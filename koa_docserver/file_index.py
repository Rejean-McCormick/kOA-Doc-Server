"""Additive navigation of captured files; never scans or extracts source repositories."""
from __future__ import annotations
from collections import Counter, defaultdict
import hashlib
import json
import ntpath
from pathlib import PurePosixPath
import re
import zipfile
import zlib
from .content_classification import enrich_rows

FORMAT = 'koa.doc-server.file-index.v1'
ROWS = 'navigation/FILES.jsonl'
SUMMARY = 'navigation/FILE_INDEX.json'
MAX_NESTED_ROWS = 500_000
MAX_HASH_BYTES = 8 * 1024**3
MAX_MANIFEST_BYTES = 256 * 1024**2
SHA = re.compile(r'[0-9a-f]{64}')


def _json(obj):
    return (json.dumps(obj, ensure_ascii=True, sort_keys=True, separators=(',', ':')) + '\n').encode('utf-8')


def _safe(name):
    return (isinstance(name, str) and bool(name) and '\\' not in name and ':' not in name
            and not any(ord(c) < 32 for c in name) and not any(p in ('', '.', '..') for p in name.split('/')))


def _root_key(value):
    if not isinstance(value, str) or not value:
        return None
    if ntpath.splitdrive(value)[0] or '\\' in value:
        return ntpath.normcase(ntpath.normpath(value))
    return str(PurePosixPath(value))


