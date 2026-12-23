"""Profil intégré à DocServer, sans modification des sources."""
from __future__ import annotations
import argparse, datetime, hashlib, json, os, re, sqlite3, stat, subprocess, sys, threading
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
HERE = Path(__file__).resolve().parent
APP = HERE.parent
sys.path.insert(0, str(APP.parent))
from MULTiSmartDump.worker.snapshot_worker import MultiPathSnapshotWorker, EMBEDDED_INDEX_FILENAME
from MULTiSmartDump.worker.smartignore import SmartIgnore
from MULTiSmartDump.gitignore_engine import GitIgnoreEngine
from koa_docserver.c0_scope import official_code_scope, selected_code_scope
from koa_docserver.process_windows import quiet_process_kwargs
from MULTiSmartDump.constants import ALWAYS_IGNORE_DIRS, ALWAYS_IGNORE_EXT, ALWAYS_IGNORE_FILES


def expand(s):
    return Path(os.path.expandvars(os.path.expanduser(s))).resolve()


def available_directory(raw):
    # Unavailable optional volumes are missing, not a failed whole plan.
    try:
        path = expand(raw)
        return path if path.is_dir() else None
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError as exc:
        # Windows ERROR_NO_SUCH_DEVICE (disconnected mapped/removable volume).
        if getattr(exc, 'winerror', None) == 433:
            return None
        raise


def key(p):
    return str(p).casefold() if os.name == 'nt' else str(p)


def is_under(p, parent):
    return p == parent or parent in p.parents


def linklike(p):
    s = p.lstat()
    return stat.S_ISLNK(s.st_mode) or bool(getattr(s, 'st_file_attributes', 0) & 0x400)


def load_config(path):
    c = json.loads(path.read_text(encoding='utf-8-sig'))
    if c['version'] != 1: raise ValueError('Version de profil inconnue')
    return c


def resolve_roots(entries):
    found, missing = [], []
    for e in entries:
        existing = next((p for raw in e['paths'] if (p := available_directory(raw)) is not None), None)
        if existing is None: missing.append(e); continue
        if any(is_under(existing, p) for _,p in found): continue
        found = [(i,p) for i,p in found if not is_under(p,existing)]
        found.append((e['id'],existing))
    return found, missing


def patterns(root, file):
    f = SmartIgnore(root_dir=root, log=print, smartignore_filename=str(file))
    f.load()
    return f


def git_commit(root):
    try:
        return subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'], stderr=subprocess.DEVNULL, timeout=15, **quiet_process_kwargs()).decode().strip()
    except (OSError, subprocess.SubprocessError): return None


