"""Optional, local composition of verified R3 captures. No source collection or Git."""
from __future__ import annotations
import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
import threading
import uuid
import zipfile
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path, PurePosixPath
from urllib.parse import quote
from .content_classification import classify_row
from .context_balance import build_context

FORMAT = 'koa.docserver.corpus.v2'
CONFIRM = 'BUILD UNIFIED CORPUS'
ROWS = 'navigation/FILES.jsonl'
SUMMARY = 'navigation/FILE_INDEX.json'
INDEX_FORMAT = 'koa.doc-server.file-index.v1'
SOURCE_FORMATS = {'koa.doc-server.export.v1','koa.doc-server.structured-ai-export.v1',
                  'koa.doc-server.local-wiki-export.v1',
                  'koa.doc-server.smartdump-delivery.v1'}
# Native wiki format is also checked by exact name (see tests and original module).
SOURCE_NAME = re.compile(r'kOA_(?:documentation|contexte|IA_TOTAL_STRUCTURE|wikis_only|SMARTDUMP)_[A-Za-z0-9_-]+\.zip\Z')
MAX_INPUTS = 8
MAX_ROWS = 500_000
MAX_INDEX_BYTES = 512 * 1024**2
MAX_META_BYTES = 256 * 1024**2
MAX_INPUT_BYTES = 16 * 1024**3
MAX_OUTPUT_BYTES = 8 * 1024**3
MAX_LINE = 64 * 1024
MAX_ZIP_MEMBERS = 1_000_000
MAX_EVIDENCE_BYTES = 512 * 1024**2
MAX_CONTEXT_FILE = 2 * 1024**2
CONTEXT_BUDGET = 400_000
EXCERPT_BUDGET = 16_000
ENGINEERING = frozenset(('SOURCE_CODE','TEST','TEST_FIXTURE','CONFIGURATION','CONTRACT','SCHEMA','AI_DOCUMENTATION'))
KNOWLEDGE = frozenset(('DOCUMENTATION','AI_DOCUMENTATION','WIKI','CONTRACT','SCHEMA'))
DATA = frozenset(('SEMANTIC_DATA','DATASET','STRUCTURED_DATA','SCHEMA','CONTRACT','INVENTORY_METADATA','INVENTORY_INDEX','DIAGNOSTIC_REPORT'))
PROFILES = ('orientation','knowledge','engineering','data','total')
SHA = re.compile(r'[0-9a-f]{64}\Z')
CHUNK = 1024 * 1024


def raw_json(data):
    return (json.dumps(data,ensure_ascii=True,sort_keys=True,separators=(',',':'))+'\n').encode()


def sha(data): return hashlib.sha256(data).hexdigest()


def safe_member(name):
    return (isinstance(name,str) and 0<len(name)<=4096 and '\\' not in name and ':' not in name
            and not any(ord(x)<32 or ord(x)==127 for x in name)
            and all(p not in ('','.','..') for p in name.split('/')))


def link(path):
    return path.is_symlink() or getattr(path,'is_junction',lambda:False)()


def stat_key(path):
    s=path.stat()
    return [s.st_size,s.st_mtime_ns,s.st_dev,s.st_ino]


def metadata(z, name, cap=MAX_META_BYTES):
    i=unique_member(z,name)
    if i.file_size>cap: raise ValueError('Metadata limit: '+name)
    data=z.read(i)
    if len(data)!=i.file_size: raise ValueError('Metadata length mismatch')
    return data


def unique_member(z,name):
    # ZIP duplicate-name resolution is never delegated to the last-member lookup.
    if not safe_member(name): raise ValueError('Unsafe member path')
    counts=getattr(z,'_koa_counts',None)
    if counts is None:
        if len(z.infolist())>MAX_ZIP_MEMBERS:raise ValueError('ZIP member count limit')
        counts=Counter(i.filename for i in z.infolist());z._koa_counts=counts
    if counts[name]!=1: raise ValueError('Missing or ambiguous member: '+name)
    info=z.getinfo(name)
    check_member(info)
    return info


def check_member(info):
    if not safe_member(info.filename) or info.is_dir() or stat.S_ISLNK(info.external_attr>>16) or info.flag_bits & 1:
        raise ValueError('Unsafe, encrypted or non-file ZIP member')


