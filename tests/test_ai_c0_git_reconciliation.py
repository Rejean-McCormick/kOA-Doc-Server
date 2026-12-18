"""Former local-only code identities resolve to exact C0 Git declarations."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from koa_docserver.ai_docs import AIDocsLibrary, CORPUS, c0_profile_key
from koa_docserver.c0_scope import C0

class GitReconciliationProfileTests(unittest.TestCase):
    def test_ekole_binding_and_ucc_projection_do_not_duplicate_profiles(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp)
            root=base/'mycode'; root.mkdir()
            corpus=base/'corpus'; corpus.mkdir()
            for name in ('repos.json','signatures.json','repository-identities.v1.json'):
                shutil.copyfile(CORPUS/name,corpus/name)
            (corpus/'manifest.json').write_text(json.dumps({
                'format':'koa.docs-ai.cumulative-overlay.v1','overlay_version':'test','files':[]}),encoding='utf8')
            kal=root/'Ekole'/'ekole-calendrier'/'Kalendar'
            kal.mkdir(parents=True)
            for marker in ('README.md','package.json','src/app.js'):
                p=kal/marker; p.parent.mkdir(parents=True,exist_ok=True); p.write_text('marker',encoding='utf8')
            (kal/'.git').mkdir()
            ucc=root/'KatholiK'/'Univers-Cite-Chretienne'; ucc.mkdir(parents=True)
            (ucc/'.git').mkdir()
            registry=root/C0/'repositories.json'; registry.parent.mkdir(parents=True)
            registry.write_text(json.dumps([
                {'github_repo':'Rejean-McCormick/Ekole-Kalendar',
                 'local_root':r'C:\mycode\Ekole\ekole-calendrier\Kalendar'},
                {'github_repo':'Rejean-McCormick/Univers-Cite-Chretienne',
                 'local_root':r'C:\mycode\KatholiK\Univers-Cite-Chretienne'},
            ]),encoding='utf8')
            lib=AIDocsLibrary(root,corpus,base/'profiles')
            self.assertEqual(lib.survey_root('ekole-calendrier'),kal)
            self.assertNotIn(c0_profile_key('Rejean-McCormick/Ekole-Kalendar'),lib.rows)
            self.assertEqual(lib.profile_only_keys,{c0_profile_key('Rejean-McCormick/Univers-Cite-Chretienne')})
            self.assertEqual(lib.survey_root(c0_profile_key('Rejean-McCormick/Univers-Cite-Chretienne')),ucc)
            self.assertNotIn(c0_profile_key('LocalSnapshot/Univers-Cite-Chretienne'),lib.rows)
            self.assertIsNone(lib.survey_root('Univers-Cite-Catho'))