class ProfileWorker(MultiPathSnapshotWorker):
    """Use native artifact writers; select files once, with explicit audit."""
    def __init__(self, output, stop, config, filter_file):
        super().__init__([], output, print, stop)
        self.config = config
        self.filter_file = filter_file
        self.selected = []
        self.scan_errors = []
        self.exclusions = {}
        self.commits = []
        self.large_omitted = []
        self.mode = 'code'
        self.code_roots = set()
        self.c0_document_root = None
        self.approved_receipts = {}
        self.selected_only = False
        self.on_progress = lambda **kw: None

    def file_progress(self, done, total):
        self.on_progress(step="Writing snapshot", files_done=done, files_total=total)

    def _collect_files(self, root):
        return self.selected

    def scan(self, root, mode):
        selected, errors, excluded, commits, large_omitted = [], [], {}, [], []
        smart = patterns(root, self.filter_file)
        # Use native root .smartignore semantics as well as scoped nested rules.
        local = patterns(root, root / '.smartignore') if mode == 'code' else None
        engine = GitIgnoreEngine(root, ALWAYS_IGNORE_DIRS, print, self.check_stop, lambda p: False, lambda: 'Fully Exclude')
        def note(reason): excluded[reason] = excluded.get(reason, 0) + 1
        def err(e): errors.append(str(e))
        visited = 0
        def walk(directory, inherited):
            nonlocal visited
            self.check_stop()
            rules = list(inherited)
            if mode == 'code':
                if (directory / '.git').exists():
                    commits.append({'root':str(directory),'commit':git_commit(directory)})
                for fn in ('.gitignore','.smartignore'):
                    f = directory / fn
                    if not f.is_file(): continue
                    try:
                        if linklike(f): continue
                        for line in f.read_text(encoding='utf-8-sig',errors='replace').splitlines():
                            r = engine._parse_gitignore_line(line)
                            if r: r['base'] = directory; rules.append(r)
                    except OSError as e: err(e)
            engine.rules = rules
            try:
                with os.scandir(directory) as it: entries = sorted(it, key=lambda e:e.name.casefold())
            except OSError as e: err(e); return
            for ent in entries:
                self.check_stop()
                visited += 1
                if visited % 1000 == 0: self.on_progress(step="Scanning", entries_seen=visited)
                # Refuser les métadonnées avant toute consultation du système de fichiers.
                if ent.name.casefold() == '.git':
                    note('systeme_git')
                    continue
                p = Path(ent.path)
                try:
                    if linklike(p): note('lien_ou_jonction'); continue
                    if is_under(p,self.output_root): note('sortie'); continue
                    isdir = ent.is_dir(follow_symlinks=False)
                    rel = p.relative_to(root).as_posix()
                    if isdir:
                        if mode == 'code' and (p.name.casefold() == '_references' or p in self.code_roots or (p / '.git').exists() or (self.selected_only and p.name.casefold().endswith('.wiki'))):
                            note('depot_distinct_ou_externe'); continue
                        if p.name.casefold() in ('.git','.hg','.svn','$recycle.bin','system volume information'):
                            note('systeme_git'); continue
                    if mode == 'code':
                        engine.rules = rules
                        # Only this C0 documentation tree uses the build directory name.
                        # Keep local ignore rules, nested roots and sensitive exclusions in force.
                        c0_specs = root == self.c0_document_root and rel == 'docs/target'
                        receipts = self.approved_receipts.get(root, ())
                        through_build = False
                        if receipts and 'build' in rel.split('/'):
                            through_build = isdir and any(name.startswith(rel+'/') for name in receipts)
                            if not through_build and rel not in receipts:
                                note('outside_reviewed_receipts'); continue
                        if not isdir and rel.casefold() == EMBEDDED_INDEX_FILENAME.casefold():
                            note('index_interne_reserve'); continue
                        if (not isdir and root == self.c0_document_root and rel.startswith('docs/target/')
                                and p.suffix.lower() not in {'.json', '.md'}):
                            note('format_hors_documentation_c0'); continue
                        if ((isdir and p.name.casefold() in ALWAYS_IGNORE_DIRS and not c0_specs and not through_build) or
                            (not isdir and (p.suffix.lower() in ALWAYS_IGNORE_EXT or p.name in ALWAYS_IGNORE_FILES))):
                            note('exclusion_native'); continue
                        if smart.match(rel,is_dir=isdir) or local.match(rel,is_dir=isdir) or engine.match_ignore(p,is_dir=isdir):
                            note('smartignore_gitignore'); continue
                    if isdir: walk(p,rules); continue
                    if not ent.is_file(follow_symlinks=False): note('non_regulier'); continue
                    if mode == 'code':
                        size = p.stat().st_size
                        if size > self.config['max_code_file_bytes']:
                            large_omitted.append({'path':rel,'bytes':size}); note('taille_max'); continue
                    selected.append(p)
                except OSError as e: err(e)
        walk(root,[])
        selected.sort(key=lambda p:p.relative_to(root).as_posix().casefold())
        self.scan_errors, self.exclusions, self.commits, self.large_omitted = errors, excluded, commits, large_omitted
        return selected

    def capture(self, root, stem, files, index=False):
        self.selected = files
        # detect changes during export; active data indexes are not transactional.
        before = {}
        if not index:
            for p in files:
                s=p.stat(); before[p]=(s.st_size,s.st_mtime_ns)
        self.on_progress(step="Writing index" if index else "Writing snapshot", files_done=0, files_total=len(files))
        result = self._write_index_only(root,stem) if index else self._write_snapshot(root,stem)
        self.on_progress(step="Checking sources", files_done=len(files), files_total=len(files))
        changes=[]
        for p,v in before.items():
            try:
                s=p.stat()
                if (s.st_size,s.st_mtime_ns)!=v: changes.append(str(p))
            except OSError: changes.append(str(p))
        return {'root':str(root),'zip':result.zip_path.name if result.zip_path else None,'index':result.index_path.name,'files':result.file_count,'bytes':result.total_bytes,'changed_during_export':changes}


