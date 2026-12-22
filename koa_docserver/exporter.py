"""Bounded, verifiable ZIP documents and documentary AI context packs."""
from __future__ import annotations
import hashlib
import json
import re
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from .file_index import write_document_index
from .core import Sources, PROFILE_EXTS, PER_FILE_CAP, normalize_slug, within, git_head, gf_audit_archive
from .wikis import WikiManager
from .core import enumerate_documents
from .export_policy import POLICY, historical_option, sensitive_path
from .context_balance import build_context

TOTAL_FILES_MAX = 5000
CONTEXT_CHAR_LIMIT = 400_000
CONTEXT_FILE_LIMIT = 16_000


def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _json(obj: Any) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def check_export_request(request: dict, sources: Sources, explorer_view=None) -> tuple[list, str, bool, str, int, list]:
    if not isinstance(request, dict):
        raise ValueError("Invalid request body")
    historical_option(request)
    entries = sources.catalog.selection(request.get("repositories", []))
    if not entries:
        raise ValueError("Select at least one repository")
    profile = request.get("profile", "technical")
    if profile not in PROFILE_EXTS:
        raise ValueError("Profil inconnu")
    compression = request.get("compression", "fast")
    if compression not in ("store", "fast"):
        raise ValueError("Compression non prise en charge")
    is_context = request.get("context", False)
    if not isinstance(is_context, bool):
        raise ValueError("Option contexte invalide")
    mb = request.get("max_mb", 50)
    if type(mb) is not int or not (5 <= mb <= 200):
        raise ValueError("Allowed budget: 5–200 MiB")
    cats = request.get("categories", [])
    if "explorer_groups_revision" in request:
        explorer_view = explorer_view if explorer_view is not None else sources.explorer_groups.public()
        if request["explorer_groups_revision"] != explorer_view["revision"]:
            raise ValueError("Explorer groups changed. Refresh the workspace before exporting.")
        allowed_cat = {c["id"] for c in sources.explorer_groups.effective(explorer_view)}
    else:
        allowed_cat = {c.get("id") for c in sources.catalog.categories}
    if not isinstance(cats, list) or any(not isinstance(x, str) or x not in allowed_cat for x in cats):
        raise ValueError("Invalid categories")
    return entries, profile, is_context, compression, mb, sorted(set(cats))


