"""Catalogue, repo resolution and strictly documentary file enumeration."""
from __future__ import annotations
import hashlib
import json
import os
import re
import time
from pathlib import Path, PureWindowsPath
from typing import Any
from .export_policy import directory_reason, file_reason, record, BLOCK_NAME_PARTS, sensitive_path

PROJECT = Path(__file__).resolve().parent.parent
DATA = PROJECT / "data"
FORMATS = {"koa.doc-server.catalog.v1"}
# Display/selection exclusion only. Preserve immutable SmartDump and C0 records.
HIDDEN_PROJECTS = frozenset()  # Kamel is integrated again; provenance retained

def hidden_project(full_name: str) -> bool:
    return isinstance(full_name, str) and full_name.casefold() in HIDDEN_PROJECTS
EXCLUDE_DIRS = {
    ".git", ".github", ".kristal", ".venv", "venv", "__pycache__", "node_modules", ".next", ".nuxt", "dist", "build", "target", "vendor", ".cache", ".tox", ".pytest_cache", ".idea", ".vscode",
    "backup", "backups", "sauvegarde", "sauvegardes", "sauvegardes-publication", "koa_upgrade_runs", "koa_upgrade", "reports", "report", "evidence", "preuves", "private", "prive", "secrets", "secret", "donnees", "data", "snapshots", "archives", "archive", "runs", "logs", "coverage", ".levelupdiag", ".konnaxiondiag", "_diagnostics", "_gf_audit", "tests", "test", "fixtures", "examples",
}
REPO_DOC_DIRS = ("docs", "documentation", "wiki", "spec", "contracts", "schemas", "guides")
ROOT_DOC_FILES = {"readme.md", "readme.rst", "readme.txt", "changelog.md", "contributing.md", "security.md", "agents.md", "license.md", "documentation.md", "architecture.md", "docs-manifest.json"}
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
        self.categories = [dict(category) for category in content["categories"]]
        self.local_domains_digest = None
        self._add_local_domains()
        self._add_snapshot_only()
        self.documentary_policy, self.documentary_policy_source = load_documentary_policy(self.root)
        self._reconcile_documentary_sources()
        self.c0_rows, self.c0_authority, self.c0_warning = documentary_c0(self.root)
        self.id_aliases = {}
        self.snapshot_aliases = {}
        if self.c0_authority:
            self._project_c0_inventory()
        from .text_based import load_text_based
        self.text_based_rows, self.text_based_wikis, self.text_based_source = load_text_based(self.root)
        self._add_text_based()
        self.repo_by_id: dict[str, dict] = {}
        for cat in self.categories:
            for entry in cat.get("repositories", []):
                rid = entry.get("id")
                if isinstance(rid, str) and rid:
                    self.repo_by_id.setdefault(rid, entry)
        self.digest = hashlib.sha256(self.path.read_bytes()).hexdigest()

    def _add_local_domains(self) -> None:
        """Add Doc Server working contexts without writing to the native catalog.

        Reuse native identities by exact full name; bundled declarations retain
        stable snapshot IDs and provenance for projects absent from Kristal.
        """
        path = DATA / "catalog.language-domains.v1.json"
        raw = path.read_bytes()
        content = json.loads(raw.decode("utf-8-sig"))
        if content.get("format") != "koa.doc-server.local-domains.v1":
            raise ValueError("Invalid Doc Server local domains format")
        self.local_domains_digest = hashlib.sha256(raw).hexdigest()
        known = {}
        ids = {}
        category_ids = {c.get("id") for c in self.categories}
        for cat in self.categories:
            for entry in cat.get("repositories", []):
                if entry.get("full_name") and entry.get("id"):
                    known.setdefault(entry["full_name"].casefold(), entry)
                    ids.setdefault(entry["id"], entry["full_name"].casefold())
        for cat in content["categories"]:
            if cat["id"] in category_ids:
                # A future native declaration of this domain takes precedence.
                continue
            repositories = []
            for row in cat["repositories"]:
                key = row["full_name"].casefold()
                entry = known.get(key, row)
                if entry["id"] in ids and ids[entry["id"]] != key:
                    raise ValueError("Conflicting repository identity in local domains")
                known.setdefault(key, entry)
                ids[entry["id"]] = key
                repositories.append(entry)
            self.categories.append({**cat, "repositories": repositories})
            category_ids.add(cat["id"])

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

    def _reconcile_documentary_sources(self) -> None:
        """Apply C0 lifecycle decisions to native, fallback and snapshot entries.

        Reuse declared identities, preserve category membership and never invent
        Git identities or scan a functional workspace parent.
        """
        known = {}
        for category in self.categories:
            for entry in category.get('repositories', []):
                known.setdefault(entry['full_name'].casefold(), entry)
        # Explicit, live documentary-only identities need not have a SmartDump
        # snapshot or a GitHub repository (e.g. historical GF audit reports).
        extra = []
        if self.documentary_policy_source == 'C0-local':
            for key, rule in self.documentary_policy.items():
                if key in known or rule.get('catalog_visible') is not True:
                    continue
                if rule.get('status') not in {'active', 'local_archive_observed'}:
                    continue
                if not key.startswith('localsnapshot/') or not windows_root_key(rule.get('local_root')):
                    continue
                entry = {'id': 'koa:documentary:' + hashlib.sha256(key.encode('utf8')).hexdigest()[:20],
                         'full_name': rule['catalog_identity'], 'url': None,
                         'display_name': rule.get('display_name') or rule['catalog_identity'].split('/')[-1]}
                known[key] = entry
                extra.append(entry)
        if extra:
            self.categories.append({'id':'koa:docscope:local-documentary',
                'label':'Local documentary sources', 'default_selected':False,
                'repositories':extra, 'diagnostic_components':[]})
        for category in self.categories:
            entries = {}
            for entry in category.get('repositories', []):
                rule = self.documentary_policy.get(entry['full_name'].casefold(), {})
                if rule.get('status') in INACTIVE_DOCUMENTARY_STATUSES:
                    for target in rule.get('documentary_targets', []):
                        current = known.get(target.casefold())
                        if current is not None and self.documentary_policy.get(target.casefold(), {}).get('status') not in INACTIVE_DOCUMENTARY_STATUSES:
                            entries.setdefault(current['id'], current)
                else:
                    if rule.get('display_name'):
                        entry = {**entry, 'display_name': rule['display_name']}
                    entries.setdefault(entry['id'], entry)
            category['repositories'] = list(entries.values())

    def _project_c0_inventory(self) -> None:
        """Project live C0 identities into the catalogue, not into Kristal files.

        Only an exact registered identity or an exact declared path of a
        LocalSnapshot alias is reconciled. Never infer from a folder basename.
        """
        entries = {}
        for category in self.categories:
            for entry in category.get('repositories', []):
                entries.setdefault(entry['full_name'].casefold(), entry)
        registered = {c0_row_identity(row).casefold(): (filename, row)
                      for filename, row in self.c0_rows}
        paths = {windows_root_key(row['local_root']): key for key, (_, row) in registered.items()
                 if windows_root_key(row['local_root'])}
        aliases = {}
        for key, snapshot in self.snapshot_index.items():
            if key.startswith('localsnapshot/') and key in entries and key not in registered:
                target = paths.get(windows_root_key(snapshot.get('local_root')))
                if target:
                    aliases[key] = target
        canonical = {}
        used_ids = {entry['id'] for entry in entries.values()}
        for key, (filename, row) in registered.items():
            matching = sorted(k for k, target in aliases.items() if target == key)
            prior = entries.get(key) or next((entries[k] for k in matching), None)
            if prior:
                entry = dict(prior)
            else:
                rid = 'koa:c0:' + hashlib.sha256(key.encode('utf-8')).hexdigest()[:20]
                if rid in used_ids:
                    raise ValueError('Conflicting C0 catalogue ID: ' + rid)
                used_ids.add(rid)
                entry = {'id': rid}
            local_code = valid_local_code_row(row)
            entry.update(full_name=c0_row_identity(row),
                         url=None if local_code else row.get('github_url', 'https://github.com/' + c0_row_identity(row)),
                         c0_register=filename,
                         code_scope='C0_LOCAL_CODE_DECLARED' if local_code else
                         ('C0_DECLARED' if windows_root_key(row['local_root']) else 'C0_ROOT_UNKNOWN'))
            # Preserve the declared product name when a new local-only identity
            # is not already present in a native/snapshot catalogue.
            if local_code and isinstance(row.get('name'), str) and row['name'].strip():
                entry['display_name'] = row['name']
            for alias in matching:
                old = entries[alias]
                if old['id'] != entry['id']:
                    self.id_aliases[old['id']] = entry['id']
                self.snapshot_aliases.setdefault(key, self.snapshot_index[alias])
            if key not in self.snapshot_index and key in self.snapshot_aliases:
                entry['snapshot_key'] = self.snapshot_aliases[key].get('snapshot_key')
                entry['snapshot_project'] = True
            canonical[key] = entry
        known_categories = {c.get('id') for c in self.categories}
        for category in self.categories:
            mapped = {}
            for entry in category.get('repositories', []):
                key = entry['full_name'].casefold()
                key = aliases.get(key, key)
                current = canonical.get(key, entry)
                if key not in canonical:
                    current = {**current, 'code_scope': 'NOT_REGISTERED_C0'}
                elif category.get('id') == 'koa:docscope:smartdump-supplementary':
                    continue  # Now explicitly classified in its C0 register.
                mapped.setdefault(current['id'], current)
            category['repositories'] = list(mapped.values())
        # The actual C0 registers are distinct from thematic/native groups.
        for filename, cid, label in (
                ('repositories.json', 'koa:docscope:portefeuille-c0', 'C0 · Canonical repositories'),
                ('additional-repositories.v1.json', 'koa:docscope:c0-additional', 'C0 · Additional repositories'),
                ('additional-repositories.v1.json', 'koa:docscope:c0-local-code', 'C0 · Authorized local code (no Git)'),
                ('companion-tools.v1.json', 'koa:docscope:c0-companions', 'C0 · Companion tools')):
            members = [entry for key, entry in canonical.items() if registered[key][0] == filename
                       and (valid_local_code_row(registered[key][1]) ==
                            (cid == 'koa:docscope:c0-local-code'))]
            if cid in known_categories:
                next(c for c in self.categories if c.get('id') == cid)['repositories'] = members
            elif members:
                self.categories.append({'id': cid, 'label': label, 'default_selected': False,
                    'repositories': members, 'diagnostic_components': []})
        visible = {entry['full_name'].casefold() for cat in self.categories for entry in cat.get('repositories', [])}
        orphans = [{**entry, 'code_scope': 'NOT_REGISTERED_C0'} for key, entry in entries.items()
                   if key not in visible and key not in aliases and key not in registered]
        if orphans:
            cid = 'koa:docscope:smartdump-supplementary'
            category = next((c for c in self.categories if c.get('id') == cid), None)
            if category is None:
                category = {'id': cid, 'label': 'Additional projects · SmartDump',
                            'default_selected': False, 'repositories': [], 'diagnostic_components': []}
                self.categories.append(category)
            category['repositories'].extend(orphans)

    def _add_text_based(self) -> None:
        """Reuse exact catalogue identities; keep documentary scope separate from code."""
        from .text_based import CATEGORY, text_id
        known = {}
        for category in self.categories:
            for entry in category.get('repositories', []):
                known.setdefault(entry['full_name'].casefold(), entry)
        members = []
        for key, row in sorted(self.text_based_rows.items()):
            if self.documentary_policy.get(key, {}).get('status') in INACTIVE_DOCUMENTARY_STATUSES:
                continue
            if key in known:
                entry = known[key]
            else:
                entry = {'id': text_id(key), 'full_name': row['identity'],
                         'url': None if row['local_only'] else 'https://github.com/' + row['identity'],
                         'code_scope': 'NOT_REGISTERED_C0'}
                if row['local_only']:
                    entry['display_name'] = row['name']
            entry = {**entry, 'text_based': True,
                     'text_based_status': 'LOCAL_ONLY_GIT_UNVERIFIED' if row['local_only'] else row['status']}
            # One ID and metadata record in all existing memberships.
            for category in self.categories:
                category['repositories'] = [entry if r['full_name'].casefold() == key else r
                                             for r in category.get('repositories', [])]
            members.append(entry)
        existing = next((c for c in self.categories if c.get('id') == CATEGORY), None)
        if existing is not None:
            existing['repositories'] = members
        elif members:
            self.categories.append({'id': CATEGORY, 'label': 'Text-based Git',
                'default_selected': False, 'repositories': members,
                'diagnostic_components': [], 'note': 'Documentary checkouts and explicitly local dossiers; no code-capture authority.'})

    def selection(self, requested: list[str]) -> list[dict]:
        if not isinstance(requested, list) or len(requested) > 200:
            raise ValueError("Invalid selection")
        if any(not isinstance(i, str) or i not in self.repo_by_id or hidden_project(self.repo_by_id[i]["full_name"]) for i in requested):
            raise ValueError("Unknown repository in selection")
        return sorted((self.repo_by_id[x] for x in set(requested)), key=lambda row: row["full_name"].casefold())

    def public(self) -> dict:
        # Hide retired local projects in the UI, but preserve their archived
        # declarations and snapshot counts for provenance.
        visible_categories=[]
        for category in self.categories:
            copy=dict(category)
            copy['repositories']=[r for r in category.get('repositories', [])
                                  if not hidden_project(r.get('full_name', ''))]
            visible_categories.append(copy)
        return {
            "format": self.raw["format"], "kristal_version": self.raw.get("kristal_version"),
            "categories": visible_categories, "origin": "Kristal local" if self.path == self.native else "Bundled catalog (fallback)",
            "sha256": self.digest, "local_domains_sha256": self.local_domains_digest, "observations": self.raw.get("observations", []),
            "warnings": self.raw.get("warnings", []) + ([self.warning] if self.warning else []) + ([self.c0_warning] if self.c0_warning else []),
            "c0_inventory_authority": self.c0_authority,
            "id_aliases": self.id_aliases,
            "c0_registered_repositories": len(self.c0_rows),
            "unique_repositories": sum(not hidden_project(r['full_name']) for r in self.repo_by_id.values()),
            "documentary_policy_source": self.documentary_policy_source,
            "text_based_source": self.text_based_source,
            "smartdump_projects": len(self.snapshot_index),
            "unclassified_projects": sum(len(c.get("repositories", [])) for c in visible_categories if c.get("id") == "koa:docscope:smartdump-supplementary"),
        }


