import json,tempfile,unittest,zipfile,hashlib
from pathlib import Path
from koa_docserver.core import Sources
from koa_docserver.c0_scope import C0
from klinik_snapshot import ensure_group,current_group,check_plan,inventory,snapshot

class KlinikSnapshotTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.base=Path(t.name);self.root=self.base/'mycode';self.root.mkdir()
        self.data=self.base/'data';self.out=self.root/'Klinik';self.out.mkdir()
        app=self.out/'Klinik';app.mkdir();(app/'README.md').write_text('# Klinik')
        (app/'main.py').write_text('print(42)')
        (app/'bad.sqlite3').write_bytes(b'PRIVATE DATABASE PAYLOAD')
        other=self.root/'Other';other.mkdir();(other/'unrelated.py').write_text('no capture')
        c0=self.root/C0;c0.mkdir(parents=True)
        (c0/'repositories.json').write_text(json.dumps([{'github_repo':'Rejean-McCormick/Klinik','local_root':r'C:\mycode\Klinik\Klinik'},{'github_repo':'Rejean-McCormick/Other','local_root':r'C:\mycode\Other'}]))
        r=self.out/'ReferenceData';r.mkdir();(r/'db.sqlite3').write_bytes(b'PRIVATE DATA CONTENT');(r/'receipt.json').write_text('{}')
        self.scope={'group':{'label':'Klinik','id':'koa:explorer:custom:'+'2'*32,'repositories':['Rejean-McCormick/Klinik']},'data_inventory':[{'id':'ReferenceData','local_root':r'C:\mycode\Klinik\ReferenceData','required':True}],'reference_receipts':['receipt.json']}
        self.sources=Sources(self.root,self.data)
    def test_group_preserves_others_and_inventory(self):
        before=self.sources.explorer_groups.public()['groups']
        ids=ensure_group(self.sources,self.scope)
        self.assertEqual(current_group(self.sources,self.scope),ids)
        self.assertEqual(self.sources.explorer_groups.public()['groups'][:-1],before)
        ensure_group(self.sources,self.scope)
        self.assertEqual(len(self.sources.explorer_groups.public()['groups']),len(before)+1)
        self.assertEqual(len(check_plan(self.root,self.scope)['code']),1)
        res=inventory(self.root,self.scope,self.base/'inventory')
        self.assertEqual(res['status'],'COMPLETE')
        self.assertTrue(any('db.sqlite3' in p.read_text() for p in (self.base/'inventory').glob('*.txt')))
        self.assertFalse(list((self.base/'inventory').rglob('*.sqlite3')))
    def test_old_group_reconciled_without_reset(self):
        store=self.sources.explorer_groups
        rid=next(rid for rid,row in self.sources.catalog.repo_by_id.items()
                 if row['full_name']=='Rejean-McCormick/Klinik')
        group={'id':'koa:docscope:obsolete-test-category','label':'Existing user group',
               'repository_ids':[rid,'koa:obsolete:removed']}
        raw=json.dumps({'format':'koa.doc-server.explorer-groups.v1','groups':[group]}).encode()
        self.data.mkdir(exist_ok=True);store.path.write_bytes(raw)
        self.assertTrue(store.public()['warning'])
        ids=ensure_group(self.sources,self.scope)
        view=store.public()
        self.assertIsNone(view['warning'])
        self.assertEqual([g['label'] for g in view['groups']],['Existing user group','Text-based Git','Médical','Applications SmartDump — 2026-12-23','Klinik'])
        self.assertEqual(view['groups'][0]['repository_ids'],[rid])
        self.assertEqual(current_group(self.sources,self.scope),ids)
        backups=list((self.data/'Klinik-group-reconciliation-backups').glob('*.json'))
        self.assertEqual(len(backups),1);self.assertEqual(backups[0].read_bytes(),raw)
    def test_corrupt_group_refused(self):
        store=self.sources.explorer_groups
        self.data.mkdir(exist_ok=True);store.path.write_bytes(b'{invalid')
        with self.assertRaisesRegex(ValueError,'operator review'):
            ensure_group(self.sources,self.scope)
        self.assertEqual(store.path.read_bytes(),b'{invalid')

    def test_native_end_to_end(self):
        ensure_group(self.sources,self.scope)
        code=snapshot(self.root,self.data,self.out,self.sources,self.scope)
        self.assertIn(code,(0,2))
        p=next(self.out.glob('Klinik-Snapshot-*.zip'))
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),p.with_suffix('.zip.sha256').read_text().split()[0])
        with zipfile.ZipFile(p) as z:
            self.assertIsNone(z.testzip())
            self.assertIn('docserver-delivery.zip',z.namelist())
            import io
            with zipfile.ZipFile(io.BytesIO(z.read('docserver-delivery.zip'))) as native:
                candidates=[n for n in native.namelist() if n.startswith('smartdump/') and n.endswith('.zip')]
                self.assertEqual(len(candidates),1)
                with zipfile.ZipFile(io.BytesIO(native.read(candidates[0]))) as codezip:
                    self.assertIn('main.py',codezip.namelist())
                    self.assertNotIn('bad.sqlite3',codezip.namelist())
                    self.assertNotIn('unrelated.py',codezip.namelist())

if __name__=='__main__':unittest.main()
