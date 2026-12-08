"""Deterministic, advisory file-role classification of existing R2 index rows.

No file-content reads, no source scans, no external services, no selection policy.
The original capture role (kind), path, member position and provenance stay intact.
"""
from __future__ import annotations
from collections import Counter, defaultdict
from pathlib import PurePosixPath
import re

FORMAT = 'koa.doc-server.content-classification.v1'
DOC_EXT = frozenset('.md .markdown .mdx .rst .adoc .asciidoc .txt .pdf .doc .docx .odt'.split())
CODE_EXT = frozenset('.py .pyw .pyi .js .jsx .mjs .cjs .ts .tsx .mts .cts .rs .go .c .h .cpp .hpp .cc .cxx .cs .java .kt .kts .swift .rb .php .lua .r .jl .scala .sh .bash .zsh .ps1 .psm1 .bat .cmd .sql .vue .svelte .dart .fs .fsx .vb .asm .luau .astro .groovy .ex .exs .vhd .vhdl .sv .html .htm .css .scss .sass .less'.split())
DATA_EXT = frozenset('.json .jsonl .ndjson .yaml .yml .xml .csv .tsv .parquet .arrow .feather .avro .json5 .db .sqlite .sqlite3 .geojson .xlsx .xls .ods'.split())
SEMANTIC_EXT = frozenset('.ttl .rdf .owl .nq .nt .trig .jsonld .skos .shacl'.split())
ASSET_EXT = frozenset('.png .jpg .jpeg .gif .webp .svg .ico .bmp .tiff .avif .mp3 .wav .ogg .flac .mp4 .webm .mov .glb .gltf .obj .fbx .stl .woff .woff2 .ttf .otf .eot'.split())
ARCHIVE_EXT = frozenset('.zip .tar .gz .bz2 .xz .7z .rar .tgz'.split())
BINARY_EXT = frozenset('.exe .dll .so .dylib .bin .pyd .class .jar .o .a .lib .pyc .pyo .wasm'.split())
CONFIG_NAMES = frozenset('pyproject.toml setup.cfg setup.py package.json package-lock.json npm-shrinkwrap.json pnpm-lock.yaml yarn.lock cargo.toml cargo.lock go.mod go.sum composer.json composer.lock gemfile gemfile.lock dockerfile containerfile makefile cmakelists.txt requirements.txt pipfile pipfile.lock poetry.lock uv.lock tsconfig.json jsconfig.json .gitignore .gitattributes .editorconfig .dockerignore .npmrc .smartignore profil.smartignore .prettierrc .eslintrc .env.example .env.sample'.split())
AI_NAMES = frozenset('agents.md ai_context.md ai-context.md claude.md gemini.md copilot-instructions.md'.split())
METADATA_NAMES = frozenset('manifest.json release_manifest.json repo_manifest.json snapshot_index.txt smartdump_index.txt delivery_manifest.json reprise_manifest.json selection.json exclusions.json context_manifest.json index_global.json coverage.json'.split())
SEMANTIC_NAMES = frozenset('graph.json semantic-graph.json semantic_graph.json knowledge-graph.json ontology.json source-ledger.json evidence-by-assertion.jsonl wikidata-import.json'.split())
TEST_DIRS = frozenset(('test','tests','__tests__','spec','specs'))
FIXTURE_DIRS = frozenset(('fixtures','fixture','testdata','test-data','snapshots','__snapshots__'))
SCHEMA_DIRS = frozenset(('schema','schemas','json-schema','json-schemas'))
CONTRACT_DIRS = frozenset(('contract','contracts','openapi','asyncapi','protocols'))
DOC_DIRS = frozenset(('doc','docs','documentation','wiki','wikis'))
DATA_DIRS = frozenset(('data','datasets','dataset','corpus','corpora','fixtures'))
SEMANTIC_DIRS = frozenset(('semantic','semantics','ontology','ontologies','knowledge-graph','knowledge-graphs','graphs','rdf','shacl','skos'))
GENERATED_ROOTS = frozenset(('dist','build','target','generated','out','coverage','.next','.nuxt'))
REPORT_DIRS = frozenset(('reports','rapport','rapports','diagnostics','diagnostic','observations','audits'))
CATEGORIES = ('SOURCE_CODE','TEST','TEST_FIXTURE','DOCUMENTATION','AI_DOCUMENTATION','WIKI',
              'CONTRACT','SCHEMA','CONFIGURATION','SEMANTIC_DATA','DATASET','STRUCTURED_DATA',
              'GENERATED_ARTIFACT','ASSET','DIAGNOSTIC_REPORT','INVENTORY_METADATA',
              'INVENTORY_INDEX','INDEX_METADATA','ARCHIVE','BINARY','UNKNOWN')