INACTIVE_DOCUMENTARY_STATUSES = frozenset({'archived', 'functional_view_consolidated', 'functional_domain_only'})
DOCUMENTARY_STATUSES = INACTIVE_DOCUMENTARY_STATUSES | {'active', 'local_archive_observed'}


def load_documentary_policy(root: Path) -> tuple[dict, str]:
    """Use validated C0 lifecycle observations; bundled copy is offline fallback."""
    live = root / 'kOA_Digital_Ecosystem/kOA_Digital_Ecosystem/docs/inventory/documentary-sources.v1.json'
    fallback = DATA / 'documentary-sources.v1.json'
    for path, source in ((live, 'C0-local'), (fallback, 'bundled')):
        if source == 'C0-local' and not within(path, root):
            continue
        content = load_json(path)
        if not isinstance(content, dict) or content.get('format') != 'koa.ecosystem.documentary-sources.v1':
            continue
        rows = content.get('observations')
        if not isinstance(rows, list) or not rows or len(rows) > 500:
            continue
        rules = {}
        valid = True
        for row in rows:
            if not isinstance(row, dict):
                valid = False; break
            key = row.get('catalog_identity')
            status = row.get('status')
            targets = row.get('documentary_targets', [])
            def identity(value):
                return isinstance(value, str) and bool(re.fullmatch(r'[A-Za-z0-9_.()-]+/[A-Za-z0-9_.()-]+', value))
            if (not identity(key) or key.casefold() in rules or not isinstance(status, str) or status not in DOCUMENTARY_STATUSES
                    or not isinstance(targets, list) or len(targets) > 30 or not all(identity(t) for t in targets)
                    or any(t.casefold() == key.casefold() for t in targets)
                    or (status in {'functional_view_consolidated', 'functional_domain_only'} and not targets)
                    or (status in {'active', 'archived', 'local_archive_observed'} and targets)
                    or ('catalog_visible' in row and type(row['catalog_visible']) is not bool)
                    or (row.get('catalog_visible') is True and
                        (not key.casefold().startswith('localsnapshot/') or
                         not windows_root_key(row.get('local_root')) or
                         status not in {'active', 'local_archive_observed'}))):
                valid = False; break
            rules[key.casefold()] = row
        if valid:
            return rules, source
    raise ValueError('No valid documentary lifecycle policy')


