"""Catalogue, repo resolution and strictly documentary file enumeration."""
from __future__ import annotations
import hashlib
import json
import os
import re
import time
from pathlib import Path, PureWindowsPath
from typing import Any

PROJECT = Path(__file__).resolve().parent.parent
DATA = PROJECT / "data"
FORMATS = {"koa.doc-server.catalog.v1"}
EXCLUDE_DIRS = {
    ".git", ".github", ".kristal", ".venv", "venv", "__pycache__", "node_modules", ".next", ".nuxt", "dist", "build", "target", "vendor", ".cache", ".tox", ".pytest_cache", ".idea", ".vscode",
    "backup", "backups", "sauvegarde", "sauvegardes", "sauvegardes-publication", "koa_upgrade_runs", "koa_upgrade", "reports", "report", "evidence", "preuves", "private", "prive", "secrets", "secret", "donnees", "data", "snapshots", "archives", "archive", "runs", "logs", "coverage", ".levelupdiag", ".konnaxiondiag", "_diagnostics", "_gf_audit", "tests", "test", "fixtures", "examples",
}
REPO_DOC_DIRS = ("docs", "documentation", "wiki", "spec", "contracts", "schemas", "guides")
ROOT_DOC_FILES = {"readme.md", "readme.rst", "readme.txt", "changelog.md", "contributing.md", "security.md", "agents.md", "license.md", "documentation.md", "architecture.md", "docs-manifest.json"}
BLOCK_NAME_PARTS = ("secret", "credential", "private_key", "api-key", "apikey", "token", "password", "passwd", "id_rsa", "id_ed25519", ".env", "keyfile", "snapshot", "dump", "backup", "sauvegarde", "session", "cookie")
PROFILE_EXTS = {
    "essential": {".md", ".mdx", ".rst", ".txt", ".adoc"},
    "technical": {".md", ".mdx", ".rst", ".txt", ".adoc", ".json", ".yaml", ".yml", ".toml", ".xsd"},
    "full": {".md", ".mdx", ".rst", ".txt", ".adoc", ".json", ".yaml", ".yml", ".toml", ".xsd", ".xml", ".html"},
}
DOC_PER_REPO_CAP = 1200
PER_FILE_CAP = 2 * 1024 * 1024


def load_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValueError):
        return default


def within(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=True).relative_to(root.resolve(strict=True))
        return True
    except (OSError, ValueError, RuntimeError):
        return False


def windows_rebase(path: str, root: Path) -> Path:
    """Replace the literal C:\\mycode anchor with the supplied root; no drive scanning."""
    item = PureWindowsPath(path)
    try:
        relative = item.relative_to(PureWindowsPath("C:/mycode"))
    except ValueError:
        return Path(path)
    return root.joinpath(*relative.parts)


def git_head(repo_root: Path) -> str | None:
    """Read a repo-local git HEAD without invoking Git or walking external gitdirs."""
    git_dir = Path(repo_root) / ".git"
    if not git_dir.is_dir():
        return None
    try:
        head = (git_dir / "HEAD").read_text(encoding="utf-8").strip()
        if re.fullmatch(r"[0-9a-fA-F]{40,64}", head):
            return head.lower()
        if not head.startswith("ref: "):
            return None
        ref = head[5:].strip()
        if not re.fullmatch(r"refs/[a-zA-Z0-9._/-]{1,190}", ref) or ".." in ref:
            return None
        ref_path = git_dir.joinpath(*ref.split("/"))
        if ref_path.is_file() and within(ref_path, git_dir):
            sha = ref_path.read_text(encoding="utf-8").strip()
            if re.fullmatch(r"[0-9a-fA-F]{40,64}", sha):
                return sha.lower()
        packed = git_dir / "packed-refs"
        if packed.is_file():
            for row in packed.read_text(encoding="utf-8", errors="replace").splitlines():
                if row.endswith(" " + ref):
                    sha = row.split(" ", 1)[0]
                    return sha.lower() if re.fullmatch(r"[0-9a-fA-F]{40,64}", sha) else None
    except (OSError, ValueError, UnicodeError):
        return None
    return None


def normalize_slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", text).strip("._-")[:100] or "repo"


