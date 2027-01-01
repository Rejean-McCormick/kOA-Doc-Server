"""Bounded, source-read-only RepoSurveyor batch and current-profile tests."""
from __future__ import annotations
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from koa_docserver.batch_survey import BatchSurveyRunner


class FakeDocs:
    def __init__(self, root, current):
        self.rows = {"Kompiler": {}, "kOA-Diag": {}, "Missing": {}}
        self.roots = {"Kompiler": root / "Kompiler", "kOA-Diag": root / "kOA-Diag"}
        self.current_root = current

    def root(self, key):
        value = self.roots.get(key)
        return value if value and value.is_dir() else None

    survey_root = root

    def profile_status(self, key):
        folder = self.current_root / key
        marker = folder / "CURRENT_PROFILE.json"
        if not marker.is_file():
            return {"available": False}
        try:
            data = json.loads(marker.read_text(encoding="utf8"))
            if data.get("format") != "koa.docs-ai.profile-current.v1" or data["key"] != key:
                return {"available": False}
            if set(data["files"]) != {"ENGINEERING_PROFILE.md", "AI_NAVIGATION_BRIEF.md", "survey.json", "PROFIL_INGENIERIE.md"}:
                return {"available": False}
            from koa_docserver.batch_survey import sha
            return {"available": all(sha((folder / n).read_bytes()) == h for n, h in data["files"].items())}
        except (OSError, ValueError, KeyError):
            return {"available": False}


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.workspace = self.base / "mycode"
        self.workspace.mkdir()
        for key in ("Kompiler", "kOA-Diag"):
            (self.workspace / key).mkdir()
        self.engine = self.workspace / "RepoSurveyor" / "RepoSurveyor_v1.0"
        (self.engine / "reposurveyor").mkdir(parents=True)
        (self.engine / "reposurveyor" / "survey.py").write_text("# fake engine")
        self.docs = FakeDocs(self.workspace, self.base / "state")
        self.sources = type("SourcesStub", (), {"root": self.workspace})()
        self.runner = BatchSurveyRunner(self.sources, self.docs)
        self.mock_engine = patch("koa_docserver.batch_survey.surveyor_status",return_value={"available": True, "path": str(self.engine)})
        self.mock_engine.start()
        self.addCleanup(self.mock_engine.stop)
        self.serial = 0
        self.mock_subproc = patch("koa_docserver.batch_survey.subprocess.run",side_effect=self._simulate)
        self.mock_subproc.start()
        self.addCleanup(self.mock_subproc.stop)

    def _simulate(self, cmd, **kwargs):
        from subprocess import CompletedProcess
        out = Path(cmd[cmd.index("--out") + 1])
        self.serial += 1
        (out / "ENGINEERING_PROFILE.md").write_text(f"Engineering profile #{self.serial}",encoding="utf8")
        (out / "AI_NAVIGATION_BRIEF.md").write_text("AI navigation brief",encoding="utf8")
        (out / "survey.json").write_text(json.dumps({"project":"test"}),encoding="utf8")
        return CompletedProcess(cmd, 0, stdout="{}", stderr="")

    def wait(self):
        for _ in range(200):
            p = self.runner.public()
            if p["status"] != "RUNNING":return p
            time.sleep(0.02)
        self.fail("Batch never completed")

    def test_catalog_and_successful_batch(self):
        cat=self.runner.catalog()
        self.assertEqual(len(cat["projects"]),3)
        self.assertTrue(next(x for x in cat["projects"] if x["key"]=="Kompiler")["available"])
        self.runner.start(["Kompiler", "kOA-Diag"],5)
        result=self.wait()
        self.assertEqual(result["status"],"COMPLETED")
        self.assertEqual(result["generated"],2)
        self.assertEqual(result["failed"],0)
        self.assertFalse(result["promoted"])
        self.assertFalse(result["history"])
        for name in ("Kompiler", "kOA-Diag"):
            self.assertTrue(self.docs.profile_status(name)["available"])
            self.assertEqual((self.docs.current_root/name/"PROFIL_INGENIERIE.md").read_bytes(),
                             (self.docs.current_root/name/"ENGINEERING_PROFILE.md").read_bytes())
        self.assertFalse(any(x.is_dir() and x.name.startswith(".koa-surveyor-") for x in self.docs.current_root.iterdir()))

    def test_previous_current_is_replaced_without_history(self):
        self.runner.start(["Kompiler"],5);self.wait()
        first=(self.docs.current_root/"Kompiler"/"ENGINEERING_PROFILE.md").read_text()
        self.runner.start(["Kompiler"],5);self.wait()
        self.assertNotEqual((self.docs.current_root/"Kompiler"/"ENGINEERING_PROFILE.md").read_text(),first)
        self.assertTrue(self.docs.profile_status("Kompiler")["available"])
        self.assertEqual(sorted(x.name for x in self.docs.current_root.iterdir()),["Kompiler"])

    def test_failure_does_not_overwrite_current(self):
        self.runner.start(["Kompiler"],5);self.wait()
        previous=(self.docs.current_root/"Kompiler"/"CURRENT_PROFILE.json").read_bytes()
        def failed(*args,**kwargs):
            from subprocess import CompletedProcess
            return CompletedProcess(args[0],5,stderr="hidden private token")
        with patch("koa_docserver.batch_survey.subprocess.run",side_effect=failed):
            self.runner.start(["Kompiler"],5)
            status=self.wait()
        self.assertEqual(status["status"],"PARTIAL")
        self.assertEqual(status["failed"],1)
        self.assertNotIn("hidden private token",status["items"][0]["error"])
        self.assertEqual((self.docs.current_root/"Kompiler"/"CURRENT_PROFILE.json").read_bytes(),previous)

    def test_catalog_survives_unreadable_current_profile(self):
        # Real Docs AI can have a missing/invalid current-profile marker.
        # A per-project failure must not produce HTTP 404 for the catalog.
        original=self.docs.profile_status
        def profile_status(key):
            if key == "Kompiler":
                raise FileNotFoundError("Projet IA inconnu")
            return original(key)
        with patch.object(self.docs,"profile_status",side_effect=profile_status):
            catalog=self.runner.catalog()
        self.assertEqual(len(catalog["projects"]),3)
        repo=next(x for x in catalog["projects"] if x["key"]=="Kompiler")
        self.assertTrue(repo["available"])
        self.assertFalse(repo["has_current"])
        self.assertIn("kOA-Diag",[x["key"] for x in catalog["projects"]])

    def test_catalog_survives_invalid_current_profile_metadata(self):
        with patch.object(self.docs,"profile_status",side_effect=ValueError("Invalid profile marker")):
            catalog=self.runner.catalog()
        self.assertEqual(len(catalog["projects"]),3)
        self.assertFalse(any(x["has_current"] for x in catalog["projects"]))

    def test_catalog_is_read_only_even_when_profile_lookup_fails(self):
        folder=self.docs.current_root/"Kompiler"
        folder.mkdir(parents=True)
        marker=folder/"CURRENT_PROFILE.json"
        marker.write_text("{not JSON}")
        before=marker.read_bytes()
        with patch.object(self.docs,"profile_status",side_effect=FileNotFoundError("Projet IA inconnu")):
            self.runner.catalog()
        self.assertEqual(marker.read_bytes(),before)

    def test_all_available_batch_no_fixed_twenty_limit(self):
        for i in range(83):
            key=f"Extra-{i}"
            (self.workspace/key).mkdir()
            self.docs.rows[key]={}
            self.docs.roots[key]=self.workspace/key
        self.assertEqual(self.runner.catalog()["max_batch"],85)
        self.assertIn("all",self.runner.catalog()["limit_options"])
        keys=[k for k in self.docs.rows if k!="Missing"]
        self.runner.start(keys,"all")
        result=self.wait()
        self.assertEqual(result["requested"],85)
        self.assertEqual(result["generated"],85)
        self.assertEqual(result["failed"],0)
        self.assertEqual(result["status"],"COMPLETED")

    def test_all_batch_rejects_unknown_and_excess(self):
        with self.assertRaises(ValueError):
            self.runner.start(["Kompiler", "unknown"], "all")
        with self.assertRaises(ValueError):
            self.runner.start(["Kompiler"]*99, "all")
        with self.assertRaises(ValueError):
            self.runner.start(["Kompiler"], True)
        with self.assertRaises(ValueError):
            self.runner.start(["Kompiler"], "ALL")

    def test_native_json_larger_than_old_ten_mb_limit_is_accepted(self):
        from subprocess import CompletedProcess
        def large(cmd, **kwargs):
            out = Path(cmd[cmd.index("--out")+1])
            (out/"ENGINEERING_PROFILE.md").write_text("Engineering profile", encoding="utf8")
            (out/"AI_NAVIGATION_BRIEF.md").write_text("AI navigation", encoding="utf8")
            (out/"survey.json").write_text('{"details":"'+("x"*10_050_000)+'"}',encoding="utf8")
            return CompletedProcess(cmd,0,stdout="{}",stderr="")
        with patch("koa_docserver.batch_survey.subprocess.run",side_effect=large):
            self.runner.start(["Kompiler"],5)
            result=self.wait()
        self.assertEqual(result["status"],"COMPLETED")
        self.assertEqual(result["generated"],1)
        self.assertGreater((self.docs.current_root/"Kompiler"/"survey.json").stat().st_size,10_000_000)
        self.assertTrue(self.docs.profile_status("Kompiler")["available"])

    def test_doc_server_cannot_bypass_authorized_root(self):
        key="kOA-Doc-Server"
        self.docs.rows[key]={}
        self.assertIsNone(self.runner._project(key))
        app=self.workspace/"DocServer"/"kOA-Doc-Server"
        (app/"koa_docserver").mkdir(parents=True)
        (app/"DOC_SERVER.pyw").write_text("# bootstrap")
        (app/"koa_docserver"/"server.py").write_text("# server")
        self.assertIsNone(self.runner._project(key))
        self.docs.roots[key]=app
        self.assertEqual(self.runner._project(key),app.resolve())

    def test_survey_json_size_is_64_megabytes(self):
        from koa_docserver.batch_survey import REPORT_LIMITS
        self.assertEqual(REPORT_LIMITS["survey.json"],64_000_000)
        self.assertEqual(REPORT_LIMITS["ENGINEERING_PROFILE.md"],1_000_000)

    def test_oversized_report_error_shows_actual_size(self):
        from koa_docserver.batch_survey import REPORT_LIMITS
        from unittest.mock import patch
        original_limit=REPORT_LIMITS["survey.json"]
        try:
            REPORT_LIMITS["survey.json"]=9
            self.runner.start(["Kompiler"],5)
            data=self.wait()
        finally:
            REPORT_LIMITS["survey.json"]=original_limit
        self.assertEqual(data["failed"],1)
        self.assertIn("Oversized output: survey.json",data["items"][0]["error"])
        self.assertIn("bytes",data["items"][0]["error"])

    def test_unknown_missing_duplicate_and_oversized_requests(self):
        for keys,limit in [(["Kompiler","Kompiler"],5), (["Missing"],5), (["../secret"],5),
                           (["Kompiler"],3), ([],5), (["Kompiler"]*21,20)]:
            with self.subTest(keys=keys,limit=limit),self.assertRaises(ValueError):
                self.runner.start(keys,limit)
        self.assertEqual(self.runner.public()["status"],"IDLE")

    def test_missing_engine(self):
        with patch("koa_docserver.batch_survey.surveyor_status",return_value={"available":False}):
            with self.assertRaises(FileNotFoundError):
                self.runner.start(["Kompiler"],5)

    def test_refuses_invalid_existing_folder(self):
        folder=self.docs.current_root/"Kompiler"
        folder.mkdir(parents=True)
        (folder/"untracked.txt").write_text("KEEP ME")
        self.runner.start(["Kompiler"],5)
        data=self.wait()
        self.assertEqual(data["failed"],1)
        self.assertEqual((folder/"untracked.txt").read_text(),"KEEP ME")

    def test_refuses_output_inside_owner_workspace(self):
        self.docs.current_root=self.workspace/"current"
        with self.assertRaisesRegex(ValueError,"outside|must not"):
            self.runner.start(["Kompiler"],5)


if __name__=="__main__":unittest.main()