def windows_root_key(value):
    """Case-insensitive exact Windows path key under the portfolio anchor."""
    if not isinstance(value, str):
        return None
    try:
        relative = PureWindowsPath(value).relative_to(PureWindowsPath('C:/mycode'))
    except ValueError:
        return None
    if not relative.parts or any(part in ('.', '..') or any(c in part for c in '\x00:') or
            part.casefold() in {'_references', '.git'} for part in relative.parts):
        return None
    return tuple(part.casefold() for part in relative.parts)


def documentary_c0(root):
    """Use live declarations when valid; never authorize code from fallback."""
    from .c0_scope import C0, load_c0_declarations
    if not (root / C0 / 'repositories.json').exists():
        return [], None, None
    try:
        rows, authority = load_c0_declarations(root)
        return rows, authority, None
    except (OSError, ValueError, UnicodeError) as exc:
        return [], None, 'Invalid live C0 inventory; using documentary fallback: ' + str(exc)


def _valid_inventory_row(row):
    if not isinstance(row, dict) or not isinstance(row.get('github_repo'), str) or not isinstance(row.get('local_root'), str):
        return False
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', row['github_repo']):
        return False
    try:
        path = PureWindowsPath(row['local_root']).relative_to(PureWindowsPath('C:/mycode'))
    except ValueError:
        return False
    return bool(path.parts) and all(part not in ('.', '..') and not any(c in part for c in '\x00:') for part in path.parts)