class Catalog:
    def __init__(self, root: Path, snapshot_index: dict | None = None):
        self.root = Path(root)
        self.snapshot_index = snapshot_index or {}
        self.kristal = self.root / "Kristal" / "locals" / "Kristal-kOA-Ecosystem"
        self.native = self.kristal / "views" / "doc-server" / "catalog.v1.json"
        self.fallback = DATA / "catalog.fallback.v1.json"
        self.path = self.native if self.native.is_file() else self.fallback
        self.warning = None
        content = load_json(self.path)
        if not isinstance(content, dict) or content.get("format") not in FORMATS or not isinstance(content.get("categories"), list):
            if self.path == self.native:
                self.warning = "Invalid local catalog: using bundled fallback without modifying Kristal."
                self.path = self.fallback
                content = load_json(self.path)
            if not isinstance(content, dict) or content.get("format") not in FORMATS or not isinstance(content.get("categories"), list):
                raise ValueError("Catalogue Doc Server introuvable ou invalide")
        self.raw = content
        self.categories = list(content["categories"])
        self._add_snapshot_only()
        self.repo_by_id: dict[str, dict] = {}
        for cat in self.categories:
            for entry in cat.get("repositories", []):
                rid = entry.get("id")
                if isinstance(rid, str) and rid:
                    self.repo_by_id.setdefault(rid, entry)
        self.digest = hashlib.sha256(self.path.read_bytes()).hexdigest()

    def _add_snapshot_only(self) -> None:
        """Preserve all native Kristal categories. Add unclassified local snapshots separately."""
        known = {r.get("full_name", "").casefold() for cat in self.categories for r in cat.get("repositories", [])}
        extra = []
        for full_name, row in sorted(self.snapshot_index.items()):
            if row["full_name"].casefold() in known:
                continue
            key = row["snapshot_key"]
            digest = hashlib.sha256(full_name.casefold().encode("utf-8")).hexdigest()[:12]
            extra.append({"id": "koa:snapshot:" + digest, "full_name": row["full_name"],
                          "snapshot_project": True, "snapshot_key": key,
                          "url": None})
        if extra:
            self.categories.append({"id":"koa:docscope:smartdump-supplementary",
                "label":"Additional projects · SmartDump", "default_selected": False,
                "repositories":extra, "diagnostic_components":[],
                "note":"Projects observed in local snapshots; GitHub identity and C0 role not inferred."})

    def selection(self, requested: list[str]) -> list[dict]:
        if not isinstance(requested, list) or len(requested) > 200:
            raise ValueError("Invalid selection")
        if any(not isinstance(i, str) or i not in self.repo_by_id for i in requested):
            raise ValueError("Unknown repository in selection")
        return sorted((self.repo_by_id[x] for x in set(requested)), key=lambda row: row["full_name"].casefold())

    def public(self) -> dict:
        return {
            "format": self.raw["format"], "kristal_version": self.raw.get("kristal_version"),
            "categories": self.categories, "origin": "Kristal local" if self.path == self.native else "Bundled catalog (fallback)",
            "sha256": self.digest, "observations": self.raw.get("observations", []),
            "warnings": self.raw.get("warnings", []) + ([self.warning] if self.warning else []),
            "unique_repositories": len(self.repo_by_id),
            "smartdump_projects": len(self.snapshot_index),
            "unclassified_projects": sum(len(c.get("repositories", [])) for c in self.categories if c.get("id") == "koa:docscope:smartdump-supplementary"),
        }


class Registry:
    EXTRAS = {
        "rejean-mccormick/koa-digital-ecosystem-github-audit": ["kOA-Digital-Ecosystem-GitHub-Audit/kOA-D-E-GitHub-Audit", "kOA-Digital-Ecosystem-GitHub-Audit"],
        "rejean-mccormick/grammatical-framework-audit": ["Grammatical-Framework/Grammatical-Framework-audit"],
        "rejean-mccormick/levelupdiag-kristal": ["Kristal/LevelUpDiag-Kristal"],
        "rejean-mccormick/kristal-reference": ["Kristal/Kristal-Reference"],
        "rejean-mccormick/uckk": ["UCKK/UCKK"],
    }

    def __init__(self, root: Path, inventory: list | None = None, snapshot_index: dict | None = None):
        self.root = Path(root)
        self.snapshot_index = snapshot_index or {}
        rows = inventory if inventory is not None else load_json(DATA / "inventory-roots.v1.json", [])
        self.inventory = {r["github_repo"].casefold(): r for r in rows if isinstance(r, dict) and r.get("github_repo") and r.get("local_root")}

    def candidates(self, full_name: str) -> list[Path]:
        key = full_name.casefold()
        out: list[Path] = []
        snapshot = self.snapshot_index.get(key)
        if snapshot:
            out.append(windows_rebase(snapshot["local_root"], self.root))
        if key in self.inventory:
            out.append(windows_rebase(self.inventory[key]["local_root"], self.root))
        out.extend(self.root / rel for rel in self.EXTRAS.get(key, []))
        return out

    def resolve(self, full_name: str) -> Path | None:
        for path in self.candidates(full_name):
            if path.is_dir():
                return path
        return None

    def status(self, full_name: str) -> dict:
        p = self.resolve(full_name)
        snapshot = self.snapshot_index.get(full_name.casefold())
        return {"present": bool(p), "location": str(p) if p else None,
                "declared_location": snapshot["local_root"] if snapshot else None,
                "snapshot_observed": bool(snapshot),
                "snapshot_at": snapshot.get("snapshot_at") if snapshot else None,
                "snapshot_file_count": snapshot.get("file_count") if snapshot else None,
                "mapped": bool(self.candidates(full_name))}