def metadata_files(files, config):
    chosen=[]; total=0; skipped=0
    for p in files:
        name=p.name.casefold()
        if p.suffix.lower() not in ('.json','.md','.txt','.csv','.tsv','.yaml','.yml','.toml','.sha1','.sha256','.sql'): continue
        if not re.search(r'manifest|inventor|inventory|catalog|schema|licen[cs]|readme|rapport|report|audit|status|checkpoint|progress|state|sha256|sha1|provenance|version|source.registry|profile|metadata|collection', name): continue
        if re.search(r'secret|credential|token|password|private', name): continue
        try: size=p.stat().st_size
        except OSError: skipped+=1; continue
        if size>config['max_metadata_file_bytes'] or total+size>config['max_metadata_root_bytes']:
            skipped+=1; continue
        chosen.append(p); total+=size
    return chosen, skipped


def report_files(directory, config):
    # Only narrowly named project reports, not the user's general Downloads.
    selected=[]
    for p in directory.iterdir():
        if not p.is_file() or linklike(p): continue
        name=p.name.upper()
        if not (name == 'INVENTAIRE_REPOS.JSON' or (name.startswith(('DIK_V600_ALPHA7','DIK_DOC_V6','DIK_V6_','DIK_CYGNET','DIK_RECHERCHE_RESSOURCES','ENCYK')) and any(x in name for x in ('RAPPORT','AUDIT','QUALIFICATION','INVENTAIRE')))): continue
        if p.suffix.lower() not in ('.json','.zip','.txt','.md','.csv'): continue
        if p.stat().st_size<=config['max_report_file_bytes']: selected.append(p)
    # Latest five per family, without silently bundling historical snapshots.
    groups={}
    for p in selected:
        family=re.split(r'\d{8}',p.name.upper(),maxsplit=1)[0]
        if p.name.upper().startswith('DIK_V600_ALPHA7'): family='ALPHA7'
        groups.setdefault(family,[]).append(p)
    return sorted([p for group in groups.values() for p in sorted(group,key=lambda p:p.stat().st_mtime,reverse=True)[:5]],key=lambda p:p.name.casefold())[:80]


def alpha7_status(root):
    # Read only the small metadata records, never clone the live database.
    db = root / 'job' / 'language-catalog.sqlite3'
    if not db.is_file(): return {'status':'catalogue absent'}
    try:
        from contextlib import closing
        with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=0.5)) as con:
            con.execute('PRAGMA query_only=ON')
            con.execute('BEGIN')
            meta={k:json.loads(v) for k,v in con.execute("SELECT key,value FROM meta WHERE key IN ('progress','config','active_selection','last_missing_codes')")}
            streams=con.execute('SELECT COUNT(*) FROM streams').fetchone()[0]
            return {'status':'lecture seule','meta':meta,'streams':streams,'captured_at':datetime.datetime.now().isoformat()}
    except (sqlite3.Error,ValueError,OSError) as e: return {'status':'indisponible','error':str(e)}


# Exact source prerequisites for the offline regression profiles. No extra root.
REPLAY = {
    'rejean-mccormick/koa-digital-ecosystem': (
        'docs/target/README.md','docs/target/portfolio.v1.json',
        'docs/target/public-architecture.v1.json','docs/target/boundaries.v1.json'),
    'rejean-mccormick/arketype': tuple(
        f'modeles/{slug}/build/v9/build-receipt.json'
        for slug in ('taxonomie-classification','etat-systemes','dossier-suivi')),
    'rejean-mccormick/ekole-pastorale': (
        'kristals-temoins/francois-assise/build/v9/state-snapshot.json',
        'extension-arketype/overlay/modeles/unite-formation-federee/build/v9/state-snapshot.json',
        'extension-arketype/overlay/modeles/temoin-vertus-sources/build/v9/state-snapshot.json'),
    'rejean-mccormick/koa-workflow': ('Workflow-Codex.pdf','handouts/'),
    'rejean-mccormick/klinik': ('backend/requirements.lock',),
}


