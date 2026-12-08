import hashlib, json, tempfile, unittest, zipfile
from pathlib import Path
from koa_docserver.core import Sources
from koa_docserver.exporter import build_export, CONTEXT_CHAR_LIMIT
from koa_docserver.structured_export import build_structured_export
from koa_docserver.wiki_library import LocalWikiLibrary

class RefactorExports(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        base=Path(tmp.name);root=base/'mycode';root.mkdir();self.out=base/'exports';self.s=Sources(root)
        self.ids=[];self.paths=[]
        for name in ('Akor','Arketype','Kompiler'):
            rid=next(k for k,v in self.s.catalog.repo_by_id.items() if v['full_name'].split('/')[-1]==name)
            repo=self.s.registry.candidates(self.s.catalog.repo_by_id[rid]['full_name'])[0];repo.mkdir(parents=True);(repo/'docs').mkdir()
            self.ids.append(rid);self.paths.append(repo)
    def classic(self,**kw):
        return build_export({'repositories':self.ids,'profile':'technical','max_mb':20,'context':True}|kw,self.s,self.out)
    def test_fair_context_and_exact_budget(self):
        for i,repo in enumerate(self.paths):
            (repo/'README.md').write_text('Project '+str(i)+'\n'+'x'*25000)
        for i in range(70): (self.paths[0]/'docs'/f'a{i:03}.md').write_text('a'*16000)
        with zipfile.ZipFile(self.classic()['path']) as z:
            manifest=json.loads(z.read('MANIFEST.json'));ctx=json.loads(z.read('CONTEXT_MANIFEST.json'));text=z.read('CONTEXT.md').decode()
            self.assertEqual(set(r['repo_id'] for r in ctx['records'][:3]),set(self.ids))
            self.assertEqual(manifest['summary']['context_projects_represented'],3)
            self.assertEqual(manifest['summary']['archive_status'],'COMPLETE')
            self.assertEqual(manifest['summary']['status'],'PARTIAL')
            self.assertLessEqual(len(text),CONTEXT_CHAR_LIMIT);self.assertEqual(len(text),ctx['actual_chars'])
            self.assertTrue(ctx['truncated']);self.assertEqual(len(manifest['files']),73)
            for r in manifest['files']: self.assertEqual(hashlib.sha256(z.read(r['archive_path'])).hexdigest(),r['sha256'])
    def test_empty_source_and_explicit_coverage(self):
        (self.paths[0]/'README.md').touch();(self.paths[0]/'docs'/'guide.md').write_text('valid content')
        with zipfile.ZipFile(self.classic()['path']) as z:
            m=json.loads(z.read('CONTEXT_MANIFEST.json'));self.assertEqual([r['status'] for r in m['coverage']].count('REPRESENTED'),1)
            self.assertIn('valid content',z.read('CONTEXT.md').decode());self.assertTrue(m['truncated'])
    def test_document_security_alignment(self):
        repo=self.paths[0];(repo/'docs'/'private-handoff.md').write_text('restricted');(repo/'docs'/'safe.md').write_text('safe');(repo/'docs'/'private-notes').mkdir();(repo/'docs'/'private-notes'/'a.md').write_text('restricted')
        structured=build_structured_export({'repositories':self.ids,'scope':'selected','confirm':'EXPORT TOTAL STRUCTURE','include_wikis':False,'max_mb':256},self.s,LocalWikiLibrary(self.s,self.out),self.out)
        for result in (self.classic(context=False),structured):
            with zipfile.ZipFile(result['path']) as z:
                m=json.loads(z.read('MANIFEST.json'));self.assertEqual(m['summary']['security_exclusions'],2)
                self.assertNotIn('private-handoff.md',str(z.namelist()));self.assertNotIn('private-notes',str(z.namelist()));self.assertEqual({r['source_relpath'] for r in m['files']},{'docs/safe.md'})

if __name__=='__main__': unittest.main()
