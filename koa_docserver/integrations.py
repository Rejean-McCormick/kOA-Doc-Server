"""Read-only diagnostics, optional Framework inspection, external Kompiler delegation."""
from __future__ import annotations
import hashlib
import json
import os
import subprocess
from .process_windows import quiet_process_kwargs
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from .core import Sources, load_json


FRAMEWORK_TARGET = "11.0.0-draft.4"
PACK_TARGET = "0.3.0-alpha.1"


def framework_status(sources: Sources) -> dict:
    fw_root = sources.registry.resolve("Rejean-McCormick/Kristal-Framework")
    pack_root = sources.registry.resolve("Rejean-McCormick/Kristal-Integration-Pack")
    fw_version = (fw_root / "VERSION").read_text(encoding="utf-8-sig").strip()[:80] if fw_root and (fw_root / "VERSION").is_file() else None
    pack_version = (pack_root / "VERSION").read_text(encoding="utf-8-sig").strip()[:80] if pack_root and (pack_root / "VERSION").is_file() else None
    has_schemas = bool(fw_root and (fw_root / "schemas" / "v11").is_dir())
    pin = load_json(pack_root / "contracts" / "v11-framework-pin.json", {}) if pack_root else {}
    if not fw_root:
        status = "ABSENT"
    elif fw_version != FRAMEWORK_TARGET:
        status = "VERSION_DIFFERENTE"
    elif not has_schemas:
        status = "INCOMPLET"
    else:
        status = "DISPONIBLE"
    return {
        "standard": "Kristal Framework", "target": FRAMEWORK_TARGET, "status": status,
        "observed_version": fw_version, "path": str(fw_root) if fw_root else None,
        "schemas_v11_present": has_schemas,
        "integration_pack": {"target": PACK_TARGET, "observed_version": pack_version, "present": bool(pack_root), "pin_declared": bool(pin)},
        "optional": True, "blocks_exports": False, "qualification": "NOT_EVALUATED",
        "notes": [
            "Local documentation inspection only; not schema or SHA-256 lock certification.",
            "Le Kristal kOA historique 0.7.1 reste utilisable sans migration v11.",
            "KQ/KP/KA/KS identities and dictionaries remain under Framework authority.",
        ],
    }


def _safe_summary(path: Path) -> dict | None:
    raw = load_json(path)
    if not isinstance(raw, dict):
        return None
    cov = raw.get("coverage", {})
    inventory = cov.get("inventory", {}) if isinstance(cov, dict) else {}
    boundaries = cov.get("boundary_evidence", {}) if isinstance(cov, dict) else {}
    return {
        "run_id": raw.get("run_id"), "suite_version": raw.get("suite_version"),
        "started_at": raw.get("started_at"), "ended_at": raw.get("ended_at"),
        "verdict": raw.get("verdict"), "selection": raw.get("selection"),
        "counts": raw.get("counts", {}),
        "inventory": {"present": inventory.get("present"), "declared": inventory.get("declared"), "oversized_files": inventory.get("oversized_files"), "unreadable_files": inventory.get("unreadable_files")},
        "boundaries": {"required": boundaries.get("required"), "required_proven": boundaries.get("required_proven"), "review_pending": boundaries.get("review_pending")},
        "previous_run": (raw.get("comparison") or {}).get("previous_run_id"),
        "provenance": "OBSERVATION_NATIVE_NON_PROMUE",
    }


def _diagnostic_root(root: Path) -> Path:
    parent = root / "kOA_Digital_Ecosystem"
    current = parent / "kOA-Diag"
    return current if current.is_dir() else parent / "kOADiag"


def diagnostic_status(sources: Sources) -> dict:
    root = sources.root
    diag_root = _diagnostic_root(root)
    summary = _safe_summary(diag_root / "reports" / "Diagnostic-kOA-Digital-Ecosystem" / "latest" / "summary.json")
    audit_root = (sources.registry.resolve("Rejean-McCormick/kOA-Audit") or sources.registry.resolve("Rejean-McCormick/kOA-Digital-Ecosystem-GitHub-Audit"))
    audit = load_json(audit_root / "docs" / "data" / "dashboard.json", {}) if audit_root else {}
    pub = load_json(audit_root / "docs" / "data" / "publication-current.json", {}) if audit_root else {}
    snapshots = audit.get("snapshots", []) if isinstance(audit, dict) else []
    snapshots = snapshots if isinstance(snapshots, list) else []
    public_snapshots = []
    for s in snapshots[-4:]:
        if isinstance(s, dict):
            public_snapshots.append({"at": s.get("at"), "mode": s.get("mode"), "declared": s.get("declared"), "scanned": s.get("scanned"), "statuses": s.get("statuses"), "findings": s.get("findings")})
    return {
        "koadiag": {"installed": (diag_root / "Diagnostic-kOA-Digital-Ecosystem-CLI.py").is_file(), "latest": summary},
        "github_audit": {"installed": bool(audit_root), "snapshots": public_snapshots, "publication_format": pub.get("format") if isinstance(pub, dict) else None},
        "maturity": "NOT_QUALIFIED", "evidence_promoted": False,
        "note": "Runs are dated observations, separate from validated historical evidence.",
    }


