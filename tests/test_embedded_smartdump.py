import hashlib,json,os,shutil,tempfile,time,unittest,zipfile,io
from pathlib import Path
from unittest.mock import patch
from koa_docserver.core import Sources
from koa_docserver.c0_scope import C0
from koa_docserver.wiki_library import LocalWikiLibrary
from koa_docserver.smartdump_delivery import SmartDumpDelivery,CONFIRM

class EmbeddedTests(unittest.TestCase):
    def test_default_profile_independent_of_external_path(self):
        with tempfile.TemporaryDirectory() as t, patch.dict(os.environ,{'KOA_SMARTDUMP_ROOT':str(Path(t)/'absent')}):
            root=Path(t)/'source'; root.mkdir(); out=Path(t)/'out'
            s=Sources(root); m=SmartDumpDelivery(s,LocalWikiLibrary(s,out),out,{})
            self.assertEqual(m.app_root,Path(__file__).resolve().parent.parent/'MULTiSmartDump')
            self.assertIn('Profil_Reprise_kOA',[x['id'] for x in m.profiles()['profiles']])
    def test_real_embedded_engine(self):
        with tempfile.TemporaryDirectory() as t:
            b=Path(t); root=b/'source'; root.mkdir(); repo=root/'code';repo.mkdir();out=b/'out'; data=b/'data'; data.mkdir()
            (repo/'keep.py').write_text('print(42)'); (repo/'hidden.py').write_text('hidden'); (repo/'.smartignore').write_text('hidden.py\n'); (data/'test.sqlite3').write_bytes(b'database')
            engine=b/'MULTiSmartDump'; shutil.copytree(Path(__file__).resolve().parent.parent/'MULTiSmartDump',engine,ignore=shutil.ignore_patterns('__pycache__'))
            shutil.copytree(Path(__file__).resolve().parent.parent/'koa_docserver',b/'koa_docserver',ignore=shutil.ignore_patterns('__pycache__'))
            (b/'data').mkdir(exist_ok=True);shutil.copy2(Path(__file__).resolve().parent.parent/'data/documentary-sources.v1.json',b/'data/documentary-sources.v1.json')
            c0=root/C0;c0.mkdir(parents=True);(c0/'repositories.json').write_text(json.dumps([{'github_repo':'owner/code','local_root':r'C:\mycode\code'}]))
            (root/'_references'/'gf-wordnet').mkdir(parents=True);(root/'_references'/'gf-wordnet'/'secret.py').write_text('external')
            (repo/'third-party'/'.git').mkdir(parents=True);(repo/'third-party'/'external.py').write_text('external')
            p=engine/'Profil_Reprise_kOA/profil.json'; c=json.loads(p.read_text()); c.update(inventory=[{'id':'data','paths':[str(data)]}],report_dirs=[]); p.write_text(json.dumps(c))
            s=Sources(root); exports={}; m=SmartDumpDelivery(s,LocalWikiLibrary(s,out),out,exports,engine)
            plan=m.preview({'profile':'Profil_Reprise_kOA'}); j=m.start(dict(profile=plan['profile'],fingerprints=plan['fingerprints'],plan_sha256=plan['plan_sha256'],confirm=CONFIRM,documents='none')); deadline=time.monotonic()+20
            while j['status']=='RUNNING' and time.monotonic()<deadline: time.sleep(.05); j=m.public(j['id'])
            self.assertEqual(j['status'],'COMPLETE',j)
            with zipfile.ZipFile(exports[j['id']]) as z:
                self.assertIsNone(z.testzip()); self.assertIn('test.sqlite3',z.read('smartdump/data_Index_Code_snapshot.txt').decode()); self.assertNotIn('smartdump/data_Code_snapshot.zip',z.namelist())
                with zipfile.ZipFile(io.BytesIO(z.read('smartdump/code_Code_snapshot.zip'))) as nested:
                    self.assertIn('keep.py',nested.namelist()); self.assertNotIn('hidden.py',nested.namelist());self.assertNotIn('third-party/external.py',nested.namelist())
                self.assertNotIn('smartdump/gf-wordnet_Code_snapshot.zip',z.namelist())
                for row in json.loads(z.read('DELIVERY_MANIFEST.json'))['files']: self.assertEqual(row['sha256'],hashlib.sha256(z.read(row['path'])).hexdigest())
