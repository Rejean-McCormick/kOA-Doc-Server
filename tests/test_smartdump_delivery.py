import hashlib,json,tempfile,time,unittest,zipfile
from pathlib import Path
from koa_docserver.core import Sources
from koa_docserver.c0_scope import C0, official_code_scope
from koa_docserver.wiki_library import LocalWikiLibrary
from koa_docserver.smartdump_delivery import SmartDumpDelivery,CONFIRM

RUNNER='''import argparse,json, pathlib,zipfile,sys
p=argparse.ArgumentParser();p.add_argument('--profil');p.add_argument('--portfolio-root');p.add_argument('--plan',action='store_true');p.add_argument('--mode');p.add_argument('--sortie');a=p.parse_args();plan=json.loads(pathlib.Path(a.profil).read_text())
if a.plan: print(json.dumps(plan));sys.exit(0)
folder=pathlib.Path(a.sortie)/'SmartDump_test';folder.mkdir()
with zipfile.ZipFile(folder/'code.zip','w') as z:z.writestr('app.py','print(1)')
(folder/'code.txt').write_text('index')
(folder/'REPRISE_MANIFEST.json').write_text(json.dumps({'plan':plan,'artifacts':[{'zip':'code.zip','index':'code.txt'}],'errors':[]}))
sys.exit(2 if plan['missing'] else 0)
'''
class DeliveryTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.base=Path(t.name)
        root=self.base/'mycode';root.mkdir();self.sources=Sources(root);self.out=self.base/'exports';self.exports={}
        self.repo=self.sources.registry.candidates('Rejean-McCormick/Akor')[0];self.repo.mkdir(parents=True);(self.repo/'README.md').write_text('# test')
        self.app=self.base/'MULTiSmartDump';(self.app/'worker').mkdir(parents=True);(self.app/'worker/snapshot_worker.py').touch();self.p=self.app/'Profil_test';self.p.mkdir()
        (self.p/'reprise.py').write_text(RUNNER);(self.p/'profil.smartignore').write_text('*.db\n');c0=root/C0;c0.mkdir(parents=True);(c0/'repositories.json').write_text(json.dumps([{'github_repo':'Rejean-McCormick/Akor','local_root':r'C:\mycode\Ekole\Akor\Akor'}]));self.plan={**official_code_scope(root),'inventory':[]};self.write_plan()
        self.manager=SmartDumpDelivery(self.sources,LocalWikiLibrary(self.sources,self.out),self.out,self.exports,self.app)
    def write_plan(self): (self.p/'profil.json').write_text(json.dumps(self.plan))
    def body(self,**kw):
        p=self.manager.preview({'profile':'Profil_test'});return {'profile':p['profile'],'fingerprints':p['fingerprints'],'plan_sha256':p['plan_sha256'],'confirm':CONFIRM,'documents':'profile'}|kw
    def run_job(self,body):
        j=self.manager.start(body);deadline=time.monotonic()+20
        while j['status']=='RUNNING' and time.monotonic()<deadline:time.sleep(.05);j=self.manager.public(j['id'])
        return j
    def test_combined(self):
        j=self.run_job(self.body());self.assertEqual(j['status'],'COMPLETE',j);p=self.exports[j['id']]
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),j['result']['sha256'])
        with zipfile.ZipFile(p) as z:
            m=json.loads(z.read('DELIVERY_MANIFEST.json'));self.assertEqual(m['document_summary']['status'],'COMPLETE');self.assertIn('smartdump/code.zip',z.namelist())
            for f in m['files']:self.assertEqual(hashlib.sha256(z.read(f['path'])).hexdigest(),f['sha256'])
            nav=m['navigation_index'];self.assertEqual(nav['status'],'COMPLETE')
            for f in nav['files']:self.assertEqual(hashlib.sha256(z.read(f['path'])).hexdigest(),f['sha256'])
            rows=[json.loads(line) for line in z.read('navigation/FILES.jsonl').splitlines()]
            self.assertTrue(any(r['container']=='smartdump/code.zip' and r['path']=='app.py' for r in rows))
    def test_document_options_and_history(self):
        history=self.repo/'docs'/'publications'/'releases'/'20261208';history.mkdir(parents=True)
        (history/'guide.md').write_text('historical document')
        for include in (False,True):
            j=self.run_job(self.body(include_history=include,include_wikis=True))
            self.assertEqual(j['status'],'COMPLETE',j)
            with zipfile.ZipFile(self.exports[j['id']]) as z:
                m=json.loads(z.read('DELIVERY_MANIFEST.json'))
                self.assertEqual(m['document_options']['include_history'],include)
                self.assertTrue(m['document_options']['include_wikis'])
                self.assertEqual(len(m['document_coverage']['matched_catalog_ids']),1)
                self.assertEqual(m['document_coverage']['unmatched_code_roots'],[])
                import io
                name=next(n for n in z.namelist() if n.startswith('documentation/'))
                with zipfile.ZipFile(io.BytesIO(z.read(name))) as doc:
                    rows=json.loads(doc.read('MANIFEST.json'))['files']
                    self.assertEqual(any(r['source_relpath'].endswith('20261208/guide.md') for r in rows),include)
        with self.assertRaises(ValueError): self.manager.start(self.body(include_history='false'))
    def test_all_documentary_scope_does_not_expand_code(self):
        before = self.manager.preview({'profile':'Profil_test','documents':'profile'})
        after = self.manager.preview({'profile':'Profil_test','documents':'all'})
        self.assertEqual(before['plan'], after['plan'])
        self.assertGreater(len(after['document_repositories']),len(before['document_repositories']))
        self.assertEqual(len(after['document_repositories']), len(self.sources.catalog.repo_by_id))
        j=self.run_job(self.body(documents='all'))
        # Missing documentary fixture roots are reported, never treated as code.
        self.assertEqual(j['status'],'PARTIAL',j)
        with zipfile.ZipFile(self.exports[j['id']]) as z:
            m=json.loads(z.read('DELIVERY_MANIFEST.json'))
            self.assertEqual(m['document_scope'],'all')
            self.assertEqual(len(m['document_coverage']['matched_catalog_ids']),len(after['document_repositories']))
            self.assertEqual(m['document_coverage']['unmatched_code_roots'],[])
    def test_partial(self):
        self.plan['missing']=[{'id':'missing','paths':['missing']}];self.write_plan();j=self.run_job(self.body(documents='none'));self.assertEqual(j['status'],'PARTIAL',j)
    def test_reject_changed_config_and_untrusted_profile(self):
        b=self.body();(self.p/'profil.smartignore').write_text('different')
        with self.assertRaises(ValueError):self.manager.start(b)
        with self.assertRaises(ValueError):self.manager.preview({'profile':'../evil'})
    def test_live_progress_and_verified_completion(self):
        event={'root':'code','step':'Writing snapshot','done':0,'total':2,'files_done':3,'files_total':9}
        text=RUNNER.replace('folder=pathlib', 'import time\nprint('+repr('SMARTDUMP_PROGRESS '+json.dumps(event))+',flush=True)\ntime.sleep(1.5)\nfolder=pathlib')
        (self.p/'reprise.py').write_text(text)
        j=self.manager.start(self.body(documents='none')); deadline=time.monotonic()+20; observed=False
        while j['status']=='RUNNING' and time.monotonic()<deadline:
            if j['progress'].get('files_done')==3:
                self.assertEqual(j['progress']['files_total'],9); self.assertEqual(j['progress']['total'],2); observed=True
            time.sleep(.05); j=self.manager.public(j['id'])
        self.assertTrue(observed,j); self.assertEqual(j['status'],'COMPLETE',j)
        self.assertEqual(j['progress'],{'stage':'Finished','done':1,'total':1})
    def test_missing_confirm(self):
        with self.assertRaises(ValueError):self.manager.start(self.body(confirm='no'))
    def test_plan_changes(self):
        b=self.body(plan_sha256='bad');j=self.run_job(b);self.assertEqual(j['status'],'FAILED');self.assertFalse(self.exports)
    def test_failed_runner(self):
        (self.p/'reprise.py').write_text(RUNNER.replace("folder=pathlib", "sys.exit(1)\nfolder=pathlib"));j=self.run_job(self.body());self.assertEqual(j['status'],'FAILED');self.assertFalse(self.exports)
if __name__=='__main__':unittest.main()