class DiagnosticsRunner:
    def __init__(self, sources: Sources):
        self.sources = sources
        self.jobs: dict[str, dict] = {}
        self._lock = threading.Lock()

    def start(self) -> dict:
        script = _diagnostic_root(self.sources.root) / "Diagnostic-kOA-Digital-Ecosystem-CLI.py"
        if not script.is_file():
            raise FileNotFoundError("Lanceur natif kOA-Diag absent")
        with self._lock:
            if any(job["status"] == "RUNNING" for job in self.jobs.values()):
                raise RuntimeError("A kOA-Diag run is already in progress")
            ticket = str(uuid.uuid4())
            job = {"id": ticket, "status": "RUNNING", "started_at": datetime.now(timezone.utc).isoformat(), "command_description": "kOA-Diag validation-integrale, local with networking disabled", "return_code": None, "log_tail": "", "error": None}
            self.jobs[ticket] = job
        thread = threading.Thread(target=self._execute, args=(ticket, script), daemon=True)
        thread.start()
        return self.public(ticket)

    def _execute(self, ticket: str, script: Path) -> None:
        cmd = [sys.executable, str(script), "run", "validation-integrale", "--root", str(self.sources.root), "--jobs", "2"]
        try:
            proc = subprocess.run(cmd, **quiet_process_kwargs(), cwd=str(script.parent), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800, shell=False)
            with self._lock:
                self.jobs[ticket].update(status="FINISHED", return_code=proc.returncode, log_tail=(proc.stdout + "\n" + proc.stderr)[-9000:])
        except Exception as exc:
            with self._lock:
                self.jobs[ticket].update(status="FAILED", error=f"{type(exc).__name__}: {str(exc)[:250]}")

    def public(self, ticket: str) -> dict:
        with self._lock:
            if ticket not in self.jobs:
                raise FileNotFoundError("Campagne inconnue")
            return dict(self.jobs[ticket])


def kompiler_status(sources: Sources) -> dict:
    root = sources.registry.resolve("Rejean-McCormick/Kompiler")
    module = root / "src" / "kompiler" / "__main__.py" if root else None
    return {
        "installed": bool(module and module.is_file()),
        "path": str(root) if root else None,
        "expected_snapshot": "0.8.0-alpha.1", "protocol": "kompiler.context-pack/1.1",
        "native_runner": "python -m kompiler", "optional": True,
        "requirements": "Kompiler Python dependencies installed; approved read-only request required",
    }


def _kompiler_env(root: Path) -> dict:
    env = os.environ.copy()
    src = str(root / "src")
    env["PYTHONPATH"] = src + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    return env


def _native_kompiler(root: Path, args: list[str], timeout: int = 20) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "kompiler", *args], **quiet_process_kwargs(), cwd=str(root), env=_kompiler_env(root), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, shell=False)


def kompiler_capabilities(sources: Sources) -> dict:
    root = sources.registry.resolve("Rejean-McCormick/Kompiler")
    if not root or not (root / "src" / "kompiler" / "__main__.py").is_file():
        raise FileNotFoundError("Kompiler introuvable")
    result = _native_kompiler(root, ["capabilities", "--json"], timeout=30)
    return {"return_code": result.returncode, "output": result.stdout[:50_000], "error": result.stderr[-5_000:], "read_only": True}


def validate_kompiler_query(query: Any) -> dict:
    if not isinstance(query, dict) or query.get("protocol") != "kompiler.query" or not isinstance(query.get("operations"), list):
        raise ValueError("Protocole Kompiler invalide")
    ops = query["operations"]
    if not 1 <= len(ops) <= 20:
        raise ValueError("Between 1 and 20 operations are permitted")
    for op in ops:
        if not isinstance(op, dict) or op.get("operation") != "read":
            raise ValueError("Kompiler: only 'read' operations are allowed")
        if not isinstance(op.get("target"), str) or len(op["target"]) > 180:
            raise ValueError("Cible Kompiler invalide")
    text = json.dumps(query, ensure_ascii=False)
    if len(text.encode("utf-8")) > 70_000:
        raise ValueError("Request is too large")
    if any(word in text.lower() for word in ("http://", "https://", "file://", "ftp://", "shell", "subprocess", "powershell")):
        raise ValueError("Requests with external command/origin are forbidden")
    return query


def kompiler_run(sources: Sources, query: dict, work_dir: Path) -> dict:
    validate_kompiler_query(query)
    root = sources.registry.resolve("Rejean-McCormick/Kompiler")
    if not root or not (root / "src" / "kompiler" / "__main__.py").is_file():
        raise FileNotFoundError("Kompiler introuvable")
    ticket = str(uuid.uuid4())
    work = work_dir / ticket
    work.mkdir(parents=True, exist_ok=False)
    query_path = work / "query.json"
    out_path = work / "context-pack.json"
    query_path.write_text(json.dumps(query, ensure_ascii=False, indent=2), encoding="utf-8")
    validation = _native_kompiler(root, ["validate", str(query_path)], timeout=35)
    if validation.returncode != 0:
        return {"status": "REJECTED", "validation_code": validation.returncode, "validation_output": validation.stdout[-8_000:], "error": validation.stderr[-3_000:], "output_path": None}
    result = _native_kompiler(root, ["run", str(query_path), "--output", str(out_path)], timeout=150)
    ok = result.returncode == 0 and out_path.is_file()
    return {"status": "SUCCESS" if ok else "FAILED", "validation_code": 0, "run_code": result.returncode, "output_path": str(out_path) if ok else None, "output_preview": out_path.read_text(encoding="utf-8")[:15_000] if ok else result.stdout[-8_000:], "error": result.stderr[-3_000:], "native_protocol": "kompiler.context-pack/1.1", "promoted": False}
