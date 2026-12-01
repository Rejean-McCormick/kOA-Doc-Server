import json,tempfile,unittest
from pathlib import Path
from koa_docserver.c0_scope import C0, official_code_scope
from koa_docserver.core import load_snapshot_index

class ScopeTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name); self.base=self.root/C0; self.base.mkdir(parents=True)
    def reg(self,rows):
        (self.base/'repositories.json').write_text(json.dumps(rows))
    def row(self,n,p): return {'github_repo':'owner/'+n,'local_root':'C:\\mycode\\'+p}
    def test_exact_checkout_and_companion(self):
        self.reg([self.row('Kristal-Manager','Kristal\\Kristal-Manager'),self.row('missing','absent')]); (self.root/'Kristal/Kristal-Manager').mkdir(parents=True); (self.root/'Kristal/unrelated').mkdir(); (self.root/'_references/gf-wordnet').mkdir(parents=True)
        (self.root/'DocServer/kOA-Doc-Server').mkdir(parents=True)
        (self.base/'companion-tools.v1.json').write_text(json.dumps({'format':'koa.ecosystem.companion-tools.v1','repositories':[self.row('kOA-Doc-Server','DocServer\\kOA-Doc-Server')]}))
        plan=official_code_scope(self.root); self.assertEqual([r['id'] for r in plan['code']],['Kristal-Manager','kOA-Doc-Server']); self.assertEqual(plan['missing'][0]['id'],'missing'); self.assertIn('companion-tools.v1.json',plan['authority']['sha256'])
    def test_missing_or_invalid_no_fallback(self):
        with self.assertRaises(ValueError): official_code_scope(self.root)
        self.reg([])
        with self.assertRaises(ValueError): official_code_scope(self.root)
    def test_reference_cannot_be_admitted_as_code(self):
        self.reg([self.row('gf-wordnet','_references\\diK\\gf-wordnet')]); (self.root/'_references/diK/gf-wordnet').mkdir(parents=True)
        with self.assertRaises(ValueError): official_code_scope(self.root)
    def test_nested_declared_separate(self):
        self.reg([self.row('parent','parent'),self.row('child','parent\\child')]); (self.root/'parent/child').mkdir(parents=True)
        self.assertEqual(len(official_code_scope(self.root)['code']),2)
    def test_import_index_does_not_admit_references(self):
        (self.root/'smartdump-roots.v1.json').write_text(json.dumps({'format':'koa.doc-server.smartdump-roots.v1','projects':[{'full_name':'owner/gf-wordnet','local_root':r'C:\mycode\_references\diK\gf-wordnet','snapshot_key':'gf-wordnet'}]}))
        self.assertFalse(load_snapshot_index(self.root)[0])
