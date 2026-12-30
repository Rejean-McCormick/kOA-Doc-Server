import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from koa_docserver.c0_scope import C0, official_code_scope


class UnknownC0RootsTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name).resolve()
        self.base = self.root / C0
        self.base.mkdir(parents=True)
        (self.root / 'known').mkdir()
        self.write('repositories.json', [self.row('Known', r'C:\mycode\known')])

    @staticmethod
    def row(name, path, **kwargs):
        return {'github_repo': 'owner/'+name, 'local_root': path, **kwargs}

    def write(self, name, rows):
        formats = {'additional-repositories.v1.json': 'koa.additional-repository-inventory.v1',
                   'companion-tools.v1.json': 'koa.ecosystem.companion-tools.v1'}
        data = {'format': formats[name], 'repositories': rows} if name in formats else rows
        p = self.base / name
        p.write_text(json.dumps(data), encoding='utf-8')
        return p

    def additional(self, rows):
        return self.write('additional-repositories.v1.json', rows)

    def test_two_identity_only_declarations_preserve_known_roots_and_hashes(self):
        (self.root / 'Kamel').mkdir()  # even a plausible local directory must not be inferred
        (self.root / 'Inkuisite').mkdir()
        (self.root / 'extra').mkdir()
        p = self.additional([
            self.row('Kamel', 'Unknown', status='user_declared_identity_snapshot_observed'),
            self.row('Inkuisite', 'Unknown', status='github_verified_local_origin_unverified'),
            self.row('Extra', r'C:\mycode\extra')])
        before = p.read_bytes()
        plan = official_code_scope(self.root)
        self.assertEqual([x['id'] for x in plan['code']], ['Known', 'Extra'])
        self.assertEqual([x['id'] for x in plan['missing']], ['Kamel', 'Inkuisite'])
        for r in plan['missing']:
            self.assertEqual(r['reason'], 'LOCAL_ROOT_UNKNOWN')
            self.assertEqual(r['paths'], [])
            self.assertNotIn('root', r)
        self.assertEqual(p.read_bytes(), before)
        self.assertEqual(plan['authority']['sha256'][p.name], hashlib.sha256(before).hexdigest())
        self.assertEqual(official_code_scope(self.root), plan)

    def test_unknown_is_not_allowed_in_primary_or_companion(self):
        self.write('companion-tools.v1.json', [self.row('Companion', 'Unknown')])
        with self.assertRaises(ValueError): official_code_scope(self.root)
        (self.base / 'companion-tools.v1.json').unlink()
        self.write('repositories.json', [self.row('Known', 'Unknown')])
        with self.assertRaises(ValueError): official_code_scope(self.root)

    def test_malformed_supplemental_rows_still_fail_closed(self):
        for row in (self.row('Bad', 'unknown'), self.row('Bad', ''), self.row('Bad', None),
                    self.row('Bad', r'C:\other\bad'), self.row('Bad', r'C:\mycode\..\bad'),
                    self.row('Bad', r'C:\mycode\_references\bad'),
                    {'github_repo': 'bad identity', 'local_root': 'Unknown'},
                    {'github_repo': 'owner/Bad'}):
            with self.subTest(row=row):
                self.additional([row])
                with self.assertRaises(ValueError): official_code_scope(self.root)

    def test_duplicate_identity_still_refused_including_unknown(self):
        self.additional([self.row('known', 'Unknown')])
        with self.assertRaisesRegex(ValueError, 'Duplicate C0 repository identity'):
            official_code_scope(self.root)

    def test_unknown_is_distinct_from_missing_declared_path(self):
        self.additional([self.row('A', 'Unknown'), self.row('B', r'C:\mycode\absent')])
        plan = official_code_scope(self.root)
        a, b = plan['missing']
        self.assertEqual(a['paths'], [])
        self.assertEqual(b['paths'], [str(self.root / 'absent')])
        self.assertNotIn('reason', b)


if __name__ == '__main__': unittest.main()