def valid_local_code_row(row):
    """Explicit local-only C0 capture; do not manufacture a GitHub identity."""
    return (isinstance(row, dict) and row.get('code_capture_authority') is True
            and isinstance(row.get('id'), str)
            and re.fullmatch(r'LocalSnapshot/[A-Za-z0-9_.-]+', row['id']) is not None
            and 'github_repo' in row and row['github_repo'] is None
            and 'github_url' in row and row['github_url'] is None
            and row.get('scope') == 'UNKNOWN'
            and bool(windows_root_key(row.get('local_root'))))


def c0_row_identity(row):
    return row['id'] if valid_local_code_row(row) else row['github_repo']


def gf_audit_archive(root: Path) -> bool:
    return root.name.casefold() == 'gf-audit' and root.parent.name.casefold() == 'grammatical-framework'


GF_AUDIT_REPORTS = frozenset({'summary.md', 'summary.json', 'ai_ready.md', 'top_errors.txt', '00_start_here.instructions.md', 'index.txt'})


def gf_audit_candidates(root: Path):
    """Only named top-level reports from dated campaigns; never raw logs or binaries."""
    if not gf_audit_archive(root):
        return
    try:
        for run in sorted(root.iterdir(), key=lambda p: p.name.casefold()):
            if not re.fullmatch(r'run_\d{8}_\d{6}', run.name) or not run.is_dir() or run.is_symlink() or not within(run, root):
                continue
            for path in sorted(run.iterdir(), key=lambda p: p.name.casefold()):
                if path.name.casefold() in GF_AUDIT_REPORTS and path.is_file() and not path.is_symlink() and within(path, root):
                    yield path
    except OSError:
        return


