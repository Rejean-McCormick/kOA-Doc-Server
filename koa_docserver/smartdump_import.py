"""Import local source_root declarations from SmartDump without extracting code.

This never writes to projects, does not infer GitHub URLs and cannot start any
snapshotted executable. The new inventory goes to the Doc Server data folder.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath
from zipfile import ZipFile, BadZipFile
from .core import DATA, load_json

FORMAT = 'koa.doc-server.smartdump-roots.v1'
ALIASES = {
    'atelierimages':'ekoleatelierimages',
    'ecolepastorale':'ekolepastorale',
    'koadegithubaudit':'koadigitalecosystemgithubaudit',
    'koalinux':'koalinuxkoali',
}

def normalize(s: str) -> str:
    return re.sub(r'[^a-z0-9]','',s.casefold())


def identities(prior: dict | None = None) -> dict[str,str]:
    native = load_json(DATA/'catalog.fallback.v1.json', {})
    known = {}
    for c in native.get('categories', []):
        for row in c.get('repositories',[]):
            full=row.get('full_name')
            if full: known[normalize(full.split('/')[-1])] = full
    for row in (prior or {}).get('projects',[]):
        full,key=row.get('full_name'),row.get('snapshot_key')
        if full and key:known.setdefault(normalize(key),full)
    return known


def parse_smartdump(path:Path, prior:dict|None=None)->dict:
    if not path.is_file():raise FileNotFoundError(f'SmartDump introuvable : {path}')
    if path.stat().st_size > 8*1024*1024*1024:raise ValueError('Archive > 8 Gio')
    previous = prior if isinstance(prior,dict) and prior.get('format')==FORMAT else {}
    known=identities(previous)
    records={r['snapshot_key'].casefold():r for r in previous.get('projects',[]) if isinstance(r,dict) and r.get('snapshot_key')}
    imported=0
    with ZipFile(path) as z:
        candidates=[i for i in z.infolist() if i.filename.endswith('_Index_Code_snapshot.txt') and not i.is_dir()]
        if not 1 <= len(candidates) <= 500:raise ValueError('Aucun index SmartDump valide (ou trop de projets)')
        for item in candidates:
            if item.file_size>8_000_000:raise ValueError('Index trop grand : '+item.filename)
            key=Path(item.filename).name.removesuffix('_Index_Code_snapshot.txt')
            if not re.fullmatch(r'[A-Za-z0-9_.()\-]+',key):raise ValueError('Nom de projet invalide')
            txt=z.read(item).decode('utf8',errors='replace')
            fields={k:v.strip() for k,v in re.findall(r'^(generated_at|source_root|file_count|zip_file):[ \t]*(.*)$',txt,re.M)}
            local=fields.get('source_root','')
            if not re.fullmatch(r'C:\\mycode\\[^\r\n\x00]+',local,re.I):raise ValueError('Racine hors C:\\mycode : '+key)
            win=PureWindowsPath(local)
            if '..' in win.parts or '.' in win.parts:raise ValueError('Racine traversante')
            try:win.relative_to(PureWindowsPath('C:/mycode'))
            except ValueError:raise ValueError('Racine non admissible')
            norm=normalize(key)
            full=known.get(norm) or known.get(ALIASES.get(norm,'')) or ('LocalSnapshot/'+key)
            records[key.casefold()]={
                'snapshot_key':key,'full_name':full,'local_root':local,
                'snapshot_at':fields.get('generated_at'),
                'file_count':int(fields.get('file_count','0')),
                'snapshot_zip':fields.get('zip_file',key+'_Code_snapshot.zip'),
                'source_archive':path.name,
                'origin':'SMARTDUMP_INDEX.source_root',
                'catalogue_name_matched':not full.startswith('LocalSnapshot/'),
                'github_identity_verified':False}
            imported+=1
    with path.open('rb') as handle:
        digest=hashlib.file_digest(handle,'sha256').hexdigest()
    return {'format':FORMAT,'source_archive':path.name,'source_sha256':digest,
            'imported_at':datetime.now(timezone.utc).isoformat(),
            'imported_count':imported,'projects':sorted(records.values(),key=lambda r:r['snapshot_key'].casefold()),
            'method':'index declarations only; live paths not verified; owner repositories not changed'}


def main(argv=None)->int:
    p=argparse.ArgumentParser(description='Import SmartDump index paths without extracting repositories')
    p.add_argument('archive',type=Path)
    p.add_argument('--data',type=Path,default=Path.home()/'Downloads'/'kOA_DocServer')
    p.add_argument('--apply',action='store_true',help='Confirm writing outside source repositories')
    opts=p.parse_args(argv)
    target=opts.data/'smartdump-roots.v1.json'
    prior=load_json(target,load_json(DATA/'smartdump-roots.v1.json',{}))
    result=parse_smartdump(opts.archive,prior)
    print('Archive :',opts.archive)
    print('Imported projects:',result['imported_count'],' | referenced: ',len(result['projects']))
    print('Destination :',target)
    if not opts.apply:
        print('Aucune modification. Relancer avec --apply pour enregistrer les chemins.')
        return 0
    target.parent.mkdir(parents=True,exist_ok=True)
    if target.is_file():
        backup=target.with_name('smartdump-roots.previous.json')
        backup.write_bytes(target.read_bytes())
    tmp=target.with_name('smartdump-roots.tmp')
    tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    tmp.replace(target)
    print('[OK] Registry updated. Restart Doc Server to refresh the selection.')
    return 0

if __name__=='__main__':
    raise SystemExit(main())
