"""Shared history policy, isolation, unchanged security and scope accounting."""
import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from koa_docserver.core import Sources
from koa_docserver.exporter import build_export
from koa_docserver.structured_export import build_structured_export, repo_candidates
from koa_docserver.wiki_library import LocalWikiLibrary


class HistoryPolicyTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'mycode'
        self.root.mkdir()
        self.out = Path(temp.name) / 'exports'
        self.sources = Sources(self.root)
        self.rid = next(k for k, v in self.sources.catalog.repo_by_id.items()
                        if v['full_name'] == 'Rejean-McCormick/Akor')
        self.repo = self.sources.registry.candidates('Rejean-McCormick/Akor')[0]
        self.repo.mkdir(parents=True)
        self.files = {
            'README.md': '# Owner',
            'docs/guide.md': '# Current',
            'docs/publications/README.md': '# Publication index',
            'docs/publications/releases/20261102/guide.md': '# Generated',
            'docs/publications/releases/20261102/render.html': '<p>Generated</p>',
            'docs/publications/releases/20261102/secret-token.md': 'never export',
            'docs/publications/releases-notes/current.md': '# Preserve sibling',
            'docs/releases/current.md': '# Preserve ordinary releases',
            'docs/diagnostics/run_20260916_154149/summary.md': '# Summary',
            'docs/diagnostics/run_20260916_154149/AI_READY.md': '# AI summary',
            'docs/diagnostics/run_20260916_154149/details/A.err.txt': 'raw error',
            'docs/diagnostics/run_20260916_154149/raw/compile.txt': 'raw output',
            'docs/diagnostics/run_20260916_154149/A.scan.txt': 'raw scan',
            'docs/diagnostics/run_20260916_154149/A.gfo': 'compiled',
            'docs/diagnostics/run_20260916_154149/A.pgf': 'compiled',
            'docs/diagnostics/run_20260916_154149/A.log': 'blocked log',
            'docs/diagnostics/current/details/contract.md': '# Current details',
            'docs/diagnostics/current/raw/contract.md': '# Current raw specification',
        }
        for name, content in self.files.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf8')

    def export(self, structured, **options):
        req = {'repositories':[self.rid], 'include_wikis':False}
        if structured:
            req.update(confirm='EXPORT TOTAL STRUCTURE',scope='selected',max_mb=256)
            req.update(options)
            result=build_structured_export(req,self.sources,LocalWikiLibrary(self.sources,self.out),self.out)
        else:
            req.update(profile='full',max_mb=20)
            req.update(options)
            result=build_export(req,self.sources,self.out)
        with zipfile.ZipFile(result['path']) as z:
            m=json.loads(z.read('MANIFEST.json'))
            policy=json.loads(z.read('EXCLUSIONS.json'))['scope_policy'] if structured else m['scope_policy']
            for item in m['files']:
                self.assertEqual(hashlib.sha256(z.read(item['archive_path'])).hexdigest(),item['sha256'])
            return m,policy,{r['source_relpath'] for r in m['files']}

    def test_default_policy_both_exporters_and_source_unchanged(self):
        before={f: (self.repo/f).read_bytes() for f in self.files}
        for structured in (False,True):
            with self.subTest(structured=structured):
                m,policy,paths=self.export(structured)
                self.assertEqual(m['summary']['status'],'COMPLETE')
                self.assertFalse(m['selection']['include_history'])
                self.assertEqual(m['summary']['scope_excluded_directories'],3)
                self.assertEqual(m['summary']['scope_excluded_files'],1)
                self.assertEqual({r['reason'] for r in policy['excluded']},{'GENERATED_PUBLICATION_HISTORY','HISTORICAL_RAW_DIAGNOSTICS'})
                self.assertTrue({'docs/guide.md','docs/publications/README.md','docs/publications/releases-notes/current.md','docs/releases/current.md','docs/diagnostics/run_20260916_154149/summary.md','docs/diagnostics/run_20260916_154149/AI_READY.md','docs/diagnostics/current/raw/contract.md'} <= paths)
                self.assertFalse(any('/publications/releases/' in x or x.endswith(('.err.txt','.scan.txt','.gfo','.pgf','.log')) for x in paths))
        self.assertEqual(before,{f: (self.repo/f).read_bytes() for f in self.files})

    def test_opt_in_does_not_disable_safety_or_leak_secrets(self):
        for structured in (False,True):
            with self.subTest(structured=structured):
                m,policy,paths=self.export(structured,include_history=True)
                self.assertTrue(m['selection']['include_history'])
                self.assertEqual(policy['excluded'],[])
                self.assertIn('docs/publications/releases/20261102/guide.md',paths)
                self.assertIn('docs/diagnostics/run_20260916_154149/details/A.err.txt',paths)
                self.assertFalse(any('secret-token' in x or x.endswith(('.gfo','.pgf','.log')) for x in paths))
                if structured:
                    self.assertEqual(m['summary']['status'],'PARTIAL')

    def test_reject_non_boolean(self):
        for structured in (False,True):
            for value in ('false',0,None,[]):
                with self.subTest(structured=structured,value=value),self.assertRaises(ValueError):
                    self.export(structured,include_history=value)

    def test_prune_before_classic_limit_and_case_insensitive(self):
        history=self.repo/'docs'/'PUBLICATIONS'/'RELEASES'/'large'
        history.mkdir(parents=True,exist_ok=True)
        for i in range(1300):
            (history/f'{i}.md').write_text('# history')
        m,_,paths=self.export(False)
        self.assertEqual(m['summary']['status'],'COMPLETE')
        self.assertIn('docs/guide.md',paths)
        self.assertFalse(any('/publications/releases/' in f.casefold() for f in paths))
        m,_,paths=self.export(True)
        self.assertFalse(any('/publications/releases/' in f.casefold() for f in paths))

    def test_document_browser_and_context(self):
        path='docs/publications/releases/20261102/guide.md'
        self.assertIn(path,{r['path'] for r in self.sources.docs(self.rid,'full')})
        self.assertIn('Generated',self.sources.document(self.rid,path,'full')['text'])
        m,_,paths=self.export(False,context=True)
        self.assertNotIn(path,paths)
        self.assertEqual(m['summary']['status'],'COMPLETE')

if __name__=='__main__': unittest.main()