def exact_member(z,row):
    pos=row.get('member_index')
    if pos is None: info=unique_member(z,row['path'])
    else:
        if type(pos) is not int or not 0<=pos<len(z.infolist()): raise ValueError('Invalid ZIP member position')
        info=z.infolist()[pos];check_member(info)
        if info.filename!=row['path']: raise ValueError('ZIP member position/path mismatch')
    if info.file_size!=row['bytes']: raise ValueError('ZIP member size mismatch')
    if row.get('crc32') is not None and row['crc32']!=f'{info.CRC:08x}': raise ValueError('ZIP member CRC metadata mismatch')
    return info


def read_index(path):
    before=stat_key(path)
    if before[0]>MAX_INPUT_BYTES: raise ValueError('Input ZIP exceeds limit')
    with zipfile.ZipFile(path) as z:
        mn='DELIVERY_MANIFEST.json' if path.name.startswith('kOA_SMARTDUMP_') else 'MANIFEST.json'
        mraw=metadata(z,mn);m=json.loads(mraw)
        if m.get('format') not in SOURCE_FORMATS: raise ValueError('Unsupported capture manifest: '+path.name)
        descriptor=m.get('navigation_index') or {}
        if descriptor.get('format')!=INDEX_FORMAT or descriptor.get('status')!='COMPLETE':
            raise ValueError('R3 COMPLETE file index required: '+path.name)
        refs=descriptor.get('files',[])
        if len(refs)!=2 or {r.get('path') for r in refs}!={ROWS,SUMMARY}:raise ValueError('Invalid navigation descriptor')
        refs={r['path']:r['sha256'] for r in refs}
        sr=metadata(z,SUMMARY)
        if sha(sr)!=refs[SUMMARY]:raise ValueError('Navigation summary checksum mismatch')
        summary=json.loads(sr)
        if summary.get('format')!=INDEX_FORMAT or summary.get('status')!='COMPLETE' or summary.get('rows_sha256')!=refs[ROWS] or summary.get('classification',{}).get('format')!='koa.doc-server.content-classification.v1':
            raise ValueError('R3 classification or complete index missing')
        count=descriptor.get('rows')
        if type(count) is not int or not 0<=count<=MAX_ROWS or summary.get('rows')!=count:raise ValueError('Invalid navigation row count')
        info=unique_member(z,ROWS)
        if info.file_size>MAX_INDEX_BYTES:raise ValueError('Index byte limit')
        manifest_files=m.get('files',[])
        capture={}
        if not isinstance(manifest_files,list) or len(manifest_files)>MAX_ROWS:raise ValueError('Invalid capture rows')
        for x in manifest_files:
            name=x.get('path') if mn=='DELIVERY_MANIFEST.json' else x.get('archive_path')
            if not safe_member(name) or name in capture:raise ValueError('Invalid capture member list')
            capture[name]=x
        rows=[];seen=set();digest=hashlib.sha256();nbytes=0
        with z.open(info) as stream:
            while line:=stream.readline(MAX_LINE+1):
                nbytes+=len(line)
                if len(line)>MAX_LINE or nbytes>MAX_INDEX_BYTES or len(rows)>=count:raise ValueError('Index line/row limit')
                digest.update(line);r=json.loads(line)
                if not isinstance(r,dict) or not safe_member(r.get('path')) or not safe_member(r.get('source_relpath')) or type(r.get('bytes')) is not int or not 0<=r['bytes']<=MAX_OUTPUT_BYTES:
                    raise ValueError('Invalid index row')
                if r.get('entity_id') is not None and (not isinstance(r['entity_id'],str) or len(r['entity_id'])>1024):raise ValueError('Invalid entity')
                if r.get('repository') is not None and (not isinstance(r['repository'],str) or len(r['repository'])>1024):raise ValueError('Invalid repository')
                if not isinstance(r.get('kind'),str) or len(r['kind'])>100:raise ValueError('Invalid capture kind')
                h=r.get('sha256')
                if h is not None and (not isinstance(h,str) or not SHA.fullmatch(h)):raise ValueError('Invalid member checksum')
                c=r.get('container');pos=r.get('member_index')
                if pos is not None and (type(pos) is not int or pos<0):raise ValueError('Invalid member index')
                if c is not None and (mn!='DELIVERY_MANIFEST.json' or not safe_member(c) or c not in capture or not c.endswith('.zip')):raise ValueError('Unbound nested container')
                if c is None:
                    cap=capture.get(r['path'])
                    if cap is None:raise ValueError('Unbound outer member')
                    size=cap.get('bytes',cap.get('size'))
                    if size!=r['bytes'] or (h is not None and cap.get('sha256')!=h):raise ValueError('Capture/index mismatch')
                    exact_member(z,r)
                key=(c,r['path'],pos)
                if key in seen:raise ValueError('Repeated index locator')
                seen.add(key)
                if r.get('classification')!=classify_row(r):raise ValueError('Classification mismatch; regenerate source with current DocServer')
                rows.append(r)
        if len(rows)!=count or digest.hexdigest()!=refs[ROWS]:raise ValueError('Index checksum/count mismatch')
        if mn!='DELIVERY_MANIFEST.json' and {r['path'] for r in rows}!=set(capture):raise ValueError('Incomplete documentary index')
        # A COMPLETE index must bind every declared data artifact, except the native manifest.
        if mn=='DELIVERY_MANIFEST.json':
            represented={r['container'] or r['path'] for r in rows}
            # Empty ZIPs are valid; check their declarations at build time only when selected.
            unrepresented=sorted(set(capture)-represented-{'smartdump/REPRISE_MANIFEST.json'})
        else:unrepresented=[]
        s=m.get('summary') or {};status=s.get('archive_status',s.get('status',m.get('status','UNKNOWN')))
        source={'name':path.name,'format':m['format'],'capture_status':status,'legacy_status':s.get('status',m.get('status')),
                'manifest_sha256':sha(mraw),'index_summary_sha256':refs[SUMMARY],'index_sha256':refs[ROWS],'stat':before,'rows':count,
                'unrepresented_artifacts':unrepresented,'selection':m.get('selection',m.get('document_scope'))}
    if stat_key(path)!=before:raise ValueError('Source changed while reading index')
    return source,rows,capture,mn