def classify_row(row):
    """Return a label, evidence basis, stable rule ID and orthogonal path hints."""
    kind = row.get('kind') or ''
    path = str(row.get('source_relpath') or row.get('path') or '')
    parts = PurePosixPath(path.casefold()).parts
    name = parts[-1] if parts else ''
    dirs = set(parts[:-1]); ext = PurePosixPath(name).suffix
    tags = set()
    if dirs & TEST_DIRS: tags.add('test_path')
    if dirs & FIXTURE_DIRS: tags.add('fixture_path')
    if dirs & DOC_DIRS: tags.add('documentation_path')
    if dirs & REPORT_DIRS: tags.add('report_path')
    if dirs & {'archive','archives','history','historical','legacy'}: tags.add('historical_path_hint')
    if any(parts[i:i+2] == ('publications','releases') for i in range(len(parts)-1)): tags.add('publication_history_hint')
    if 'ai_corpus' in dirs: tags.add('ai_corpus_path')
    generated = bool(parts and parts[0] in GENERATED_ROOTS) or name.endswith(('.min.js','.min.css','.map','.prompt-sha256')) or ext in ('.pyc','.pyo')
    if generated: tags.add('generated_path_hint')
    def result(category, basis, rule):
        return {'category':category,'basis':basis,'rule':rule,'tags':sorted(tags)}

    if kind == 'wiki': return result('WIKI','capture_role','role.wiki')
    if kind == 'inventory_index': return result('INVENTORY_INDEX','capture_role','role.inventory_index')
    if kind == 'inventory_metadata': return result('INVENTORY_METADATA','capture_role','role.inventory_metadata')
    if kind in ('snapshot_index','artifact_index'): return result('INDEX_METADATA','capture_role','role.index')
    # Never identify an arbitrary captured file as generated merely because its name
    # matches the native index. R2 distinguishes the actual generated occurrence.
    if name == 'smartdump_index.txt': return result('UNKNOWN','unknown','collision.native_index_name')
    if kind == 'unclassified_snapshot' and re.fullmatch(r'rapports_\d+_code_snapshot\.zip',PurePosixPath(str(row.get('container') or '').casefold()).name):
        return result('DIAGNOSTIC_REPORT','path_hint','container.native_report_name')
    if dirs & TEST_DIRS and dirs & FIXTURE_DIRS: return result('TEST_FIXTURE','path_hint','path.test_fixture')
    if name in AI_NAMES: return result('AI_DOCUMENTATION','path_hint','name.ai_orientation')
    if name.endswith(('.schema.json','.schema.yaml','.schema.yml','.xsd')) or (ext in DATA_EXT and dirs & SCHEMA_DIRS):
        return result('SCHEMA','path_hint','path.schema')
    if name in ('openapi.json','openapi.yaml','openapi.yml','asyncapi.json','asyncapi.yaml','asyncapi.yml') or ext == '.proto' or (dirs & CONTRACT_DIRS and ext in DATA_EXT | DOC_EXT | {'.proto'}):
        return result('CONTRACT','path_hint','path.contract')
    if name in CONFIG_NAMES or name.startswith(('requirements-','tsconfig.','vite.config.','webpack.config.','eslint.config.','jest.config.','vitest.config.')) or ext in ('.ini','.toml','.cfg','.conf','.properties','.lock') or (ext in DATA_EXT and dirs & {'config','configs','configuration','settings','.github'}):
        return result('CONFIGURATION','path_hint' if ext in DATA_EXT or name in CONFIG_NAMES else 'extension_hint','path.configuration')
    if name in METADATA_NAMES: return result('INDEX_METADATA','path_hint','name.manifest')
    if ext in ('.sha256','.sha512'): return result('INDEX_METADATA','extension_hint','extension.checksum')
    if generated: return result('GENERATED_ARTIFACT','path_hint','path.generated')
    if ext in CODE_EXT and (dirs & TEST_DIRS or name.startswith('test_') or name.endswith(('_test.py','_test.go','.test.js','.test.ts','.test.tsx','.spec.js','.spec.ts','.spec.tsx'))):
        return result('TEST','path_hint','path.test_code')
    if ext in SEMANTIC_EXT: return result('SEMANTIC_DATA','extension_hint','extension.semantic')
    if ext in DATA_EXT and (name in SEMANTIC_NAMES or dirs & SEMANTIC_DIRS or (len(parts)>3 and parts[0]=='kristals' and parts[2]=='canon')):
        return result('SEMANTIC_DATA','path_hint','path.semantic_data')
    if dirs & REPORT_DIRS and ext in DATA_EXT | DOC_EXT:
        return result('DIAGNOSTIC_REPORT','path_hint','path.report')
    if name in ('readme','license','licence','copying','notice','changelog','authors','contributing'):
        return result('DOCUMENTATION','path_hint','name.document')
    if ext in DOC_EXT or ext in ('.puml','.mmd','.mermaid'): return result('DOCUMENTATION','extension_hint','extension.document')
    if ext in ('.html','.htm') and (kind=='document' or dirs & DOC_DIRS): return result('DOCUMENTATION','path_hint','path.html_document')
    if ext in CODE_EXT: return result('SOURCE_CODE','extension_hint','extension.code')
    if ext in ASSET_EXT: return result('ASSET','extension_hint','extension.asset')
    if ext in DATA_EXT and (dirs & DATA_DIRS or ext in ('.csv','.tsv','.parquet','.arrow','.feather','.avro','.xlsx','.xls','.ods')):
        return result('DATASET','path_hint' if dirs & DATA_DIRS else 'extension_hint','path.dataset')
    if ext in DATA_EXT: return result('STRUCTURED_DATA','extension_hint','extension.structured')
    if ext in ARCHIVE_EXT: return result('ARCHIVE','extension_hint','extension.archive')
    if ext in BINARY_EXT: return result('BINARY','extension_hint','extension.binary')
    return result('UNKNOWN','unknown','fallback.unknown')


