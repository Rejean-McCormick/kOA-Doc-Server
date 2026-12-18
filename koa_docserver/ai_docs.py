"""Read-only preview of the cumulative AI-documentation overlay.

Authoritative sources stay in their repositories. Proposed docs are bundled,
not silently installed. No historical evidence or v11 conformance implied.
"""
from __future__ import annotations
import hashlib
import json
import os
import re
from pathlib import Path, PurePosixPath
from .core import (PROJECT, windows_rebase, windows_root_key, documentary_c0,
                   c0_row_identity, load_documentary_policy, valid_local_code_row)
from .c0_scope import C0, _safe_root, _linklike

CORPUS=PROJECT/'ai_corpus'
WRAPPED={'Akor':'Akor','Arketype':'arketype','ekole-calendrier':'Kalendar',
         'GF_Wordbench':'GF_Wordbench','MediKristal':'MediKristal',
         'RepoSurveyor':'RepoSurveyor_v1.0'}
PROFILE_FILES={'profile':'ENGINEERING_PROFILE.md','brief':'AI_NAVIGATION_BRIEF.md',
               'fr':'PROFIL_INGENIERIE.md'}
PROFILE_REQUIRED=set(PROFILE_FILES.values())|{'survey.json'}


def sha(data:bytes)->str:return hashlib.sha256(data).hexdigest()


