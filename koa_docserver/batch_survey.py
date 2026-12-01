"""Opt-in sequential RepoSurveyor batch for current AI profiles only.

Never writes into owner checkouts or invents diagnostic/maturity qualifications.
Jobs are transient, in-memory; one validated current profile per AI key is kept
in the same location used by the existing cumulative overlay.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from .process_windows import quiet_process_kwargs
import sys
import tempfile
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .core import PROJECT, Sources
from .surveyor import surveyor_status

BATCH_LIMITS = (5, 10, 20)
ALL_BATCH = "all"  # ALL_AVAILABLE_BATCH_UI_FIX4 — bounded by registered AI projects
CONFIRMATION = "GENERATE REPOSURVEYOR BATCH"
NAMES = ("ENGINEERING_PROFILE.md", "AI_NAVIGATION_BRIEF.md", "survey.json", "PROFIL_INGENIERIE.md")
REPORT_LIMITS = {"ENGINEERING_PROFILE.md": 1_000_000,
                 "AI_NAVIGATION_BRIEF.md": 1_000_000,
                 "PROFIL_INGENIERIE.md": 1_000_000, "survey.json": 64_000_000}
KEY_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.() -]{0,79}\Z")


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class BatchSurveyRunner:
    """Single in-flight batch, bounded selection, sequential subprocess workers."""

    def __init__(self, sources: Sources, ai_docs):
        self.sources = sources
        self.ai_docs = ai_docs
        self.lock = threading.Lock()
        self.job: dict | None = None

    def _project(self, key: str) -> Path | None:
        if not isinstance(key, str) or not KEY_PATTERN.fullmatch(key) or key in (".", ".."):
            return None
        if key not in self.ai_docs.rows:
            return None
        root = self.ai_docs.root(key)
        # Some AI catalogues still refer to the retired kOA-Doc-Server-1.3.0
        # directory. The verified current owner checkout is kOA-Doc-Server.
        # This single explicit alias does not search or rewrite the registry.
        if root is None and key == "kOA-Doc-Server":
            alternative = self.sources.root / "DocServer" / "kOA-Doc-Server"
            if (not alternative.is_symlink() and
                    (alternative / "DOC_SERVER.pyw").is_file() and
                    (alternative / "koa_docserver" / "server.py").is_file() and
                    not (alternative / "DOC_SERVER.pyw").is_symlink() and
                    not (alternative / "koa_docserver").is_symlink()):
                root = alternative
        if root is None:
            return None
        try:
            if root.is_symlink() or not root.is_dir():
                return None
            actual = root.resolve(strict=True)
            if not actual.is_relative_to(self.sources.root.resolve(strict=True)):
                return None
            return actual
        except (OSError, RuntimeError, ValueError):
            return None

    def catalog(self) -> dict:
        rows = []
        for key in sorted(self.ai_docs.rows, key=str.casefold):
            if not KEY_PATTERN.fullmatch(key):
                continue
            # Current AI profile inspection is optional. One inconsistent or
            # inaccessible profile must not disable the *entire* project list.
            # No files are changed by catalog enumeration.
            try:
                path = self._project(key)
            except (OSError, ValueError, KeyError, TypeError, RuntimeError):
                path = None
            try:
                current = bool(self.ai_docs.profile_status(key).get("available", False))
            except (OSError, ValueError, KeyError, TypeError, RuntimeError):
                current = False
            rows.append({"key": key, "available": path is not None,
                         "has_current": current})
        return {"projects": rows, "limit_options": [5, 10, 20, ALL_BATCH],
                "max_batch": sum(x["available"] for x in rows),
                "engine_available": surveyor_status(self.sources)["available"],
                "qualification": "NOT_ESTABLISHED", "promoted": False, "history": False}

    def running(self) -> bool:
        with self.lock:
            return bool(self.job and self.job["status"] == "RUNNING")

    def public(self, ticket: str | None = None) -> dict:
        with self.lock:
            if self.job is None:
                if ticket:
                    raise FileNotFoundError("No batch in this server session")
                return {"status": "IDLE", "items": [], "history": False}
            if ticket is not None and ticket != self.job["id"]:
                raise FileNotFoundError("Batch job not found in current server session")
            # Return an isolated snapshot. No mutable state leaks to callers.
            return json.loads(json.dumps(self.job))

    def start(self, keys: list[str], limit: int | str) -> dict:
        # An all-project request remains restricted to the known AI catalogue.
        # The engine processes one project at a time, even in full-batch mode.
        if limit == ALL_BATCH:
            cap = len(self.ai_docs.rows)
        elif type(limit) is int and limit in BATCH_LIMITS:
            cap = limit
        else:
            raise ValueError("Batch limit must be 5, 10, 20, or all")
        if not isinstance(keys, list) or not (1 <= len(keys) <= cap):
            raise ValueError("Select between 1 and the configured batch limit")
        if any(not isinstance(k, str) for k in keys) or len(set(keys)) != len(keys):
            raise ValueError("Repeated or invalid project selection")
        projects = []
        for key in keys:
            root = self._project(key)
            if root is None:
                raise ValueError("Project is absent, unknown, or not a safe local checkout: " + str(key)[:80])
            projects.append((key, root))
        status = surveyor_status(self.sources)
        if not status["available"]:
            raise FileNotFoundError("RepoSurveyor engine is not available")
        engine = Path(status["path"])
        if engine.is_symlink() or not (engine / "reposurveyor" / "survey.py").is_file():
            raise FileNotFoundError("RepoSurveyor engine is not an eligible installation")
        root = self.ai_docs.current_root
        if root.is_symlink():
            raise ValueError("The current-profile output location is a symlink")
        if root.resolve().is_relative_to(self.sources.root.resolve()):
            raise ValueError("Profile output location must not be within owner repositories")
        with self.lock:
            if self.job and self.job["status"] == "RUNNING":
                raise RuntimeError("Another RepoSurveyor batch is running")
            ticket = str(uuid.uuid4())
            self.job = {"id": ticket, "status": "RUNNING", "started_at": utcnow(),
                        "ended_at": None, "requested": len(keys), "limit": limit,
                        "generated": 0, "failed": 0, "completed": 0,
                        "items": [{"key": k, "status": "PENDING", "error": None,
                                   "updated_at": None} for k in keys],
                        "qualification": "NOT_ESTABLISHED", "promoted": False,
                        "history": False, "output": "Current AI profiles outside repositories"}
        threading.Thread(target=self._work, args=(ticket, projects, engine), daemon=True).start()
        return self.public(ticket)

    def _change(self, ticket, index, status, error=None):
        with self.lock:
            if self.job is None or self.job["id"] != ticket:
                return
            item = self.job["items"][index]
            item.update(status=status, error=error, updated_at=utcnow())
            self.job["completed"] = sum(x["status"] in ("SUCCESS", "FAILED") for x in self.job["items"])
            self.job["generated"] = sum(x["status"] == "SUCCESS" for x in self.job["items"])
            self.job["failed"] = sum(x["status"] == "FAILED" for x in self.job["items"])

    def _work(self, ticket: str, projects: list[tuple[str, Path]], engine: Path):
        try:
            for i, (key, project) in enumerate(projects):
                self._change(ticket, i, "RUNNING")
                try:
                    self._survey_one(ticket, key, project, engine)
                    self._change(ticket, i, "SUCCESS")
                except (Exception, subprocess.TimeoutExpired) as exc:
                    # Never return raw subprocess output (which may include private excerpts).
                    message = f"{type(exc).__name__}: {str(exc)[:180]}"
                    self._change(ticket, i, "FAILED", message)
        finally:
            with self.lock:
                if self.job is not None and self.job["id"] == ticket:
                    self.job["status"] = "COMPLETED" if self.job["failed"] == 0 else "PARTIAL"
                    self.job["ended_at"] = utcnow()

    def _survey_one(self, ticket: str, key: str, project: Path, engine: Path):
        current_root = self.ai_docs.current_root
        current_root.mkdir(parents=True, exist_ok=True)
        if current_root.is_symlink():
            raise ValueError("Current-profile root became a symlink")
        target = current_root / key
        if target.is_symlink():
            raise ValueError("Existing current profile is a symlink")
        if target.exists() and not self.ai_docs.profile_status(key)["available"]:
            raise ValueError("Existing current profile is not validated; preservation required")
        original_marker = sha((target / "CURRENT_PROFILE.json").read_bytes()) if target.exists() else None
        with tempfile.TemporaryDirectory(prefix=".koa-surveyor-batch-", dir=current_root) as tmp:
            temp = Path(tmp)
            output = temp / "next"
            output.mkdir()
            worker = PROJECT / "koa_docserver" / "reposurveyor_worker.py"
            cmd = [sys.executable, str(worker), "--engine", str(engine),
                   "--project", str(project), "--out", str(output)]
            result = subprocess.run(cmd, **quiet_process_kwargs(), capture_output=True, text=True, encoding="utf8",
                                    errors="replace", timeout=600, shell=False)
            if result.returncode != 0:
                raise RuntimeError(f"RepoSurveyor worker returned exit code {result.returncode}")
            profile = output / "ENGINEERING_PROFILE.md"
            if not profile.is_file() or profile.is_symlink():
                raise ValueError("Missing engineering profile")
            shutil.copyfile(profile, output / "PROFIL_INGENIERIE.md")
            checksums = {}
            for name in NAMES:
                file = output / name
                if file.is_symlink() or not file.is_file():
                    raise ValueError("Missing output: " + name)
                size = file.stat().st_size
                if size > REPORT_LIMITS[name]:
                    raise ValueError(f"Oversized output: {name}: {size:,} bytes; "
                                     f"limit {REPORT_LIMITS[name]:,} bytes")
                data = file.read_bytes()
                if name.endswith(".md") and b"\x00" in data[:4096]:
                    raise ValueError("Binary profile is not allowed")
                if name == "survey.json":
                    json.loads(data.decode("utf-8-sig"))
                checksums[name] = sha(data)
            marker = {"format": "koa.docs-ai.profile-current.v1", "key": key,
                      "created_at": utcnow(), "files": checksums,
                      "generated_by": "kOA Doc Server RepoSurveyor batch UI",
                      "qualification": "NOT_ESTABLISHED", "promoted": False, "history": False}
            (output / "CURRENT_PROFILE.json").write_text(
                json.dumps(marker, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
            # Keep exactly the four user-facing current artifacts plus marker.
            # The worker's intermediate summary is not a history item.
            (output / "SURVEY_SUMMARY.json").unlink(missing_ok=True)
            # Protect concurrent external overlay batch updates.
            actual_marker = sha((target / "CURRENT_PROFILE.json").read_bytes()) if target.exists() else None
            if actual_marker != original_marker:
                raise RuntimeError("Current profile changed during generation; it was preserved")
            backup = temp / "previous"
            moved_old = False
            if target.exists():
                target.rename(backup)
                moved_old = True
            try:
                output.rename(target)
                if not self.ai_docs.profile_status(key)["available"]:
                    raise RuntimeError("New current profile did not pass validation")
            except BaseException:
                if target.exists():
                    shutil.rmtree(target)
                if moved_old:
                    backup.rename(target)
                raise
            # Previous current profile is discarded; this is not an archive.
