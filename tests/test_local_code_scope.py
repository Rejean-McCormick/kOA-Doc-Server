"""Local code capture is explicitly declared by C0, never inferred from snapshots."""
import io
import json
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from koa_docserver.c0_scope import C0, official_code_scope, selected_code_scope
from koa_docserver.core import Sources
from koa_docserver.smartdump_delivery import SmartDumpDelivery, CONFIRM
from koa_docserver.wiki_library import LocalWikiLibrary


class LocalCodeScopeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'mycode'
        self.inv = self.root / C0
        self.inv.mkdir(parents=True)
        self.output = self.root.parent / 'out'
        self.project = self.root / 'code/project'
        self.project.mkdir(parents=True)
        self.child = self.project / 'nested'
        self.child.mkdir()
        self.archive = self.root / 'Grammatical-Framework/gf-audit'
        (self.archive / 'run_20261217_120000').mkdir(parents=True)
        self.gf = self.archive.parent / 'Grammatical-Framework-audit'
        self.gf.mkdir()
        (self.gf / 'README.md').write_text('# Audit source')
        (self.archive / 'run_20261217_120000/summary.md').write_text('# Historical report')
        (self.archive / 'run_20261217_120000/raw.txt').write_text('not a permitted report')
        (self.project/'README.md').write_text('# Local code')
        (self.project/'main.py').write_text('print("local")')
        (self.child/'nested.py').write_text('not selected')
        (self.project/'backup_before_20261005').mkdir()
        (self.project/'backup_before_20261005/old.py').write_text('backup')
        (self.project/'secrets.json').write_text('must not enter capture')
        (self.project/'courses.php.bak_core_text_20260622_084804').write_text('backup outside directory')
        self.write('repositories.json',[{'github_repo':'Owner/Base','local_root':'C:/mycode/base'}])
        self.local = {'id':'LocalSnapshot/project','name':'project','github_repo':None,'github_url':None,
                      'scope':'UNKNOWN','local_root':'C:/mycode/code/project','code_capture_authority':True}
        self.nested = {**self.local,'id':'LocalSnapshot/nested','local_root':'C:/mycode/code/project/nested'}
        self.unauthorized = {**self.local,'id':'LocalSnapshot/unapproved','local_root':'C:/mycode/other','code_capture_authority':False}
        self.additional = {'format':'koa.additional-repository-inventory.v1',
            'repositories':[{'github_repo':'Rejean-McCormick/Grammatical-Framework-audit','local_root':'C:/mycode/Grammatical-Framework/Grammatical-Framework-audit'}],
            'local_snapshot_repositories':[self.local,self.nested,self.unauthorized]}
        self.write('additional-repositories.v1.json',self.additional)
        self.write('documentary-sources.v1.json',{
            'format':'koa.ecosystem.documentary-sources.v1','observations':[
            {'catalog_identity':'LocalSnapshot/gf-audit-reports','local_root':'C:/mycode/Grammatical-Framework/gf-audit',
             'status':'local_archive_observed','catalog_visible':True},
            {'catalog_identity':'Rejean-McCormick/Grammatical-Framework-audit',
             'local_root':'C:/mycode/Grammatical-Framework/Grammatical-Framework-audit','status':'active'}]})

    def write(self,name,value):
        (self.inv/name).write_text(json.dumps(value))

    def test_distinct_catalog_and_authority(self):
        s=Sources(self.root)
        entries={e['full_name']:e for e in s.catalog.repo_by_id.values()}
        self.assertEqual(entries['LocalSnapshot/project']['code_scope'],'C0_LOCAL_CODE_DECLARED')
        self.assertIsNone(entries['LocalSnapshot/project']['url'])
        self.assertEqual(entries['LocalSnapshot/project']['display_name'],'project')
        self.assertEqual(s.registry.resolve('LocalSnapshot/project'),self.project)
        self.assertEqual(s.registry.resolve('LocalSnapshot/gf-audit-reports'),self.archive)
        self.assertEqual(s.registry.resolve('Rejean-McCormick/Grammatical-Framework-audit'),self.gf)
        self.assertEqual({r['path'] for r in s.docs(entries['LocalSnapshot/gf-audit-reports']['id'])},
                         {'run_20261217_120000/summary.md'})
        plan=selected_code_scope(official_code_scope(self.root),
              ['LocalSnapshot/project','LocalSnapshot/unapproved','LocalSnapshot/gf-audit-reports'])
        self.assertEqual([r['repository'] for r in plan['code']],['LocalSnapshot/project'])
        self.assertEqual(plan['code'][0]['root_kind'],'LOCAL_CODE')
        self.assertEqual({r['repository'] for r in plan['missing']},
                         {'LocalSnapshot/unapproved','LocalSnapshot/gf-audit-reports'})

    def test_local_git_boundary_changed(self):
        (self.project/'.git').mkdir()
        plan=official_code_scope(self.root)
        self.assertEqual({r['repository'] for r in plan['missing'] if r.get('reason')=='LOCAL_CODE_GIT_SCOPE_CHANGED'},
                         {'LocalSnapshot/project','LocalSnapshot/nested'})

    def test_invalid_authorization_fails_closed(self):
        for bad in [{**self.local,'github_repo':'Owner/fake'},
                    {**self.local,'local_root':'D:/other'},
                    {**self.local,'local_root':'C:/mycode/_references/other'},
                    {**self.local,'code_capture_authority':'true'},
                    {**self.local,'id':'Owner/synthetic'}]:
            with self.subTest(bad=bad):
                self.write('additional-repositories.v1.json',{**self.additional,'local_snapshot_repositories':[bad]})
                with self.assertRaises(ValueError): official_code_scope(self.root)

    def test_duplicate_root_rejected(self):
        self.write('additional-repositories.v1.json',{**self.additional,
            'local_snapshot_repositories':[self.local,{**self.local,'id':'LocalSnapshot/duplicate'}]})
        with self.assertRaises(ValueError): official_code_scope(self.root)

    def test_native_export_local_code_preserves_nested_and_backup_exclusions(self):
        s=Sources(self.root)
        rid=next(k for k,v in s.catalog.repo_by_id.items() if v['full_name']=='LocalSnapshot/project')
        exports={}
        manager=SmartDumpDelivery(s,LocalWikiLibrary(s,self.output),self.output,exports)
        preview=manager.preview({'profile':'Profil_Reprise_kOA','repositories':[rid]})
        job=manager.start({'confirm':CONFIRM,'profile':preview['profile'],'repositories':[rid],
            'fingerprints':preview['fingerprints'],'plan_sha256':preview['plan_sha256'],'mode':'code','documents':'profile',
            'include_wikis':False,'max_mb':256})
        deadline=time.monotonic()+30
        while job['status']=='RUNNING' and time.monotonic()<deadline:
            time.sleep(.05)
            job=manager.public(job['id'])
        self.assertEqual(job['status'],'COMPLETE',job)
        with zipfile.ZipFile(exports[job['id']]) as z:
            manifest=json.loads(z.read('smartdump/REPRISE_MANIFEST.json'))
            self.assertEqual(manifest['plan']['code'][0]['root_kind'],'LOCAL_CODE')
            with zipfile.ZipFile(io.BytesIO(z.read('smartdump/'+manifest['artifacts'][0]['zip']))) as code:
                self.assertIn('main.py',code.namelist())
                self.assertFalse(any('nested.py' in n or 'backup_before' in n or 'secrets.json' in n or '.bak_' in n for n in code.namelist()))
