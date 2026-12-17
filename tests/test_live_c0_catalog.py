"""Regression tests for the three-register Doc Server projection."""
import json
import tempfile
import unittest
from pathlib import Path
from koa_docserver.core import Catalog, Registry, Sources
from koa_docserver.c0_scope import C0, official_code_scope, selected_code_scope


class LiveC0CatalogTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.base = self.root / C0
        self.base.mkdir(parents=True)

    def write(self, filename, rows, fmt=None):
        value = {'format': fmt, 'repositories': rows} if fmt else rows
        (self.base / filename).write_text(json.dumps(value), encoding='utf8')

    def row(self, name, rel):
        (self.root / rel).mkdir(parents=True, exist_ok=True)
        return {'github_repo': name, 'local_root': 'C:/mycode/' + rel}

    def test_catalog_and_registry_use_same_three_registers(self):
        self.write('repositories.json', [self.row('Owner/Base', 'base')])
        self.write('additional-repositories.v1.json',
                   [{**self.row('Owner/New', 'new'), 'github_url': None}, {'github_repo': 'Owner/Unknown', 'local_root':'Unknown'}],
                   'koa.additional-repository-inventory.v1')
        self.write('companion-tools.v1.json', [self.row('Owner/Tool', 'tool')],
                   'koa.ecosystem.companion-tools.v1')
        snapshots = {
            'localsnapshot/new': {'full_name':'LocalSnapshot/new', 'snapshot_key':'new', 'local_root':r'c:\MYCODE\NEW'},
            'localsnapshot/tool': {'full_name':'LocalSnapshot/tool', 'snapshot_key':'tool', 'local_root':'C:/mycode/not-tool'}
        }
        c = Catalog(self.root, snapshots)
        entries = {r['full_name']: r for r in c.repo_by_id.values()}
        self.assertEqual(c.public()['c0_registered_repositories'], 4)
        self.assertNotIn('LocalSnapshot/new', entries)
        self.assertIn('LocalSnapshot/tool', entries)  # Similar basename is not evidence.
        for name in ('Owner/Base','Owner/New','Owner/Tool','Owner/Unknown'):
            self.assertIn(name, entries)
            self.assertEqual(entries[name]['url'], None if name=='Owner/New' else 'https://github.com/'+name)
        self.assertEqual(entries['Owner/New']['snapshot_key'],'new')
        self.assertEqual(entries['Owner/Unknown']['code_scope'],'C0_ROOT_UNKNOWN')
        registry = Registry(self.root, snapshot_index=snapshots)
        self.assertEqual(registry.resolve('Owner/New'), self.root/'new')
        self.assertEqual(registry.resolve('Owner/Tool'), self.root/'tool')
        self.assertIsNone(registry.resolve('Owner/Unknown'))
        plan = selected_code_scope(official_code_scope(self.root),
                  ['Owner/Base','Owner/New','Owner/Tool','Owner/Unknown','LocalSnapshot/tool'])
        self.assertEqual(len(plan['code']), 3)
        self.assertEqual({m['reason'] for m in plan['missing']},
                         {'LOCAL_ROOT_UNKNOWN','NO_AUTHORIZED_C0_ROOT'})

    def test_existing_canonical_id_wins_over_exact_duplicate_alias(self):
        name = 'Rejean-McCormick/LevelUpDiag-kOA-Linux'
        self.write('repositories.json', [self.row(name, 'same')])
        snapshot = {'localsnapshot/levelupdiag-koali': {
            'full_name':'LocalSnapshot/LevelUpDiag-Koali','snapshot_key':'LevelUpDiag-Koali',
            'local_root':'C:/mycode/same'}}
        c = Catalog(self.root, snapshot)
        matches = [r for r in c.repo_by_id.values() if r['full_name'] == name]
        self.assertEqual(len(matches), 1)
        self.assertTrue(c.id_aliases)
        self.assertIn(matches[0]['id'], c.id_aliases.values())
        self.assertFalse(any(r['full_name']=='LocalSnapshot/LevelUpDiag-Koali' for r in c.repo_by_id.values()))

    def test_current_documentary_root_supersedes_old_snapshot_even_when_both_exist(self):
        old = self.root/'UCKK/KeyFlow(formulaires)'
        old.mkdir(parents=True)
        current = self.root/'KeyFlow'
        current.mkdir()
        s = Sources(self.root)
        key = 'LocalSnapshot/KeyFlow(formulaires)'
        self.assertEqual(s.registry.resolve(key), current)
        self.assertEqual(s.registry.status(key)['declared_location'], r'C:\mycode\KeyFlow')
        self.assertEqual(s.registry.status(key)['snapshot_file_count'],91)
        current.rmdir()
        self.assertIsNone(s.registry.resolve(key))  # Never fall back to a known obsolete root.

    def test_bad_supplement_does_not_authorize_code_or_project_partial_inventory(self):
        self.write('repositories.json', [self.row('Owner/Base', 'base')])
        self.write('companion-tools.v1.json',[self.row('Owner/Tool','tool')], 'wrong-format')
        c=Catalog(self.root)
        self.assertIsNone(c.c0_authority)
        self.assertTrue(c.c0_warning)
        self.assertEqual(Registry(self.root).inventory_source,'bundled')
        with self.assertRaises(ValueError):
            official_code_scope(self.root)