def code_coverage(scope, plan, summary):
    """Explain exclusions without expanding the chosen set or reading excluded roots."""
    selected = {r['repository'].casefold() for r in plan['code']}
    requested = {name.casefold() for name in plan.get('selected_repositories', [])}
    artifacts = {a['root']:a for a in summary['artifacts'] if a.get('zip')}
    rows = []
    for row in scope['code'] + scope['missing']:
        if row.get('register') != 'repositories.json':
            continue
        name = row['repository']
        key = name.casefold()
        artifact = artifacts.get(row.get('root'))
        if summary['mode'] == 'donnees':
            state = 'CODE_NOT_REQUESTED'
        elif 'selected_repositories' in plan and key not in requested:
            state = 'NOT_SELECTED'
        elif key not in selected:
            state = row.get('reason') or 'NO_ACCESSIBLE_ROOT'
        elif not artifact:
            state = 'NOT_CAPTURED'
        elif not artifact.get('files') or any(artifact.get(reason) for reason in
                ('scan_errors','changed_during_export','large_files_omitted')):
            state = 'INCOMPLETE'
        else:
            state = 'CAPTURED'
        item = {'repository':name,'state':state}
        if artifact and key in selected:
            item['archive'] = artifact['zip']
        rows.append(item)
    return sorted(rows, key=lambda item:item['repository'].casefold())