def c0_profile_key(identity:str)->str:
    """Stable, portable profile folder key; never uses a local checkout path."""
    normalized=identity.casefold()
    slug=re.sub(r'[^a-z0-9_.-]+','-',normalized.split('/')[-1])[:32]
    digest=sha(normalized.encode('utf8'))[:24]
    return f'c0-{slug}-{digest}'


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
        self.workspace_root=Path(workspace_root).resolve()
        self.corpus_root=Path(corpus_root or CORPUS)
        m=json.loads((self.corpus_root/'manifest.json').read_text(encoding='utf8'))
        if m.get('format')!='koa.docs-ai.cumulative-overlay.v1':
            raise ValueError('Catalogue IA inattendu')
        self.manifest=m
        rows=json.loads((self.corpus_root/'repos.json').read_text(encoding='utf8'))['sources']
        signatures=json.loads((self.corpus_root/'signatures.json').read_text(encoding='utf8'))['sources']
        self.rows={r['key']:r for r in rows}
        self.signatures=signatures
        identity_map=json.loads((self.corpus_root/'repository-identities.v1.json').read_text(encoding='utf8'))
        bindings=identity_map.get('sources')
        if (identity_map.get('format')!='koa.docs-ai.repository-identities.v1'
                or not isinstance(bindings,dict) or set(bindings)!=set(self.rows)
                or any(v is not None and (not isinstance(v,str) or
                    not re.fullmatch(r'[A-Za-z0-9_.()-]+/[A-Za-z0-9_.()-]+',v))
                    for v in bindings.values())):
            raise ValueError('Invalid AI repository identities')
        bound=[v.casefold() for v in bindings.values() if v is not None]
        if len(set(bound))!=len(bound):
            raise ValueError('Duplicate AI repository identity')
        self.identities=dict(bindings)
        self.labels={key:key for key in self.rows}
        self.profile_only_keys=set()
        declarations,authority,warning=documentary_c0(self.workspace_root)
        self.c0_mode=('live' if authority else 'invalid'
                      if warning or (self.workspace_root/C0).exists() else 'offline')
        self.c0_rows={c0_row_identity(row).casefold():row for _,row in declarations}
        self.c0_documentary={}
        if self.c0_mode=='live':
            policy,source=load_documentary_policy(self.workspace_root)
            if source=='C0-local':
                self.c0_documentary=policy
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
        # Only after validating the immutable historical manifest: add live
        # C0-only profile entries in memory, with no invented documentary payload.
        self._add_c0_profiles()
        if current_root is None:
            if os.name=='nt':
                appdata=Path(os.getenv('LOCALAPPDATA') or (Path.home()/'AppData'/'Local'))
                current_root=appdata/'kOA'/'DocServer-AI-Overlay'/'profiles-current'
            else:
                current_root=Path.home()/'.local'/'state'/'kOA'/'DocServer-AI-Overlay'/'profiles-current'
        self.current_root=Path(current_root)

    def _add_c0_profiles(self)->None:
        if self.c0_mode!='live':
            return
        bound={v.casefold() for v in self.identities.values() if v is not None}
        used={k.casefold() for k in self.rows}
        for normalized,row in sorted(self.c0_rows.items()):
            if normalized in bound:
                continue
            identity=c0_row_identity(row)
            key=c0_profile_key(identity)
            if key.casefold() in used:
                raise ValueError('Conflicting C0 profile key: '+key)
            used.add(key.casefold())
            self.rows[key]={'key':key,'path':None,'status':'C0_PROFILE_ONLY'}
            self.identities[key]=identity
            self.labels[key]=identity
            self.profile_only_keys.add(key)
            self.docs[key]={}

    def _declared_root(self,key:str)->tuple[str|None,str]:
        """Live C0 is authoritative; historical paths are offline preview only."""
        if key not in self.rows:
            return None,'unregistered'
        if self.c0_mode=='invalid':
            return None,'C0-invalid'
        if self.c0_mode=='offline':
            return self.rows[key]['path'],'historical-offline'
        identity=self.identities[key]
        if identity is None:
            return None,'unregistered'
        row=self.c0_rows.get(identity.casefold())
        if row is not None:
            raw=row.get('local_root')
            return (raw,'C0') if windows_root_key(raw) else (None,'C0-root-unknown')
        rule=self.c0_documentary.get(identity.casefold(),{})
        raw=rule.get('local_root')
        if rule.get('status')=='active' and windows_root_key(raw):
            return raw,'C0-documentary'
        return None,'unregistered'

    def _resolve(self,key:str,raw:str|None,source:str)->Path|None:
        if not windows_root_key(raw):
            return None
        p=windows_rebase(raw,self.workspace_root)
        candidates=[p]
        if source=='historical-offline' and key in WRAPPED:
            candidates.append(p/WRAPPED[key])
        markers=self.signatures.get(key,[])
        for candidate in candidates:
            try:
                if not _safe_root(candidate,self.workspace_root):
                    continue
                if not all(self._safe_marker(candidate,marker) for marker in markers):
                    continue
                return candidate
            except (OSError,ValueError,RuntimeError):
                pass
        return None

    @staticmethod
    def _safe_marker(candidate:Path,marker:str)->bool:
        path=candidate/marker
        if not path.is_file() or not path.resolve().is_relative_to(candidate.resolve()):
            return False
        return not any(_linklike(p) for p in (path,*path.parents)
                       if p!=candidate and candidate in p.parents)

    def root(self,key:str)->Path|None:
        raw,source=self._declared_root(key)
        return self._resolve(key,raw,source)

    def survey_root(self,key:str)->Path|None:
        """Only a validated, exact live C0 code declaration permits surveying."""
        raw,source=self._declared_root(key)
        if source!='C0':
            return None
        root=self._resolve(key,raw,source)
        if root is None:
            return None
        row=self.c0_rows[self.identities[key].casefold()]
        # Same local-only Git-scope guard as official_code_scope.
        if valid_local_code_row(row) and any(os.path.lexists(p/'.git')
                    for p in (root,*root.parents)
                    if p!=self.workspace_root and self.workspace_root in p.parents):
            return None
        return root

    def summary(self)->dict:
        rows=[]
        for key in sorted(self.rows,key=str.casefold):
            raw,source=self._declared_root(key)
            root=self._resolve(key,raw,source)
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
            rows.append({'key':key,'label':self.labels[key],
                'profile_only':key in self.profile_only_keys,
                'present':bool(root),'declared_path':raw, 'root_source':source,
                'repository_identity':self.identities[key], 'historical_path':self.rows[key]['path'],
                'docs':len(items),'installed_identical':identical,'locally_different':different,
                'not_installed':not_installed if root else len(items),
                'profile_current':self.profile_status(key)['available']})
        return {'format':'koa.doc-server.ai-library.v1','overlay_version':self.manifest['overlay_version'],
            'components':len(rows),'documents':len(self.manifest['files']),
            'profile_only_components':len(self.profile_only_keys),
            'root_authority':self.c0_mode,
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
        return {'key':key,'label':self.labels[key],'profile_only':key in self.profile_only_keys,
                'root':str(root) if root else None,'documents':rows,'profile':self.profile_status(key),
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
            if key in self.profile_only_keys:
                identity=data.get('repository_identity')
                if not isinstance(identity,str) or identity.casefold()!=self.identities[key].casefold():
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