def group_key(source_id,row):
    # Unidentified snapshots must not be silently merged into a known project.
    return row['entity_id'] or source_id+':unidentified:'+str(row.get('container') or row['kind'])


def doc_candidate(row):
    return (row['classification']['category'] in ('DOCUMENTATION','AI_DOCUMENTATION','WIKI')
            and 0<row['bytes']<=MAX_CONTEXT_FILE
            and PurePosixPath(row['source_relpath'].casefold()).suffix in ('.md','.markdown','.mdx','.txt','.rst','.adoc','.asciidoc'))


def doc_priority(row):
    p=PurePosixPath(row['source_relpath'].casefold());name=p.name
    if name=='ai_context.md':rank=0
    elif len(p.parts)==1 and name.startswith('readme'):rank=1
    elif name in ('agents.md','index.md','architecture.md','home.md'):rank=2
    else:rank=3
    return (rank,row['kind'] not in ('document','wiki'),str(p),row['input_id'],row['path'],row.get('member_index') or 0)


def choose(rows,profile,include_unknown):
    groups=defaultdict(list)
    for r in rows:groups[r['group_id']].append(r)
    orientation=set()
    for group in groups.values():
        seen=set();count=0
        for r in sorted((x for x in group if doc_candidate(x)),key=doc_priority):
            h=r.get('sha256') or r['row_id']
            if h in seen:continue
            seen.add(h);orientation.add(r['row_id']);count+=1
            if count==3:break
    for r in rows:
        cat=r['classification']['category'];chosen=False
        if profile=='total':chosen=True
        elif profile=='orientation':chosen=r['row_id'] in orientation
        elif profile=='knowledge':chosen=cat in KNOWLEDGE or r['kind'] in ('document','wiki')
        elif profile=='engineering':chosen=cat in ENGINEERING or r['row_id'] in orientation
        elif profile=='data':chosen=cat in DATA
        if include_unknown and cat=='UNKNOWN' and profile!='orientation':chosen=True
        r['selected']=chosen
    return groups


