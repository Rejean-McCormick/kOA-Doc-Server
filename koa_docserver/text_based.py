"""Read-only text portfolio projection from the existing supplemental C0 register.

A local fallback is a documentary copy, not a code or Git authority.
Wiki rows resolve for their parent, never as separate selectable projects.
"""
from __future__ import annotations
import hashlib
from pathlib import Path, PureWindowsPath
import re

CATEGORY = 'koa:docscope:text-based-git'
REGISTER = 'additional-repositories.v1.json'
FORMAT = 'koa.additional-repository-inventory.v1'
ANCHOR = PureWindowsPath(r'C:\mycode\01-Text_Based_Git')


def load_text_based(root: Path):
    from .core import DATA, load_json, windows_root_key, within
    from .c0_scope import C0
    live = root / C0 / REGISTER
    fallback = DATA / 'text-based-checkouts.fallback.v1.json'
    for path, source in ((live, 'C0-local'), (fallback, 'bundled')):
        if source == 'C0-local' and not within(path, root):
            continue
        obj = load_json(path)
        if not isinstance(obj, dict) or obj.get('format') != FORMAT:
            continue
        projects, wikis, paths = {}, {}, set()
        valid = True
        for section, local in (('supplemental_git_checkouts', False), ('text_based_local_sources', True)):
            rows = obj.get(section, [])
            if not isinstance(rows, list) or len(rows) > 500:
                valid = False; break
            for row in rows:
                if not isinstance(row, dict):
                    valid = False; break
                key = windows_root_key(row.get('local_root'))
                # Ignore supplemental rows for other portfolios.
                if not key or key[0] != ANCHOR.name.casefold():
                    if local:
                        valid = False; break
                    continue
                if (len(key) < 2 or key in paths or row.get('code_capture_authority') is not False
                        or row.get('publication_authority') is not False
                        or row.get('qualification_authority') is not False):
                    valid = False; break
                ident = row.get('id') if local else row.get('github_repo')
                if (not isinstance(ident, str) or not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', ident)
                        or (local and (not ident.startswith('LocalSnapshot/') or row.get('github_repo') is not None or row.get('github_url') is not None))
                        or (not local and ident.casefold().startswith('localsnapshot/'))):
                    valid = False; break
                paths.add(key)
                if not local and ident.casefold().endswith('.wiki'):
                    if not key[-1].endswith('.wiki'):
                        valid = False; break
                    parent_identity = row.get('wiki_parent_repository', ident[:-5])
                    if not isinstance(parent_identity, str) or not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', parent_identity):
                        valid = False; break
                    parent = parent_identity.casefold()
                    if parent in wikis:
                        valid = False; break
                    wikis[parent] = row['local_root']
                else:
                    k = ident.casefold()
                    if k in projects:
                        valid = False; break
                    projects[k] = {**row, 'identity': ident, 'local_only': local}
            if not valid:
                break
        if valid:
            return projects, {k: p for k, p in wikis.items() if k in projects}, source
    return {}, {}, 'unavailable'


def text_id(identity: str) -> str:
    return 'koa:text-based:' + hashlib.sha256(identity.casefold().encode('utf8')).hexdigest()[:20]
