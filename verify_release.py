"""Check portable release file integrity without any network or source-repo IO."""
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path

def main():
    root=Path(__file__).resolve().parent
    doc=json.loads((root/'RELEASE_MANIFEST.json').read_text(encoding='utf8'))
    if doc.get('version')!='1.4.3' or doc.get('format')!='koa.doc-server.release.v1':
        print('[FAILED] Invalid release manifest');return 1
    for row in doc['files']:
        rel=Path(row['path'])
        if rel.is_absolute() or '..' in rel.parts:
            print('[FAILED] Forbidden manifest path:', rel);return 1
        path=root/rel
        if not path.is_file() or path.is_symlink() or path.stat().st_size!=row['size']:
            print('[FAILED] Missing or modified file:',rel);return 1
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        if digest!=row['sha256']:
            print('[FAILED] Incorrect checksum:',rel);return 1
    print('[OK] '+str(len(doc['files']))+' SHA-256 checksums verified.\n')
    return 0

if __name__=='__main__':sys.exit(main())