def plan(paths,profile,include_unknown=False):
    if profile not in PROFILES or type(include_unknown) is not bool or (profile=='orientation' and include_unknown):raise ValueError('Invalid profile/options')
    if not 1<=len(paths)<=MAX_INPUTS or len({p.name.casefold() for p in paths})!=len(paths):raise ValueError('Select 1 to 8 distinct sources')
    sources=[];rows=[];captures={}
    for n,path in enumerate(sorted(paths,key=lambda p:p.name.casefold()),1):
        src,rr,capture,mn=read_index(path);sid=f's{n:02d}';src['id']=sid;sources.append(src);captures[sid]=(path,capture,mn)
        if len(rows)+len(rr)>MAX_ROWS:raise ValueError('Combined index row limit')
        for k,r in enumerate(rr,1):
            r['input_id']=sid;r['row_id']=f'{sid}-{k:07d}';r['group_id']=group_key(sid,r);rows.append(r)
    groups=choose(rows,profile,include_unknown)
    stats=defaultdict(lambda:{'available_rows':0,'available_bytes':0,'selected_rows':0,'selected_bytes':0})
    for r in rows:
        v=stats[r['classification']['category']];v['available_rows']+=1;v['available_bytes']+=r['bytes']
        if r['selected']:v['selected_rows']+=1;v['selected_bytes']+=r['bytes']
    total=sum(v['selected_bytes'] for v in stats.values())
    if total>MAX_OUTPUT_BYTES:raise ValueError('Selected payload exceeds 8 GiB limit')
    coverage=[{'group_id':g,'entity_id':rr[0]['entity_id'],'repository':next((r['repository'] for r in rr if r.get('repository')),None),
               'available_rows':len(rr),'selected_rows':sum(r['selected'] for r in rr)} for g,rr in sorted(groups.items())]
    result={'format':FORMAT,'profile':profile,'include_unknown':include_unknown,'sources':sources,'categories':dict(stats),'coverage':coverage,
            'available_rows':len(rows),'selected_rows':sum(v['selected_rows'] for v in stats.values()),'selected_bytes':total,
            'source_status':'COMPLETE' if all(s['capture_status']=='COMPLETE' and not s['unrepresented_artifacts'] for s in sources) else 'PARTIAL'}
    result['plan_sha256']=sha(raw_json(result))
    return result,rows,captures


def portable_part(part):
    # Encode disallowed Windows characters and literal '%' without losing original mapping.
    result=quote(part,safe=' -_.~()[]{}!@#$&+,=;')
    if result.rstrip(' .')!=result or result.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}:
        result='_'+result.rstrip(' .')+'-'+sha(part.encode())[:8]
    if len(result)>120:result=result[:100]+'-'+sha(part.encode())[:16]
    return result or '_'


def allocate(rows):
    # Keep native hierarchy under each source/container, with a distinct fallback
    # namespace for case, duplicate-path and file/directory collisions.
    containers={};used=set();dirs=set()
    for r in rows:
        if not r['selected']:continue
        sid=r['input_id'];c=r['container'];key=(sid,c)
        if key not in containers:containers[key]='outer' if c is None else f'c{len(containers)+1:05d}'
        tail='/'.join(portable_part(p) for p in r['path'].split('/'))
        base=f'payload/{sid}/{containers[key]}/';dest=base+tail
        folded=dest.casefold();parents={str(p).casefold() for p in PurePosixPath(dest).parents}
        if folded in used or folded in dirs or parents & used or len(dest)>350:
            dest=f'collisions/{sid}/{r["row_id"]}/{portable_part(PurePosixPath(r["path"]).name)}';folded=dest.casefold();parents={str(p).casefold() for p in PurePosixPath(dest).parents}
        used.add(folded);dirs.update(parents);r['output_path']=dest
    return containers


def copy_verified(z,info,dst,expected,size):
    digest=hashlib.sha256();written=0
    with z.open(info) as stream:
        while chunk:=stream.read(CHUNK):
            written+=len(chunk)
            if written>size:raise ValueError('Expanded member exceeds declared size')
            digest.update(chunk);dst.write(chunk)
    h=digest.hexdigest()
    if written!=size or (expected is not None and h!=expected):raise ValueError('Captured member checksum/size mismatch: '+info.filename)
    return h