def _allowed_name(path: Path) -> bool:
    name = path.name.casefold()
    return not (name.startswith(".") or any(tag in name for tag in BLOCK_NAME_PARTS) or name.endswith((".log", ".bak", ".tmp", ".old")))


def _allowed_document(path: Path, repo_root: Path, profile: str) -> bool:
    if profile not in PROFILE_EXTS or not path.is_file() or path.is_symlink():
        return False
    if not within(path, repo_root):
        return False
    rel = path.relative_to(repo_root)
    if any(part.casefold() in EXCLUDE_DIRS or part.startswith(".") for part in rel.parts[:-1]):
        return False
    if not _allowed_name(path) or path.suffix.casefold() not in PROFILE_EXTS[profile]:
        return False
    if len(rel.parts) == 1 and path.name.casefold() not in ROOT_DOC_FILES:
        return False
    if path.stat().st_size > PER_FILE_CAP:
        return False
    return True


def enumerate_documents(repo_root: Path, profile: str = "technical", max_docs: int = DOC_PER_REPO_CAP, with_issues: bool = False):
    """Only root metadata and known documentary trees; do not traverse the whole repo.

    ``with_issues`` returns (admitted, omissions) so an export cannot silently
    call itself complete when its documentary scan finds oversized documents.
    """
    if profile not in PROFILE_EXTS:
        raise ValueError("Profil documentaire invalide")
    root = Path(repo_root)
    if not root.is_dir():
        return ([], []) if with_issues else []
    chosen: dict[str, dict] = {}
    omitted: list[dict] = []

    def add(path: Path) -> None:
        try:
            if path.is_symlink() or not path.is_file() or not within(path, root):
                return
            rel = path.relative_to(root)
            if (len(rel.parts) == 1 and path.name.casefold() not in ROOT_DOC_FILES) or any(part.casefold() in EXCLUDE_DIRS or part.startswith(".") for part in rel.parts[:-1]):
                return
            if not _allowed_name(path) or path.suffix.casefold() not in PROFILE_EXTS[profile]:
                return
            key = rel.as_posix()
            if len(chosen) >= max_docs:
                if len(omitted) < 40:
                    omitted.append({"path": key, "reason": "SCANNER_LIMIT"})
                return
            size = path.stat().st_size
            if size > PER_FILE_CAP:
                if len(omitted) < 200:
                    omitted.append({"path": key, "reason": "OVERSIZE"})
                return
            chosen[key] = {"path": key, "size": size}
        except (OSError, ValueError):
            return

    # Scan root files exactly once. On Windows, Path.is_file('readme.md')
    # also matches 'README.md' (case-insensitive FS). Combining that
    # lookup with iterdir() duplicated each README in the ZIP export.
    try:
        for p in root.iterdir():
            if p.is_file() and p.name.casefold() in ROOT_DOC_FILES:
                add(p)
    except OSError:
        pass
    for dirname in REPO_DOC_DIRS:
        folder = root / dirname
        if not folder.is_dir() or folder.is_symlink():
            continue
        for current, dirs, files in os.walk(folder, followlinks=False):
            dirs[:] = [d for d in dirs if d.casefold() not in EXCLUDE_DIRS and not d.startswith(".") and not (Path(current) / d).is_symlink()]
            for fname in files:
                add(Path(current) / fname)
            if len(chosen) >= max_docs:
                # A cap was reached. We cannot assert exhaustiveness.
                if len(omitted) < 200:
                    omitted.append({"path": Path(current).relative_to(root).as_posix(), "reason": "SCANNER_LIMIT"})
                break
        if len(chosen) >= max_docs:
            break
    docs = [chosen[k] for k in sorted(chosen, key=str.casefold)]
    return (docs, omitted) if with_issues else docs