class FileIndex:
    def __init__(self):
        self.rows = []
        self.locations = set()
        self.issues = Counter()
        self.warnings = Counter()
        self.hashed_bytes = 0
        self.nested_rows = 0

    def issue(self, reason):
        self.issues[reason] += 1

    def add(self, *, container=None, path, source_path, kind, entity_id=None,
            repository=None, size, sha256=None, hash_basis=None, crc32=None, member_index=None, path_occurrences=1):
        if not _safe(path) or (container is not None and not _safe(container)) or not _safe(source_path):
            self.issue('UNSAFE_MEMBER_PATH'); return
        location = (container, path, member_index)
        if location in self.locations:
            self.issue('DUPLICATE_LOCATION'); return
        self.locations.add(location)
        self.rows.append({'container':container, 'path':path, 'source_relpath':source_path,
                          'kind':kind, 'entity_id':entity_id, 'repository':repository,
                          'bytes':size, 'sha256':sha256, 'hash_basis':hash_basis, 'crc32':crc32,
                          'member_index':member_index, 'path_occurrences':path_occurrences})

    def documents(self, rows, archive, container=None):
        names = Counter(i.filename for i in archive.infolist() if not i.is_dir())
        for r in rows:
            path = r['archive_path']
            if names[path] != 1:
                self.issue('MISSING_OR_AMBIGUOUS_DOCUMENT'); continue
            size = r.get('bytes', r.get('size'))
            sha = r.get('sha256')
            info = archive.getinfo(path)
            if size != info.file_size or not isinstance(sha, str) or not SHA.fullmatch(sha):
                self.issue('INVALID_DOCUMENT_METADATA'); continue
            wiki = r.get('kind') == 'wiki' or 'wiki_id' in r
            self.add(container=container, path=path, source_path=r.get('source_relpath', r.get('name', path)),
                     kind='wiki' if wiki else 'document', entity_id=r.get('entity_id', r.get('wiki_id', r.get('repo_id'))),
                     repository=r.get('repository'), size=size, sha256=sha, hash_basis='capture_manifest',
                     crc32=f'{info.CRC:08x}')

    def snapshot(self, archive, container, kind, entity_id, repository):
        infos = [(n,i) for n,i in enumerate(archive.infolist()) if not i.is_dir()]
        names = Counter(i.filename for _,i in infos)
        last = {i.filename:n for n,i in infos}
        for ordinal,info in infos:
            path = info.filename
            if self.nested_rows >= MAX_NESTED_ROWS:
                self.issue('NESTED_ROW_LIMIT'); break
            self.nested_rows += 1
            if names[path] != 1:
                self.warnings['REPEATED_MEMBER_PATH'] += 1
            if not _safe(path):
                self.issue('UNSAFE_MEMBER_PATH'); continue
            row_kind = 'snapshot_index' if path == 'SMARTDUMP_INDEX.txt' and ordinal == last[path] else kind
            sha = None
            if self.hashed_bytes + info.file_size <= MAX_HASH_BYTES:
                try:
                    digest = hashlib.sha256()
                    with archive.open(info) as stream:
                        for chunk in iter(lambda:stream.read(1024*1024), b''):
                            self.hashed_bytes += len(chunk)
                            if self.hashed_bytes > MAX_HASH_BYTES:
                                raise ValueError('Nested hash budget exceeded')
                            digest.update(chunk)
                    sha = digest.hexdigest()
                except (OSError, RuntimeError, ValueError, zipfile.BadZipFile, NotImplementedError, EOFError, zlib.error):
                    self.issue('MEMBER_HASH_FAILED')
            else:
                self.issue('HASH_BUDGET_EXCEEDED')
            self.add(container=container, path=path, source_path=path, kind=row_kind,
                     entity_id=entity_id, repository=repository, size=info.file_size,
                     sha256=sha, hash_basis='captured_bytes' if sha else None, crc32=f'{info.CRC:08x}',
                     member_index=ordinal,path_occurrences=names[path])

    def artifact(self, path, size, kind, entity_id=None, repository=None):
        self.add(path=path, source_path=PurePosixPath(path).name, kind=kind,
                 entity_id=entity_id, repository=repository, size=size)

    def write(self, archive, compress=False):
        self.rows.sort(key=lambda r: (r['container'] or '', r['path'], r['member_index'] if r['member_index'] is not None else -1))
        classification = enrich_rows(self.rows)
        groups = defaultdict(lambda: {'rows':0, 'bytes':0, 'containers':set(), 'kinds':Counter()})
        kinds = Counter(); hashes = Counter(); sizes = {}; digest = hashlib.sha256()
        target = ROWS
        if compress:
            target = zipfile.ZipInfo(ROWS)
            target.compress_type = zipfile.ZIP_DEFLATED
        with archive.open(target, 'w', force_zip64=True) as stream:
            for r in self.rows:
                raw = _json(r); stream.write(raw); digest.update(raw)
                kinds[r['kind']] += 1
                group = groups[r['entity_id']]
                group['rows'] += 1; group['bytes'] += r['bytes']; group['kinds'][r['kind']] += 1
                if r['container']: group['containers'].add(r['container'])
                if r['sha256'] and r['kind'] not in ('snapshot_index', 'artifact_index', 'inventory_index'):
                    hashes[r['sha256']] += 1; sizes[r['sha256']] = r['bytes']
        summary = {'format':FORMAT, 'status':'PARTIAL' if self.issues else 'COMPLETE', 'rows':len(self.rows),
                   'kinds':dict(kinds), 'issues':dict(self.issues), 'warnings':dict(self.warnings), 'rows_path':ROWS, 'rows_sha256':digest.hexdigest(),
                   'nested_hash_bytes_read':self.hashed_bytes,
                   'limits':{'nested_rows':MAX_NESTED_ROWS,'nested_hash_bytes':MAX_HASH_BYTES},
                   'entities':[{'entity_id':key, **v, 'containers':sorted(v['containers']), 'kinds':dict(v['kinds'])}
                               for key,v in sorted(groups.items(), key=lambda item:item[0] or '')],
                   'duplicates':{'groups':sum(n>1 for n in hashes.values()),
                                 'extra_occurrences':sum(n-1 for n in hashes.values()),
                                 'extra_bytes':sum((n-1)*sizes[h] for h,n in hashes.items())},
                   'notes':['Index of captured payloads and native index artifacts only; not a source completeness claim.',
                            'container=null: path is in outer ZIP; otherwise open container then path. When member_index is set, use ZipFile.infolist()[member_index] (zero-based, including directories) to open the exact occurrence.',
                            'Repeated names are retained with distinct member_index values. The last SMARTDUMP_INDEX.txt is the generated index by native writer convention; earlier occurrences remain payloads.',
                            'capture_manifest SHA-256 is inherited; captured_bytes SHA-256 is calculated from nested ZIP bytes.',
                            'inventory_index lists metadata, not captured inventory contents. Snapshot kinds are capture roles, not semantic file classifications.',
                            'Duplicates are exact hash matches across indexed payloads; no physical deduplication. CRC32 is not a cryptographic hash.']}
        summary['classification'] = classification
        raw = _json(summary); archive.writestr(SUMMARY, raw, compress_type=zipfile.ZIP_DEFLATED if compress else None)
        return {'format':FORMAT, 'status':summary['status'], 'rows':len(self.rows),
                'files':[{'path':ROWS,'sha256':digest.hexdigest()},
                         {'path':SUMMARY,'sha256':hashlib.sha256(raw).hexdigest()}]}


