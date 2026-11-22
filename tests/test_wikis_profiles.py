"""Wiki checkout and on-screen RepoSurveyor profile contract tests (offline fixtures)."""
from __future__ import annotations
import hashlib
import io
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from koa_docserver.core import Sources
from koa_docserver.exporter import build_export
from koa_docserver.server import create_server
from koa_docserver.surveyor import SurveyRunner
from koa_docserver.wikis import WikiManager, WIKI_FORMAT


class LocalWikiTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)/'mycode'
        self.root.mkdir()
        self.data = Path(temp.name)/'doc-server-output'
        self.source = Sources(self.root, self.data)
        self.manager = WikiManager(self.source, self.data)
        self.central_rid=next(k for k,v in self.source.catalog.repo_by_id.items()
                              if v['full_name'].casefold()=='rejean-mccormick/koa-digital-ecosystem')
        self.central = self.source.registry.candidates('Rejean-McCormick/kOA-Digital-Ecosystem')[0]
        self.central.mkdir(parents=True)
        self.wiki = self.central.parent/'kOA-Digital-Ecosystem.wiki'
        self.wiki.mkdir()
        (self.wiki/'Home.md').write_text('# wiki central\nUne documentation dérivée.', encoding='utf8')
        (self.wiki/'_Sidebar.md').write_text('Accueil\n',encoding='utf8')

    def test_sibling_wiki_is_distinct_from_owner(self):
        result = self.manager.pages(self.central_rid)
        self.assertTrue(result['available'])
        self.assertEqual(result['total'],2)
        self.assertEqual(self.manager.locate(self.central_rid), self.wiki)
        self.assertFalse((self.central/'Home.md').exists())
        self.assertIn('wiki central', self.manager.page(self.central_rid,'Home.md')['text'])
        self.assertEqual(self.manager.page(self.central_rid,'Home.md')['sha256'],
                         hashlib.sha256((self.wiki/'Home.md').read_bytes()).hexdigest())

    def test_invalid_wiki_page_paths_denied(self):
        for name in ('../Home.md','\\other.md','some/path.md','Home.md/../../data.md','x\x00.md'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.manager.page(self.central_rid,name)
        with self.assertRaises(FileNotFoundError): self.manager.page(self.central_rid,'No.md')

    def test_external_and_nonwiki_location_denied(self):
        with self.assertRaises(ValueError):
            self.manager.register(self.central_rid,r'C:\Users\outside\Demo.wiki')
        with self.assertRaises(ValueError):
            self.manager.register(self.central_rid,r'C:\mycode\Repo\docs')
        with self.assertRaises(ValueError):
            self.manager.register(self.central_rid,r'C:\mycode\..\private.wiki')

    def test_explicit_wiki_path_mapping_outside_owner(self):
        self.wiki.rename(self.root/'Elsewhere.wiki')
        saved=self.manager.register(self.central_rid,r'C:\mycode\Elsewhere.wiki')
        self.assertEqual(saved['total'],2)
        self.assertEqual(self.manager.locate(self.central_rid),self.root/'Elsewhere.wiki')
        doc=json.loads(self.manager.mapping_file.read_text())
        self.assertEqual(doc['format'],WIKI_FORMAT)
        self.assertTrue(self.manager.page(self.central_rid,'Home.md')['text'].startswith('# wiki'))

    def test_export_wiki_opt_in_provenance(self):
        normal=build_export({'repositories':[self.central_rid],'max_mb':5},self.source,self.data)
        with zipfile.ZipFile(normal['path']) as z:
            self.assertFalse(any(n.startswith('WIKIS/') for n in z.namelist()))
        with_wiki=build_export({'repositories':[self.central_rid],'max_mb':5,'include_wikis':True},
                               self.source,self.data,wiki_manager=self.manager)
        with zipfile.ZipFile(with_wiki['path']) as z:
            m=json.loads(z.read('MANIFEST.json'))
            assert 'wikis' in m
            rows=[r for r in m['files'] if r.get('kind')=='wiki']
            self.assertEqual(len(rows),2)
            for row in rows:
                self.assertEqual(row['sha256'],hashlib.sha256(z.read(row['archive_path'])).hexdigest())
                self.assertEqual(row['origin'],'local')
                self.assertTrue(row['reading_view_not_authority'])

    def test_mirror_refuses_incomplete_c0_sources(self):
        # The Nov 21 snapshot also lacks docs/target/: do not publish partial views.
        with self.assertRaises(FileNotFoundError): self.manager.prepare_c0()
        script = self.central/'scripts/render_target_wiki.py'
        script.parent.mkdir(parents=True)
        script.write_text('print("fake")\n')
        with self.assertRaises(RuntimeError): self.manager.prepare_c0()
        self.assertFalse(self.manager.generated_root.exists())

    def test_native_47_page_render_offline(self):
        srczip=Path('/mnt/data/znapshot_kOA_Digital_Ecosystem_11210813.zip')
        if not srczip.is_file():self.skipTest('Snapshot de référence absent')
        with zipfile.ZipFile(srczip) as z:
            script=self.central/'scripts/render_target_wiki.py'
            script.parent.mkdir(parents=True)
            script.write_bytes(z.read('scripts/render_target_wiki.py'))
        top=['README','architecture','journeys','PORTFOLIO','BOUNDARIES',
             'CODE_ALIGNMENT_INSTRUCTIONS','SNAPSHOT_RECONCILIATION','adjacent-projects']
        files=[f'docs/target/{name}.md' for name in top]
        files+=['docs/target/functional-chains/README.md']
        files += [f'docs/target/functional-chains/{i:02}-chapter.md' for i in range(12)]
        files += [f'docs/target/functional-chains/chains/FC-{i:02}-example.md' for i in range(1,25)]
        files += ['docs/status/current.md','docs/inventory/README.md']
        self.assertEqual(len(files),47)
        for name in files:
            file=self.central/name;file.parent.mkdir(parents=True,exist_ok=True)
            file.write_text('# '+Path(name).stem+'\nTEST design, non qualifié.\n',encoding='utf8')
        original={name:(self.central/name).read_bytes() for name in files}
        output=self.manager.prepare_c0()
        self.assertEqual(output['pages'],47)
        self.assertFalse(output['published'])
        self.assertTrue((self.manager.generated_root/'Final-System.md').exists())
        pages=self.manager.pages(self.central_rid,'generated')
        self.assertEqual(pages['total'],47)
        self.assertTrue(self.manager.page(self.central_rid,'Final-System.md','generated')['generated'])
        self.assertEqual(original,{name:(self.central/name).read_bytes() for name in files})
        self.assertFalse((self.wiki/'Final-System.md').exists())

    def test_readonly_api_and_csrf_gate(self):
        http,app=create_server(self.root,self.data)
        thread=threading.Thread(target=http.serve_forever,daemon=True)
        thread.start()
        self.addCleanup(http.server_close)
        self.addCleanup(http.shutdown)
        base=f'http://127.0.0.1:{http.server_port}'
        with urllib.request.urlopen(base+'/api/wikis') as r:
            data=json.load(r)
            self.assertGreaterEqual(data['checkout_count'],1)
        with urllib.request.urlopen(base+'/api/wikis/pages?repo='+self.central_rid) as r:
            data=json.load(r)
            self.assertEqual(data['total'],2)
        request=urllib.request.Request(base+'/api/wikis/prepare-c0',data=b'{}',headers={'Content-Type':'application/json'},method='POST')
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(request)
        self.assertEqual(ctx.exception.code,403)
        with urllib.request.urlopen(base+'/api/wikis/page?repo='+self.central_rid+'&name=Home.md') as r:
            data=json.load(r)
            self.assertIn('wiki central',data['text'])


class SurveyContentTests(unittest.TestCase):
    def test_profile_and_brief_content_retrieval_is_bounded(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'mycode';root.mkdir()
            data=Path(temp)/'out'
            sources=Sources(root,data)
            survey=SurveyRunner(sources,data/'reposurveyor')
            rid='11111111-1111-4111-8111-111111111111'
            folder=survey.output_dir/rid;folder.mkdir(parents=True)
            (folder/'ENGINEERING_PROFILE.md').write_text('# Profil test\n',encoding='utf8')
            (folder/'AI_NAVIGATION_BRIEF.md').write_text('# Brief test\n',encoding='utf8')
            survey.jobs[rid]={'status':'SUCCESS'}
            self.assertIn('Profil test',survey.content(rid,'profile')['text'])
            self.assertIn('Brief test',survey.content(rid,'brief')['text'])
            with self.assertRaises(ValueError):survey.content(rid,'../secret')
            with self.assertRaises(FileNotFoundError):survey.content('22222222-2222-4222-8222-222222222222','profile')
            (folder/'ENGINEERING_PROFILE.md').write_bytes(b'x'*1_000_001)
            with self.assertRaises(ValueError):survey.content(rid,'profile')

if __name__=='__main__':unittest.main()
