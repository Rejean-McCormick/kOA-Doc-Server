"""Klinik CLI using the native C0 catalogue, ExplorerGroups and SmartDump delivery."""
from __future__ import annotations
import argparse, hashlib, json, os, sys, tempfile, threading, time, zipfile
from datetime import datetime
from pathlib import Path
from koa_docserver.core import Sources, windows_rebase
from koa_docserver.c0_scope import C0, official_code_scope, selected_code_scope
from koa_docserver.smartdump_delivery import SmartDumpDelivery, CONFIRM, digest
from koa_docserver.wiki_library import LocalWikiLibrary
from MULTiSmartDump.Profil_Reprise_kOA.reprise import ProfileWorker, load_config, HERE, linklike

def require(condition, message):
    if not condition: raise ValueError(message)

def scope_for(root):
    p=root/C0/'klinik-local-scope.v1.json'
    d=json.loads(p.read_text(encoding='utf-8-sig'))
    require(d.get('format')=='koa.klinik.local-scope.v1','Invalid Klinik scope')
    return d

def get_members(sources,scope):
    result=[]
    for name in scope['group']['repositories']:
        ids=[rid for rid,row in sources.catalog.repo_by_id.items() if row['full_name'].casefold()==name.casefold()]
        require(len(ids)==1,'Missing or ambiguous catalogue identity: '+name)
        result.append(ids[0])
    return result

def check_plan(root,scope):
    plan=selected_code_scope(official_code_scope(root),scope['group']['repositories'])
    require(not plan['missing'],'Unresolved or changed C0 root: '+json.dumps(plan['missing'],ensure_ascii=False))
    for row in plan['code']:
        print('CODE:',row['repository'],row['root'],flush=True)
    return plan

RECONCILED_WARNING = ('Saved groups were reconciled with the current catalogue. '
                      'Unavailable repositories are omitted; former reference groups are retained as custom groups.')

def check_group_view(view):
    warning=view.get('warning')
    require(not warning or (warning==RECONCILED_WARNING and view.get('customized') is True),
            'Existing group file requires operator review: '+str(warning))
    return warning==RECONCILED_WARNING

def ensure_group(sources,scope):
    ids=get_members(sources,scope); cfg=scope['group']; store=sources.explorer_groups
    view=store.public()
    reconciled=check_group_view(view)
    groups=list(view['groups'])
    matches=[g for g in groups if g['id']==cfg['id'] or g['label'].casefold()==cfg['label'].casefold()]
    require(len(matches)<=1,'Ambiguous existing Klinik group')
    gid=matches[0]['id'] if matches else cfg['id']
    replacement=dict(id=gid,label=cfg['label'],repository_ids=ids)
    if matches: groups=[replacement if g['id']==gid else g for g in groups]
    else: groups.append(replacement)
    if reconciled:
        # Preserve the exact pre-reconciliation user file even outside the installer.
        folder=store.path.parent/'Klinik-group-reconciliation-backups'
        folder.mkdir(parents=True,exist_ok=True)
        backup=folder/('explorer-groups-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.json')
        with backup.open('xb') as f: f.write(store.path.read_bytes())
        print('GROUP RECONCILIATION: original groups backed up to',backup,flush=True)
    if reconciled or groups!=view['groups']:
        store.save(dict(revision=view['revision'],groups=groups))
    print('GROUP:',cfg['label'],len(ids),'repositories',flush=True)
    return ids

def current_group(sources,scope):
    view=sources.explorer_groups.public(); cfg=scope['group']
    check_group_view(view)
    groups=[g for g in view['groups'] if g['label'].casefold()==cfg['label'].casefold()]
    require(len(groups)==1,'Run group registration first')
    ids=groups[0]['repository_ids']; expected=get_members(sources,scope)
    require(set(ids)==set(expected),'Klinik group changed; reconcile against C0 scope before snapshot')
    return ids

def safe_physical(root,p):
    return (p.is_dir() and p.resolve()==p.absolute() and root in p.parents
            and not any(linklike(x) for x in (p,*p.parents) if x!=root and root in x.parents))

