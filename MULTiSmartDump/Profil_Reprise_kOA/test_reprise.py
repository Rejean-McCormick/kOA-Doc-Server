import contextlib, io, json, sqlite3, tempfile, threading, unittest
from pathlib import Path
from zipfile import ZipFile
import reprise as r
from koa_docserver.c0_scope import C0

class TestProfile(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name)
        self.root=self.base/'source'; self.root.mkdir()
        self.out=self.base/'out'; self.out.mkdir()
        self.c={'max_code_file_bytes':128,'max_metadata_file_bytes':128,'max_metadata_root_bytes':256,'max_report_file_bytes':128}
        self.w=r.ProfileWorker(self.out,threading.Event(),self.c,r.HERE/'profil.smartignore')
        self.w.output_dir=self.out/'run'; self.w.output_dir.mkdir()
    def file(self,name,content=b'x'):
        p=self.root/name; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(content); return p
    def scan(self,mode): return {p.relative_to(self.root).as_posix() for p in self.w.scan(self.root,mode)}
    def test_c0_target_is_scoped_and_local_exclusions_still_apply(self):
        for name in ('docs/target/README.md','docs/target/portfolio.v1.json',
                     'docs/target/chains/a.md','docs/target/ignored.md',
                     'docs/target/foo.py','docs/target/.env','docs/target/build/s.json',
                     'src/target/file.md','docs/target/credentials.json'):
            self.file(name)
        self.file('.smartignore',b'docs/target/ignored.md\n')
        self.assertEqual(self.scan('code'),{'.smartignore'})
        self.w.c0_document_root=self.root
        self.assertEqual(self.scan('code'),{'.smartignore','docs/target/README.md',
                         'docs/target/portfolio.v1.json','docs/target/chains/a.md'})

    def test_existing_index_is_not_the_generated_index(self):
        old=self.file('SMARTDUMP_INDEX.txt',b'old')
        self.file('data/SMARTDUMP_INDEX.txt',b'keep')
        self.file('src/app.py')
        selected=self.w.scan(self.root,'code')
        self.assertNotIn(old,selected)
        self.assertEqual(self.w.exclusions.get('index_interne_reserve'),1)
        art=self.w.capture(self.root,'reserved',selected)
        with ZipFile(self.w.output_dir/art['zip']) as z:
            self.assertEqual(z.namelist().count('SMARTDUMP_INDEX.txt'),1)
            self.assertNotEqual(z.read('SMARTDUMP_INDEX.txt'),b'old')
            self.assertEqual(z.read('data/SMARTDUMP_INDEX.txt'),b'keep')
            self.assertEqual(art['files'],2)
        self.assertEqual(old.read_bytes(),b'old')
        self.assertIn('SMARTDUMP_INDEX.txt',self.scan('inventory'))

    def test_writer_requires_unique_paths_even_for_custom_collections(self):
        p=self.file('a.md')
        with self.assertRaisesRegex(ValueError, 'Duplicate snapshot path'):
            self.w.capture(self.root,'duplicate',[p,p])
        self.assertFalse((self.w.output_dir/'duplicate_Code_snapshot.zip').exists())

    def test_snapshot_filters(self):
        for n in ['src/a.py','docs/guide.md','source.db.gz','x.sqlite3','x.parquet','private.pem','big.txt','source.toml']:
            self.file(n,b'x'*129 if n=='big.txt' else b'x')
        self.assertEqual(self.scan('code'),{'src/a.py','docs/guide.md','source.toml'})
    def test_local_filters(self):
        self.file('.smartignore',b'/private/\n'); self.file('private/a.py'); self.file('nested/.smartignore',b'ignore.txt\n');self.file('nested/ignore.txt');self.file('ignore.txt');self.file('nested/ok.py')
        files=self.scan('code'); self.assertNotIn('private/a.py',files);self.assertNotIn('nested/ignore.txt',files);self.assertIn('ignore.txt',files);self.assertIn('nested/ok.py',files)
    def test_inventory_ignores_no_extensions(self):
        for n in ['db.sqlite3','file.gz','source.zip','some.bin','data/x.parquet','hidden/a.log']:
            self.file(n)
        self.file('.smartignore',b'data/\n') 
        # L'entrée simulée échoue au premier accès au chemin. Aucun dossier de dépôt.
        from unittest.mock import patch
        original = r.os.scandir
        class Metadata:
            name = '.git'
            @property
            def path(self):
                raise AssertionError('Une entrée exclue a été ouverte')
        @contextlib.contextmanager
        def listing(directory):
            with original(directory) as it:
                yield [*it, Metadata()] if Path(directory)==self.root else list(it)
        with patch.object(r.os, 'scandir', listing):
            selection = self.scan('inventory')
        self.assertEqual(selection,{'db.sqlite3','file.gz','source.zip','some.bin','data/x.parquet','hidden/a.log','.smartignore'})
    def test_native_writers(self):
        self.file('src/a.py');self.file('x.db')
        a=self.w.capture(self.root,'code',self.w.scan(self.root,'code'))
        with ZipFile(self.w.output_dir/a['zip']) as z:
            self.assertIsNone(z.testzip());self.assertEqual(set(z.namelist()),{'src/a.py','SMARTDUMP_INDEX.txt'})
        b=self.w.capture(self.root,'invent',self.w.scan(self.root,'inventory'),True)
        self.assertIsNone(b['zip']);self.assertIn('x.db\t1 bytes',(self.w.output_dir/b['index']).read_text())
    def test_metadata_limits(self):
        self.file('manifest.json',b'x'*129); self.file('catalog.json');self.file('secret-manifest.json');self.file('file.db');self.file('collection.json')
        selected,skipped=r.metadata_files(self.w.scan(self.root,'inventory'),self.c)
        self.assertEqual({p.name for p in selected},{'catalog.json','collection.json'});self.assertEqual(skipped,1)
    def test_report_allowlist(self):
        for n in ['DIK_CYGNET_AUDIT.json','DIK_V600_ALPHA7_X_RAPPORT.zip','INVENTAIRE_REPOS.json','private.zip','DIK_V600_ALPHA5_RAPPORT.zip']:
            self.file(n)
        self.assertEqual({p.name for p in r.report_files(self.root,self.c)},{'DIK_CYGNET_AUDIT.json','DIK_V600_ALPHA7_X_RAPPORT.zip','INVENTAIRE_REPOS.json'})
    def test_resolve(self):
        child=self.root/'x';child.mkdir()
        found,missing=r.resolve_roots([{'id':'a','paths':[str(self.base/'missing'),str(self.root)]},{'id':'b','paths':[str(child)]},{'id':'c','paths':[str(self.base/'notthere')]}])
        self.assertEqual(found,[('a',self.root)]);self.assertEqual(len(missing),1)
    def test_alpha7_status(self):
        db=self.root/'job'/'language-catalog.sqlite3';db.parent.mkdir()
        with contextlib.closing(sqlite3.connect(db)) as con, con:
            con.executescript('CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT);CREATE TABLE streams(k TEXT);')
            con.execute('INSERT INTO meta VALUES (?,?)',('progress',json.dumps({'entities':20000})));con.execute('INSERT INTO streams VALUES (?)',('fr',))
        x=r.alpha7_status(self.root);self.assertEqual(x['meta']['progress']['entities'],20000);self.assertEqual(x['streams'],1)
    def test_code_only_plan_excludes_unrequested_data(self):
        self.file('file.py')
        c0=self.base/C0;c0.mkdir(parents=True)
        (c0/'repositories.json').write_text(json.dumps([{'github_repo':'owner/code','local_root':'C:/mycode/source'}]))
        cfg=self.base/'profile.json'
        cfg.write_text(json.dumps(dict(self.c,version=1,output=str(self.out),code_source='C0-live',
                                       inventory=[{'id':'missing-data','paths':[str(self.base/'absent')]}],report_dirs=[])))
        output=io.StringIO()
        with contextlib.redirect_stdout(output):
            rc=r.main(['--profil',str(cfg),'--portfolio-root',str(self.base),'--mode','code','--plan'])
        plan=json.loads(output.getvalue())
        self.assertEqual(rc,0)
        self.assertEqual(len(plan['code']),1)
        self.assertEqual(plan['inventory'],[])
        self.assertEqual(plan['missing'],[])
    def test_scope_distinguishes_absence_selection_and_capture(self):
        a = dict(register='repositories.json',repository='owner/a',root='a')
        b = dict(a,repository='owner/b',root='b')
        c = dict(register='repositories.json',repository='owner/c')
        scope = dict(code=[a,b],missing=[c])
        summary = dict(mode='code',artifacts=[dict(root='a',zip='a.zip',files=1)])
        plan = dict(code=[a],selected_repositories=['owner/a','owner/c'])
        self.assertEqual([x['state'] for x in r.code_coverage(scope,plan,summary)],
                         ['CAPTURED','NOT_SELECTED','NO_ACCESSIBLE_ROOT'])
        summary['artifacts'][0]['scan_errors'] = ['missing']
        self.assertEqual(r.code_coverage(scope,plan,summary)[0]['state'],'INCOMPLETE')

    def test_v9_receipts_are_narrow_and_opt_in(self):
        key='rejean-mccormick/arketype'
        names=r.REPLAY[key]
        for name in (*names,'modeles/dossier-suivi/build/v9/other.json',
                     'modeles/dossier-suivi/build/v9/.env','other/build/v9/build-receipt.json'):
            self.file(name, b'{}')
        self.assertFalse(self.scan('code'))
        self.w.approved_receipts[self.root]=names
        self.assertEqual(self.scan('code'),set(names))
        self.file('.smartignore', (names[0]+'\n').encode())
        self.assertNotIn(names[0],self.scan('code'))

    def test_member_proof_uses_the_finished_archive(self):
        key='rejean-mccormick/koa-digital-ecosystem'
        path=self.base/'fixture.zip'
        with ZipFile(path,'w') as z:
            z.writestr(r.EMBEDDED_INDEX_FILENAME,'ok')
            z.writestr(r.REPLAY[key][0],'doc')
            z.writestr(r.REPLAY[key][1],b'')
        row=dict(repository=key)
        receipt=r.replay_coverage(row,dict(zip=path.name,files=2),self.base)
        self.assertEqual(receipt['missing'],list(r.REPLAY[key][1:]))
        with self.assertRaises(ValueError):
            r.replay_coverage(row,dict(zip=path.name,files=1),self.base)

    def test_end_to_end(self):
        self.file('file.py');self.file('x.db');self.file('manifest.json',b'{}')
        data=self.base/'data';data.mkdir();(data/'source.db').write_bytes(b'db');(data/'manifest.json').write_text('{}')
        c0=self.base/C0;c0.mkdir(parents=True);(c0/'repositories.json').write_text(json.dumps([{'github_repo':'owner/code','local_root':r'C:\mycode\source'}]))
        c=dict(self.c,version=1,output=str(self.out),code_source='C0-live',inventory=[{'id':'data','paths':[str(data)]}],report_dirs=[])
        cfg=self.base/'profile.json';cfg.write_text(json.dumps(c))
        output=io.StringIO()
        with contextlib.redirect_stdout(output): rc=r.main(['--profil',str(cfg),'--portfolio-root',str(self.base),'--zip-global'])
        events=[json.loads(line.split(' ',1)[1]) for line in output.getvalue().splitlines() if line.startswith('SMARTDUMP_PROGRESS ')]
        self.assertEqual([e['done'] for e in events if e['step']=='Processed'],[1,2])
        self.assertTrue(all(e['total']==2 for e in events))
        self.assertTrue(any(e.get('files_done')==e.get('files_total') and e.get('files_total',0)>0 for e in events if e.get('files_total') is not None))
        self.assertEqual(rc,0); bundle=next(self.out.glob('*.zip'))
        with ZipFile(bundle) as z:
            self.assertIsNone(z.testzip());self.assertIn('REPRISE_MANIFEST.json',z.namelist());self.assertIn('data_Index_Code_snapshot.txt',z.namelist());self.assertNotIn('data_Code_snapshot.zip',z.namelist());self.assertIn('data_METADONNEES_Code_snapshot.zip',z.namelist())
            self.assertIn('source.db',z.read('data_Index_Code_snapshot.txt').decode())

if __name__=='__main__':unittest.main()