def build_export(request: dict, sources: Sources, export_dir: Path, framework: dict | None = None,
                 wiki_manager: WikiManager | None = None) -> dict:
    explorer_view = sources.explorer_groups.public() if "explorer_groups_revision" in request else None
    entries, profile, is_context, compression, mb, cats = check_export_request(request, sources, explorer_view)
    include_history = historical_option(request)
    scope_excluded = []
    include_wikis = request.get("include_wikis", False)
    if not isinstance(include_wikis, bool):
        raise ValueError("Option wiki invalide")
    export_dir.mkdir(parents=True, exist_ok=True)
    ticket = str(uuid.uuid4())
    title = "contexte" if is_context else "documentation"
    filename = f"kOA_{title}_{datetime.now(timezone.utc):%Y%m%d_%H%M%S}_{ticket[:8]}.zip"
    destination = export_dir / filename
    temp = export_dir / f".{ticket}.part"
    max_bytes = mb * 1024 * 1024
    included: list[dict] = []
    skipped: list[dict] = []
    missing: list[str] = []
    total_bytes = 0
    ctx_included: list[dict] = []
    ctx_truncated = False
    opts = {"compression": compression, "profile": profile, "max_mb": mb, "max_files": TOTAL_FILES_MAX, "max_file_bytes": PER_FILE_CAP}
    selection = {"categories": cats, "repositories": [r["id"] for r in entries], "profile": profile, "context": is_context, "compression": compression, "max_mb": mb, "include_wikis": include_wikis, "include_history": include_history}
    if explorer_view is not None:
        selection["explorer_groups_revision"] = explorer_view["revision"]
        selection["explorer_groups"] = [g for g in sources.explorer_groups.effective(explorer_view) if g["id"] in cats]
    manifest = {
        "format": "koa.doc-server.export.v1", "type": "document-context" if is_context else "document-archive",
        "generated_at": iso_now(),
        "catalog": {"format": sources.catalog.raw["format"], "version": sources.catalog.raw.get("kristal_version"), "sha256": sources.catalog.digest, "local_domains_sha256": sources.catalog.local_domains_digest, "origin": "local" if sources.catalog.path == sources.catalog.native else "bundled-fallback"},
        "selection": selection,
        "inventory_source": sources.registry.inventory_source,
        "snapshot_registry": {"format":"koa.doc-server.smartdump-roots.v1",
                              "projects":sources.snapshot_meta.get("projects"),
                              "source_archive":sources.snapshot_meta.get("source_archive"),
                              "registry_sha256":sources.snapshot_meta.get("registry_sha256")},
        "framework": {k: framework.get(k) for k in ("target", "status", "observed_version", "optional") } if framework else {"optional": True, "status": "NOT_INSPECTED"},
        "maturity": "NOT_QUALIFIED", "evidence_promoted": False,
        "files": included, "repositories": {}, "skipped": skipped, "missing_repositories": missing,
        "limits": opts, "scope_policy": {"format": POLICY, "include_history": include_history, "excluded": scope_excluded}, "summary": {}, "wikis": {"requested": include_wikis, "available": [], "unavailable": []},
    }
    try:
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_STORED if compression == "store" else zipfile.ZIP_DEFLATED, compresslevel=None if compression == "store" else 1, allowZip64=True) as archive:
            for entry in entries:
                root = sources.registry.resolve(entry["full_name"])
                if root is None:
                    missing.append(entry["full_name"])
                    manifest["repositories"][entry["full_name"]] = {"present": False, "git_commit": None}
                    continue
                snapshot = sources.snapshot_index.get(entry["full_name"].casefold())
                manifest["repositories"][entry["full_name"]] = {
                    "present": True, "git_commit": git_head(root),
                    "source_root": str(root), "source_kind": "historical_audit_archive" if gf_audit_archive(root) else ("text_based_documentary_root" if entry.get("text_based") else "local_documentary_root"),
                    "snapshot_observed_at": snapshot.get("snapshot_at") if snapshot else None,
                    "snapshot_key": snapshot.get("snapshot_key") if snapshot else None,
                    "snapshot_source": snapshot.get("source_archive") if snapshot else None,
                    "snapshot_file_count": snapshot.get("file_count") if snapshot else None,
                }
                scope_rows = []
                docs, issues = enumerate_documents(root, profile, with_issues=True,
                                                  include_history=include_history, scope_exclusions=scope_rows, export_security=True, text_based=entry.get("text_based", False))
                scope_excluded.extend({"repo_id": entry["id"], **r} for r in scope_rows)
                for issue in issues:
                    skipped.append({"repo_id": entry["id"], **issue})
                for doc in docs:
                    rel = doc["path"]
                    if len(included) >= TOTAL_FILES_MAX:
                        skipped.append({"repo_id": entry["id"], "path": rel, "reason": "MAX_FILES"})
                        continue
                    path = root / rel
                    if not within(path, root) or path.is_symlink():
                        skipped.append({"repo_id": entry["id"], "path": rel, "reason": "UNSAFE_PATH"})
                        continue
                    try:
                        before = path.stat()
                        if before.st_size > PER_FILE_CAP:
                            skipped.append({"repo_id": entry["id"], "path": rel, "reason": "OVERSIZE"})
                            continue
                        raw = path.read_bytes()
                        after = path.stat()
                    except OSError:
                        skipped.append({"repo_id": entry["id"], "path": rel, "reason": "UNREADABLE"})
                        continue
                    if before.st_size != len(raw) or before.st_size != after.st_size or before.st_mtime_ns != after.st_mtime_ns:
                        skipped.append({"repo_id": entry["id"], "path": rel, "reason": "SOURCE_CHANGED"})
                        continue
                    if b"\x00" in raw[:4096]:
                        skipped.append({"repo_id": entry["id"], "path": rel, "reason": "BINARY"})
                        continue
                    if total_bytes + len(raw) > max_bytes:
                        skipped.append({"repo_id": entry["id"], "path": rel, "reason": "BUDGET"})
                        continue
                    # Casefold collisions avoided using the explicit stable repo id suffix.
                    slug = normalize_slug(entry["full_name"].split("/")[-1]) + "-" + hashlib.sha256(entry["id"].encode()).hexdigest()[:8]
                    zip_path = f"repositories/{slug}/{rel}"
                    archive.writestr(zip_path, raw)
                    digest = hashlib.sha256(raw).hexdigest()
                    included.append({"repo_id": entry["id"], "repository": entry["full_name"], "source_relpath": rel, "archive_path": zip_path, "size": len(raw), "sha256": digest})
                    total_bytes += len(raw)
            # Wiki checkouts are independent reading views; explicit opt-in only.
            if include_wikis:
                wm = wiki_manager or WikiManager(sources, export_dir.parent)
                for entry in entries:
                    repo_id = entry["id"]
                    root = wm.locate(repo_id)
                    origin = 'local'
                    if root is None:
                        root = wm.locate(repo_id, 'generated')
                        origin = 'generated'
                    if root is None:
                        manifest["wikis"]["unavailable"].append(entry["full_name"])
                        continue
                    manifest["wikis"]["available"].append({"repository": entry["full_name"], "source": str(root), "origin": origin})
                    page_rows = wm.pages(repo_id, origin)["pages"]
                    for row in page_rows:
                        name = row["name"]
                        if len(included) >= TOTAL_FILES_MAX:
                            skipped.append({"repo_id": repo_id, "path": name, "reason": "MAX_FILES", "kind": "wiki"})
                            continue
                        if sensitive_path(name):
                            skipped.append({"repo_id": repo_id, "path": "[redacted]", "reason": "SENSITIVE_NAME_OR_PATH", "kind": "wiki"})
                            continue
                        if not row["available"]:
                            skipped.append({"repo_id": repo_id, "path": name, "reason": "OVERSIZE", "kind": "wiki"})
                            continue
                        try:
                            page = wm.page(repo_id, name, origin)
                        except (OSError, ValueError, FileNotFoundError):
                            skipped.append({"repo_id": repo_id, "path": name, "reason": "UNREADABLE", "kind": "wiki"})
                            continue
                        source_file = Path(page["source"])
                        try:
                            raw = source_file.read_bytes()
                        except OSError:
                            skipped.append({"repo_id": repo_id, "path": name, "reason": "UNREADABLE", "kind": "wiki"})
                            continue
                        if hashlib.sha256(raw).hexdigest() != page['sha256']:
                            skipped.append({"repo_id": repo_id, "path": name, "reason": "SOURCE_CHANGED", "kind": "wiki"})
                            continue
                        if total_bytes + len(raw) > max_bytes:
                            skipped.append({"repo_id": repo_id, "path": name, "reason": "BUDGET", "kind": "wiki"})
                            continue
                        slug = normalize_slug(entry["full_name"].split("/")[-1]) + "-" + hashlib.sha256(repo_id.encode()).hexdigest()[:8]
                        dest = f"WIKIS/{slug}/{name}"
                        archive.writestr(dest, raw)
                        included.append({"kind": "wiki", "repo_id": repo_id, "repository": entry["full_name"],
                                         "source_relpath": name, "source_wiki_root": str(root), "origin": origin,
                                         "archive_path": dest, "size": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                                         "reading_view_not_authority": True})
                        total_bytes += len(raw)
            if is_context:
                ctx_text, ctx_included, ctx_coverage, ctx_truncated = build_context(
                    archive, included, entries, CONTEXT_CHAR_LIMIT, CONTEXT_FILE_LIMIT)
            wiki_missing = len(manifest["wikis"]["unavailable"])
            wiki_files = sum(1 for row in included if row.get("kind") == "wiki")
            manifest["summary"] = {"included_files": len(included), "included_bytes": total_bytes, "missing_repositories": len(missing), "skipped_files": len(skipped), "scope_excluded_directories": sum(r["kind"] == "directory" for r in scope_excluded), "scope_excluded_files": sum(r["kind"] == "file" for r in scope_excluded), "missing_wiki_checkouts": wiki_missing, "included_wiki_pages": wiki_files, "context_truncated": ctx_truncated, "context_sources_excerpted": len(ctx_included), "status": "PARTIAL" if missing or skipped or ctx_truncated or (include_wikis and wiki_missing) else "COMPLETE"}
            # Retain the v1 aggregate status; distinguish source capture from excerpt coverage.
            manifest["summary"]["archive_status"] = "PARTIAL" if missing or skipped or (include_wikis and wiki_missing) else "COMPLETE"
            manifest["summary"]["security_exclusions"] = sum(r["reason"] == "SENSITIVE_NAME_OR_PATH" for r in skipped)
            if is_context:
                manifest["summary"].update(context_projects_selected=len(entries),
                    context_projects_represented=sum(r["status"] == "REPRESENTED" for r in ctx_coverage),
                    context_chars=len(ctx_text))
            manifest["navigation_index"] = write_document_index(archive, included)
            archive.writestr("MANIFEST.json", _json(manifest))
            archive.writestr("SELECTION.json", _json(selection))
            readme = (
                "# kOA Doc Server — livraison documentaire\n\n"
                f"Type : {title} | Date UTC : {manifest['generated_at']}\n\n"
                f"Documents: {len(included)}; missing repositories: {len(missing)}; skipped files: {len(skipped)}.\n\n"
                f"**Status: {manifest['summary']['status']}** within requested scope; maturity: NOT QUALIFIED.\n\n"
                f"Historical scope: {include_history}; intentionally excluded {len(scope_excluded)} path(s) (see scope_policy in MANIFEST.json). Pruned trees are not counted file by file.\n\n"
                "SHA-256 hashes and relative paths are recorded in MANIFEST.json. See navigation/FILE_INDEX.json and navigation/FILES.jsonl for exact file locations. Local source repositories remain owner-controlled.\n"
                "Do not redistribute without reviewing licenses, permissions and sensitive content.\n"
            )
            archive.writestr("README_CONTEXT.md", readme.encode("utf-8"))
            if is_context:
                context_manifest = {"format": "koa.doc-server.document-context.v1", "generated_at": manifest["generated_at"], "derived_not_semantic": True, "not_kompiler_context_pack": True, "excerpt_budget_chars": CONTEXT_CHAR_LIMIT, "truncated": ctx_truncated, "records": ctx_included, "strategy": "project-round-robin-v1", "coverage": ctx_coverage, "actual_chars": len(ctx_text)}
                archive.writestr("CONTEXT_MANIFEST.json", _json(context_manifest))
                archive.writestr("CONTEXT.md", ctx_text.encode("utf-8"))
        temp.replace(destination)
    except Exception:
        temp.unlink(missing_ok=True)
        raise
    checksum = hashlib.sha256()
    with destination.open("rb") as result_file:
        for block in iter(lambda: result_file.read(131072), b""):
            checksum.update(block)
    return {"ticket": ticket, "filename": filename, "path": str(destination), "sha256": checksum.hexdigest(), "summary": manifest["summary"], "type": manifest["type"]}
