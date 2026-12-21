"""Embedded SmartDump delivery. No shell or source writes."""
from __future__ import annotations
import hashlib, json, os, re, subprocess, sys, tempfile, threading, uuid, zipfile
from pathlib import Path
from .file_index import delivery_index
from .process_windows import quiet_process_kwargs
from .c0_scope import official_code_scope, selected_code_scope
from .structured_export import build_structured_export, utc_now

PROFILE_NAME = re.compile(r'Profil_[A-Za-z0-9_-]{1,80}')
MODES = ('code', 'donnees', 'tout')
CONFIRM = 'BUILD SMARTDUMP DELIVERY'


def digest(path, on_bytes=None):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
            if on_bytes: on_bytes(len(block))
    return h.hexdigest()


def plan_digest(plan):
    return hashlib.sha256(json.dumps(plan,sort_keys=True,ensure_ascii=False).encode('utf-8')).hexdigest()


def overlaps(a, b):
    return a == b or a in b.parents or b in a.parents


class SmartDumpDelivery:
    def __init__(self, sources, local_wikis, export_dir, exports, app_root=None):
        self.sources, self.local_wikis = sources, local_wikis
        self.export_dir, self.exports = Path(export_dir), exports
        self.app_root = Path(app_root or (Path(__file__).resolve().parent.parent / 'MULTiSmartDump')).resolve()
        self.lock = threading.Lock()
        self.jobs = {}

    def profiles(self):
        rows = []
        if (self.app_root/'worker'/'snapshot_worker.py').is_file():
            for p in sorted(self.app_root.iterdir()):
                if PROFILE_NAME.fullmatch(p.name) and p.is_dir() and p.resolve().parent == self.app_root:
                    if all((p/n).is_file() and (p/n).resolve().parent == p.resolve() for n in ('reprise.py','profil.json','profil.smartignore')):
                        rows.append({'id':p.name, 'label':p.name.removeprefix('Profil_').replace('_',' '), 'path':str(p)})
        return {'root':str(self.app_root), 'profiles':rows,
                'note':'Bundled reprise.py profiles. No external SmartDump installation required.'}

    def _profile(self, name):
        if not isinstance(name,str) or name not in {p['id'] for p in self.profiles()['profiles']}:
            raise ValueError('Select an installed SmartDump profile')
        return self.app_root/name

    def _command(self,p,*args):
        return [sys.executable, '-u', str(p/'reprise.py'), '--profil',str(p/'profil.json'),'--portfolio-root',str(Path(self.sources.root).resolve()),*args]

    def _selected_ids(self, body):
        if 'repositories' not in body: return None
        ids=body['repositories']; catalog=self.sources.catalog.repo_by_id
        if (not isinstance(ids,list) or not 1<=len(ids)<=200
                or any(not isinstance(x,str) or x not in catalog for x in ids)
                or len(set(ids))!=len(ids)):
            raise ValueError('Select distinct known repositories')
        return sorted(ids)

    def _selection_args(self, ids):
        return [arg for rid in ids for arg in ('--repository',self.sources.catalog.repo_by_id[rid]['full_name'])] if ids is not None else []

    def _plan(self,p,ids=None,mode="tout"):
        result=subprocess.run(self._command(p,'--plan','--mode',mode,*self._selection_args(ids)), **quiet_process_kwargs(),cwd=p, capture_output=True, encoding='utf-8',errors='replace',timeout=60,check=False,env=dict(os.environ,PYTHONIOENCODING='utf-8',PYTHONUTF8='1'))
        if result.returncode: raise RuntimeError('SmartDump plan failed: '+result.stderr[-600:])
        try: plan=json.loads(result.stdout)
        except ValueError as exc: raise RuntimeError('Incompatible SmartDump plan output') from exc
        for key in ('code','inventory','missing'):
            if not isinstance(plan.get(key),list): raise RuntimeError('Invalid SmartDump plan')
        for row in plan['code']+plan['inventory']:
            if not isinstance(row,dict) or not isinstance(row.get('root'),str) or not Path(row['root']).is_absolute():
                raise RuntimeError('Invalid SmartDump root')
        authority=official_code_scope(self.sources.root)
        if ids is not None:
            expected=selected_code_scope(authority,[self.sources.catalog.repo_by_id[rid]['full_name'] for rid in ids])
            if plan!=expected: raise RuntimeError('SmartDump plan differs from selected live C0 scope')
        elif plan.get('authority')!=authority['authority'] or plan['code']!=authority['code']:
            raise RuntimeError('SmartDump plan is not the live C0 declared scope')
        return plan

    def _fingerprints(self,p):
        return {n:digest(p/n) for n in ('reprise.py','profil.json','profil.smartignore')}

    def _doc_ids(self,plan):
        roots={r['repository'].casefold():Path(r['root']).resolve() for r in plan['code']}
        result=[]
        for rid,row in self.sources.catalog.repo_by_id.items():
            expected=roots.get(row['full_name'].casefold())
            if expected is None: continue
            local=self.sources.registry.resolve(row['full_name'])
            if local is not None and Path(local).resolve()==expected: result.append(rid)
        return sorted(result)

    def preview(self,body):
        p=self._profile(body.get('profile'))
        hashes=self._fingerprints(p)
        ids=self._selected_ids(body)
        if ids is not None and p.name!='Profil_Reprise_kOA': raise ValueError('Selected export requires the bundled kOA profile')
        mode=body.get('mode','code' if ids is not None else 'tout')
        if mode not in MODES or (ids is not None and mode!='code'): raise ValueError('Invalid preview mode')
        plan=self._plan(p,ids,mode)
        if self._fingerprints(p)!=hashes: raise RuntimeError('Profile changed during preview')
        docs = body.get('documents', 'profile')
        if docs not in ('none','profile','all') or (ids is not None and docs=='all'): raise ValueError('Invalid document scope')
        document_ids = [] if docs == 'none' else (ids if ids is not None else
                         sorted(self.sources.catalog.repo_by_id) if docs == 'all' else self._doc_ids(plan))
        return {'profile':p.name,'plan':plan,'fingerprints':hashes,'plan_sha256':plan_digest(plan),'document_repositories':document_ids}

    def start(self,body):
        if body.get('confirm')!=CONFIRM: raise ValueError('Explicit delivery confirmation missing')
        mode=body.get('mode','tout'); docs=body.get('documents','profile')
        if mode not in MODES or docs not in ('none','profile','all'): raise ValueError('Invalid delivery mode or document scope')
        wikis=body.get('include_wikis',False)
        if type(wikis) is not bool: raise ValueError('Invalid wiki option')
        history=body.get('include_history',False)
        if type(history) is not bool: raise ValueError('Invalid history option')
        budget=body.get('max_mb',2048)
        if type(budget) is not int or budget not in (256,512,1024,2048,4096,8192): raise ValueError('Invalid document budget')
        p=self._profile(body.get('profile'))
        selected_ids=self._selected_ids(body)
        if selected_ids is not None and (p.name!='Profil_Reprise_kOA' or mode!='code' or docs not in ('profile','none')):
            raise ValueError('Selected export requires kOA code mode with selected documentation or none')
        # Legacy advanced mode still ignores wiki options when documents=none.
        include_documents=docs!='none'
        include_document_archive=include_documents or (selected_ids is not None and wikis)
        hashes=self._fingerprints(p)
        if body.get('fingerprints')!=hashes: raise ValueError('Preview required or profile changed; preview again')
        with self.lock:
            if any(j['status']=='RUNNING' for j in self.jobs.values()): raise RuntimeError('SmartDump delivery already running')
            jid=str(uuid.uuid4())
            job={'id':jid,'status':'RUNNING','phase':'PLAN','current':'Reading bundled profile','started_at':utc_now(),'result':None,'error':None,'progress':{'stage':'Plan','done':None,'total':None}}
            self.jobs[jid]=job
        def update(**values):
            with self.lock: job.update(values)
        def worker():
            tmp=None
            try:
                plan=self._plan(p,selected_ids,mode)
                if self._fingerprints(p)!=hashes or plan_digest(plan)!=body.get('plan_sha256'): raise RuntimeError('Profile or source plan changed after confirmation; preview again')
                self.export_dir.mkdir(parents=True,exist_ok=True)
                out=self.export_dir.resolve()
                if overlaps(out,Path(self.sources.root).resolve()) or any(overlaps(out,Path(r['root']).resolve()) for r in plan['code']+plan['inventory']):
                    raise ValueError('Delivery output overlaps source roots')
                with tempfile.TemporaryDirectory(prefix='.smartdump-',dir=out) as work:
                    work=Path(work); logs=work/'run.log'; stage=work/'smartdump'; stage.mkdir()
                    update(phase='SMARTDUMP',current='Running native profile',progress={'stage':'SmartDump roots','done':None,'total':None})
                    env=dict(os.environ,PYTHONIOENCODING='utf-8',PYTHONUTF8='1')
                    with logs.open('w',encoding='utf-8') as log:
                        with subprocess.Popen(self._command(p,'--mode',mode,'--sortie',str(stage),*self._selection_args(selected_ids)), **quiet_process_kwargs(),cwd=p,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf-8',errors='replace',env=env) as child:
                            for line in child.stdout:
                                log.write(line)
                                if line.startswith('SMARTDUMP_PROGRESS '):
                                    try:
                                        event=json.loads(line[len('SMARTDUMP_PROGRESS '):])
                                        done,total=event['done'],event['total']
                                        if type(done) is not int or type(total) is not int or not 0<=done<=total: raise ValueError('Invalid counters')
                                        update(progress={'stage':'SmartDump roots',**event},current=f"{event.get('root','')} — {event.get('step','')}")
                                    except (ValueError,KeyError,TypeError):
                                        pass  # Old/custom profiles can still emit plain-text logs.
                                elif line.strip(): update(current=line.strip()[:400])
                            rc=child.wait()
                    manifests=list(stage.glob('*/REPRISE_MANIFEST.json'))
                    if rc not in (0,2) or len(manifests)!=1: raise RuntimeError(f'SmartDump failed ({rc}); no valid run manifest')
                    mp=manifests[0]; report=json.loads(mp.read_text(encoding='utf-8'))
                    if report.get('interrupted'): raise RuntimeError('SmartDump interrupted')
                    if self._fingerprints(p)!=hashes: raise RuntimeError('Profile changed during export')
                    if report.get('plan')!=plan: raise RuntimeError('Source plan changed during export; preview again')
                    artifacts=report.get('artifacts',[])
                    if not isinstance(artifacts,list): raise RuntimeError('Invalid SmartDump manifest')
                    expected={'REPRISE_MANIFEST.json'}
                    for a in artifacts:
                        for k in ('zip','index'):
                            if a.get(k):
                                name=a[k]
                                if not isinstance(name,str) or Path(name).name!=name or '/' in name or '\\' in name: raise RuntimeError('Unsafe artifact name')
                                expected.add(name)
                    if not artifacts and selected_ids is None: raise RuntimeError('SmartDump produced no artifacts')
                    if selected_ids is not None:
                        allowed={Path(r['root']).resolve() for r in plan['code']}
                        if any(not isinstance(a.get('root'),str) or Path(a['root']).resolve() not in allowed for a in artifacts):
                            raise RuntimeError('Artifact outside selected C0 scope')
                    files=[]
                    for name in sorted(expected):
                        f=mp.parent/name
                        if not f.is_file() or f.is_symlink(): raise RuntimeError('Missing SmartDump artifact: '+name)
                        files.append(('smartdump/'+name,f))
                    partial=bool(rc or plan['missing'] or report.get('errors') or any(a.get('scan_errors') or a.get('changed_during_export') or a.get('large_files_omitted') or a.get('metadata_skipped_limits') for a in artifacts))
                    if selected_ids is not None and {Path(a['root']).resolve() for a in artifacts} != allowed:
                        partial=True
                    doc_summary=None
                    ids=[]
                    if include_document_archive:
                        doc_progress={'stage':'Documentation','done':None,'total':None}
                        update(phase='DOCUMENTS',current='Building existing structured documentation export',progress=dict(doc_progress))
                        def document_progress(**kw):
                            doc_progress.update({k:v for k,v in kw.items() if k!='current'})
                            values={'progress':dict(doc_progress)}
                            if 'current' in kw: values['current']=str(kw['current'])[:400]
                            update(**values)
                        ids=selected_ids if selected_ids is not None else (sorted(self.sources.catalog.repo_by_id) if docs=='all' else self._doc_ids(plan))
                        if not ids:
                            partial=True; doc_summary={'status':'PARTIAL','reason':'No catalog projects matched profile roots'}
                        else:
                            req={'confirm':'EXPORT TOTAL STRUCTURE','scope':'selected','repositories':ids,'include_documents':include_documents,'include_wikis':wikis,'include_history':history,'max_mb':budget}
                            wiki_roots={Path(r['root']).resolve() for r in plan['code']}
                            if selected_ids is not None or docs=='all':
                                # Include wikis only for explicit resolved documentary owners or selected C0 roots.
                                wiki_roots.update(Path(local).resolve() for rid in ids
                                    if (local:=self.sources.registry.resolve(self.sources.catalog.repo_by_id[rid]['full_name'])) is not None)
                            res=build_structured_export(req,self.sources,self.local_wikis,work/'docs',document_progress, allowed_wiki_repo_roots=wiki_roots)
                            doc_summary=res['summary']; partial|=doc_summary['status']!='COMPLETE'
                            files.append(('documentation/'+res['filename'],Path(res['path'])))
                    update(phase='PACKAGING',current='Hashing and packaging artifacts',progress={'stage':'Packaging artifacts','done':0,'total':len(files)})
                    manifest={'format':'koa.doc-server.smartdump-delivery.v1','profile':p.name,'profile_sha256':hashes,'c0_authority':plan['authority'],'mode':mode,'document_scope':docs,'document_summary':doc_summary,'smartdump_exit':rc,'status':'PARTIAL' if partial else 'COMPLETE','files':[],'created_at':utc_now()}
                    matched={self.sources.catalog.repo_by_id[rid]['full_name'].casefold() for rid in ids}
                    manifest['document_options']={'include_documents':include_documents,'include_wikis':wikis,'include_history':history,'max_mb':budget,'applied':include_document_archive}
                    if selected_ids is not None:
                        manifest['selected_catalog_ids']=selected_ids
                        manifest['code_unavailable']=plan['missing']
                        manifest['code_roots_without_artifact']=[r['repository'] for r in plan['code'] if Path(r['root']).resolve() not in {Path(a['root']).resolve() for a in artifacts}]
                    manifest['document_coverage']={'matched_catalog_ids':ids,'unmatched_code_roots':[r['id'] for r in plan['code'] if r['repository'].casefold() not in matched] if include_document_archive else []}
                    target=out/('kOA_SMARTDUMP_'+jid+'.zip'); tmp=out/('.'+jid+'.part')
                    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
                        for n,(arc,f) in enumerate(files,1):
                            update(current='Hashing '+arc,progress={'stage':'Packaging artifacts','done':n-1,'total':len(files)})
                            manifest['files'].append({'path':arc,'bytes':f.stat().st_size,'sha256':digest(f)})
                            update(current='Packaging '+arc)
                            z.write(f,arc)
                            update(progress={'stage':'Packaging artifacts','done':n,'total':len(files)})
                        update(phase='INDEX',current='Building file navigation index')
                        catalog_ids={self.sources.catalog.repo_by_id[rid]['full_name'].casefold():rid for rid in self._doc_ids(plan)}
                        manifest['navigation_index']=delivery_index(z,files,artifacts,plan,catalog_ids,update)
                        z.writestr('DELIVERY_MANIFEST.json',json.dumps(manifest,ensure_ascii=False,indent=2))
                        z.writestr('START_HERE.md','# kOA — Reprise\n\nRead DELIVERY_MANIFEST.json first, then smartdump/REPRISE_MANIFEST.json. Use navigation/FILE_INDEX.json and navigation/FILES.jsonl to locate files across nested ZIPs. Open each nested ZIP and its index as needed. Documentation uses the existing DocServer structured export and its own exclusions. Inventories are metadata, not copies of live databases. Verify content before sharing.\n')
                    size=tmp.stat().st_size; checked=0; last_report=0
                    update(phase='VERIFY',current='SHA-256 of final archive',progress={'stage':'Archive verification (bytes)','done':0,'total':size})
                    def hash_progress(n):
                        nonlocal checked,last_report
                        checked+=n
                        if checked-last_report>=8*1024*1024 or checked==size:
                            last_report=checked
                            update(progress={'stage':'Archive verification (bytes)','done':checked,'total':size})
                    checksum=digest(tmp,hash_progress); os.replace(tmp,target)
                    with self.lock:
                        self.exports[jid]=target
                        job.update(status=manifest['status'],phase='DONE',finished_at=utc_now(),progress={'stage':'Finished','done':1,'total':1},result={'filename':target.name,'sha256':checksum,'download_url':'/api/download/'+jid,'manifest':manifest})
            except Exception as exc:
                if tmp is not None: tmp.unlink(missing_ok=True)
                update(status='FAILED',phase='FAILED',error=f'{type(exc).__name__}: {str(exc)[:600]}',finished_at=utc_now())
        threading.Thread(target=worker,daemon=True,name='SmartDumpDelivery').start()
        return self.public(jid)

    def public(self,jid):
        with self.lock:
            if jid not in self.jobs: raise FileNotFoundError('Unknown SmartDump delivery')
            return json.loads(json.dumps(self.jobs[jid]))
