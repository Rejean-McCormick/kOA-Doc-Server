"""Live C0 profile-only projections, without a second root catalogue."""
import hashlib
import json
import shutil
import tempfile
import time
import unittest
from pathlib import Path, PureWindowsPath
from subprocess import CompletedProcess
from unittest.mock import patch
from koa_docserver.ai_docs import AIDocsLibrary, CORPUS, c0_profile_key
from koa_docserver.batch_survey import BatchSurveyRunner, KEY_PATTERN
from koa_docserver.c0_scope import C0

REPO='Rejean-McCormick/KeyFlow-Diag'
ROOT=r'C:\mycode\KeyFlow\KeyFlow-Diag'
OTHER='OtherOwner/KeyFlow-Diag'


class C0ProfileTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.workspace=self.base/'mycode'
        self.workspace.mkdir()
        self.current=self.base/'profiles'
        self.corpus=self.base/'corpus'
        self.corpus.mkdir()
        for name in ('repos.json','signatures.json','repository-identities.v1.json'):
            shutil.copyfile(CORPUS/name,self.corpus/name)
        self.write(self.corpus/'manifest.json',{
            'format':'koa.docs-ai.cumulative-overlay.v1',
            'overlay_version':'test','files':[]})

    def write(self,p,value):
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(json.dumps(value),encoding='utf8')

    def registry(self,*rows):
        self.write(self.workspace/C0/'repositories.json',
                   [{'github_repo':name,'local_root':path} for name,path in rows])

    def path(self,raw):
        p=self.workspace.joinpath(*PureWindowsPath(raw).relative_to(
            PureWindowsPath('C:/mycode')).parts)
        p.mkdir(parents=True,exist_ok=True)
        return p

    def lib(self):
        return AIDocsLibrary(self.workspace,self.corpus,self.current)

    def runner(self,lib):
        return BatchSurveyRunner(type('SourcesStub',(),{'root':self.workspace})(),lib)

    def test_profile_only_entry_is_not_bundled_documentation(self):
        actual=self.path(ROOT)
        self.registry((REPO,ROOT))
        before={p.name:p.read_bytes() for p in self.corpus.iterdir()}
        lib=self.lib()
        key=c0_profile_key(REPO)
        self.assertEqual(len(lib.rows),86)
        self.assertEqual(lib.profile_only_keys,{key})
        self.assertEqual(lib.identities[key],REPO)
        self.assertEqual(lib.labels[key],REPO)
        self.assertIsNone(lib.rows[key]['path'])
        self.assertEqual(lib.survey_root(key),actual)
        self.assertEqual(lib.documents(key)['documents'],[])
        self.assertTrue(lib.documents(key)['profile_only'])
        with self.assertRaises(FileNotFoundError):
            lib.content(key,'docs/ai/INDEX.md')
        self.assertEqual(lib.summary()['profile_only_components'],1)
        self.assertEqual(lib.summary()['documents'],0)
        self.assertEqual({p.name:p.read_bytes() for p in self.corpus.iterdir()},before)
        self.assertFalse(self.current.exists())

    def test_existing_identity_uses_historical_key_without_duplication(self):
        self.registry(('Rejean-McCormick/KeyFlow',r'C:\mycode\KeyFlow\KeyFlow'),
                      (REPO,ROOT))
        lib=self.lib()
        self.assertEqual(lib.identities['KeyFlow(formulaires)'],'Rejean-McCormick/KeyFlow')
        self.assertEqual(lib.profile_only_keys,{c0_profile_key(REPO)})
        self.assertNotIn(c0_profile_key('Rejean-McCormick/KeyFlow'),lib.rows)

    def test_stable_key_handles_case_and_root_changes_and_distinct_owners(self):
        first=c0_profile_key(REPO)
        self.assertEqual(first,c0_profile_key(REPO.upper()))
        self.assertNotEqual(first,c0_profile_key(OTHER))
        self.assertTrue(KEY_PATTERN.fullmatch(first))
        self.assertTrue(KEY_PATTERN.fullmatch(c0_profile_key('Owner/'+'a'*200)))
        self.registry((REPO,ROOT))
        self.assertIn(first,self.lib().rows)
        new=r'C:\mycode\Moved\KeyFlow-Diag'
        actual=self.path(new)
        self.registry((REPO.upper(),new))
        self.assertEqual(self.lib().survey_root(first),actual)

    def test_absent_and_unknown_roots_are_visible_but_never_scanned(self):
        self.registry((REPO,ROOT))
        self.write(self.workspace/C0/'additional-repositories.v1.json',{
            'format':'koa.additional-repository-inventory.v1',
            'repositories':[{'github_repo':OTHER,'local_root':'Unknown'}]})
        lib=self.lib()
        for identity in (REPO,OTHER):
            key=c0_profile_key(identity)
            self.assertIn(key,lib.rows)
            self.assertIsNone(lib.survey_root(key))
            with self.assertRaises(ValueError):
                self.runner(lib).start([key],'all')

    def test_offline_and_invalid_c0_never_project_new_entries(self):
        self.assertEqual(self.lib().profile_only_keys,set())
        self.registry((REPO,ROOT),(REPO,r'C:\mycode\Other'))
        lib=self.lib()
        self.assertEqual(lib.c0_mode,'invalid')
        self.assertEqual(lib.profile_only_keys,set())

    def test_derived_key_collision_fails_closed(self):
        self.registry((REPO,ROOT))
        with patch('koa_docserver.ai_docs.c0_profile_key',return_value='kompiler'):
            with self.assertRaisesRegex(ValueError,'Conflicting C0 profile key'):
                self.lib()

    def test_local_code_projection_retains_git_scope_guard(self):
        self.registry((REPO,ROOT))
        identity='LocalSnapshot/Tool'
        raw=r'C:\mycode\Tool'
        actual=self.path(raw)
        self.write(self.workspace/C0/'additional-repositories.v1.json',{
            'format':'koa.additional-repository-inventory.v1','repositories':[],
            'local_snapshot_repositories':[{'id':identity,'github_repo':None,
                'github_url':None,'scope':'UNKNOWN','local_root':raw,
                'code_capture_authority':True}]})
        lib=self.lib()
        key=c0_profile_key(identity)
        self.assertEqual(lib.survey_root(key),actual)
        (actual/'.git').mkdir()
        self.assertIsNone(lib.survey_root(key))

    def test_batch_generates_identity_bound_current_profile(self):
        self.path(ROOT)
        self.registry((REPO,ROOT))
        lib=self.lib()
        key=c0_profile_key(REPO)
        runner=self.runner(lib)
        engine=self.workspace/'engine'
        (engine/'reposurveyor').mkdir(parents=True)
        (engine/'reposurveyor'/'survey.py').write_text('# native engine',encoding='utf8')
        def simulate(cmd,**kwargs):
            out=Path(cmd[cmd.index('--out')+1])
            (out/'ENGINEERING_PROFILE.md').write_text('# profile',encoding='utf8')
            (out/'AI_NAVIGATION_BRIEF.md').write_text('# brief',encoding='utf8')
            (out/'survey.json').write_text('{}',encoding='utf8')
            return CompletedProcess(cmd,0,stdout='',stderr='')
        with patch('koa_docserver.batch_survey.surveyor_status',
                   return_value={'available':True,'path':str(engine)}), \
             patch('koa_docserver.batch_survey.subprocess.run',side_effect=simulate):
            row=next(x for x in runner.catalog()['projects'] if x['key']==key)
            self.assertEqual(row['label'],REPO)
            self.assertEqual(row['repository_identity'],REPO)
            self.assertTrue(row['available'])
            self.assertFalse(row['has_current'])
            runner.start([key],'all')
            for _ in range(200):
                job=runner.public()
                if job['status']!='RUNNING':
                    break
                time.sleep(.02)
            self.assertEqual(job['status'],'COMPLETED')
            self.assertEqual(job['items'][0]['label'],REPO)
            self.assertTrue(lib.profile_status(key)['available'])
            self.assertEqual(lib.profile_content(key,'profile')['text'],'# profile')
            marker=self.current/key/'CURRENT_PROFILE.json'
            meta=json.loads(marker.read_text(encoding='utf8'))
            self.assertEqual(meta['repository_identity'],REPO)
            meta['repository_identity']=OTHER
            self.write(marker,meta)
            self.assertFalse(lib.profile_status(key)['available'])

    def test_encyk_v10_signature_replaces_obsolete_files(self):
        raw=r'C:\mycode\EncyKlopedia\EncyKlopedia'
        root=self.path(raw)
        self.registry(('Rejean-McCormick/EncyKlopedia',raw))
        (root/'README.md').write_text('old',encoding='utf8')
        (root/'Audit_Qualite_Lexicale_UI.pyw').write_text('old',encoding='utf8')
        lib=self.lib()
        self.assertIsNone(lib.survey_root('EncyKlopedia'))
        for marker in ('LISEZ_MOI_V10.md','ENCYK_V10.py','encyk_v10/__init__.py'):
            path=root/marker
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text('marker',encoding='utf8')
        self.assertEqual(lib.survey_root('EncyKlopedia'),root)
        self.assertNotIn(c0_profile_key('Rejean-McCormick/EncyKlopedia'),lib.rows)

    def test_deregister_does_not_delete_existing_profile_folder(self):
        self.path(ROOT)
        self.registry((REPO,ROOT))
        key=c0_profile_key(REPO)
        self.assertIn(key,self.lib().rows)
        folder=self.current/key
        folder.mkdir(parents=True)
        evidence=folder/'keep'
        evidence.write_text('preserve',encoding='utf8')
        self.registry((OTHER,r'C:\mycode\Other'))
        lib=self.lib()
        self.assertNotIn(key,lib.rows)
        self.assertTrue(evidence.is_file())


if __name__=='__main__':
    unittest.main()