def read_document(repo_root: Path, relative: str, profile: str = "technical", preview_limit: int = 150_000) -> dict:
    if not isinstance(relative, str) or len(relative) > 600 or "\\" in relative or "\x00" in relative:
        raise ValueError("Chemin non admissible")
    rel = Path(relative)
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        raise ValueError("Chemin non admissible")
    path = Path(repo_root) / rel
    if not _allowed_document(path, Path(repo_root), profile):
        raise FileNotFoundError("Document absent ou non admissible")
    raw = path.read_bytes()
    if b"\x00" in raw[:4096]:
        raise ValueError("Document non textuel")
    text = raw[:preview_limit].decode("utf-8-sig", errors="replace")
    return {"path": relative, "size": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "text": text, "truncated": len(raw) > preview_limit}


def load_snapshot_index(data_dir: Path | None = None) -> tuple[dict, dict]:
    """Bounded, validated path declarations, never a filesystem-wide discovery."""
    user_file = Path(data_dir) / "smartdump-roots.v1.json" if data_dir else None
    path = user_file if user_file and user_file.is_file() else DATA / "smartdump-roots.v1.json"
    content = load_json(path, {})
    if not isinstance(content, dict) or content.get("format") != "koa.doc-server.smartdump-roots.v1":
        return {}, {"status":"INVALID","source":str(path),"projects":0}
    rows = content.get("projects", [])
    if not isinstance(rows, list) or len(rows) > 500:
        return {}, {"status":"INVALID","source":str(path),"projects":0}
    out = {}
    for row in rows:
        if not isinstance(row,dict):
            continue
        full, local, key = row.get("full_name"),row.get("local_root"),row.get("snapshot_key")
        if not all(isinstance(x,str) and 0 < len(x) <= 350 for x in (full,local,key)):
            continue
        if not re.fullmatch(r"[A-Za-z0-9_.()-]+/[A-Za-z0-9_.()/-]+", full):
            continue
        win = PureWindowsPath(local)
        if any(x in ("..", ".") for x in win.parts):
            continue
        try:
            sub = win.relative_to(PureWindowsPath("C:/mycode"))
        except ValueError:
            continue
        if not sub.parts or any("\x00" in x for x in win.parts):
            continue
        out[full.casefold()] = row
    return out, {"status":"LOADED","source":str(path),"projects":len(out),
                 "source_archive":content.get("source_archive"),"source_sha256":content.get("source_sha256"),"registry_sha256":hashlib.sha256(path.read_bytes()).hexdigest()}


class Sources:
    def __init__(self, root: Path, data_dir: Path | None = None):
        self.root = Path(root)
        self.snapshot_index, self.snapshot_meta = load_snapshot_index(data_dir)
        self.catalog = Catalog(self.root, self.snapshot_index)
        self.registry = Registry(self.root, snapshot_index=self.snapshot_index)
        self._cache: dict[tuple[str, str], tuple[float, list, list]] = {}

    def docs(self, rid: str, profile: str = "technical") -> list[dict]:
        entry = self.catalog.repo_by_id.get(rid)
        if not entry:
            raise ValueError("Unknown repository")
        loc = self.registry.resolve(entry["full_name"])
        if not loc:
            return []
        key = (rid, profile)
        saved = self._cache.get(key)
        if saved and time.monotonic() - saved[0] < 20:
            return saved[1]
        docs, omitted = enumerate_documents(loc, profile, with_issues=True)
        self._cache[key] = (time.monotonic(), docs, omitted)
        return docs

    def scan_issues(self, rid: str, profile: str) -> list[dict]:
        self.docs(rid, profile)
        return list(self._cache.get((rid, profile), (0, [], []))[2])

    def document(self, rid: str, rel: str, profile: str) -> dict:
        entry = self.catalog.repo_by_id.get(rid)
        if not entry:
            raise ValueError("Unknown repository")
        loc = self.registry.resolve(entry["full_name"])
        if not loc:
            raise FileNotFoundError("Repository not available")
        # Membership in same enumeration enforces the approved selection surface.
        if rel not in {x["path"] for x in self.docs(rid, profile)}:
            raise FileNotFoundError("Document not in the allowed inventory")
        return read_document(loc, rel, profile)