class Registry:
    EXTRAS = {
        "rejean-mccormick/koa-audit": ["kOA_Digital_Ecosystem/kOA-Audit/kOA-Audit", "kOA-Audit/kOA-Audit"],
        "rejean-mccormick/koa-graph": ["kOA_Digital_Ecosystem/kOA-Graph", "kOA-Graph"],
        "rejean-mccormick/koa-digital-ecosystem-github-audit": ["kOA_Digital_Ecosystem/kOA-Audit/kOA-Audit", "kOA-Audit/kOA-Audit", "kOA-Digital-Ecosystem-GitHub-Audit/kOA-D-E-GitHub-Audit", "kOA-Digital-Ecosystem-GitHub-Audit"],
        "rejean-mccormick/grammatical-framework-audit": ["Grammatical-Framework/gf-audit"],
    }

    def __init__(self, root: Path, inventory: list | None = None, snapshot_index: dict | None = None):
        self.root = Path(root)
        self.snapshot_index = snapshot_index or {}
        self.documentary_policy, _ = load_documentary_policy(self.root)
        self.inventory_source = 'explicit' if inventory is not None else 'bundled'
        rows = inventory
        if rows is None:
            declarations, authority, _ = documentary_c0(self.root)
            if authority:
                rows = [row for _, row in declarations]
                self.inventory_source = 'C0-local'
            else:
                rows = load_json(DATA / "inventory-roots.v1.json", [])
        from .text_based import load_text_based
        self.text_based_rows, self.text_based_wikis, _ = load_text_based(self.root)
        self.inventory = {c0_row_identity(r).casefold(): r for r in rows
                          if (_valid_inventory_row(r) or valid_local_code_row(r)) and windows_root_key(r["local_root"])}


    def candidates(self, full_name: str) -> list[Path]:
        key = full_name.casefold()
        if self.documentary_policy.get(key, {}).get("status") in INACTIVE_DOCUMENTARY_STATUSES:
            return []
        out: list[Path] = []
        # The verified inventory is more precise than historical SmartDump roots.
        # Older snapshots may refer to an existing wrapper directory that contains
        # the true Git checkout as a child (Akor, Arketype, Klinik).
        # Retain the snapshot as a fallback if the inventory checkout is absent.
        if key in self.inventory:
            out.append(windows_rebase(self.inventory[key]["local_root"], self.root))
        if key in self.text_based_rows and key not in self.inventory:
            out.append(windows_rebase(self.text_based_rows[key]['local_root'], self.root))
            return out  # An exact documentary root, never a wrapper or stale snapshot.
        rule = self.documentary_policy.get(key, {})
        if rule.get('status') in {'active', 'local_archive_observed'} and windows_root_key(rule.get('local_root')):
            # An explicit current documentary root supersedes historical paths.
            return out + [windows_rebase(rule['local_root'], self.root)]
        if key == 'rejean-mccormick/grammatical-framework-audit':
            return out or [self.root / 'Grammatical-Framework' / 'gf-audit']
        snapshot = self.snapshot_index.get(key)
        if snapshot:
            out.append(windows_rebase(snapshot["local_root"], self.root))
        out.extend(self.root / rel for rel in self.EXTRAS.get(key, []))
        return out

    def resolve(self, full_name: str) -> Path | None:
        for path in self.candidates(full_name):
            if full_name.casefold() in self.text_based_rows:
                from .c0_scope import _safe_root
                try:
                    if not _safe_root(path, self.root.resolve()):
                        continue
                except OSError:
                    continue
            if path.is_dir() and within(path, self.root):
                return path
        return None

    def status(self, full_name: str) -> dict:
        p = self.resolve(full_name)
        key = full_name.casefold()
        snapshot = self.snapshot_index.get(key)
        rule_root = self.documentary_policy.get(key, {}).get('local_root')
        declared = self.inventory.get(key, {}).get('local_root') or self.text_based_rows.get(key, {}).get('local_root') or (
            rule_root if windows_root_key(rule_root) else None) or (snapshot["local_root"] if snapshot else None)
        return {"present": bool(p), "location": str(p) if p else None,
                "declared_location": snapshot["local_root"] if snapshot else declared,
                "effective_declared_location": declared,
                "snapshot_observed": bool(snapshot),
                "snapshot_at": snapshot.get("snapshot_at") if snapshot else None,
                "snapshot_file_count": snapshot.get("file_count") if snapshot else None,
                "mapped": bool(self.candidates(full_name))}


