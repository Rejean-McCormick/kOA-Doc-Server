"""Isolated regression tests for registry source priority; no local kOA reads."""
from __future__ import annotations
import tempfile
import unittest
from pathlib import Path
from koa_docserver.core import Registry

class RegistryPriorityFix9Test(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'mycode'
        self.root.mkdir()

    def _registry(self, name, inventory_rel, snapshot_rel):
        return Registry(
            self.root,
            inventory=[{'github_repo':'Rejean-McCormick/'+name,
                        'local_root':'C:/mycode/'+inventory_rel}],
            snapshot_index={('Rejean-McCormick/'+name).casefold():
                {'local_root':'C:/mycode/'+snapshot_rel}},
        )

    def test_verified_inventory_wins_over_existing_snapshot_wrapper(self):
        for name, wrapper, checkout in (
            ('Akor','Ekole/Akor','Ekole/Akor/Akor'),
            ('Arketype','Kristal/Arketype','Kristal/Arketype/arketype'),
            ('MediKristal','Kristal/MediKristal','Kristal/MediKristal/MediKristal'),
        ):
            with self.subTest(name=name):
                repo = self.root / checkout
                repo.mkdir(parents=True, exist_ok=True)
                (repo/'README.md').write_text('# '+name, encoding='utf8')
                registry = self._registry(name,checkout,wrapper)
                self.assertEqual(registry.resolve('Rejean-McCormick/'+name),repo)

    def test_snapshot_fallback_when_inventory_checkout_not_present(self):
        (self.root/'Some/Parent').mkdir(parents=True)
        registry=self._registry('Example','Some/Parent/Missing','Some/Parent')
        self.assertEqual(registry.resolve('Rejean-McCormick/Example'), self.root/'Some/Parent')

    def test_unknown_identity_never_inferred_from_similar_directory(self):
        (self.root/'Kristal/LevelUpDiag-Kristal-Navigation').mkdir(parents=True)
        registry=Registry(self.root, inventory=[], snapshot_index={})
        self.assertIsNone(registry.resolve('Rejean-McCormick/LevelUpDiag-Kristal'))

    def test_parent_folder_not_auto_assigned_to_uckk(self):
        (self.root/'UCKK/UCKK_Assets').mkdir(parents=True)
        registry=Registry(self.root, inventory=[], snapshot_index={})
        self.assertIsNone(registry.resolve('Rejean-McCormick/UCKK'))

if __name__=='__main__':unittest.main()
