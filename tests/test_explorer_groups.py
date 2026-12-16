import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from koa_docserver.core import Sources
from koa_docserver.exporter import build_export

CUSTOM = 'koa:explorer:custom:' + '1'*32
PORTFOLIO = 'koa:docscope:portefeuille-c0'

class ExplorerGroupsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)/'root'
        self.root.mkdir()
        self.data = Path(self.tmp.name)/'data'
        self.sources = Sources(self.root,self.data)
        self.store = self.sources.explorer_groups
        self.initial = self.store.public()
        self.rid = self.initial['groups'][0]['repository_ids'][0]

    def test_edit_delete_create_and_restart(self):
        original = self.sources.catalog.public()
        groups = [dict(id=CUSTOM,label='My group',repository_ids=[self.rid])]
        result = self.store.save(dict(revision=self.initial['revision'],groups=groups))
        self.assertEqual(result['groups'],groups)
        self.assertEqual(len(result['ungrouped']), original['unique_repositories']-1)
        self.assertEqual(self.sources.catalog.public(),original)
        self.assertEqual(Sources(self.root,self.data).explorer_groups.public(),result)
        empty = self.store.save(dict(revision=result['revision'],groups=[]))
        self.assertEqual(len(empty['ungrouped']),original['unique_repositories'])
        restored = self.store.save(dict(revision=empty['revision'],groups=empty['defaults']))
        self.assertEqual(restored,self.initial)
        self.assertFalse(self.store.path.exists())

    def test_validation_and_conflict(self):
        for group in [dict(id=CUSTOM,label='',repository_ids=[]),dict(id=CUSTOM,label='A',repository_ids=['unknown']),dict(id=CUSTOM,label='A',repository_ids=[self.rid,self.rid]),dict(id='fake',label='A',repository_ids=[])]:
            with self.assertRaises(ValueError):
                self.store.save(dict(revision=self.initial['revision'],groups=[group]))
        self.assertFalse(self.store.path.exists())
        self.store.save(dict(revision=self.initial['revision'],groups=[]))
        with self.assertRaises(RuntimeError):
            self.store.save(dict(revision=self.initial['revision'],groups=[]))

    def test_custom_group_export_and_deduplication(self):
        g=dict(id=CUSTOM,label='My group',repository_ids=[self.rid])
        view=self.store.save(dict(revision=self.initial['revision'],groups=[g]))
        row=self.sources.catalog.repo_by_id[self.rid]
        path=self.sources.registry.candidates(row['full_name'])[0]
        path.mkdir(parents=True,exist_ok=True)
        (path/'README.md').write_text('# Test',encoding='utf-8')
        req=dict(repositories=[self.rid,self.rid],categories=[CUSTOM],explorer_groups_revision=view['revision'],max_mb=5)
        result=build_export(req,self.sources,self.data/'exports')
        with zipfile.ZipFile(result['path']) as z:
            selection=json.loads(z.read('SELECTION.json'))
            self.assertEqual(selection['repositories'],[self.rid])
            self.assertEqual(selection['explorer_groups'],[g])
        with self.assertRaises(ValueError):
            build_export(dict(req,explorer_groups_revision='stale'),self.sources,self.data/'exports')

    def test_corrupt_saved_file_is_visible_and_recoverable(self):
        self.data.mkdir()
        self.store.path.write_text('{bad',encoding='utf-8')
        result=self.store.public()
        self.assertTrue(result['warning'])
        self.assertEqual(result['groups'],self.initial['groups'])
        self.assertEqual(self.store.save(dict(revision=result['revision'],reset=True)),self.initial)