def inventory(root,scope,stage):
    stage.mkdir()
    worker=ProfileWorker(stage,threading.Event(),load_config(HERE/'profil.json'),HERE/'profil.smartignore')
    worker.output_dir=stage
    result=[]
    for row in scope['data_inventory']:
        p=windows_rebase(row['local_root'],root)
        if not safe_physical(root,p):
            result.append(dict(id=row['id'],root=str(p),status='MISSING_OR_UNSAFE',required=row['required']))
            continue
        files=worker.scan(p,'inventory')
        artifact=worker.capture(p,row['id'],files,index=True)
        result.append(dict(id=row['id'],status='PARTIAL' if worker.scan_errors else 'COMPLETE',required=row['required'],
                           scan_errors=worker.scan_errors,excluded=worker.exclusions,**artifact))
    reference=windows_rebase(scope['data_inventory'][0]['local_root'],root)
    proofs=[]
    for rel in scope['reference_receipts']:
        p=reference/rel
        if (safe_physical(root,reference) and p.is_file() and p.resolve()==p.absolute()
                and reference in p.parents and p.stat().st_size<=4*1024*1024
                and not any(linklike(x) for x in (p,*p.parents) if x!=reference and reference in x.parents)):
            raw=p.read_bytes(); json.loads(raw)
            target=stage/'proofs'/rel; target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
            proofs.append(dict(path=rel,sha256=hashlib.sha256(raw).hexdigest(),status='COPIED'))
        else: proofs.append(dict(path=rel,status='MISSING_OR_UNSAFE'))
    partial=any(r['required'] and r['status']!='COMPLETE' for r in result) or any(p['status']!='COPIED' for p in proofs)
    manifest=dict(format='koa.klinik.data-inventory.v1',status='PARTIAL' if partial else 'COMPLETE',roots=result,proofs=proofs,raw_data_copied=False)
    (stage/'INVENTORY_MANIFEST.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    return manifest

def snapshot(root,data,output,sources,scope):
    ids=current_group(sources,scope)
    plan=check_plan(root,scope)
    output=output.resolve(strict=True)
    require(all(not (output==Path(r['root']) or Path(r['root']) in output.parents) for r in plan['code']),'Output is inside a code root')
    require(root!=data.resolve() and root not in data.resolve().parents,'Doc Server data must be outside portfolio')
    data.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='klinik-snapshot-',dir=data) as temp:
        work=Path(temp); export_dir=work/'exports'; exports={}
        manager=SmartDumpDelivery(sources,LocalWikiLibrary(sources,export_dir),export_dir,exports)
        request=dict(profile='Profil_Reprise_kOA',repositories=ids,mode='code',documents='profile',include_wikis=True,include_history=False,max_mb=1024)
        preview=manager.preview(request)
        require(preview['plan']==plan,'Selected C0 plan changed')
        job=manager.start(dict(request,confirm=CONFIRM,fingerprints=preview['fingerprints'],plan_sha256=preview['plan_sha256']))
        jid=job['id']; last=None
        while job['status']=='RUNNING':
            progress=(job['phase'],job['current'])
            if progress!=last: print(*progress,flush=True);last=progress
            time.sleep(.5);job=manager.public(jid)
        require(job['status'] in ('COMPLETE','PARTIAL'),'Doc Server delivery failed: '+str(job.get('error')))
        native=exports[jid]
        require(digest(native)==job['result']['sha256'],'Native ZIP checksum mismatch')
        inventory_manifest=inventory(root,scope,work/'inventory')
        stamp=datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        state='COMPLETE' if job['status']==inventory_manifest['status']=='COMPLETE' else 'PARTIAL'
        target=output/f'Klinik-Snapshot-{stamp}.zip'
        tmp=target.with_suffix('.zip.partial')
        try:
            with zipfile.ZipFile(tmp,'x',compression=zipfile.ZIP_DEFLATED,allowZip64=True) as z:
                files=[]
                def add(path,name):
                    z.write(path,name);files.append(dict(path=name,sha256=digest(path),bytes=path.stat().st_size))
                add(native,'docserver-delivery.zip')
                for p in sorted((work/'inventory').rglob('*')):
                    if p.is_file(): add(p,'inventory/'+p.relative_to(work/'inventory').as_posix())
                manifest=dict(format='koa.klinik.snapshot.v1',status=state,group='Klinik',repositories=scope['group']['repositories'],
                              native_delivery_status=job['status'],inventory_status=inventory_manifest['status'],files=files,clinical_admission=False)
                z.writestr('KLINIK_SNAPSHOT_MANIFEST.json',json.dumps(manifest,indent=2,ensure_ascii=False))
                z.writestr('START_HERE.md','# Klinik snapshot\nOpen docserver-delivery.zip for native code, documentation, wiki and navigation. The inventory directory lists large data files and selected engineering receipts; no raw medical databases. Read both manifests and review private content before sharing.\n')
            with zipfile.ZipFile(tmp) as z: require(z.testzip() is None,'ZIP CRC verification failed')
            checksum=digest(tmp)
            require(not target.exists(),'Snapshot destination collision')
            os.rename(tmp,target)
            target.with_suffix('.zip.sha256').write_text(checksum+'  '+target.name+'\n',encoding='ascii')
            print(state, target, '\nSHA256:',checksum,flush=True)
        finally: tmp.unlink(missing_ok=True)
        return 0 if state=='COMPLETE' else 2

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path('C:/mycode'))
    p.add_argument('--data',type=Path,default=Path(os.environ.get('KOA_DOCSERVER_DATA',str(Path.home()/'Downloads'/'kOA_DocServer'))))
    p.add_argument('--output',type=Path)
    p.add_argument('action',choices=['group','check','snapshot'])
    a=p.parse_args(argv)
    root=a.root.resolve(strict=True); scope=scope_for(root);sources=Sources(root,a.data)
    if a.action=='group': check_plan(root,scope);ensure_group(sources,scope);return 0
    if a.action=='check': check_plan(root,scope);current_group(sources,scope);return 0
    require(a.output is not None,'Specify output directory')
    return snapshot(root,a.data,a.output,sources,scope)

if __name__=='__main__':
    try: sys.exit(main())
    except (OSError,ValueError,RuntimeError) as e: print('ERROR:',e,file=sys.stderr);sys.exit(1)