def replay_coverage(row, artifact, folder):
    """Check names from the finished ZIP, not the in-memory scan."""
    required = REPLAY.get(row['repository'].casefold(), ())
    with ZipFile(folder / artifact['zip']) as z:
        names = [item.filename for item in z.infolist() if not item.is_dir()]
        folded = {name.casefold() for name in names}
        if (len(folded) != len(names) or EMBEDDED_INDEX_FILENAME not in names
                or len(names) != artifact['files']+1):
            raise ValueError('Snapshot member list is ambiguous or incomplete')
        usable = {item.filename for item in z.infolist() if item.file_size > 0 and not item.is_dir()}
    missing = [p for p in required if not (any(k.startswith(p) for k in usable) if p.endswith('/') else p in usable)]
    return {'required':list(required), 'missing':missing,
            'state':('NOT_ASSESSED' if not required else 'MISSING' if missing else 'NAMES_PRESENT')}


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--profil',type=Path,default=HERE/'profil.json')
    ap.add_argument('--sortie',type=Path)
    ap.add_argument('--portfolio-root',type=Path,default=Path('C:/mycode'))
    ap.add_argument('--mode',choices=['tout','code','donnees'],default='tout')
    ap.add_argument('--repository', action='append', help='Exact C0 repository identity; selected code only')
    ap.add_argument('--reviewed-v9', action='store_true',
                    help='Include the six named Arketype/Pastorale JSON test receipts if local rules allow')
    ap.add_argument('--plan',action='store_true')
    ap.add_argument('--zip-global',action='store_true')
    args=ap.parse_args(argv)
    c=load_config(args.profil)
    if c.get('code_source')!='C0-live' or 'code' in c or 'references' in c:
        raise ValueError('Code roots must come exclusively from the live C0 registry')
    scope=official_code_scope(args.portfolio_root)
    if args.repository is not None:
        if not args.plan and args.mode != 'code': raise ValueError('Selected roots require code mode')
        plan=selected_code_scope(scope,args.repository)
        data=[]
    else:
        # In code-only mode, data roots are not requested: do not resolve them
        # or report an unrelated missing data disk as partial code coverage.
        data,missing_data=([],[]) if args.mode=='code' else resolve_roots(c['inventory'])
        plan={'authority':scope['authority'],'code':scope['code'], 'inventory':[{'id':i,'root':str(p)} for i,p in data], 'missing':scope['missing']+missing_data}
    code=[(r['id'],Path(r['root'])) for r in plan['code']]
    print(json.dumps(plan,ensure_ascii=False,indent=2))
    if args.plan: return 0
    out=(args.sortie or expand(c['output'])).resolve()
    if any(is_under(out,p) or is_under(p,out) for _,p in code+data): raise ValueError('Sortie et sources ne doivent pas se chevaucher')
    w=ProfileWorker(out,threading.Event(),c,HERE/'profil.smartignore')
    # Keep *all* authorized boundaries, not just selected roots.
    w.code_roots={Path(r['root']) for r in scope['code']}
    w.c0_document_root = next((Path(r['root']) for r in plan['code']
        if r.get('repository','').casefold() == 'rejean-mccormick/koa-digital-ecosystem'), None)
    by_code = {r['id']:r for r in plan['code']}
    if args.reviewed_v9:
        for row in plan['code']:
            receipts = [p for p in REPLAY.get(row['repository'].casefold(), ()) if '/build/v9/' in p]
            if receipts:
                w.approved_receipts[Path(row['root'])] = receipts
    w.selected_only=args.repository is not None
    out.mkdir(parents=True,exist_ok=True)
    w.output_dir=w._make_run_folder()
    summary={'profile_version':1,'mode':args.mode,'started':datetime.datetime.now().isoformat(),'plan':plan,'artifacts':[],'errors':[],'interrupted':False}
    summary['reviewed_v9'] = args.reviewed_v9
    def save():
        summary['c0_coverage'] = code_coverage(scope, plan, summary)
        (w.output_dir/'REPRISE_MANIFEST.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    tasks = ([] if args.mode == 'donnees' else [(i,p,'code') for i,p in code])
    if args.mode != 'code':
        tasks += [(i,p,'inventory') for i,p in data]
        tasks += [(f'RAPPORTS_{n+1}', p, 'reports') for n,d in enumerate(c['report_dirs']) if (p := available_directory(d)) is not None]
    done = 0
    def emit(**values):
        print('SMARTDUMP_PROGRESS '+json.dumps({'done':done,'total':len(tasks),**values},ensure_ascii=False),flush=True)
    emit(step='Preparing',root='')
    def run_root(i,p,mode):
        print('\n===',i,p,mode,'===',flush=True)
        stem=w._safe_name(i)
        files=w.scan(p,mode)
        artifact=w.capture(p,stem,files,index=mode=='inventory')
        artifact.update({'excluded':w.exclusions,'scan_errors':w.scan_errors,'git_commits':w.commits,'large_files_omitted':w.large_omitted})
        if mode == 'code':
            artifact['replay'] = replay_coverage(by_code[i], artifact, w.output_dir)
        summary['artifacts'].append(artifact)
        if i=='C_alpha7_atelier':
            summary['alpha7']=alpha7_status(p)
        if mode=='inventory':
            selected,skipped=metadata_files(files,c)
            if selected:
                meta=w.capture(p,stem+'_METADONNEES',selected)
                meta['metadata_skipped_limits']=skipped
                summary['artifacts'].append(meta)
            else: artifact['metadata_skipped_limits']=skipped
        save()
    try:
        for i,p,mode in tasks:
            emit(root=i,step='Scanning',files_done=None,files_total=None,entries_seen=0)
            w.on_progress = lambda _root=i, **kw: emit(root=_root,**kw)
            try:
                if mode=='reports':
                    files=report_files(p,c)
                    if files: summary['artifacts'].append(w.capture(p,i,files))
                else:
                    run_root(i,p,mode)
            except Exception as e:
                summary['errors'].append({'root':str(p),'error':str(e)}); save()
            done += 1
            emit(root=i,step='Processed',files_done=None,files_total=None)
    except KeyboardInterrupt:
        summary['interrupted']=True
    finally:
        summary['ended']=datetime.datetime.now().isoformat(); save()
    bad=summary['errors'] or summary['interrupted'] or any(a.get('scan_errors') or a.get('changed_during_export') for a in summary['artifacts'])
    print('\nDOSSIER:',w.output_dir,flush=True)
    if args.zip_global and not summary['interrupted']:
        bundle=w.output_dir.with_suffix('.zip'); tmp=bundle.with_suffix('.zip.part')
        with ZipFile(tmp,'w',compression=ZIP_STORED) as z:
            for p in sorted(w.output_dir.iterdir()):
                if p.is_file() and not p.name.endswith('.partial'): z.write(p,p.name)
        tmp.replace(bundle)
        h=hashlib.sha256()
        with bundle.open('rb') as f:
            for block in iter(lambda:f.read(4*1024*1024),b''): h.update(block)
        bundle.with_suffix('.zip.sha256').write_text(h.hexdigest()+'  '+bundle.name+'\n',encoding='ascii')
        print('ZIP GLOBAL:',bundle,flush=True)
        print('SHA256:',h.hexdigest(),flush=True)
    print('Voir REPRISE_MANIFEST.json pour chemins manquants, exclusions et erreurs.')
    return 2 if bad or plan['missing'] else 0

if __name__=='__main__': sys.exit(main())
