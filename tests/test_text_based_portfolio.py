import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from koa_docserver.core import Sources, DATA, windows_rebase
from koa_docserver.c0_scope import C0, official_code_scope
from koa_docserver.text_based import CATEGORY, load_text_based
from koa_docserver.wikis import WikiManager
from koa_docserver.exporter import build_export
from koa_docserver.structured_export import repo_candidates

class TextBasedPortfolioTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'mycode'
        self.root.mkdir()
        self.state = Path(self.tmp.name) / 'appdata'
        self.s = Sources(self.root, self.state)
        self.group = next(g for g in self.s.catalog.categories if g['id']==CATEGORY)
        self.entries = {r['full_name'].casefold(): r for r in self.group['repositories']}

    def test_catalogue_count_and_explicit_wikis(self):
        self.assertEqual(len(self.entries), 22)
        self.assertEqual(len(self.s.registry.text_based_wikis), 7)
        self.assertEqual(sum(r['full_name'].startswith('LocalSnapshot/') for r in self.entries.values()), 2)
        self.assertTrue(all(r['code_scope']=='NOT_REGISTERED_C0' for r in self.entries.values()))
        self.assertTrue(all(self.s.registry.candidates(r['full_name']) for r in self.entries.values()))
        for key, path in self.s.registry.text_based_wikis.items():
            self.assertIn(key, self.entries)
            repo = self.s.registry.candidates(key)[0]
            repo.mkdir(parents=True, exist_ok=True)
            wiki = windows_rebase(path, self.root)
            wiki.mkdir(parents=True, exist_ok=True)
            (wiki/'Home.md').write_text('# Wiki')
            self.assertEqual(WikiManager(self.s,self.state).locate(self.entries[key]['id']),wiki)

    def test_live_overlay_never_authorizes_code(self):
        base=self.root/C0
        base.mkdir(parents=True)
        (self.root/'base').mkdir()
        (base/'repositories.json').write_text(json.dumps([{'github_repo':'Owner/Base','local_root':r'C:\mycode\base'}]))
        reg=json.loads((DATA/'text-based-checkouts.fallback.v1.json').read_text())
        reg['repositories']=[]
        (base/'additional-repositories.v1.json').write_text(json.dumps(reg))
        s=Sources(self.root,self.state)
        self.assertEqual(s.catalog.text_based_source,'C0-local')
        self.assertEqual(s.catalog.public()['c0_registered_repositories'],1)
        self.assertEqual([r['repository'] for r in official_code_scope(self.root)['code']],['Owner/Base'])

    def test_documents_and_export_outside_docs_and_private_exclusion(self):
        entry=self.entries['rejean-mccormick/guild']
        repo=self.s.registry.candidates(entry['full_name'])[0]
        repo.mkdir(parents=True)
        for rel in ['CHARTER.md','01_CANON/principles.md','docs/intro.md','09_PRIVATE/notes.md','token.txt','nested/.git/HEAD','nested/README.md','tools/worker.py']:
            p=repo/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('# document')
        expected={'CHARTER.md','01_CANON/principles.md','docs/intro.md'}
        docs=self.s.docs(entry['id'])
        self.assertEqual({d['path'] for d in docs},expected)
        self.assertIn('document',self.s.document(entry['id'],'CHARTER.md','technical')['text'])
        self.assertEqual({rel for rel,_ in repo_candidates(repo,text_based=True)},expected)
        result=build_export({'repositories':[entry['id']],'max_mb':5},self.s,self.state/'exports')
        with zipfile.ZipFile(result['path']) as z:
            self.assertTrue(any(n.endswith('/CHARTER.md') for n in z.namelist()))
            self.assertFalse(any('09_PRIVATE' in n or 'nested/README.md' in n for n in z.namelist()))

    def test_migrate_existing_layout_then_respect_explicit_delete(self):
        store=self.s.explorer_groups
        self.state.mkdir()
        custom={'id':'koa:explorer:custom:'+'a'*32,'label':'My existing group','repository_ids':[self.entries['rejean-mccormick/guild']['id']]}
        store.path.write_text(json.dumps({'format':'koa.doc-server.explorer-groups.v1','groups':[custom]}))
        view=store.public()
        self.assertEqual([g['id'] for g in view['groups']],[custom['id'], CATEGORY, 'koa:docscope:medical', 'koa:docscope:smartdump-20261223'])
        saved=store.save({'revision':view['revision'],'groups':[custom]})
        self.assertEqual(saved['groups'],[custom])
        self.assertEqual(Sources(self.root,self.state).explorer_groups.public()['groups'],[custom])

    def test_all_group_cards_natural_height(self):
        css=(DATA.parent/'web/app.css').read_text()
        self.assertIn('max-height:none;overflow:visible',css)
        self.assertNotIn('max-height:132px;overflow:auto',css)

if __name__=='__main__':
    unittest.main()
