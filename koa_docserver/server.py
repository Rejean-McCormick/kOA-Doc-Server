"""Loopback-only JSON API and static interface. No external server dependencies."""
from __future__ import annotations
import hmac
import json
import mimetypes
import re
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from . import __version__
from .core import PROJECT, Sources
from .exporter import build_export
from .surveyor import SurveyRunner, surveyor_status
from .batch_survey import BatchSurveyRunner
from .wikis import WikiManager
from .wiki_library import LocalWikiLibrary
from .structured_export import StructuredExportManager
from .ai_docs import AIDocsLibrary
from .smartdump_delivery import SmartDumpDelivery
from .unified_export import UnifiedExports
from .core import hidden_project
from .integrations import DiagnosticsRunner, diagnostic_status, framework_status, kompiler_status, kompiler_capabilities, kompiler_run

MAX_POST_BYTES = 110_000
STATIC_FILES = {"/unified-export-ui.js": "unified-export-ui.js", "/smartdump-delivery-ui.js": "smartdump-delivery-ui.js", "/": "index.html", "/index.html": "index.html", "/app.css": "app.css", "/app.js": "app.js", "/logo.svg": "logo.svg", "/surveyor-ui.js": "surveyor-ui.js", "/wiki-ui.js": "wiki-ui.js", "/ai-docs-ui.js": "ai-docs-ui.js", "/surveyor-batch-ui.js": "surveyor-batch-ui.js", "/surveyor-batch.css": "surveyor-batch.css", "/wiki-library-ui.js": "wiki-library-ui.js", "/wiki-library.css": "wiki-library.css", "/structured-export-ui.js": "structured-export-ui.js", "/structured-export.css": "structured-export.css"}
GUIDES = {
    "smartdump_delivery": "docs/13-SMARTDUMP-DELIVERY.md",
    "overview": "README.md",
    "architecture": "docs/01-ARCHITECTURE.md",
    "framework": "docs/02-STANDARD-KRISTAL-FRAMEWORK-V11.md",
    "portal": "docs/03-PORTAIL-ET-CONTEXT-PACKS.md",
    "api": "docs/04-CONTRATS-API-ET-EXPORTS.md",
    "diagnostics": "docs/05-DIAGNOSTICS-ET-PREUVES.md",
    "operations": "docs/06-OPERATIONS-SECURITE.md",
    "validation": "docs/07-VALIDATION.md",
    "inventory": "docs/08-SMARTDUMP-INVENTAIRE.md",
    "surveyor": "docs/09-REPOSURVEYOR.md",
    "wikis": "docs/11-WIKIS-ET-MIROIRS.md",
    "ai_docs": "docs/12-DOCUMENTATION-IA-CUMULATIVE.md",
}


class Application:
    def __init__(self, root: Path, data_dir: Path):
        self.sources = Sources(root, data_dir)
        self.data_dir = data_dir
        self.export_dir = data_dir / "exports"
        self.jobs_dir = data_dir / "kompiler"
        self.runner = DiagnosticsRunner(self.sources)
        self.survey_runner = SurveyRunner(self.sources, data_dir / "reposurveyor")
        self.wikis = WikiManager(self.sources, data_dir)
        self.local_wikis = LocalWikiLibrary(self.sources, self.export_dir)
        self.ai_docs = AIDocsLibrary(self.sources.root)
        self.survey_mutex = threading.Lock()
        self.survey_batch = BatchSurveyRunner(self.sources, self.ai_docs)
        self.csrf = secrets.token_urlsafe(32)
        self.exports: dict[str, Path] = {}
        self.structured_exports = StructuredExportManager(self.sources, self.local_wikis, self.export_dir, self.exports)
        self.smartdump_delivery = SmartDumpDelivery(self.sources,self.local_wikis,self.export_dir,self.exports)
        self.unified_exports = UnifiedExports(self.export_dir,self.exports,self.sources.root)

    def state(self) -> dict:
        catalog = self.sources.catalog.public()
        statuses = {}
        for rid, row in self.sources.catalog.repo_by_id.items():
            if not hidden_project(row["full_name"]):
                statuses[rid] = self.sources.registry.status(row["full_name"])
        return {
            "app_version": __version__, "name": "kOA Doc Server", "catalog": catalog,
            "repositories": statuses, "csrf": self.csrf,
            "explorer_groups": self.sources.explorer_groups.public(),
            "smartdump":self.sources.snapshot_meta, "surveyor":surveyor_status(self.sources),
            "wikis": self.wikis.summary(),
            "ai_docs": {"components":len(self.ai_docs.rows),"documents":len(self.ai_docs.manifest["files"]),"overlay_version":self.ai_docs.manifest["overlay_version"]},
            "framework": framework_status(self.sources),
            "kompiler": kompiler_status(self.sources),
            "portal": {"local": self.sources.registry.status("Rejean-McCormick/initkoa-docs"), "public_url": "https://docs.initkoa.org", "owner_repo": "Rejean-McCormick/initkoa-docs", "mode": "LOCAL_READ_ONLY"},
            "export_directory": str(self.export_dir),
            "maturity": "NOT_QUALIFIED", "evidence_promoted": False,
        }


