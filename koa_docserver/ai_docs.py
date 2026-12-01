"""Read-only preview of the cumulative AI-documentation overlay.

Authoritative sources stay in their repositories. Proposed docs are bundled,
not silently installed. No historical evidence or v11 conformance implied.
"""
from __future__ import annotations
import hashlib
import json
import os
import re
from pathlib import Path, PurePosixPath, PureWindowsPath
from .core import PROJECT, windows_rebase

CORPUS=PROJECT/'ai_corpus'
WRAPPED={'Akor':'Akor','Arketype':'arketype','ekole-calendrier':'Kalendar',
         'GF_Wordbench':'GF_Wordbench','MediKristal':'MediKristal',
         'RepoSurveyor':'RepoSurveyor_v1.0'}
PROFILE_FILES={'profile':'ENGINEERING_PROFILE.md','brief':'AI_NAVIGATION_BRIEF.md',
               'fr':'PROFIL_INGENIERIE.md'}
PROFILE_REQUIRED=set(PROFILE_FILES.values())|{'survey.json'}


def sha(data:bytes)->str:return hashlib.sha256(data).hexdigest()


def safe_text_file(path:Path,root:Path,limit:int=300_000)->bytes:
    if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
        raise FileNotFoundError('Fichier non admissible')
    if path.stat().st_size > limit:
        raise ValueError('Fichier trop volumineux')
    raw=path.read_bytes()
    if b'\x00' in raw[:4096]:raise ValueError('Binary files are not permitted')
    return raw