def _allowed_name(path: Path) -> bool:
    name = path.name.casefold()
    return not (name.startswith(".") or any(tag in name for tag in BLOCK_NAME_PARTS) or name.endswith((".log", ".bak", ".tmp", ".old")))


def _allowed_document(path: Path, repo_root: Path, profile: str, *, text_based: bool = False) -> bool:
    if profile not in PROFILE_EXTS or not path.is_file() or path.is_symlink():
        return False
    if not within(path, repo_root):
        return False
    rel = path.relative_to(repo_root)
    if gf_audit_archive(repo_root) and len(rel.parts) > 1:
        if len(rel.parts) != 2 or not re.fullmatch(r'run_\d{8}_\d{6}', rel.parts[0]) or path.name.casefold() not in GF_AUDIT_REPORTS:
            return False
    if any(part.casefold() in EXCLUDE_DIRS or part.startswith(".") for part in rel.parts[:-1]):
        return False
    if not _allowed_name(path) or path.suffix.casefold() not in PROFILE_EXTS[profile]:
        return False
    if text_based and sensitive_path(rel.as_posix()):
        return False
    if len(rel.parts) == 1 and not text_based and path.name.casefold() not in ROOT_DOC_FILES:
        return False
    if path.stat().st_size > PER_FILE_CAP:
        return False
    return True