def make_handler(app: Application):
    class Handler(BaseHTTPRequestHandler):
        server_version = f"kOA-DocServer/{__version__}"
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):
            # Do not log document contents or query strings.
            print(f"[local] {self.client_address[0]} " + (fmt % args).split("?")[0], flush=True)

        def _headers(self, code: int, content_type: str, length: int, extra: dict | None = None):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(length))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            if extra:
                for name, value in extra.items():
                    self.send_header(name, value)
            self.end_headers()

        def _send_bytes(self, data: bytes, kind="application/json; charset=utf-8", status=200, extra=None):
            self._headers(status, kind, len(data), extra)
            self.wfile.write(data)

        def _json(self, data, status=200):
            self._send_bytes(json.dumps(data, ensure_ascii=False, separators=(",", ":"), default=str).encode("utf-8"), status=status)

        def _error(self, code: int, message: str):
            self._json({"error": message}, status=code)

        def _trusted(self) -> bool:
            if self.client_address[0] not in ("127.0.0.1", "::1"):
                self._error(403, "Remote connection denied")
                return False
            host = self.headers.get("Host", "")
            if host not in (f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"):
                self._error(403, "Invalid host")
                return False
            return True

        def _origin_ok(self) -> bool:
            origin = self.headers.get("Origin", "")
            valid = (f"http://127.0.0.1:{self.server.server_port}", f"http://localhost:{self.server.server_port}")
            if origin and origin not in valid:
                return False
            site = self.headers.get("Sec-Fetch-Site", "")
            return site not in ("cross-site",)

        def do_GET(self):
            if not self._trusted():
                return
            url = urlparse(self.path)
            path = url.path
            qs = parse_qs(url.query, keep_blank_values=False)
            def q(name: str, default: str = "") -> str:
                return qs.get(name, [default])[0][:800]
            try:
                if path in STATIC_FILES:
                    file = PROJECT / "web" / STATIC_FILES[path]
                    kind = {".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml"}.get(file.suffix, "application/octet-stream")
                    return self._send_bytes(file.read_bytes(), kind + "; charset=utf-8")
                if path == "/api/export/unified/sources":
                    return self._json(app.unified_exports.catalog())
                if path.startswith("/api/export/unified/jobs/"):
                    return self._json(app.unified_exports.public(path.rsplit("/",1)[-1]))
                if path == "/api/smartdump/profiles":
                    return self._json(app.smartdump_delivery.profiles())
                if path.startswith("/api/smartdump/jobs/"):
                    return self._json(app.smartdump_delivery.public(path.rsplit("/",1)[-1]))
                if path == "/api/explorer/groups":
                    return self._json(app.sources.explorer_groups.public())
                if path == "/api/state":
                    return self._json(app.state())
                if path == "/api/documents":
                    rid, profile, search = q("repo"), q("profile", "technical"), q("q").casefold()
                    rows = app.sources.docs(rid, profile)
                    filtered = [x for x in rows if search in x["path"].casefold()]
                    return self._json({"repo": rid, "total": len(filtered), "documents": filtered[:400], "truncated": len(filtered) > 400})
                if path == "/api/document":
                    return self._json(app.sources.document(q("repo"), q("path"), q("profile", "technical")))
                if path == "/api/diagnostics":
                    return self._json(diagnostic_status(app.sources))
                if path == "/api/framework":
                    return self._json(framework_status(app.sources))
                if path == "/api/survey/batch/catalog":
                    return self._json(app.survey_batch.catalog())
                if path == "/api/survey/batch":
                    return self._json(app.survey_batch.public())
                if path.startswith("/api/survey/batch/"):
                    return self._json(app.survey_batch.public(path[len("/api/survey/batch/"):]))
                if path == "/api/survey":
                    return self._json(surveyor_status(app.sources))
                if path.startswith("/api/survey/jobs/"):
                    match = re.fullmatch(r"/api/survey/jobs/([0-9a-f-]{36})/content", path)
                    if match:
                        return self._json(app.survey_runner.content(match.group(1), q("kind")))
                    return self._json(app.survey_runner.public(path[len("/api/survey/jobs/"):]))
                if path == "/api/ai-docs":
                    return self._json(app.ai_docs.summary())
                if path == "/api/ai-docs/documents":
                    return self._json(app.ai_docs.documents(q("key")))
                if path == "/api/ai-docs/content":
                    return self._json(app.ai_docs.content(q("key"),q("path"),q("origin","proposal")))
                if path == "/api/ai-docs/profile":
                    return self._json(app.ai_docs.profile_content(q("key"),q("kind")))
                if path.startswith("/api/export/structured/"):
                    return self._json(app.structured_exports.public(path.rsplit("/",1)[-1]))
                if path == "/api/wikis/local-catalog":
                    return self._json(app.local_wikis.catalog(refresh=q("refresh")=="1"))
                if path == "/api/wikis/local-pages":
                    return self._json(app.local_wikis.pages(q("id")))
                if path == "/api/wikis/local-page":
                    return self._json(app.local_wikis.page(q("id"),q("name")))
                if path == "/api/wikis":
                    return self._json(app.wikis.summary())
                if path == "/api/wikis/pages":
                    return self._json(app.wikis.pages(q("repo"), q("origin", "local")))
                if path == "/api/wikis/page":
                    return self._json(app.wikis.page(q("repo"), q("name"), q("origin", "local")))
                if path.startswith("/api/survey/download/"):
                    ticket = path[len("/api/survey/download/"):]
                    file = app.survey_runner.archive(ticket)
                    self._headers(200,"application/zip",file.stat().st_size,
                        {"Content-Disposition": f'attachment; filename="{file.name}"'})
                    with file.open("rb") as r:
                        while block := r.read(65536):
                            self.wfile.write(block)
                    return
                if path == "/api/kompiler":
                    return self._json(kompiler_status(app.sources))
                if path.startswith("/api/jobs/"):
                    return self._json(app.runner.public(path[len("/api/jobs/"):]))
                if path == "/api/guide":
                    guide = GUIDES.get(q("id", "overview"))
                    if not guide:
                        return self._error(404, "Guide inconnu")
                    text = (PROJECT / guide).read_text(encoding="utf-8")
                    return self._json({"id": q("id"), "text": text[:90_000]})
                if path.startswith("/api/download/"):
                    ticket = path.split("/")[-1]
                    if not re.fullmatch(r"[0-9a-f-]{36}", ticket):
                        return self._error(404, "Export inconnu")
                    file = app.exports.get(ticket)
                    if not file or not file.is_file() or file.parent.resolve() != app.export_dir.resolve():
                        return self._error(404, "Export indisponible")
                    self._headers(200, "application/zip", file.stat().st_size, {"Content-Disposition": f'attachment; filename="{file.name}"'})
                    with file.open("rb") as source:
                        while True:
                            block = source.read(65536)
                            if not block:
                                break
                            self.wfile.write(block)
                    return
                return self._error(404, "Page inconnue")
            except ValueError as exc:
                return self._error(400, str(exc))
            except FileNotFoundError as exc:
                return self._error(404, str(exc))
            except (OSError, UnicodeError) as exc:
                return self._error(500, f"Lecture impossible: {type(exc).__name__}")

        def do_POST(self):
            if not self._trusted():
                return
            if not self._origin_ok() or not hmac.compare_digest(self.headers.get("X-KOA-CSRF", ""), app.csrf):
                return self._error(403, "Jeton ou origine invalide")
            try:
                size = int(self.headers.get("Content-Length", "-1"))
                if size < 0 or size > MAX_POST_BYTES:
                    return self._error(413, "Request is too large")
                body = json.loads(self.rfile.read(size).decode("utf-8"))
                if not isinstance(body, dict):
                    raise ValueError("Un objet JSON est requis")
                path = urlparse(self.path).path
                if path == "/api/explorer/groups":
                    return self._json(app.sources.explorer_groups.save(body))
                if path == "/api/export/unified/preview":
                    return self._json(app.unified_exports.preview(body))
                if path == "/api/export/unified/build":
                    return self._json(app.unified_exports.start(body), status=202)
                if path == "/api/smartdump/preview":
                    return self._json(app.smartdump_delivery.preview(body))
                if path == "/api/smartdump/delivery":
                    return self._json(app.smartdump_delivery.start(body), status=202)
                if path == "/api/export":
                    result = build_export(body, app.sources, app.export_dir, framework_status(app.sources), app.wikis)
                    ticket = result["ticket"]
                    app.exports[ticket] = Path(result.pop("path"))
                    result["download_url"] = "/api/download/" + ticket
                    return self._json(result)
                if path == "/api/survey/batch":
                    if body.get("confirm") != "GENERATE REPOSURVEYOR BATCH":
                        raise ValueError("Explicit RepoSurveyor batch confirmation missing")
                    with app.survey_mutex:
                        with app.survey_runner.lock:
                            single_running = any(x["status"] == "RUNNING" for x in app.survey_runner.jobs.values())
                        if single_running:
                            raise RuntimeError("A single RepoSurveyor survey is already running")
                        return self._json(app.survey_batch.start(body.get("keys"), body.get("limit")),status=202)
                if path == "/api/survey/run":
                    if body.get("confirm") != "EXAMINER REPOSURVEYOR":
                        raise ValueError("Confirmation RepoSurveyor manquante")
                    with app.survey_mutex:
                        if app.survey_batch.running():
                            raise RuntimeError("A RepoSurveyor batch is running")
                        return self._json(app.survey_runner.start(body.get("repo")),status=202)
                if path == "/api/export/structured":
                    return self._json(app.structured_exports.start(body), status=202)
                if path == "/api/wikis/local-export":
                    if body.get("confirm") != "EXPORT LOCAL WIKIS":
                        raise ValueError("Explicit wiki export confirmation missing")
                    result=app.local_wikis.export(body.get("ids"),body.get("max_mb",50))
                    ticket=result["ticket"]
                    app.exports[ticket]=Path(result.pop("path"))
                    result["download_url"]="/api/download/"+ticket
                    return self._json(result)
                if path == "/api/wikis/register":
                    if body.get("confirm") != "ENREGISTRER WIKI":
                        raise ValueError("Confirmation du chemin wiki manquante")
                    return self._json(app.wikis.register(body.get("repo"),body.get("path")))
                if path == "/api/wikis/prepare-c0":
                    if body.get("confirm") != "PREPARER MIROIR C0":
                        raise ValueError("Missing generation confirmation")
                    return self._json(app.wikis.prepare_c0())
                if path == "/api/diagnostics/run":
                    if body.get("confirm") != "EXECUTER DIAGNOSTIC":
                        raise ValueError("Confirmation explicite manquante")
                    return self._json(app.runner.start(), status=202)
                if path == "/api/kompiler/capabilities":
                    if body.get("confirm") != "CAPACITES KOMPILER":
                        raise ValueError("Confirmation explicite manquante")
                    return self._json(kompiler_capabilities(app.sources))
                if path == "/api/kompiler/run":
                    if body.get("confirm") != "EXECUTER LECTURE KOMPILER":
                        raise ValueError("Confirmation explicite manquante")
                    return self._json(kompiler_run(app.sources, body.get("query"), app.jobs_dir))
                return self._error(404, "Action inconnue")
            except (ValueError, json.JSONDecodeError, UnicodeError) as exc:
                return self._error(400, str(exc)[:300])
            except FileNotFoundError as exc:
                return self._error(404, str(exc))
            except RuntimeError as exc:
                return self._error(409, str(exc))
            except TimeoutError:
                return self._error(504, "Operation timed out")
            except Exception as exc:
                return self._error(500, f"Operation did not complete: {type(exc).__name__}")

    return Handler


def create_server(root: Path, data_dir: Path, port: int = 0):
    app = Application(root, data_dir)
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(app))
    server.daemon_threads = True
    return server, app
