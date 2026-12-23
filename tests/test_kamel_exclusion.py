import tempfile
import unittest
from pathlib import Path
from koa_docserver.server import Application

class KamelIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'mycode';self.root.mkdir()
        self.app=Application(self.root,Path(self.tmp.name)/'data')
        # Never read the operator's actual generated profile in this fixture.
        self.app.ai_docs.current_root=Path(self.tmp.name)/'profiles-current'
        self.catalog=self.app.sources.catalog
        self.kamel_id=next(rid for rid,row in self.catalog.repo_by_id.items()
                           if row['full_name']=='LocalSnapshot/Kamel')

    def test_kamel_is_in_explorer_and_ai_docs(self):
        self.assertEqual(self.catalog.public()['unique_repositories'],125)
        self.assertIn(self.kamel_id,{r['id'] for group in self.catalog.public()['categories']
                                      for r in group['repositories']})
        self.assertIn(self.kamel_id,self.app.state()['repositories'])
        self.assertIn('Kamel',{r['key'] for r in self.app.ai_docs.summary()['rows']})
        self.assertEqual(self.app.ai_docs.summary()['components'],85)
        self.assertEqual(self.app.ai_docs.summary()['documents'],246)

    def test_kamel_direct_document_reading_and_selection_allowed(self):
        self.assertEqual(self.catalog.selection([self.kamel_id])[0]['full_name'],'LocalSnapshot/Kamel')
        docs=self.app.ai_docs.documents('Kamel')
        self.assertEqual(len(docs['documents']),3)
        self.assertEqual(self.app.ai_docs.content('Kamel','docs/ai/INDEX.md')['key'],'Kamel')
        self.assertFalse(self.app.ai_docs.profile_status('Kamel')['available'])
        self.assertEqual(self.app.wikis._entry(self.kamel_id)['full_name'],'LocalSnapshot/Kamel')

if __name__=='__main__':unittest.main()