def enumerate_documents(repo_root: Path, profile: str = "technical", max_docs: int = DOC_PER_REPO_CAP, with_issues: bool = False, *, include_history: bool = False, scope_exclusions: list | None = None, export_security: bool = False, text_based: bool = False):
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
            if (len(rel.parts) == 1 and not text_based and path.name.casefold() not in ROOT_DOC_FILES) or any(part.casefold() in EXCLUDE_DIRS or part.startswith(".") for part in rel.parts[:-1]):
                return
            if path.suffix.casefold() not in PROFILE_EXTS[profile]:
                return
            if (export_security or text_based) and sensitive_path(rel.as_posix()):
                omitted.append({"path": "[redacted]", "reason": "SENSITIVE_NAME_OR_PATH"})
                return
            if not _allowed_name(path):
                return
            key = rel.as_posix()
            reason = file_reason(key) if not include_history else None
            if reason:
                if scope_exclusions is not None:
                    scope_exclusions.append(record(key, reason, "file"))
                return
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
            if p.is_file() and (text_based or p.name.casefold() in ROOT_DOC_FILES):
                add(p)
    except OSError:
        pass
    # Text portfolios have numbered sections, manuscripts, and root Markdown, not just docs/.
    directories = REPO_DOC_DIRS
    if text_based:
        try:
            directories = tuple(p.name for p in sorted(root.iterdir(), key=lambda p:p.name.casefold())
                if p.is_dir() and p.name.casefold() not in EXCLUDE_DIRS and not sensitive_path(p.name)
                and not p.is_symlink() and within(p, root) and not (p / '.git').exists())
        except OSError:
            directories = ()
    for dirname in (() if gf_audit_archive(root) else directories):
        folder = root / dirname
        if not folder.is_dir() or folder.is_symlink():
            continue
        for current, dirs, files in os.walk(folder, followlinks=False):
            dirs[:] = [d for d in dirs if d.casefold() not in EXCLUDE_DIRS and not d.startswith(".") and not (Path(current) / d).is_symlink()]
            if text_based:
                dirs[:] = [d for d in dirs if not (Path(current) / d / ".git").exists() and within(Path(current) / d, root)]
            if export_security or text_based:
                for d in dirs[:]:
                    if sensitive_path(d):
                        dirs.remove(d)
                        omitted.append({"path": "[redacted]", "reason": "SENSITIVE_NAME_OR_PATH", "kind": "directory"})
            if not include_history:
                for d in dirs[:]:
                    rel = (Path(current) / d).relative_to(root).as_posix()
                    reason = directory_reason(rel)
                    if reason:
                        dirs.remove(d)
                        if scope_exclusions is not None:
                            scope_exclusions.append(record(rel, reason, "directory"))
            for fname in files:
                add(Path(current) / fname)
            if len(chosen) >= max_docs:
                # A cap was reached. We cannot assert exhaustiveness.
                if len(omitted) < 200:
                    omitted.append({"path": Path(current).relative_to(root).as_posix(), "reason": "SCANNER_LIMIT"})
                break
        if len(chosen) >= max_docs:
            break
    for path in gf_audit_candidates(root):
        add(path)
    docs = [chosen[k] for k in sorted(chosen, key=str.casefold)]
    return (docs, omitted) if with_issues else docs