def enrich_rows(rows):
    """Add only `classification`; aggregate indexed occurrences, not unique bytes."""
    totals = defaultdict(lambda: {'rows':0,'bytes':0})
    entities = defaultdict(lambda: defaultdict(lambda: {'rows':0,'bytes':0}))
    bases = Counter(); rules = Counter(); tags = Counter()
    for row in rows:
        label = classify_row(row); row['classification'] = label
        category = label['category']; size = row['bytes']
        for bucket in (totals[category], entities[row.get('entity_id')][category]):
            bucket['rows'] += 1; bucket['bytes'] += size
        bases[label['basis']] += 1; rules[label['rule']] += 1; tags.update(label['tags'])
    return {'format':FORMAT,'method':'capture-role-and-path-heuristics','rows':sum(bases.values()),
            'by_category':dict(totals),'by_basis':dict(bases),'by_rule':dict(rules),'tags':dict(tags),
            'by_entity':[{'entity_id':key,'categories':dict(value)} for key,value in sorted(entities.items(),key=lambda x:x[0] or '')],
            'notes':['Advisory labels only: no filtering, content reads, semantic validation, or secret detection.',
                     'Counts and bytes include indexed occurrences, not unique payloads; nested and documentary representations may overlap.',
                     'Capture role remains authoritative for provenance; path and extension labels are heuristics. UNKNOWN is intentional.',
                     'Historical and generated tags are path hints, not proof of lifecycle status. Inventory metadata is not live data.']}
