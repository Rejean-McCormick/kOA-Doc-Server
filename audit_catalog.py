"""Read-only local C0/Doc Server coverage audit; never exports code or prints Git credentials."""
from __future__ import annotations
import argparse
import csv
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit
from koa_docserver.core import Sources, windows_root_key
from koa_docserver.c0_scope import official_code_scope, selected_code_scope, _safe_root


def git_read(root, *args):
    try:
        result = subprocess.run(['git', '-C', str(root), *args], capture_output=True,
                                text=True, encoding='utf8', errors='replace', timeout=8,
                                env={**os.environ, 'GIT_OPTIONAL_LOCKS':'0'})
        return result.stdout.strip() if result.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def github_identity(origin):
    if not origin:
        return None
    try:
        if re.match(r'^(?:[^@\s]+@)?github\.com:', origin, re.I):
            path = origin.split(':', 1)[1]
        else:
            url = urlsplit(origin)
            if url.hostname != 'github.com' or url.scheme not in ('https','http','ssh','git'):
                return None
            path = url.path.lstrip('/')
        path = path.rstrip('/').removesuffix('.git')
        return path if re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',path) else None
    except ValueError:
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('C:/mycode'))
    parser.add_argument('--data', type=Path, default=Path.home()/'Downloads'/'kOA_DocServer')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    output = args.output.resolve()
    if root == output or root in output.parents:
        raise ValueError('Audit output must be outside the portfolio')
    sources = Sources(root,args.data)
    plan = official_code_scope(root)
    entries = list(sources.catalog.repo_by_id.values())
    selected = selected_code_scope(plan,[e['full_name'] for e in entries])
    code = {r['repository'].casefold(): r for r in selected['code']}
    absent = {r['repository'].casefold(): r for r in selected['missing']}
    rows = []
    for entry in sorted(entries,key=lambda e:e['full_name'].casefold()):
        name = entry['full_name']; key = name.casefold()
        status = sources.registry.status(name)
        path = Path(status['location']) if status['location'] else None
        marker = bool(path and _safe_root(path,root) and (path/'.git').exists())
        top = git_read(path,'rev-parse','--show-toplevel') if marker else None
        exact = bool(top and Path(top).resolve()==path.resolve())
        origin = github_identity(git_read(path,'config','--local','--get','remote.origin.url')) if exact else None
        scope = 'C0_AVAILABLE' if key in code else absent[key].get('reason','C0_ROOT_MISSING')
        declared = sources.registry.inventory.get(key, {})
        verified_aliases = {a.casefold() for a in declared.get('verified_remote_aliases', [])
                            if isinstance(a, str)}
        root_kind = (code.get(key) or absent.get(key) or {}).get('root_kind')
        if not root_kind:
            root_kind = 'DOCUMENTARY_ONLY' if scope=='NO_AUTHORIZED_C0_ROOT' else 'GIT_IDENTITY'
        rows.append(dict(catalog_identity=name, code_scope=scope, root_kind=root_kind, documentary_present=status['present'],
            declared_root=status['effective_declared_location'], resolved_root=status['location'],
            git_marker=marker, exact_checkout=exact, github_origin=origin or '',
            origin_matches_c0=(origin.casefold()==key if origin and scope!='NO_AUTHORIZED_C0_ROOT' else ''),
            origin_matches_verified_alias=(origin.casefold() in verified_aliases if origin and scope!='NO_AUTHORIZED_C0_ROOT' else '')))
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x',encoding='utf-8-sig',newline='') as handle:
        writer = csv.DictWriter(handle,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f'C0 catalogue entries: {len(entries)} | code roots available: {len(code)} | '
          f'local code available: {sum(r["root_kind"]=="LOCAL_CODE" and r["code_scope"]=="C0_AVAILABLE" for r in rows)} | '
          f'outside C0: {sum(r["code_scope"]=="NO_AUTHORIZED_C0_ROOT" for r in rows)} | '
          f'document roots missing: {sum(not r["documentary_present"] for r in rows)}')
    print(f'Read-only audit: {output}')


if __name__ == '__main__':
    main()