def read_document(repo_root: Path, relative: str, profile: str = "technical", preview_limit: int = 150_000, *, text_based: bool = False) -> dict:
    if not isinstance(relative, str) or len(relative) > 600 or "\\" in relative or "\x00" in relative:
        raise ValueError("Chemin non admissible")
    rel = Path(relative)
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        raise ValueError("Chemin non admissible")
    path = Path(repo_root) / rel
    if not _allowed_document(path, Path(repo_root), profile, text_based=text_based):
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
        if not sub.parts or any("\x00" in x for x in win.parts) or any(x.casefold()=="_references" for x in sub.parts):
            continue
        out[full.casefold()] = row
    return out, {"status":"LOADED","source":str(path),"projects":len(out),
                 "source_archive":content.get("source_archive"),"source_sha256":content.get("source_sha256"),"registry_sha256":hashlib.sha256(path.read_bytes()).hexdigest()}


class Sources:
    def __init__(self, root: Path, data_dir: Path | None = None):
        self.root = Path(root)
        self.snapshot_index, self.snapshot_meta = load_snapshot_index(data_dir)
        self.catalog = Catalog(self.root, self.snapshot_index)
        for key, rule in self.catalog.documentary_policy.items():
            evidence = rule.get('source_evidence', {})
            if (rule.get('status') == 'active' and key in self.snapshot_index
                    and windows_root_key(rule.get('local_root')) and isinstance(evidence, dict)
                    and isinstance(evidence.get('archive'), str) and isinstance(evidence.get('file_count'), int)):
                self.snapshot_index[key] = {**self.snapshot_index[key],
                    'local_root': rule['local_root'], 'snapshot_at': evidence.get('observed_on'),
                    'file_count': evidence['file_count'], 'snapshot_zip': evidence['archive'],
                    'source_archive': evidence['archive'], 'origin': 'C0 documentary source observation',
                    'github_identity_verified': False}
        self.snapshot_index.update({k: v for k, v in self.catalog.snapshot_aliases.items() if k not in self.snapshot_index})
        from .explorer_groups import ExplorerGroups
        self.explorer_groups = ExplorerGroups(self.catalog, data_dir)
        self.registry = Registry(self.root, snapshot_index={**self.catalog.snapshot_aliases, **self.snapshot_index})
        self._cache: dict[tuple[str, str], tuple[float, list, list]] = {}

    def docs(self, rid: str, profile: str = "technical") -> list[dict]:
        entry = self.catalog.repo_by_id.get(rid)
        if not entry or hidden_project(entry["full_name"]):
            raise ValueError("Unknown repository")
        loc = self.registry.resolve(entry["full_name"])
        if not loc:
            return []
        key = (rid, profile)
        saved = self._cache.get(key)
        if saved and time.monotonic() - saved[0] < 20:
            return saved[1]
        docs, omitted = enumerate_documents(loc, profile, with_issues=True, include_history=True, text_based=entry.get("text_based", False))
        self._cache[key] = (time.monotonic(), docs, omitted)
        return docs

    def scan_issues(self, rid: str, profile: str) -> list[dict]:
        self.docs(rid, profile)
        return list(self._cache.get((rid, profile), (0, [], []))[2])

    def document(self, rid: str, rel: str, profile: str) -> dict:
        entry = self.catalog.repo_by_id.get(rid)
        if not entry or hidden_project(entry["full_name"]):
            raise ValueError("Unknown repository")
        loc = self.registry.resolve(entry["full_name"])
        if not loc:
            raise FileNotFoundError("Repository not available")
        # Membership in same enumeration enforces the approved selection surface.
        if rel not in {x["path"] for x in self.docs(rid, profile)}:
            raise FileNotFoundError("Document not in the allowed inventory")
        return read_document(loc, rel, profile, text_based=entry.get("text_based", False))
