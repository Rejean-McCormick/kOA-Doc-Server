"""Integration tests for snapshot paths and native RepoSurveyor, on isolated fixtures."""
from __future__ import annotations
import hashlib
import io
import json
import tempfile
import time
import unittest
import urllib.request
import zipfile
from pathlib import Path
from koa_docserver.core import DATA, Sources, windows_rebase, load_snapshot_index
from koa_docserver.exporter import build_export
from koa_docserver.smartdump_import import parse_smartdump
from koa_docserver.surveyor import SurveyRunner, surveyor_status


class SmartDumpTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/'mycode';self.root.mkdir()
        self.data=Path(self.temp.name)/'out'
        self.s=Sources(self.root,self.data)

    def test_all_81_declarations_and_categories(self):
        self.assertEqual(self.s.snapshot_meta['projects'],81)
        self.assertEqual(len(self.s.catalog.categories),15)
        self.assertEqual(len(self.s.catalog.repo_by_id),125)
        self.assertEqual(len(next(c for c in self.s.catalog.categories if c['id']=='koa:docscope:smartdump-supplementary')['repositories']),22)
        seen={r['snapshot_key'] for r in self.s.snapshot_index.values()}
        self.assertIn('RepoSurveyor',seen)
        self.assertIn('Atelier-Images',seen)
        self.assertIn('Konnaxion',seen)
        self.assertIn('KorDiag',seen)
        self.assertIn('UCKK_SecurityDiag',seen)

    def test_smartdump_path_overrides_stale_c0(self):
        registry=self.s.registry
        r=registry.status('Rejean-McCormick/Akor')
        self.assertEqual(r['declared_location'],r'C:\mycode\Ekole\Akor')
        self.assertFalse(r['present'])
        expected=self.root/'Ekole'/'Akor'
        expected.mkdir(parents=True)
        self.assertEqual(registry.resolve('Rejean-McCormick/Akor'),expected)
        self.assertTrue(registry.status('Rejean-McCormick/Akor')['present'])

    def test_all_snapshots_are_selectable_and_exportable(self):
        snap=self.s.snapshot_index
        for row in snap.values():
            loc=windows_rebase(row['local_root'],self.root)
            loc.mkdir(parents=True,exist_ok=True)
            (loc/'README.md').write_text('# '+row['snapshot_key']+'\nLocal source',encoding='utf8')
        # 81 retained projects are linked to a full_name and selectable id
        all_ids=[rid for rid,entry in self.s.catalog.repo_by_id.items()
                 if entry['full_name'].casefold() in snap]
        self.assertEqual(len(all_ids),81)
        for rid in all_ids:
            self.assertTrue(self.s.registry.status(self.s.catalog.repo_by_id[rid]['full_name'])['present'])
        r=build_export({'repositories':all_ids,'max_mb':5},self.s,self.data)
        with zipfile.ZipFile(r['path']) as z:
            m=json.loads(z.read('MANIFEST.json'))
            self.assertEqual(m['summary']['included_files'],81)
            self.assertEqual(m['summary']['status'],'COMPLETE')
            self.assertEqual(len(m['repositories']),81)
            for item in m['files']:
                self.assertEqual(item['sha256'],hashlib.sha256(z.read(item['archive_path'])).hexdigest())

    def test_import_only_indexes_and_ignores_code_zip(self):
        outer=Path(self.temp.name)/'new.zip'
        index='SMART DUMPER INDEX\ngenerated_at: 2026-11-20T22:55:00\nsource_root: C:\\mycode\\Demo\\Demo\nfile_count: 2\nzip_file: Demo_Code_snapshot.zip\n'
        with zipfile.ZipFile(outer,'w') as z:
            z.writestr('SmartDump/Demo_Index_Code_snapshot.txt',index)
            z.writestr('SmartDump/Demo_Code_snapshot.zip',b'UNTRUSTED-EXECUTABLE-CONTENT')
        previous=json.loads((DATA/'smartdump-roots.v1.json').read_text())
        result=parse_smartdump(outer,previous)
        self.assertEqual(result['imported_count'],1)
        self.assertEqual(len(result['projects']),82)
        self.assertIn('Demo', [r['snapshot_key'] for r in result['projects']])
        self.assertFalse((self.root/'Demo').exists())
        out=self.data/'smartdump-roots.v1.json';out.parent.mkdir(parents=True)
        out.write_text(json.dumps(result),encoding='utf8')
        changed=Sources(self.root,self.data)
        self.assertEqual(len(changed.snapshot_index),82)
        self.assertEqual(len(next(c for c in changed.catalog.categories if c['id']=='koa:docscope:smartdump-supplementary')['repositories']),23)

    def test_import_rejects_traversal_root(self):
        for root in (r'C:\mycode\..\private',r'D:\other\project'):
            outer=Path(self.temp.name)/'invalid.zip'
            with zipfile.ZipFile(outer,'w') as z:
                z.writestr('Dump/Z_Index_Code_snapshot.txt',f'source_root: {root}\nfile_count: 1\n')
            with self.assertRaises(ValueError):parse_smartdump(outer)

    def test_surveyor_optional_when_not_installed(self):
        self.assertFalse(surveyor_status(self.s)['available'])
        r=next(iter(self.s.catalog.repo_by_id))
        with self.assertRaises(FileNotFoundError):SurveyRunner(self.s,self.data).start(r)

    def test_surveyor_detects_versioned_zip_installation(self):
        # SmartDump points to the vestibule, not necessarily the code root.
        vestibule=self.root/'RepoSurveyor'
        engine=vestibule/'RepoSurveyor_v1.0'
        entry=engine/'reposurveyor'/'survey.py'
        entry.parent.mkdir(parents=True)
        entry.write_text('# owner engine fixture\n',encoding='utf-8')
        self.assertEqual(self.s.registry.resolve('LocalSnapshot/RepoSurveyor'),vestibule)
        observed=surveyor_status(self.s)
        self.assertTrue(observed['available'])
        self.assertEqual(Path(observed['path']),engine.resolve())
        self.assertFalse(observed['writes_to_owner_repo'])
        self.assertTrue(observed['not_a_maturity_score'])

    def test_surveyor_rejects_only_a_vestibule_without_engine(self):
        vestibule=self.root/'RepoSurveyor'
        (vestibule/'RepoSurveyor_v1.0'/'docs'/'ai').mkdir(parents=True)
        (vestibule/'RepoSurveyor_v1.0'/'docs'/'ai'/'INDEX.md').write_text('Documentation only')
        self.assertFalse(surveyor_status(self.s)['available'])

    def test_surveyor_prefers_direct_engine_over_nested_engine(self):
        base=self.root/'RepoSurveyor'
        for engine in (base,base/'RepoSurveyor_v1.0'):
            entry=engine/'reposurveyor'/'survey.py'
            entry.parent.mkdir(parents=True,exist_ok=True)
            entry.write_text('# owner engine fixture\n')
        self.assertEqual(Path(surveyor_status(self.s)['path']),base.resolve())

    def test_native_surveyor_engine_on_small_project(self):
        # This test uses the uploaded RepoSurveyor v1.0 code, without copying it into Doc Server.
        path=Path('/mnt/data/RepoSurveyor_v1.0.zip')
        if not path.is_file():self.skipTest('RepoSurveyor fixture unavailable')
        engine=self.root/'RepoSurveyor';engine.mkdir()
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                if info.filename.startswith('RepoSurveyor_v1.0/reposurveyor/') and info.filename.endswith('.py'):
                    rel=Path(info.filename).relative_to('RepoSurveyor_v1.0')
                    f=engine/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(z.read(info))
        project=self.root/'Ekole'/'Akor';project.mkdir(parents=True)
        (project/'README.md').write_text('# Akor\nOwner documentation',encoding='utf8')
        (project/'foo.py').write_text('def main():\n    return 2\n',encoding='utf8')
        (project/'AGENTS.md').write_text('Follow docs and tests\n',encoding='utf8')
        original={p.name:p.read_bytes() for p in project.iterdir()}
        self.s=Sources(self.root,self.data)
        self.assertTrue(surveyor_status(self.s)['available'])
        rid=next(r for r,e in self.s.catalog.repo_by_id.items() if e['full_name'].endswith('/Akor'))
        runner=SurveyRunner(self.s,self.data/'reposurveyor')
        job=runner.start(rid)
        final=None
        for _ in range(150):
            final=runner.public(job['id'])
            if final['status']!='RUNNING':break
            time.sleep(0.1)
        self.assertEqual(final['status'],'SUCCESS',final.get('error'))
        archive=runner.archive(job['id'])
        with zipfile.ZipFile(archive) as z:
            self.assertTrue({'AI_NAVIGATION_BRIEF.md','ENGINEERING_PROFILE.md','survey.json','SURVEY_SUMMARY.json'}.issubset(z.namelist()))
            summary=json.loads(z.read('SURVEY_SUMMARY.json'))
            self.assertEqual(summary['counts']['source_files'],1)
            self.assertFalse(summary['promoted'])
        self.assertEqual(original,{p.name:p.read_bytes() for p in project.iterdir()})


if __name__=='__main__': unittest.main()
