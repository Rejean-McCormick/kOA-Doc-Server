"""Static contract guardrails for RepoSurveyor batch interface and endpoints."""
import unittest
from pathlib import Path
from koa_docserver.core import PROJECT

class BatchUIContractTests(unittest.TestCase):
    def test_every_ui_control_is_in_page(self):
        html=(PROJECT/'web/index.html').read_text(encoding='utf8')
        for name in ('batch-filter','batch-limit','batch-projects','batch-run','batch-retry',
                     'batch-select-visible','batch-select-all','batch-select-missing','batch-clear','batch-progress','batch-results',
                     'batch-reader','batch-reader-title','batch-info','batch-count','batch-total',
                     'batch-engine','batch-refresh'):
            with self.subTest(name=name):
                self.assertIn(f'id="{name}"',html)
        self.assertIn('<!-- RepoSurveyor Batch UI v1:',html)

    def test_missing_selection_keeps_current_profiles_out(self):
        frontend=(PROJECT/'web/surveyor-batch-ui.js').read_text(encoding='utf8')
        self.assertIn('if(row.available&&!row.has_current)selected.add(row.key)',frontend)
        self.assertIn('const displayName = row => row.label || row.key',frontend)

    def test_profile_only_reader_clears_previous_document(self):
        frontend=(PROJECT/'web/ai-docs-ui.js').read_text(encoding='utf8')
        self.assertIn('No bundled AI documents for this C0 project',frontend)
        self.assertIn('r.profile_only?"profile only"',frontend)

    def test_ui_and_server_have_static_assets_and_routes(self):
        server=(PROJECT/'koa_docserver/server.py').read_text(encoding='utf8')
        html=(PROJECT/'web/index.html').read_text(encoding='utf8')
        for file in ('surveyor-batch-ui.js','surveyor-batch.css'):
            self.assertIn('/'+file,html)
            self.assertIn('/'+file,server)
            self.assertTrue((PROJECT/'web'/file).is_file())
        for route in ('/api/survey/batch/catalog','/api/survey/batch','/api/survey/run'):
            self.assertIn(route,server)
        self.assertIn('app.survey_mutex',server)

    def test_browser_requires_confirmation_and_repo_limit(self):
        frontend=(PROJECT/'web/surveyor-batch-ui.js').read_text(encoding='utf8')
        backend=(PROJECT/'koa_docserver/batch_survey.py').read_text(encoding='utf8')
        self.assertIn('GENERATE REPOSURVEYOR BATCH',frontend)
        self.assertIn('GENERATE REPOSURVEYOR BATCH',backend)
        self.assertIn('ALL_BATCH = "all"',backend)
        self.assertIn('64_000_000',backend)
        self.assertIn('option value="all"', (PROJECT/'web/index.html').read_text(encoding='utf8'))
        self.assertIn("64_000_000 if filename=='survey.json'", (PROJECT/'koa_docserver/ai_docs.py').read_text(encoding='utf8'))
        self.assertIn('profiles-current', (PROJECT/'docs/09-REPOSURVEYOR.md').read_text(encoding='utf8'))

if __name__=='__main__':unittest.main()
