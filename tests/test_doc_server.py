"""Isolated regression tests. No kOA Windows repository writes."""
from __future__ import annotations
import hashlib
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from koa_docserver.core import Catalog, Registry, Sources, enumerate_documents, read_document, windows_rebase
from koa_docserver.exporter import build_export, check_export_request
from koa_docserver.integrations import framework_status, diagnostic_status, validate_kompiler_query
from koa_docserver.server import create_server


class ProductTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "mycode"
        self.root.mkdir()
        self.outputs = Path(self.temp.name) / "out"
        self.portal = self.root / "HomePage" / "docs-initkoa-org"
        (self.portal / "docs").mkdir(parents=True)
        (self.portal / "docs" / "index.md").write_text("# Portail\nContenu source", encoding="utf-8")
        (self.portal / "README.md").write_text("# README", encoding="utf-8")
        (self.portal / "docs" / "private").mkdir()
        (self.portal / "docs" / "private" / "credentials.json").write_text('{"secret":"x"}', encoding="utf-8")
        (self.portal / "docs" / "backup").mkdir()
        (self.portal / "docs" / "backup" / "history.md").write_text("Do not include", encoding="utf-8")
        self.s = Sources(self.root)
        self.portal_id = next(rid for rid,r in self.s.catalog.repo_by_id.items() if r["full_name"].endswith("/initkoa-docs"))

    def test_catalog_has_15_categories_with_81_snapshots_and_54_inventory(self):
        self.assertEqual(len(self.s.catalog.categories),15)
        self.assertEqual(len(self.s.catalog.repo_by_id),125)
        self.assertEqual(len(self.s.registry.inventory),54)
        self.assertIn("Rejean-McCormick/Klinik", {r["full_name"] for r in self.s.catalog.repo_by_id.values()})
        self.assertIn("rejean-mccormick/klinik", self.s.registry.inventory)
        self.assertEqual(len(next(c for c in self.s.catalog.categories if c["id"] == "koa:docscope:portefeuille-c0")["repositories"]),54)

    def test_catalog_prefers_local_v071(self):
        native = self.root / "Kristal" / "locals" / "Kristal-kOA-Ecosystem" / "views" / "doc-server"
        native.mkdir(parents=True)
        native.joinpath("catalog.v1.json").write_text(self.s.catalog.fallback.read_text(encoding="utf-8"),encoding="utf-8")
        self.assertEqual(Catalog(self.root).path, native / "catalog.v1.json")

    def test_invalid_local_catalog_uses_safe_fallback(self):
        native = self.root / "Kristal" / "locals" / "Kristal-kOA-Ecosystem" / "views" / "doc-server"
        native.mkdir(parents=True)
        native.joinpath("catalog.v1.json").write_text("{bad json",encoding="utf-8")
        model = Catalog(self.root)
        self.assertEqual(model.path, model.fallback)
        self.assertTrue(model.warning)

    def test_oversized_document_is_reported_and_excluded(self):
        huge = self.portal / "docs" / "large.json"
        huge.write_bytes(b"0" * (2 * 1024 * 1024 + 1))
        docs = self.s.docs(self.portal_id, "technical")
        self.assertNotIn("docs/large.json", {x["path"] for x in docs})
        result=build_export({"repositories":[self.portal_id],"context":False,"profile":"technical","compression":"fast","max_mb":5},self.s,self.outputs)
        with zipfile.ZipFile(result["path"]) as z:
            manifest=json.loads(z.read("MANIFEST.json"))
        self.assertEqual(manifest["summary"]["status"],"PARTIAL")
        self.assertTrue(any(x["reason"]=="OVERSIZE" for x in manifest["skipped"]))

    def test_windows_rebasing(self):
        self.assertEqual(windows_rebase(r"C:\mycode\HomePage\docs-initkoa-org", self.root), self.portal)

    def test_portal_local_resolution(self):
        self.assertEqual(self.s.registry.resolve("Rejean-McCormick/initkoa-docs"),self.portal)
        self.assertFalse(self.s.registry.status("Rejean-McCormick/Kristal-Manager")["present"])

    def test_each_root_document_counted_once(self):
        docs = self.s.docs(self.portal_id, 'technical')
        names = [d['path'] for d in docs]
        self.assertEqual(len(names), len(set(name.casefold() for name in names)))
        self.assertEqual(len(names), 2)

    def test_documents_exclude_private_and_backups(self):
        docs=self.s.docs(self.portal_id, "technical")
        paths={d["path"] for d in docs}
        self.assertIn("docs/index.md",paths)
        self.assertIn("README.md",paths)
        self.assertNotIn("docs/private/credentials.json",paths)
        self.assertNotIn("docs/backup/history.md",paths)

    def test_traversal_denied(self):
        for rel in ["../secrets.md", "docs/../../unsafe.md", "C:/windows/win.ini", "docs\\index.md"]:
            with self.assertRaises((ValueError,FileNotFoundError)):
                self.s.document(self.portal_id,rel,"technical")

    def test_symlink_denied(self):
        external=Path(self.temp.name)/"external.md"
        external.write_text("private", encoding="utf-8")
        link=self.portal/"docs"/"external.md"
        try:link.symlink_to(external)
        except OSError:self.skipTest("Symlinks unavailable")
        self.assertNotIn("docs/external.md",{d["path"] for d in self.s.docs(self.portal_id)})
        with self.assertRaises(FileNotFoundError):
            self.s.document(self.portal_id,"docs/external.md","technical")

    def test_export_manifest_hashes_and_missing(self):
        id_missing=next(rid for rid,r in self.s.catalog.repo_by_id.items() if r["full_name"].endswith("/Kristal-Manager"))
        result=build_export({"repositories":[self.portal_id,self.portal_id,id_missing],"context":False,"profile":"technical","compression":"store","max_mb":5},self.s,self.outputs)
        with zipfile.ZipFile(result["path"]) as z:
            manifest=json.loads(z.read("MANIFEST.json"));selection=json.loads(z.read("SELECTION.json"))
            self.assertEqual(manifest["summary"]["included_files"],2)
            self.assertEqual(manifest["summary"]["missing_repositories"],1)
            self.assertEqual(manifest["summary"]["status"],"PARTIAL")
            self.assertFalse(manifest["evidence_promoted"])
            self.assertEqual(len(selection["repositories"]),2)
            for f in manifest["files"]:
                self.assertEqual(hashlib.sha256(z.read(f["archive_path"])).hexdigest(),f["sha256"])
                self.assertNotIn("C:\\",f["archive_path"])
            self.assertNotIn("credentials.json","\n".join(z.namelist()))

    def test_ia_context_is_explicitly_not_kompiler(self):
        r=build_export({"repositories":[self.portal_id],"profile":"essential","compression":"fast","context":True,"max_mb":5},self.s,self.outputs)
        with zipfile.ZipFile(r["path"]) as z:
            pack=json.loads(z.read("CONTEXT_MANIFEST.json"))
            self.assertTrue(pack["not_kompiler_context_pack"])
            self.assertIn("Contenu source",z.read("CONTEXT.md").decode())

    def test_export_validation_rejects_bad_fields(self):
        cases=[{"repositories":[]},{"repositories":["unknown"]},{"repositories":[self.portal_id],"max_mb":900},{"repositories":[self.portal_id],"profile":"all-code"},{"repositories":[self.portal_id],"context":"yes"}]
        for x in cases:
            with self.subTest(x=x),self.assertRaises(ValueError):check_export_request(x,self.s)

    def test_framework_optional_and_nonblocking(self):
        status=framework_status(self.s)
        self.assertEqual(status["status"],"ABSENT")
        self.assertTrue(status["optional"])
        self.assertFalse(status["blocks_exports"])
        root=self.root/"Kristal"/"Kristal-Framework"
        (root/"schemas"/"v11").mkdir(parents=True)
        (root/"VERSION").write_text("11.0.0-draft.4",encoding="utf-8")
        self.assertEqual(framework_status(self.s)["status"],"DISPONIBLE")

    def test_diagnostic_summary_read_only(self):
        loc=self.root/"kOA_Digital_Ecosystem"/"kOA-Diag"/"reports"/"Diagnostic-kOA-Digital-Ecosystem"/"latest"
        loc.mkdir(parents=True)
        (loc/"summary.json").write_text(json.dumps({"verdict":"PARTIAL","coverage":{"inventory":{"present":55,"declared":55,"oversized_files":10},"boundary_evidence":{"required_proven":0,"required":4}}}),encoding="utf-8")
        result=diagnostic_status(self.s)
        self.assertEqual(result["koadiag"]["latest"]["verdict"],"PARTIAL")
        self.assertFalse(result["evidence_promoted"])

    def test_kompiler_rejects_non_read(self):
        base={"protocol":"kompiler.query","version":"1.1","operations":[{"target":"Local","operation":"read"}]}
        self.assertEqual(validate_kompiler_query(base),base)
        for op in ("write","delete","execute","scan"):
            base["operations"][0]["operation"]=op
            with self.assertRaises(ValueError):validate_kompiler_query(base)

    def test_http_service_and_csrf(self):
        server,app=create_server(self.root,self.outputs,0)
        t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        self.addCleanup(lambda:(server.shutdown(),server.server_close(),t.join(timeout=3)))
        base=f"http://127.0.0.1:{server.server_port}"
        with urllib.request.urlopen(base+"/api/state",timeout=8) as r:
            result=json.loads(r.read())
            self.assertEqual(result["catalog"]["unique_repositories"],125)
        data=json.dumps({"repositories":[self.portal_id],"max_mb":5}).encode()
        req=urllib.request.Request(base+"/api/export",data=data,headers={"Content-Type":"application/json"},method="POST")
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req,timeout=8)
        self.assertEqual(ctx.exception.code,403)
        req=urllib.request.Request(base+"/api/export",data=data,headers={"Content-Type":"application/json","X-KOA-CSRF":app.csrf},method="POST")
        with urllib.request.urlopen(req,timeout=8) as r:
            body=json.loads(r.read())
            self.assertEqual(body["summary"]["included_files"],2)
        with urllib.request.urlopen(base+body["download_url"],timeout=8) as r:
            self.assertEqual(r.headers.get_content_type(),"application/zip")
            self.assertGreater(len(r.read()),100)

if __name__=="__main__":unittest.main()