def copy_meta(z,out,src,target,expected=None):
    data=metadata(z,src)
    if expected and sha(data)!=expected:raise ValueError('Metadata changed after preview')
    out.writestr(target,data)
    return {'path':target,'sha256':sha(data),'bytes':len(data)}


def save_jsonl(z,name,rows):
    digest=hashlib.sha256();count=0;size=0
    with z.open(name,'w',force_zip64=True) as f:
        for row in rows:
            b=raw_json(row);f.write(b);digest.update(b);count+=1;size+=len(b)
    return {'path':name,'sha256':digest.hexdigest(),'rows':count,'bytes':size}


def build(paths,profile,include_unknown,dest,expected_plan,progress=lambda **kw:None):
    selection,rows,captures=plan(paths,profile,include_unknown)
    if selection['plan_sha256']!=expected_plan:raise ValueError('Source or selection changed; preview again')
    if not selection['selected_rows']:raise ValueError('No payload for this profile')
    allocate(rows);chosen=[r for r in rows if r['selected']];evidence=[];source_hashes={};completed=0
    dest=Path(dest)
    if dest.exists() or link(dest):raise ValueError('Output already exists')
    if shutil.disk_usage(dest.parent).free < selection['selected_bytes']+64*1024**2:raise ValueError('Insufficient free disk space for selected payload')
    # Read existing ZIPs only; temporary nested containers are never extracted to member paths.
    fd,tmpname=tempfile.mkstemp(prefix='.unified-',suffix='.part',dir=dest.parent);os.close(fd);tmp=Path(tmpname)
    try:
        with tempfile.TemporaryDirectory(prefix='.unified-stage-',dir=dest.parent) as stage,zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as out:
            for src in selection['sources']:
                sid=src['id'];p,cap,mn=captures[sid]
                if stat_key(p)!=src['stat'] or link(p):raise ValueError('Input changed')
                progress(phase='VERIFY',current=src['name'],done=completed,total=len(chosen))
                digest=hashlib.sha256()
                with p.open('rb') as f:
                    for chunk in iter(lambda:f.read(CHUNK),b''):digest.update(chunk)
                source_hashes[sid]=digest.hexdigest()
                with zipfile.ZipFile(p) as z:
                    prefix=f'evidence/{sid}/'
                    evidence.append(copy_meta(z,out,mn,prefix+mn,src['manifest_sha256']))
                    evidence.append(copy_meta(z,out,SUMMARY,prefix+'FILE_INDEX.json',src['index_summary_sha256']))
                    for extra in ('SELECTION.json','EXCLUSIONS.json','CONTEXT_MANIFEST.json','smartdump/REPRISE_MANIFEST.json'):
                        if extra in z.namelist():
                            expected=cap.get(extra,{}).get('sha256')
                            evidence.append(copy_meta(z,out,extra,prefix+extra,expected))
                    if sum(e['bytes'] for e in evidence)>MAX_EVIDENCE_BYTES:raise ValueError('Evidence byte limit')
                    by_container=defaultdict(list)
                    for r in chosen:
                        if r['input_id']==sid:by_container[r['container']].append(r)
                    for c,rr in by_container.items():
                        with ExitStack() as stack:
                            inner=z
                            if c is not None:
                                item=cap[c];info=unique_member(z,c);size=item.get('bytes');h=item.get('sha256')
                                if type(size) is not int or size!=info.file_size or not isinstance(h,str) or not SHA.fullmatch(h):raise ValueError('Invalid captured artifact metadata')
                                if shutil.disk_usage(dest.parent).free<size+64*1024**2:raise ValueError('Insufficient space for nested ZIP verification')
                                f=stack.enter_context(tempfile.TemporaryFile(dir=stage));copy_verified(z,info,f,h,size);f.seek(0)
                                inner=stack.enter_context(zipfile.ZipFile(f))
                                if len(inner.infolist())>MAX_ZIP_MEMBERS:raise ValueError('Nested ZIP member count limit')
                                if c.startswith('documentation/'):
                                    # Bind documentary rows to their original embedded manifest as well.
                                    mdata=metadata(inner,'MANIFEST.json');m=json.loads(mdata)
                                    bound={x['archive_path']:x for x in m['files']}
                                    for r in rr:
                                        x=bound.get(r['path'],{});size=x.get('bytes',x.get('size'))
                                        if size!=r['bytes'] or x.get('sha256')!=r['sha256']:raise ValueError('Embedded document index mismatch')
                                    ep=prefix+'nested/'+sha(c.encode())[:16]+'/'
                                    out.writestr(ep+'MANIFEST.json',mdata);evidence.append({'path':ep+'MANIFEST.json','sha256':sha(mdata),'bytes':len(mdata)})
                                    if 'EXCLUSIONS.json' in inner.namelist():evidence.append(copy_meta(inner,out,'EXCLUSIONS.json',ep+'EXCLUSIONS.json'))
                            if sum(e['bytes'] for e in evidence)>MAX_EVIDENCE_BYTES:raise ValueError('Evidence byte limit')
                            for r in rr:
                                info=exact_member(inner,r)
                                h=r.get('sha256')
                                if c is None and h is None:h=cap[r['path']].get('sha256')
                                if h is None:raise ValueError('Selected member has no verifiable source checksum')
                                with out.open(r['output_path'],'w',force_zip64=True) as dst:r['output_sha256']=copy_verified(inner,info,dst,h,r['bytes'])
                                completed+=1
                                if completed%100==0 or completed==len(chosen):progress(phase='COPY',current=r['path'][:200],done=completed,total=len(chosen))
                if stat_key(p)!=src['stat']:raise ValueError('Input changed during composition')
            progress(phase='INDEX',current='Writing corpus navigation',done=completed,total=len(chosen))
            # Reuse R1's fair context on small, documentary members only. All group
            # coverage is also listed separately, including groups without excerpts.
            entries=[{'id':g['group_id'],'full_name':g['repository'] or g['group_id']} for g in selection['coverage']]
            docrows=[];seen=set()
            for r in sorted(chosen,key=doc_priority):
                if not doc_candidate(r):continue
                k=(r['group_id'],r['output_sha256'])
                if k in seen:continue
                seen.add(k)
                docrows.append({'repo_id':r['group_id'],'repository':r.get('repository') or r['group_id'],'source_relpath':r['source_relpath'],
                                'archive_path':r['output_path'],'sha256':r['output_sha256'],'kind':'wiki' if r['kind']=='wiki' else 'document'})
            context,records,context_coverage,truncated=build_context(out,docrows,entries,CONTEXT_BUDGET,EXCERPT_BUDGET)
            out.writestr('AI_CONTEXT.md',context.encode('utf-8'))
            ctx={'strategy':'R1 project-round-robin','records':records,'coverage':context_coverage,'truncated':truncated,'actual_chars':len(context)}
            out.writestr('CONTEXT_MANIFEST.json',raw_json(ctx))
            nav=save_jsonl(out,'index/FILES.jsonl',({k:v for k,v in r.items() if k!='selected'} for r in chosen))
            excl=save_jsonl(out,'EXCLUSIONS.jsonl',({'input_id':r['input_id'],'row_id':r['row_id'],'container':r['container'],'path':r['path'],
                       'member_index':r.get('member_index'),'category':r['classification']['category'],'bytes':r['bytes'],'reason':'PROFILE_NOT_SELECTED'} for r in rows if not r['selected']))
            out.writestr('SELECTION.json',raw_json(selection));out.writestr('COVERAGE.json',raw_json({'groups':selection['coverage'],'context':context_coverage,'sources':selection['sources']}))
            out.writestr('START_HERE.md',('# kOA Unified Corpus\n\nProfile: '+profile+'\n\nRead SELECTION.json, COVERAGE.json, AI_CONTEXT.md and index/FILES.jsonl. Each output_path locates exact copied bytes. Source capture manifests are under evidence/. EXCLUSIONS.jsonl lists profile omissions; original omissions remain in evidence. No files from source repositories were scanned. This is a derived corpus, not a native backup or Kompiler Context Pack. Classification is advisory. Source capture status may be PARTIAL. Review before sharing.\n').encode())
            manifest={'format':FORMAT,'profile':profile,'status':'COMPLETE','source_status':selection['source_status'],'plan_sha256':expected_plan,
                      'sources':[dict(s,zip_sha256=source_hashes[s['id']]) for s in selection['sources']],
                      'selected_rows':len(chosen),'selected_bytes':selection['selected_bytes'],'profile_excluded_rows':len(rows)-len(chosen),
                      'file_index':nav,'profile_exclusions':excl,'evidence':evidence,'context':{'truncated':truncated,'actual_chars':len(context)},
                      'notes':['COMPLETE means composition completed, not source completeness. No physical deduplication.', 'Only indexed payloads are copied; native generated navigation is not fully reproduced. Original exports remain unchanged.']}
            out.writestr('MANIFEST.json',raw_json(manifest))
        digest=hashlib.sha256()
        with tmp.open('rb') as f:
            for chunk in iter(lambda:f.read(CHUNK),b''):digest.update(chunk)
        if dest.exists() or link(dest):raise ValueError('Output already exists')
        os.replace(tmp,dest)
        return {'filename':dest.name,'sha256':digest.hexdigest(),'manifest':manifest}
    finally:tmp.unlink(missing_ok=True)


