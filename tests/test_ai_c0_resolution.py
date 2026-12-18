"""AI corpus identity bindings and live C0 path authority."""
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from koa_docserver.ai_docs import AIDocsLibrary, CORPUS
from koa_docserver.batch_survey import BatchSurveyRunner
from koa_docserver.c0_scope import C0

KEY = 'KeyFlow(formulaires)'
IDENTITY = 'Rejean-McCormick/KeyFlow'
OLD = r'C:\mycode\UCKK\KeyFlow(formulaires)'
NEW = r'C:\mycode\KeyFlow\KeyFlow'


class AIC0ResolutionTests(unittest.TestCase):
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
        # Test actual shipped catalog and signatures independently of payload.
        self.write(self.corpus/'manifest.json', {
            'format':'koa.docs-ai.cumulative-overlay.v1',
            'overlay_version':'test','files':[]})
        # A stale historic path must never win, even if present with all markers.
        rows=json.loads((self.corpus/'repos.json').read_text(encoding='utf8'))
        next(r for r in rows['sources'] if r['key']==KEY)['path']=OLD
        self.write(self.corpus/'repos.json',rows)

    def write(self,p,value):
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(json.dumps(value),encoding='utf8')

    def lib(self):
        return AIDocsLibrary(self.workspace,self.corpus,self.current)

    def path(self,parts):
        from pathlib import PureWindowsPath
        return self.workspace.joinpath(*PureWindowsPath(parts).relative_to(
            PureWindowsPath('C:/mycode')).parts)

    def markers(self,key,path):
        markers=json.loads((self.corpus/'signatures.json').read_text(encoding='utf8'))['sources'].get(key,[])
        path=self.path(path)
        path.mkdir(parents=True,exist_ok=True)
        for marker in markers:
            p=path/marker
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text('marker',encoding='utf8')
        return path

    def registry(self,*rows):
        self.write(self.workspace/C0/'repositories.json',
                   [{'github_repo':name,'local_root':path} for name,path in rows])

    def runner(self,lib):
        return BatchSurveyRunner(type('SourcesStub',(),{'root':self.workspace})(),lib)

    def test_keyflow_uses_live_c0_not_historical_path(self):
        old=self.markers(KEY,OLD)
        new=self.markers(KEY,NEW)
        self.registry((IDENTITY,NEW))
        lib=self.lib()
        self.assertEqual(lib.root(KEY),new)
        self.assertEqual(self.runner(lib)._project(KEY),new.resolve())
        row=next(r for r in lib.summary()['rows'] if r['key']==KEY)
        self.assertEqual(row['declared_path'],NEW)
        self.assertEqual(row['historical_path'],OLD)
        self.assertEqual(row['repository_identity'],IDENTITY)
        self.assertEqual(row['root_source'],'C0')
        self.assertTrue(old.is_dir())

    def test_relocated_identity_does_not_need_corpus_edit(self):
        moved=r'C:\mycode\Moved\KeyFlow'
        target=self.markers(KEY,moved)
        self.registry((IDENTITY,NEW))
        self.assertIsNone(self.lib().survey_root(KEY))
        before=(self.corpus/'repos.json').read_bytes()
        self.registry((IDENTITY,moved))
        self.assertEqual(self.lib().survey_root(KEY),target)
        self.assertEqual((self.corpus/'repos.json').read_bytes(),before)

    def test_missing_canonical_root_never_falls_back(self):
        self.markers(KEY,OLD)
        self.registry((IDENTITY,NEW))
        self.assertIsNone(self.lib().root(KEY))
        self.assertIsNone(self.lib().survey_root(KEY))

    def test_wrong_identity_with_same_name_is_not_guessed(self):
        self.markers(KEY,NEW)
        self.registry(('OtherOwner/KeyFlow',NEW))
        self.assertIsNone(self.lib().survey_root(KEY))

    def test_offline_preview_but_no_batch_authority(self):
        old=self.markers(KEY,OLD)
        lib=self.lib()
        self.assertEqual(lib.root(KEY),old)
        self.assertIsNone(self.runner(lib)._project(KEY))
        self.assertEqual(lib.summary()['root_authority'],'offline')

    def test_corrupt_c0_never_falls_back(self):
        self.markers(KEY,OLD)
        self.registry((IDENTITY,NEW),(IDENTITY,OLD))
        lib=self.lib()
        self.assertEqual(lib.summary()['root_authority'],'invalid')
        self.assertIsNone(lib.root(KEY))
        self.assertIsNone(self.runner(lib)._project(KEY))

    def test_missing_markers_and_symlink_are_rejected(self):
        target=self.path(NEW)
        target.mkdir(parents=True)
        self.registry((IDENTITY,NEW))
        self.assertIsNone(self.lib().survey_root(KEY))
        self.markers(KEY,NEW)
        marker=target/'README.md'
        marker.unlink()
        outside=self.base/'outside.md'
        outside.write_text('outside',encoding='utf8')
        try:
            marker.symlink_to(outside)
        except (OSError,NotImplementedError):
            self.skipTest('Symlinks unavailable')
        self.assertIsNone(self.lib().survey_root(KEY))

    def test_doc_server_has_no_backdoor(self):
        key='kOA-Doc-Server'
        path=r'C:\mycode\DocServer\kOA-Doc-Server'
        actual=self.markers(key,path)
        self.registry((IDENTITY,NEW))
        self.assertIsNone(self.runner(self.lib())._project(key))
        self.registry((IDENTITY,NEW),('Rejean-McCormick/kOA-Doc-Server',path))
        self.assertEqual(self.runner(self.lib())._project(key),actual.resolve())

    def test_previous_profile_remains_readable_after_move(self):
        folder=self.current/KEY
        folder.mkdir(parents=True)
        vals={'ENGINEERING_PROFILE.md':'old profile','AI_NAVIGATION_BRIEF.md':'brief',
              'PROFIL_INGENIERIE.md':'profil','survey.json':'{}'}
        for n,v in vals.items():
            (folder/n).write_bytes(v.encode('utf8'))
        self.write(folder/'CURRENT_PROFILE.json',{
            'format':'koa.docs-ai.profile-current.v1','key':KEY,
            'files':{n:hashlib.sha256(v.encode('utf8')).hexdigest() for n,v in vals.items()}})
        self.registry((IDENTITY,NEW))
        lib=self.lib()
        self.assertIsNone(lib.survey_root(KEY))
        self.assertTrue(lib.profile_status(KEY)['available'])
        self.assertEqual(lib.profile_content(KEY,'profile')['text'],'old profile')

    def test_historical_views_are_not_retargeted_implicitly(self):
        old=self.markers('KinCityV36',r'C:\mycode\Kin_City\KinCityV36')
        self.registry(('Rejean-McCormick/Kin-City',r'C:\mycode\Kin_City\Kin-City'))
        self.assertTrue(old.exists())
        self.assertIsNone(self.lib().survey_root('KinCityV36'))

    def test_local_code_cannot_silently_become_git_scope(self):
        key='RepoSurveyor'
        path=r'C:\mycode\RepoSurveyor\RepoSurveyor_v1.0'
        actual=self.markers(key,path)
        self.registry((IDENTITY,NEW))
        self.write(self.workspace/C0/'additional-repositories.v1.json',{
            'format':'koa.additional-repository-inventory.v1','repositories':[],
            'local_snapshot_repositories':[{'id':'LocalSnapshot/RepoSurveyor',
                'github_repo':None,'github_url':None,'scope':'UNKNOWN',
                'local_root':path,'code_capture_authority':True}]})
        lib=self.lib()
        self.assertEqual(lib.survey_root(key),actual)
        (actual.parent/'.git').mkdir()
        self.assertIsNone(lib.survey_root(key))

    def test_documentary_only_root_cannot_authorize_batch(self):
        key='mediatheque-references'
        path=r'C:\mycode\EncyKlopedia\mediatheque-references'
        actual=self.markers(key,path)
        self.registry((IDENTITY,NEW))
        self.write(self.workspace/C0/'documentary-sources.v1.json',{
            'format':'koa.ecosystem.documentary-sources.v1','observations':[
                {'catalog_identity':'LocalSnapshot/mediatheque-references',
                 'status':'active','local_root':path}]})
        lib=self.lib()
        self.assertEqual(lib.root(key),actual)
        self.assertIsNone(lib.survey_root(key))

    def test_full_binding_manifest_preserves_every_key(self):
        lib=self.lib()
        self.assertEqual(len(lib.rows),85)
        self.assertEqual(set(lib.rows),set(lib.identities))
        values=[v.casefold() for v in lib.identities.values() if v]
        self.assertEqual(len(values),len(set(values)))


if __name__=='__main__':
    unittest.main()