def write_document_index(archive, rows):
    index = FileIndex(); index.documents(rows, archive); return index.write(archive)


def delivery_index(archive, files, artifacts, plan, catalog_ids, progress=lambda **kw:None):
    """Index only staged artifacts that the existing delivery has already selected."""
    index = FileIndex()
    by_root = defaultdict(list)
    for r in plan.get('code', []):
        by_root[_root_key(r.get('root'))].append(r)
    inventory = defaultdict(list)
    for r in plan.get('inventory', []):
        inventory[_root_key(r.get('root'))].append(r)
    by_name = defaultdict(list)
    for a in artifacts:
        for key in ('zip','index'):
            if a.get(key): by_name['smartdump/'+a[key]].append(a)
    for n,(arc, file) in enumerate(files,1):
        progress(current='Indexing '+arc, progress={'stage':'Indexing captured artifacts','done':n-1,'total':len(files)})
        if arc == 'smartdump/REPRISE_MANIFEST.json': continue
        if arc.startswith('documentation/'):
            try:
                with zipfile.ZipFile(file) as doc:
                    if doc.getinfo('MANIFEST.json').file_size > MAX_MANIFEST_BYTES:
                        index.issue('DOCUMENT_MANIFEST_LIMIT'); continue
                    index.documents(json.loads(doc.read('MANIFEST.json'))['files'],doc,arc)
            except (OSError, ValueError, KeyError, TypeError, RuntimeError, zipfile.BadZipFile, EOFError):
                index.issue('DOCUMENT_INDEX_FAILED')
            continue
        matches=by_name[arc]
        if len(matches)!=1:
            index.issue('UNKNOWN_OR_AMBIGUOUS_ARTIFACT'); continue
        a=matches[0]; key=_root_key(a.get('root')); owners=by_root.get(key,[])
        entity=repo=None
        if len(owners)==1 and key not in inventory:
            owner=owners[0]; repo=owner.get('repository'); entity=catalog_ids.get(repo.casefold()) if repo else None
            entity=entity or ('c0:'+owner['id'] if owner.get('id') else None)
            kind='code_snapshot'
        elif key in inventory and not owners:
            kind='inventory_metadata'
            if len(inventory[key])==1 and inventory[key][0].get('id'):
                entity='inventory:'+inventory[key][0]['id']
        else:
            kind='unclassified_snapshot'
        if arc.endswith('.zip'):
            try:
                with zipfile.ZipFile(file) as nested: index.snapshot(nested,arc,kind,entity,repo)
            except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, EOFError, NotImplementedError, zlib.error):
                index.issue('SNAPSHOT_INDEX_FAILED')
        else:
            index.artifact(arc,file.stat().st_size,'inventory_index' if key in inventory and not a.get('zip') else 'artifact_index',entity,repo)
    return index.write(archive, compress=True)
