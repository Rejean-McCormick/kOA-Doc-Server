"""Report all mismatches against the dated release. No refresh or adoption."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re
import stat


def ordinary(base, name):
    current = base
    for item in name.split('/'):
        current = current / item
        mode = current.lstat()
        if stat.S_ISLNK(mode.st_mode) or getattr(mode, 'st_file_attributes', 0) & 1024:
            raise ValueError('LINK')
    if not stat.S_ISREG(mode.st_mode):
        raise ValueError('NOT_FILE')
    return current


def valid(name):
    if not isinstance(name, str) or not name or '\\' in name or PureWindowsPath(name).drive:
        return False
    return all(x.casefold() not in ('', '.', '..', '.git') and not x.endswith(('.', ' '))
               and not re.search(r'[<>:"|?*\x00-\x1f]', x)
               and not re.fullmatch(r'(?:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\..*)?', x, re.I)
               for x in name.split('/'))


def inspect(root, doc, excluded=()):
    if (not isinstance(doc, dict) or doc.get('version') != '1.4.6'
            or doc.get('format') != 'koa.doc-server.release.v1'
            or not isinstance(doc.get('files'), list) or not doc['files']):
        raise ValueError('Invalid release manifest')
    seen = set()
    ignored = {part.casefold() for part in excluded}
    for i, row in enumerate(doc['files'], 1):
        name = row.get('path') if isinstance(row,dict) else None
        if not valid(name):
            yield f'row-{i}', 'INVALID_PATH'
            continue
        if name.casefold() in seen:
            yield name, 'DUPLICATE'
            continue
        seen.add(name.casefold())
        if type(row.get('size')) is not int or row['size'] < 0 or not isinstance(row.get('sha256'), str) or not re.fullmatch(r'[a-f0-9]{64}', row['sha256']):
            yield name, 'INVALID_ROW'
            continue
        if ignored.intersection(x.casefold() for x in name.split('/')):
            yield f'row-{i}', 'OUT_OF_SCOPE'
            continue
        try:
            f = ordinary(root,name)
            with f.open('rb') as fp:
                sha = hashlib.sha256()
                size = 0
                for block in iter(lambda: fp.read(1024*1024), b''):
                    size += len(block)
                    sha.update(block)
            state = 'MATCH' if size == row['size'] and sha.hexdigest() == row['sha256'] else 'MISMATCH'
        except FileNotFoundError:
            state = 'MISSING'
        except (ValueError, OSError):
            state = 'INACCESSIBLE'
        yield name, state


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--exclude-component', action='append', default=[])
    args=ap.parse_args(argv)
    root = Path(__file__).resolve().parent
    try:
        doc = json.loads(ordinary(root,'RELEASE_MANIFEST.json').read_bytes())
        result = list(inspect(root, doc, args.exclude_component))
    except (OSError, ValueError) as exc:
        print('[FAILED] Invalid or unreadable release manifest', type(exc).__name__)
        return 1
    counts = Counter(state for _, state in result)
    for path,state in result:
        if state not in ('MATCH','OUT_OF_SCOPE'):
            print('[FAILED]',state,path)
    print('TOTAL',len(result),dict(counts))
    if set(counts)-{'MATCH','OUT_OF_SCOPE'}:
        return 1
    if counts['OUT_OF_SCOPE']:
        print('VERDICT=PARTIAL')
        return 2
    print('[OK]',len(result),'SHA-256 checksums verified.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
