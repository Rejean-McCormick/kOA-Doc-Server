import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from koa_docserver.core import Sources, Registry
from koa_docserver.exporter import build_export
from koa_docserver.structured_export import repo_candidates, build_structured_export

class PathReconciliationTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'mycode'; self.root.mkdir()

    def test_live_c0_inventory_and_safe_fallback(self):
        p=self.root/'kOA_Digital_Ecosystem/kOA_Digital_Ecosystem/docs/inventory/repositories.json'
        p.parent.mkdir(parents=True)
        target=self.root/'New/Location'; target.mkdir(parents=True)
        p.write_text(json.dumps([{'github_repo':'Owner/Repo','local_root':'C:/mycode/New/Location'}]))
        r=Registry(self.root)
        self.assertEqual(r.inventory_source,'C0-local')
        self.assertEqual(r.resolve('Owner/Repo'),target)
        p.write_text(json.dumps([{'github_repo':'Owner/Repo','local_root':'C:/mycode/../outside'}]))
        self.assertEqual(Registry(self.root).inventory_source,'bundled')

    def test_consolidated_views_not_duplicate_repositories(self):
        s=Sources(self.root)
        names={r['full_name'].casefold() for r in s.catalog.repo_by_id.values()}
        self.assertIn('rejean-mccormick/konnaxiondiag',names)
        self.assertNotIn('rejean-mccormick/konnaxion-levelupdiag',names)
        self.assertNotIn('rejean-mccormick/konnaxion-securitydiag',names)
        for name in ['Kristal-Reference','LevelUpDiag-Kristal']:
            self.assertNotIn('rejean-mccormick/'+name.casefold(),names)
        self.assertIn('rejean-mccormick/uckk', names)

    def test_lifecycle_native_and_snapshot_entries(self):
        s = Sources(self.root)
        raw = json.loads(s.catalog.fallback.read_text(encoding="utf-8-sig"))
        native = s.catalog.native
        native.parent.mkdir(parents=True)
        native.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
        before = native.read_bytes()
        changed = Sources(self.root)
        self.assertEqual(native.read_bytes(), before)
        self.assertEqual(changed.catalog.public()['unique_repositories'],125)
        self.assertEqual(changed.catalog.documentary_policy_source, 'bundled')
        groups = {c['label']: {r['full_name'] for r in c['repositories']} for c in changed.catalog.categories}
        for label in ['Kristal', 'Analyse et diagnostics']:
            self.assertIn('LocalSnapshot/LevelUpDiag-Kristal-Navigation', groups[label])
        self.assertTrue({'Rejean-McCormick/UCKK-Assets', 'Rejean-McCormick/UCKK-Ops-Console', 'LocalSnapshot/uckk-moodle'} <= groups['Univers-Cité King Klown'])
        for old in ['Kristal-Reference', 'LevelUpDiag-Kristal', 'Konnaxion-LevelUpDiag', 'Konnaxion-SecurityDiag']:
            full = 'Rejean-McCormick/' + old
            self.assertFalse(changed.registry.candidates(full))
            self.assertFalse(any(r['full_name'] == full for r in changed.catalog.repo_by_id.values()))
        with self.assertRaises(ValueError):
            changed.catalog.selection(['koa:repo:kristal-reference'])

    def test_c0_lifecycle_policy_and_invalid_fallback(self):
        from koa_docserver.core import DATA, Catalog
        bundled = json.loads((DATA/'documentary-sources.v1.json').read_text(encoding="utf-8-sig"))
        live = self.root/'kOA_Digital_Ecosystem/kOA_Digital_Ecosystem/docs/inventory/documentary-sources.v1.json'
        live.parent.mkdir(parents=True)
        live.write_text(json.dumps(bundled, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(Sources(self.root).catalog.documentary_policy_source, 'C0-local')
        live.write_text('{bad json')
        self.assertEqual(Sources(self.root).catalog.documentary_policy_source, 'bundled')
        # Historical SmartDump imports must not resurrect inactive identities.
        snapshot = {'rejean-mccormick/kristal-reference': {'full_name':'Rejean-McCormick/Kristal-Reference','snapshot_key':'historical'}}
        catalog = Catalog(self.root, snapshot)
        self.assertNotIn('Rejean-McCormick/Kristal-Reference', {r['full_name'] for r in catalog.repo_by_id.values()})

    def test_archive_scope_and_both_export_candidate_paths(self):
        root=self.root/'Grammatical-Framework/gf-audit'; run=root/'run_20260916_154149'; run.mkdir(parents=True)
        (run/'summary.md').write_text('# Summary')
        (run/'summary.json').write_text('{}')
        (run/'AI_READY.md').write_text('# Ready')
        (run/'raw.txt').write_text('excluded')
        (run/'secret.txt').write_text('excluded')
        (run/'details').mkdir(); (run/'details/summary.md').write_text('excluded')
        (root/'run_wrong').mkdir(); (root/'run_wrong/summary.md').write_text('excluded')
        s=Sources(self.root)
        rid=next(k for k,v in s.catalog.repo_by_id.items() if v['full_name'].casefold().endswith('/grammatical-framework-audit'))
        expected={'run_20260916_154149/'+n for n in ['summary.md','summary.json','AI_READY.md']}
        self.assertEqual({x['path'] for x in s.docs(rid)},expected)
        self.assertEqual({x[0] for x in repo_candidates(root)},expected)
        self.assertEqual(s.document(rid,'run_20260916_154149/summary.md','technical')['text'],'# Summary')
        with self.assertRaises(FileNotFoundError): s.document(rid,'run_20260916_154149/raw.txt','technical')
        for include_history in (False, True):
            with self.subTest(include_history=include_history):
                self.assertEqual({x[0] for x in repo_candidates(root, include_history=include_history)}, expected)
                result=build_export({'repositories':[rid],'max_mb':5,'include_history':include_history},s,self.root/'out')
                with zipfile.ZipFile(result['path']) as z:
                    m=json.loads(z.read('MANIFEST.json'))
                    self.assertEqual(m['summary']['included_files'],3)
                    self.assertEqual(m['summary']['missing_repositories'],0)
                    self.assertEqual(m['inventory_source'],'bundled')
                    self.assertEqual(m['repositories'][s.catalog.repo_by_id[rid]['full_name']]['source_kind'],'historical_audit_archive')
                    self.assertEqual(m['scope_policy']['include_history'],include_history)
                    self.assertEqual({f['source_relpath'] for f in m['files']},expected)

                result=build_structured_export({'confirm':'EXPORT TOTAL STRUCTURE','scope':'selected','repositories':[rid],'include_wikis':False,'include_history':include_history,'max_mb':256},s,None,self.root.parent/'structured-out')
                with zipfile.ZipFile(result['path']) as z:
                    m=json.loads(z.read('MANIFEST.json'))
                    self.assertEqual(m['summary']['documents_included'],3)
                    self.assertEqual(m['summary']['missing_sources'],0)
                    self.assertEqual(m['provenance']['inventory_source'],'bundled')
                    self.assertEqual(m['scope_policy']['include_history'],include_history)
                    self.assertEqual({f['source_relpath'] for f in m['files']},expected)
                    index=json.loads(z.read('INDEX_GLOBAL.json'))
                    self.assertEqual(index['projects'][0]['source_kind'],'historical_audit_archive')
