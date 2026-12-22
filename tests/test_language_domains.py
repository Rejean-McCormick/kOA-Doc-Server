"""Language working contexts are additive, identity-preserving and exportable."""
import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from koa_docserver.core import Sources
from koa_docserver.exporter import build_export

GF = 'koa:docscope:languages-gf'
PRODUCTION = 'koa:docscope:languages-production'

class LanguageDomainsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'mycode'
        self.root.mkdir()
        self.out = Path(tmp.name) / 'out'

    def groups(self, sources):
        return {c['id']: c for c in sources.catalog.categories}

    def assert_memberships(self, sources):
        groups = self.groups(sources)
        gf, prod = (groups[k] for k in (GF, PRODUCTION))
        self.assertFalse(gf['default_selected'])
        self.assertFalse(prod['default_selected'])
        self.assertEqual({r['full_name'].split('/')[-1] for r in gf['repositories']}, {
            'GF_RGL_AI_Compendium', 'GF_Wordbench', 'GF_Observatory',
            'Grammatical_Framework-Albanian', 'Grammatical-Framework-audit', 'ars-magna-defluens'})
        self.assertEqual({r['full_name'].split('/')[-1] for r in prod['repositories']}, {
            'Spek', 'diK', 'SemantiK-Architect', 'SemantiK_Phrase_Ops_Console',
            'SemantiK_Runtime_Orchestrator', 'LevelUpDiag_SemantiK-Architect',
            'ars-magna-defluens', 'GF_Wordbench'})
        a,b = ({r['id'] for r in c['repositories']} for c in (gf,prod))
        self.assertEqual((len(a),len(b),len(a & b),len(a | b)), (6,8,2,12))
        return gf['repositories'] + prod['repositories']

    def test_fallback_and_export_deduplication(self):
        sources = Sources(self.root)
        entries = self.assert_memberships(sources)
        for entry in entries:
            path = sources.registry.candidates(entry['full_name'])[0]
            path.mkdir(parents=True, exist_ok=True)
            (path / 'README.md').write_text('# ' + entry['full_name'], encoding='utf-8')
        result = build_export({'repositories':[r['id'] for r in entries],
                               'categories':[GF, PRODUCTION], 'max_mb':5},sources,self.out)
        with zipfile.ZipFile(result['path']) as z:
            m=json.loads(z.read('MANIFEST.json'))
            self.assertEqual(m['summary']['status'],'COMPLETE')
            self.assertEqual(m['summary']['included_files'],12)
            self.assertEqual(len(m['repositories']),12)
            self.assertEqual(m['catalog']['local_domains_sha256'],sources.catalog.local_domains_digest)
            self.assertEqual(len({r['archive_path'] for r in m['files']}),12)

    def test_konnaxion_orgo_context_is_additive_and_exportable(self):
        group_id = 'koa:docscope:konnaxion-orgo'
        sources = Sources(self.root)
        groups = self.groups(sources)
        group = groups[group_id]
        self.assertFalse(group['default_selected'])
        expected = {'Konnaxion', 'Konnaxion-Worlds', 'Konnaxion-Capsule-Manager',
                    'Konnaxion-Universe-Worlds-Manager', 'KonnaxionDiag', 'Orgo',
                    'Orgo-Worlds', 'LevelUpDiag-Orgo', 'Interaction-Kernel', 'UCKK-Ops-Console'}
        self.assertEqual({r['full_name'].split('/')[-1] for r in group['repositories']}, expected)
        portfolio = {r['full_name']: r['id'] for r in groups['koa:docscope:portefeuille-c0']['repositories']}
        for entry in group['repositories']:
            if entry['full_name'] in portfolio:
                self.assertEqual(entry['id'], portfolio[entry['full_name']])
            path = sources.registry.candidates(entry['full_name'])[0]
            path.mkdir(parents=True, exist_ok=True)
            (path / 'README.md').write_text('# ' + entry['full_name'], encoding='utf-8')
        manager = next(r for r in group['repositories'] if r.get('snapshot_project'))
        self.assertNotIn(manager['id'], {r['id'] for r in groups['koa:docscope:smartdump-supplementary']['repositories']})
        ids = [r['id'] for r in group['repositories']]
        result = build_export({'repositories': ids + ids, 'categories': [group_id], 'max_mb': 5}, sources, self.out)
        with zipfile.ZipFile(result['path']) as archive:
            manifest = json.loads(archive.read('MANIFEST.json'))
            self.assertEqual(manifest['summary']['status'], 'COMPLETE')
            self.assertEqual(len(manifest['repositories']), len(expected))
        raw = json.loads(sources.catalog.fallback.read_text(encoding='utf-8'))
        for cat in raw['categories']:
            for row in cat['repositories']:
                if row['full_name'].endswith('/Orgo'):
                    row['id'] = 'native:custom:orgo'
        native = sources.catalog.native
        native.parent.mkdir(parents=True)
        original = json.dumps(raw).encode()
        native.write_bytes(original)
        changed = Sources(self.root)
        self.assertIn('native:custom:orgo', {r['id'] for r in self.groups(changed)[group_id]['repositories']})
        self.assertEqual(native.read_bytes(), original)

    def test_native_catalog_preserved_and_native_id_reused(self):
        sources=Sources(self.root)
        raw=json.loads(sources.catalog.fallback.read_text(encoding='utf-8'))
        for c in raw['categories']:
            for r in c['repositories']:
                if r['full_name'].endswith('/diK'):
                    r['id']='native:custom:dik'
        raw['categories'].append({'id':'native:custom','label':'Custom', 'repositories':[]})
        native=sources.catalog.native
        native.parent.mkdir(parents=True)
        original=json.dumps(raw).encode()
        native.write_bytes(original)
        changed=Sources(self.root)
        self.assert_memberships(changed)
        self.assertEqual(changed.catalog.path,native)
        self.assertEqual(native.read_bytes(),original)
        self.assertEqual(changed.catalog.digest,hashlib.sha256(original).hexdigest())
        self.assertIn('native:custom',self.groups(changed))
        self.assertIn('native:custom:dik', {r['id'] for r in self.groups(changed)[PRODUCTION]['repositories']})
        self.assertEqual(changed.catalog.public()['unique_repositories'],108)

if __name__=='__main__': unittest.main()