class UnifiedExports:
    def __init__(self,export_dir,exports,source_root):
        self.export_dir=Path(export_dir);self.exports=exports;self.source_root=Path(source_root).resolve();self.jobs={};self.lock=threading.Lock()

    def directory(self):
        d=self.export_dir.resolve()
        if link(self.export_dir) or d==self.source_root or self.source_root in d.parents or d in self.source_root.parents:raise ValueError('Export directory overlaps source workspace')
        return d

    def catalog(self):
        d=self.directory();rows=[]
        if d.is_dir():
            for p in sorted(d.iterdir(),key=lambda x:x.name.casefold()):
                if SOURCE_NAME.fullmatch(p.name) and p.is_file() and not link(p):rows.append({'name':p.name,'bytes':p.stat().st_size})
        return {'sources':rows[:1000],'truncated':len(rows)>1000,'profiles':list(PROFILES)}

    def paths(self,body):
        names=body.get('sources');d=self.directory()
        if not isinstance(names,list) or not 1<=len(names)<=MAX_INPUTS:raise ValueError('Select 1 to 8 sources')
        paths=[]
        for n in names:
            if not isinstance(n,str) or not SOURCE_NAME.fullmatch(n):raise ValueError('Invalid source filename')
            p=d/n
            if not p.is_file() or link(p) or p.resolve().parent!=d:raise ValueError('Source unavailable')
            paths.append(p)
        return paths

    def preview(self,body):
        try:return plan(self.paths(body),body.get('profile'),body.get('include_unknown',False))[0]
        except (zipfile.BadZipFile,KeyError,TypeError,AttributeError,RuntimeError,EOFError) as e:raise ValueError('Invalid or unreadable source index') from e

    def start(self,body):
        if body.get('confirm')!=CONFIRM or not isinstance(body.get('plan_sha256'),str) or not SHA.fullmatch(body['plan_sha256']):raise ValueError('Preview and explicit confirmation required')
        paths=self.paths(body);profile=body.get('profile');unknown=body.get('include_unknown',False)
        if profile not in PROFILES or type(unknown) is not bool:raise ValueError('Invalid profile/options')
        with self.lock:
            if any(j['status']=='RUNNING' for j in self.jobs.values()):raise RuntimeError('Unified export already running')
            # Bound retained job metadata.
            while len(self.jobs)>=30:self.jobs.pop(next(iter(self.jobs)))
            jid=str(uuid.uuid4());job={'id':jid,'status':'RUNNING','phase':'PLAN','current':'Verifying source indexes','done':0,'total':None};self.jobs[jid]=job
        def update(**values):
            with self.lock:job.update(values)
        def worker():
            try:
                dest=self.directory()/('kOA_CORPUS_'+profile.upper()+'_'+jid+'.zip')
                result=build(paths,profile,unknown,dest,body['plan_sha256'],update)
                with self.lock:self.exports[jid]=dest;job.update(status='COMPLETE',phase='DONE',result=dict(result,download_url='/api/download/'+jid))
            except Exception as e:update(status='FAILED',phase='FAILED',error=str(e)[:300] or type(e).__name__)
        threading.Thread(target=worker,daemon=True,name='DocServerUnifiedExport').start()
        return {'id':jid,'status':'RUNNING'}

    def public(self,jid):
        with self.lock:
            if jid not in self.jobs:raise FileNotFoundError('Unknown unified job')
            return dict(self.jobs[jid])