class AIDocsLibrary:
    def __init__(self,workspace_root:Path, corpus_root:Path|None=None, current_root:Path|None=None):
        self.workspace_root=Path(workspace_root)
        self.corpus_root=Path(corpus_root or CORPUS)
        m=json.loads((self.corpus_root/'manifest.json').read_text(encoding='utf8'))
        if m.get('format')!='koa.docs-ai.cumulative-overlay.v1':
            raise ValueError('Catalogue IA inattendu')
        self.manifest=m
        rows=json.loads((self.corpus_root/'repos.json').read_text(encoding='utf8'))['sources']
        signatures=json.loads((self.corpus_root/'signatures.json').read_text(encoding='utf8'))['sources']
        self.rows={r['key']:r for r in rows}
        self.signatures=signatures
        self.docs={k:{} for k in self.rows}
        for f in m['files']:
            key,rel=f['key'],f['relative_path']
            parts=PurePosixPath(rel)
            if key not in self.rows or rel.startswith('/') or '\\' in rel or '..' in parts.parts or parts.suffix!='.md':
                raise ValueError('Invalid preview entry')
            file=self.corpus_root/'payload'/key/Path(*parts.parts)
            if sha(safe_text_file(file,self.corpus_root))!=f['sha256']:
                raise ValueError('Bundled AI documentation checksum mismatch: '+rel)
            self.docs[key][rel]=f
        if current_root is None:
            if os.name=='nt':
                appdata=Path(os.getenv('LOCALAPPDATA') or (Path.home()/'AppData'/'Local'))
                current_root=appdata/'kOA'/'DocServer-AI-Overlay'/'profiles-current'
            else:
                current_root=Path.home()/'.local'/'state'/'kOA'/'DocServer-AI-Overlay'/'profiles-current'
        self.current_root=Path(current_root)

    def root(self,key:str)->Path|None:
        row=self.rows.get(key)
        if not row:return None
        raw=row['path'];win=PureWindowsPath(raw)
        try:relative=win.relative_to(PureWindowsPath('C:/mycode'))
        except ValueError:return None
        if not relative.parts or any(x in ('.','..') for x in relative.parts):return None
        p=self.workspace_root.joinpath(*relative.parts)
        candidates=[p]
        if key in WRAPPED:candidates.append(p/WRAPPED[key])
        markers=self.signatures.get(key,[])
        for candidate in candidates:
            try:
                if (not candidate.is_dir() or candidate.is_symlink() or
                    not candidate.resolve().is_relative_to(self.workspace_root.resolve())):
                    continue
                if markers and not all((candidate/marker).is_file() and not (candidate/marker).is_symlink() for marker in markers):
                    continue
                return candidate
            except (OSError,ValueError):pass
        return None

    def summary(self)->dict:
        rows=[]
        for key in sorted(self.rows,key=str.casefold):
            root=self.root(key)
            items=self.docs[key]
            identical=0;different=0;not_installed=0
            if root:
                for rel,item in items.items():
                    target=root/Path(*PurePosixPath(rel).parts)
                    if target.is_symlink() or not target.is_file():not_installed+=1;continue
                    try:
                        if sha(safe_text_file(target,root))==item['sha256']:identical+=1
                        else:different+=1
                    except (OSError,ValueError):different+=1
            rows.append({'key':key,'present':bool(root),'declared_path':self.rows[key]['path'],
                'docs':len(items),'installed_identical':identical,'locally_different':different,
                'not_installed':not_installed if root else len(items),
                'profile_current':self.profile_status(key)['available']})
        return {'format':'koa.doc-server.ai-library.v1','overlay_version':self.manifest['overlay_version'],
            'components':len(rows),'documents':len(self.manifest['files']),
            'qualification':'NOT_ESTABLISHED','installation_performed':False,
            'framework_v11_required':False,'rows':rows}

    def documents(self,key:str)->dict:
        if key not in self.docs:raise FileNotFoundError('Projet IA inconnu')
        root=self.root(key)
        rows=[]
        for rel,meta in sorted(self.docs[key].items()):
            status='PROPOSE'
            if root:
                target=root/Path(*PurePosixPath(rel).parts)
                if target.is_file() and not target.is_symlink():
                    try: status='IDENTIQUE' if sha(safe_text_file(target,root))==meta['sha256'] else 'DIFFERENT'
                    except (OSError,ValueError):status='PROTEGE'
            rows.append({'path':rel,'status':status,'sha256':meta['sha256'],'bytes':meta['bytes']})
        return {'key':key,'root':str(root) if root else None,'documents':rows,'profile':self.profile_status(key),
                'installation': 'AUCUNE_ACTION','qualification':'NOT_ESTABLISHED'}

    def content(self,key:str,relative:str,origin:str='proposal')->dict:
        if key not in self.docs or relative not in self.docs[key]:
            raise FileNotFoundError('AI document is not declared')
        if origin not in ('proposal','local'):raise ValueError('Origine documentaire invalide')
        if origin=='proposal':root=self.corpus_root;file=root/'payload'/key/Path(*PurePosixPath(relative).parts)
        else:
            root=self.root(key)
            if root is None:raise FileNotFoundError('Projet absent ou signature invalide')
            file=root/Path(*PurePosixPath(relative).parts)
        raw=safe_text_file(file,root)
        return {'key':key,'path':relative,'origin':origin,'sha256':sha(raw),
                'expected_sha256':self.docs[key][relative]['sha256'],'bytes':len(raw),
                'text':raw.decode('utf-8-sig',errors='replace'),
                'qualified':False,'installed_by_this_request':False}

    def profile_status(self,key:str)->dict:
        if key not in self.rows:raise FileNotFoundError('Projet IA inconnu')
        folder=self.current_root/key
        if folder.is_symlink() or not folder.is_dir():return {'available':False}
        marker=folder/'CURRENT_PROFILE.json'
        try:
            data=json.loads(safe_text_file(marker,folder,50_000))
            if data.get('format')!='koa.docs-ai.profile-current.v1' or data.get('key')!=key:
                return {'available':False}
            if set(data.get('files',{}))!=PROFILE_REQUIRED:return {'available':False}
            for filename,hashvalue in data.get('files',{}).items():
                if filename not in PROFILE_REQUIRED or not re.fullmatch(r'[0-9a-f]{64}',hashvalue):
                    return {'available':False}
                if sha(safe_text_file(folder/filename,folder,64_000_000 if filename=='survey.json' else 1_000_000))!=hashvalue:
                    return {'available':False}
            return {'available':True,'created_at':data.get('created_at'),
                    'qualification':'NOT_ESTABLISHED','promoted':False}
        except (OSError,ValueError,KeyError,TypeError):return {'available':False}

    def profile_content(self,key:str,kind:str)->dict:
        if kind not in PROFILE_FILES:raise ValueError('Rapport IA inconnu')
        if not self.profile_status(key)['available']:
            raise FileNotFoundError('Current profile missing or not validated')
        folder=self.current_root/key
        name=PROFILE_FILES[kind]
        raw=safe_text_file(folder/name,folder,1_000_000)
        return {'key':key,'kind':kind,'path':name,'text':raw.decode('utf-8-sig',errors='replace'),
                'sha256':sha(raw),'bytes':len(raw),'qualification':'NOT_ESTABLISHED'}
