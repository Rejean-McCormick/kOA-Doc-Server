import copy, hashlib, json, tempfile, unittest, zipfile
from pathlib import Path
from koa_docserver.content_classification import classify_row, enrich_rows, CATEGORIES, FORMAT
from koa_docserver.file_index import FileIndex, ROWS, SUMMARY


def row(path,kind='code_snapshot',size=10,entity='repo',**kw):
    return {'source_relpath':path,'path':path,'kind':kind,'bytes':size,'entity_id':entity,**kw}


class ContentClassificationTests(unittest.TestCase):
    def test_roles_and_capture_provenance(self):
        cases=[('app.py','wiki','WIKI'),('data.json','inventory_metadata','INVENTORY_METADATA'),
               ('files.txt','inventory_index','INVENTORY_INDEX'),('SMARTDUMP_INDEX.txt','snapshot_index','INDEX_METADATA'),
               ('SMARTDUMP_INDEX.txt','code_snapshot','UNKNOWN'),('README.md','artifact_index','INDEX_METADATA')]
        for path,kind,expected in cases:
            with self.subTest(path=path,kind=kind): self.assertEqual(classify_row(row(path,kind))['category'],expected)
        self.assertEqual(classify_row(row('result.json','unclassified_snapshot',container='smartdump/RAPPORTS_1_Code_snapshot.zip'))['category'],'DIAGNOSTIC_REPORT')

    def test_classification_and_precedence(self):
        cases={'src/main.py':'SOURCE_CODE','src/main.luau':'SOURCE_CODE','web/page.astro':'SOURCE_CODE','module.wasm':'BINARY','x.sha256':'INDEX_METADATA','docs/diagram.puml':'DOCUMENTATION','tests/test_app.py':'TEST','tests/fixtures/schema.json':'TEST_FIXTURE',
               'docs/API.md':'DOCUMENTATION','docs/api.schema.json':'SCHEMA','docs/openapi.yaml':'CONTRACT',
               'contracts/api.json':'CONTRACT','config/settings.json':'CONFIGURATION','package-lock.json':'CONFIGURATION',
               'kristals/catho/canon/v11/semantic-graph.json':'SEMANTIC_DATA','ontology.owl':'SEMANTIC_DATA',
               'docs/architecture.html':'DOCUMENTATION','web/index.html':'SOURCE_CODE','assets/icon.svg':'ASSET',
               'dataset.csv':'DATASET','arbitrary.json':'STRUCTURED_DATA','DATA/raw.json':'DATASET',
               'generated/app.js':'GENERATED_ARTIFACT','x.prompt-sha256':'GENERATED_ARTIFACT','src/build/main.py':'SOURCE_CODE',
               'AGENTS.md':'AI_DOCUMENTATION','RELEASE_MANIFEST.json':'INDEX_METADATA','backup.zip':'ARCHIVE',
               'x.dll':'BINARY','unrecognized.blah':'UNKNOWN','LICENSE':'DOCUMENTATION','reports/summary.json':'DIAGNOSTIC_REPORT'}
        for path,expected in cases.items():
            with self.subTest(path=path): self.assertEqual(classify_row(row(path))['category'],expected)
        self.assertEqual(classify_row(row('graph.json','document'))['category'],'SEMANTIC_DATA')
        self.assertIn('publication_history_hint',classify_row(row('docs/publications/releases/a.md'))['tags'])
        self.assertIn('ai_corpus_path',classify_row(row('ai_corpus/payload/AGENTS.md'))['tags'])

    def test_preservation_totals_idempotence(self):
        rows=[row('app.py',size=12),row('app.py',size=12,entity=None),row('stuff.bin',size=20),row('x.json',size=0)]
        original=copy.deepcopy(rows); summary=enrich_rows(rows)
        self.assertEqual(summary['format'],FORMAT); self.assertEqual(summary['rows'],4)
        self.assertEqual(sum(x['bytes'] for x in summary['by_category'].values()),44)
        self.assertEqual(sum(x['rows'] for x in summary['by_category'].values()),4)
        self.assertEqual([{k:v for k,v in r.items() if k!='classification'} for r in rows],original)
        self.assertEqual(enrich_rows(rows),summary)
        self.assertTrue(set(summary['by_category'])<=set(CATEGORIES))
        self.assertEqual(enrich_rows([])['rows'],0)

    def test_r2_index_integration_and_checksums(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'index.zip'; index=FileIndex()
            index.add(path='repo/app.py',source_path='app.py',kind='code_snapshot',size=5,entity_id='p',sha256='a'*64,hash_basis='captured_bytes')
            index.add(path='repo/graph.json',source_path='graph.json',kind='document',size=8,entity_id='p',sha256='b'*64,hash_basis='capture_manifest')
            index.issue('TEST_PARTIAL')
            with zipfile.ZipFile(f,'w') as z: descriptor=index.write(z,compress=True)
            with zipfile.ZipFile(f) as z:
                for item in descriptor['files']: self.assertEqual(hashlib.sha256(z.read(item['path'])).hexdigest(),item['sha256'])
                summary=json.loads(z.read(SUMMARY)); rows=[json.loads(line) for line in z.read(ROWS).splitlines()]
                self.assertEqual(summary['status'],'PARTIAL'); self.assertEqual(summary['issues'],{'TEST_PARTIAL':1})
                self.assertEqual(summary['rows'],2); self.assertEqual(summary['classification']['rows'],2)
                self.assertEqual(summary['classification']['by_category']['SOURCE_CODE']['bytes'],5)
                self.assertEqual({r['classification']['category'] for r in rows},{'SOURCE_CODE','SEMANTIC_DATA'})
                self.assertEqual(rows[0]['sha256'],'a'*64); self.assertEqual(rows[1]['sha256'],'b'*64)
                self.assertEqual(z.getinfo(ROWS).compress_type,zipfile.ZIP_DEFLATED)

if __name__=='__main__':unittest.main()
