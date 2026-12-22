"""Bounded, read-only filesystem wiki library for kOA Doc Server 1.3.2.

A Wiki is a distinct checkout, not a copy of its repository documents. In
particular, KinCity/Wikis_de_reference is reference material of KinCity, not
the owner wiki of each referenced ecosystem project.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from .file_index import write_document_index
from .core import Sources, within
from .export_policy import sensitive_path

MAX_DIRS = 16000
MAX_DEPTH = 6
MAX_PAGES_PER_WIKI = 500
MAX_PAGE_BYTES = 2_000_000
MAX_FILES = 5000
MAX_EXPORT_MIB = 200
EXCLUDE = frozenset({
    '_references','.git','.svn','.hg','.venv','venv','node_modules','__pycache__','.cache',
    '.next','.nuxt','dist','build','target','vendor','backups','backup','archives',
    'snapshots','_diagnostics','.tox','.pytest_cache','private','secrets',
    'site-packages','.mypy_cache','.idea','.vscode'
})
# Verified against user-supplied SmartDump snapshot indexes (2026-11-23).
# A path alias is accepted only if the actual directory exists alongside the wiki.
ALIASES = {
    'ekole/ekole-pastorale.wiki':'ecole-pastorale',
    'koa-digital-ecosystem-github-audit/koa-digital-ecosystem-github-audit.wiki':'kOA-D-E-GitHub-Audit',
    '01-text_based_git/science_silk_road/science-silk-road-koali.wiki':'science_silk_road',
    '01-text_based_git/king_klown/king-klown-canon.wiki':'king-clown-canon',
}


def _normalize(name: str) -> str:
    return re.sub(r'[^a-z0-9]', '', name.casefold())


def _safe_directories(parent: Path) -> list[Path]:
    try:
        with os.scandir(parent) as it:
            return sorted((Path(item.path) for item in it if item.is_dir(follow_symlinks=False)
                           and not item.is_symlink()), key=lambda p:p.name.casefold())
    except (OSError,PermissionError):
        return []


def _pages(root: Path):
    result = []
    for p in _safe_files(root):
        if p.suffix.casefold() != '.md':
            continue
        try:
            size=p.stat().st_size
        except OSError:
            continue
        result.append({'name':p.name,'size':size,'available':size<=MAX_PAGE_BYTES})
        if len(result)>=MAX_PAGES_PER_WIKI:
            break
    return result


def _safe_files(root: Path) -> list[Path]:
    try:
        with os.scandir(root) as it:
            return sorted((Path(e.path) for e in it if e.is_file(follow_symlinks=False)
                           and not e.is_symlink()),key=lambda x:x.name.casefold())
    except (OSError,PermissionError):
        return []


def _repo_candidate(wiki: Path, portfolio:Path, categories: set[str]):
    name=wiki.name[:-5]
    siblings=[p for p in _safe_directories(wiki.parent) if not p.name.casefold().endswith('.wiki')]
    rel=wiki.relative_to(portfolio).as_posix().casefold()
    if 'kin_city/wikis_de_reference/' in '/'+rel:
        kin=portfolio/'Kin_City'/'KinCityV36'
        return (str(kin) if kin.is_dir() and not kin.is_symlink() else None,
                'KIN_CITY_REFERENCE','Reference de KinCity, distincte du wiki principal du projet cité')
    alias=ALIASES.get(rel)
    if alias:
        matches=[p for p in siblings if p.name.casefold()==alias.casefold()]
        if len(matches)==1:
            return str(matches[0]),'SNAPSHOT_ALIAS','Identite du depot confirmee par snapshot; chemin local verifie'
    exact=[p for p in siblings if p.name.casefold()==name.casefold()]
    if len(exact)==1:
        return str(exact[0]),'SIBLING_REPO','Depot frere associe par le nom (casse ignoree)'
    normalized=[p for p in siblings if _normalize(p.name)==_normalize(name)]
    if len(normalized)==1:
        return str(normalized[0]),'NAME_VARIANT','Depot frere associe par normalisation - _ .'
    # A .wiki checkout can itself be a Git repository; never claim no owner exists.
    return None,'WIKI_CHECKOUT','Wiki local identifie; depot source non resolu automatiquement'


class LocalWikiLibrary:
    def __init__(self, sources: Sources, export_dir:Path):
        self.sources=sources
        self.root=Path(sources.root)
        self.export_dir=Path(export_dir)
        self._lock=threading.Lock()
        self._cached=None
        self._cached_at=0.0

    def catalog(self, refresh: bool=False) -> dict:
        with self._lock:
            if not refresh and self._cached is not None and time.monotonic()-self._cached_at<90:
                return json.loads(json.dumps(self._cached))
            if not self.root.is_dir() or self.root.is_symlink():
                raise FileNotFoundError('Portfolio root is unavailable')
            projects=self.sources.catalog.repo_by_id
            names={x['full_name'].split('/')[-1].casefold() for x in projects.values()}
            from .core import windows_rebase
            declared = {str(windows_rebase(path, self.root).resolve()).casefold(): key
                        for key, path in self.sources.registry.text_based_wikis.items()}
            queue=[(self.root,0)]
            found=[]
            visited=0
            truncated=False
            while queue:
                parent,depth=queue.pop()
                visited+=1
                if visited>MAX_DIRS:
                    truncated=True
                    break
                children=_safe_directories(parent)
                for child in children:
                    if child.name.casefold().endswith('.wiki'):
                        if not within(child, self.root):
                            continue
                        names_here=_pages(child)
                        if not names_here:continue
                        owner,kind,note=_repo_candidate(child,self.root,names)
                        registered = declared.get(str(child.resolve()).casefold())
                        if registered:
                            exact = self.sources.registry.resolve(registered)
                            owner = str(exact) if exact else None
                            kind = 'DECLARED_TEXT_BASED_WIKI'
                            note = 'Explicit supplemental C0 documentary checkout; local availability only' 
                        rel=child.relative_to(self.root).as_posix()
                        wid=hashlib.sha256(rel.casefold().encode()).hexdigest()[:20]
                        found.append({'id':wid,'name':child.name,'path':str(child),
                                      'relative_path':rel,'repository_path':owner,
                                      'kind':kind,'note':note,'pages':len(names_here)})
                        continue
                    if depth>=MAX_DEPTH or child.name.casefold() in EXCLUDE:continue
                    # Never descend into Git repositories: wikis are siblings.
                    if (child/'.git').exists():continue
                    queue.append((child,depth+1))
            found.sort(key=lambda x:x['relative_path'].casefold())
            if len({x['id'] for x in found})!=len(found):
                raise ValueError('Wiki path identity collision')
            doc={'format':'koa.doc-server.local-wikis.v1','root':str(self.root),
                 'count':len(found), 'truncated':truncated,
                 'kin_city_rule':'Wikis_de_reference belong to KinCity; never replace owner project wiki',
                 'wikis':found}
            self._cached=doc
            self._cached_at=time.monotonic()
            return json.loads(json.dumps(doc))

    def _root_for(self,wid:str) -> tuple[Path,dict]:
        if not isinstance(wid,str) or not re.fullmatch(r'[0-9a-f]{20}',wid):
            raise ValueError('Wiki identifier invalid')
        info=next((x for x in self.catalog()['wikis'] if x['id']==wid),None)
        if info is None:
            raise FileNotFoundError('Wiki not found in local catalog')
        target=self.root.joinpath(*Path(info['relative_path']).parts)
        if (not target.is_dir() or target.is_symlink() or
                not within(target,self.root) or
                hashlib.sha256(target.relative_to(self.root).as_posix().casefold().encode()).hexdigest()[:20]!=wid):
            raise FileNotFoundError('Wiki path changed or is no longer safe')
        return target, info

    def pages(self,wid:str):
        path,info=self._root_for(wid)
        rows=_pages(path)
        return {'id':wid,'name':info['name'],'path':str(path),'kind':info['kind'],
                'total':len(rows),'pages':rows}

    def page(self,wid:str,name:str):
        if (not isinstance(name,str) or not (1<=len(name)<=180) or
            not name.casefold().endswith('.md') or '/' in name or '\\' in name or
            name in ('.','..') or any(ord(c)<32 for c in name)):
            raise ValueError('Unsafe wiki page name')
        root,info=self._root_for(wid)
        if name not in {x['name'] for x in _pages(root)}:
            raise FileNotFoundError('Wiki page not declared')
        source=root/name
        if source.is_symlink() or not source.is_file() or not within(source,root):
            raise FileNotFoundError('Wiki page unavailable')
        if source.stat().st_size>MAX_PAGE_BYTES:
            raise ValueError('Wiki page too large')
        raw=source.read_bytes()
        if len(raw)>MAX_PAGE_BYTES or b'\x00' in raw[:4096]:
            raise ValueError('Wiki page is not a safe text file')
        return {'id':wid,'name':name,'kind':info['kind'],
                'text':raw.decode('utf-8-sig',errors='replace'),'size':len(raw),
                'sha256':hashlib.sha256(raw).hexdigest(),
                'status':'LOCAL_READING_VIEW_NOT_AUTHORITY'}

    def export(self,ids:list[str], max_mb:int=50):
        if (not isinstance(ids,list) or not 1<=len(ids)<=100 or
                len(set(ids))!=len(ids) or any(not isinstance(x,str) for x in ids)):
            raise ValueError('Select 1 to 100 distinct local wikis')
        if type(max_mb) is not int or max_mb not in (5,20,50,100,200):
            raise ValueError('Export budget must be 5, 20, 50, 100 or 200 MiB')
        catalog=self.catalog()
        known={x['id']:x for x in catalog['wikis']}
        if not set(ids)<=set(known):
            raise ValueError('Unknown wiki in selection')
        self.export_dir.mkdir(parents=True,exist_ok=True)
        if self.export_dir.is_symlink() or self.export_dir.resolve().is_relative_to(self.root.resolve()):
            raise ValueError('Export directory cannot be inside source portfolio')
        ticket=str(uuid.uuid4())
        filename='kOA_wikis_only_'+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+ticket[:8]+'.zip'
        dest=self.export_dir/filename
        temp=self.export_dir/('.'+ticket+'.part')
        manifest={'format':'koa.doc-server.local-wiki-export.v1',
                  'created_at':datetime.now(timezone.utc).isoformat(),
                  'type':'WIKIS_ONLY','sources':[known[x] for x in ids],
                  'files':[],'skipped':[],
                  'summary':{'selected_wikis':len(ids),'included_pages':0,'included_bytes':0,
                             'skipped_pages':0,'status':'COMPLETE'},
                  'qualification':'NOT_ESTABLISHED','promoted':False}
        total=0
        try:
            with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
                for wid in ids:
                    root,entry=self._root_for(wid)
                    for info in _pages(root):
                        name=info['name']
                        reason=None
                        if len(manifest['files'])>=MAX_FILES:reason='MAX_FILES'
                        elif sensitive_path(name):reason='SENSITIVE_NAME'
                        elif not info['available']:reason='OVERSIZE'
                        else:
                            src=root/name
                            if not src.is_file() or src.is_symlink() or not within(src,root):reason='UNSAFE_PATH'
                            else:
                                try:raw=src.read_bytes()
                                except OSError:reason='UNREADABLE'
                                else:
                                    if len(raw)>MAX_PAGE_BYTES:reason='OVERSIZE'
                                    elif b'\x00' in raw[:4096]:reason='BINARY'
                                    elif total+len(raw)>max_mb*1024*1024:reason='BUDGET'
                        if reason:
                            manifest['skipped'].append({'wiki_id':wid,'name':'[redacted]' if reason=='SENSITIVE_NAME' else name,'reason':reason})
                            continue
                        rel=f'WIKIS/{wid}/{name}'
                        z.writestr(rel,raw)
                        sha=hashlib.sha256(raw).hexdigest()
                        manifest['files'].append({'wiki_id':wid,'archive_path':rel,'name':name,
                                                  'size':len(raw),'sha256':sha})
                        total+=len(raw)
                summary=manifest['summary']
                summary.update(included_pages=len(manifest['files']),included_bytes=total,
                               skipped_pages=len(manifest['skipped']),
                               status='PARTIAL' if manifest['skipped'] or catalog['truncated'] else 'COMPLETE')
                manifest['navigation_index']=write_document_index(z,manifest['files'])
                z.writestr('MANIFEST.json',(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode())
                z.writestr('README.md',('# kOA Doc Server - local wiki pages only\n\n'
                                       'This export contains wiki Markdown only, plus metadata.\n'
                                       'KinCity references remain separate from original owner wikis.\n'
                                       'Check MANIFEST.json for exclusions and SHA-256 integrity. See navigation/FILES.jsonl for exact paths.\n').encode())
            temp.replace(dest)
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
        return {'ticket':ticket,'path':str(dest),'filename':filename,
                'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),
                'summary':manifest['summary']}
