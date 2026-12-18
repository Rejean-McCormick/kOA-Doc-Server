"""Live C0 owner declarations are the sole authority for SmartDump code roots."""
from __future__ import annotations
import hashlib, json, os, re, stat
from pathlib import Path, PureWindowsPath
from .core import _valid_inventory_row, windows_rebase, within, normalize_slug, load_documentary_policy, INACTIVE_DOCUMENTARY_STATUSES, valid_local_code_row, c0_row_identity

C0 = Path('kOA_Digital_Ecosystem/kOA_Digital_Ecosystem/docs/inventory')
REGISTERS = (('repositories.json', None),
             ('additional-repositories.v1.json', 'koa.additional-repository-inventory.v1'),
             ('companion-tools.v1.json', 'koa.ecosystem.companion-tools.v1'))

def _linklike(p):
    s=p.lstat()
    return stat.S_ISLNK(s.st_mode) or bool(getattr(s,'st_file_attributes',0)&0x400)

def _safe_root(p, root):
    if not p.is_dir() or not within(p,root): return False
    return not any(_linklike(x) for x in (p,*p.parents) if x != root and root in x.parents)

def _identity_without_root(row, filename):
    """Recognize explicit supplemental identity declarations, never code roots."""
    return (filename == 'additional-repositories.v1.json'
            and isinstance(row, dict)
            and row.get('local_root') == 'Unknown'
            and isinstance(row.get('github_repo'), str)
            and re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', row['github_repo']) is not None)


def load_c0_declarations(portfolio):
    """Read the same validated live C0 declarations for code and catalogue use.

    No root discovery, snapshot aliases or bundled fallback may authorize code.
    """
    root=Path(portfolio).resolve(strict=True)
    base=root/C0
    rows=[]; hashes={}; seen=set(); paths=set()
    policy,_=load_documentary_policy(root)
    for filename,fmt in REGISTERS:
        p=base/filename
        if fmt and not p.exists(): continue
        if not p.is_file() or not within(p,root) or _linklike(p):
            raise ValueError('C0 registry missing or unsafe: '+str(p))
        raw=p.read_bytes(); obj=json.loads(raw.decode('utf-8-sig'))
        if fmt:
            if not isinstance(obj,dict) or obj.get('format')!=fmt: raise ValueError('Invalid C0 registry: '+filename)
            local_rows=obj.get('local_snapshot_repositories', []) if filename=='additional-repositories.v1.json' else []
            if (not isinstance(local_rows,list) or len(local_rows)>500 or
                any(not isinstance(r,dict) or ('code_capture_authority' in r and
                    type(r['code_capture_authority']) is not bool) for r in local_rows)):
                raise ValueError('Invalid local C0 code declarations')
            authorized=[r for r in local_rows if r.get('code_capture_authority') is True]
            if not all(valid_local_code_row(r) for r in authorized):
                raise ValueError('Invalid authorized local C0 code row')
            obj=obj.get('repositories')
        else:
            authorized=[]
        if not isinstance(obj,list) or (not fmt and not obj) or len(obj)>500 or not all(_valid_inventory_row(r) or _identity_without_root(r, filename) for r in obj):
            raise ValueError('Invalid C0 registry rows: '+filename)
        hashes[filename]=hashlib.sha256(raw).hexdigest()
        for row in obj+authorized:
            name=c0_row_identity(row); k=name.casefold()
            if k.startswith('localsnapshot/') and not valid_local_code_row(row):
                raise ValueError('Local identity is not a GitHub repository: '+name)
            if k in seen: raise ValueError('Duplicate C0 repository identity: '+name)
            seen.add(k)
            if policy.get(k,{}).get('status') in INACTIVE_DOCUMENTARY_STATUSES: continue
            if not _identity_without_root(row, filename):
                parts=PureWindowsPath(row['local_root']).relative_to(PureWindowsPath('C:/mycode')).parts
                if any(x.casefold() in {'_references','.git'} for x in parts):
                    raise ValueError('External or Git metadata path in C0 registry: '+name)
                pk=str(windows_rebase(row['local_root'],root)).casefold()
                if pk in paths: raise ValueError('Duplicate C0 checkout path: '+pk)
                paths.add(pk)
            rows.append((filename,row))
    return rows, {'root':str(base),'sha256':hashes}


def official_code_scope(portfolio):
    root=Path(portfolio).resolve(strict=True)
    rows, authority=load_c0_declarations(root)
    ids=set(); found=[]; missing=[]
    for filename,row in rows:
        name=c0_row_identity(row)
        id=normalize_slug(name.split('/')[-1])
        if id.casefold() in ids: id=normalize_slug(name.replace('/','-'))
        if id.casefold() in ids: raise ValueError('Duplicate C0 artifact ID: '+name)
        ids.add(id.casefold())
        item={'id':id,'repository':name,'register':filename}
        local_code=valid_local_code_row(row)
        if local_code: item['root_kind']='LOCAL_CODE'
        if _identity_without_root(row, filename):
            missing.append({**item, 'paths': [], 'reason': 'LOCAL_ROOT_UNKNOWN',
                            'declared_local_root': 'Unknown'})
            continue
        p=windows_rebase(row['local_root'],root)
        if not _safe_root(p,root):
            missing.append({**item,'paths':[str(p)]})
        elif local_code and any(os.path.lexists(x/'.git') for x in (p,*p.parents)
                                if x != root and root in x.parents):
            missing.append({**item,'paths':[str(p)],'reason':'LOCAL_CODE_GIT_SCOPE_CHANGED'})
        else:
            found.append({**item,'root':str(p.resolve())})
    return {'authority':authority,'code':found,'missing':missing}


def selected_code_scope(scope, repositories):
    """Restrict a verified live C0 scope by exact repository identities, never paths.

    Unregistered catalog identities are reported, not inferred or scanned.
    The caller must retain the full C0 root set for nested-repository exclusion.
    """
    if (not isinstance(repositories, list) or not 1 <= len(repositories) <= 200
            or any(not isinstance(x, str) or not x for x in repositories)
            or len({x.casefold() for x in repositories}) != len(repositories)):
        raise ValueError('Select distinct repository identities')
    names = {x.casefold(): x for x in repositories}
    code = [r for r in scope['code'] if r['repository'].casefold() in names]
    missing = [r for r in scope['missing'] if r['repository'].casefold() in names]
    known = {r['repository'].casefold() for r in code + missing}
    for k in sorted(names.keys() - known):
        missing.append({'id': names[k], 'repository': names[k], 'paths': [],
                        'reason': 'NO_AUTHORIZED_C0_ROOT'})
    return {'authority': scope['authority'], 'code': code, 'missing': missing,
            'inventory': [], 'selected_repositories': sorted(names.values(), key=str.casefold)}
