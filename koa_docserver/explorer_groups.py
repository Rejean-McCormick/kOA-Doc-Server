"""User-owned Explorer grouping; never modifies the reference catalogue or repos."""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import threading
from pathlib import Path

FORMAT = 'koa.doc-server.explorer-groups.v1'
UNGROUPED = 'koa:explorer:ungrouped'
CUSTOM_ID = re.compile(r'koa:explorer:custom:[0-9a-f]{32}')


class ExplorerGroups:
    def __init__(self, catalog, data_dir: Path | None):
        self.catalog = catalog
        self.path = Path(data_dir) / 'explorer-groups.v1.json' if data_dir is not None else None
        self.lock = threading.RLock()

    def _defaults(self):
        return [dict(id=c['id'], label=c['label'], repository_ids=list(dict.fromkeys(
            r['id'] for r in c['repositories']))) for c in self.catalog.public()['categories']]

    def _normalize(self, groups, defaults, known, *, loading=False):
        if not isinstance(groups, list) or len(groups) > 100:
            raise ValueError('Expected at most 100 groups.')
        default_ids = {g['id'] for g in defaults}
        seen = set()
        result = []
        for g in groups:
            if not isinstance(g, dict):
                raise ValueError('Invalid group.')
            gid, label, ids = g.get('id'), g.get('label'), g.get('repository_ids')
            if not isinstance(gid, str) or not (gid in default_ids or CUSTOM_ID.fullmatch(gid) or
                    (loading and gid.startswith('koa:docscope:') and len(gid) <= 200)) or gid in seen:
                raise ValueError('Invalid or duplicate group ID.')
            if not isinstance(label, str) or not label.strip() or len(label.strip()) > 120 or any(ord(c)<32 for c in label):
                raise ValueError('Group name must contain 1–120 characters without control characters.')
            if not isinstance(ids, list) or len(ids)>2000 or any(not isinstance(r, str) for r in ids):
                raise ValueError('Invalid repository list.')
            if len(ids)!=len(set(ids)):
                raise ValueError('Duplicate repository in a group.')
            if not loading and any(r not in known for r in ids):
                raise ValueError('Unknown repository in group.')
            seen.add(gid)
            # Preserve an obsolete reference group as a user group if its
            # original catalogue ID has disappeared after a catalogue update.
            if gid not in default_ids and not CUSTOM_ID.fullmatch(gid):
                gid = 'koa:explorer:custom:' + hashlib.sha256(gid.encode()).hexdigest()[:32]
            if loading:
                aliases = getattr(self.catalog, 'id_aliases', {})
                ids = list(dict.fromkeys(aliases.get(r, r) for r in ids))
            result.append(dict(id=gid,label=label.strip(),repository_ids=[r for r in ids if r in known]))
        return result

    def public(self):
        with self.lock:
            defaults = self._defaults()
            known = {r for g in defaults for r in g['repository_ids']}
            raw = b''
            warning = None
            groups = defaults
            customized = False
            if self.path is not None and self.path.exists():
                try:
                    raw = self.path.read_bytes()
                    if len(raw)>2_000_000:
                        raise ValueError('Group file too large.')
                    doc = json.loads(raw)
                    if not isinstance(doc,dict) or doc.get('format')!=FORMAT:
                        raise ValueError('Invalid group file format.')
                    groups = self._normalize(doc.get('groups'),defaults,known,loading=True)
                    # Migrate existing user layouts once. A deliberate deletion or
                    # customization saved after this upgrade is respected.
                    from .text_based import CATEGORY
                    if not doc.get('text_based_group_initialized') and not any(g['id'] == CATEGORY for g in groups):
                        group = next((g for g in defaults if g['id'] == CATEGORY), None)
                        if group:
                            groups.append(group)
                    # Install the requested 2026-12-23 working selections once.
                    # Preserve other groups and user-added medical dependencies.
                    if not doc.get('medical_smartdump_groups_initialized'):
                        for gid, labels in (
                            ('koa:docscope:medical', {'medical', 'médical', 'klinik'}),
                            ('koa:docscope:smartdump-20261223', {'applications smartdump — 2026-12-23'}),
                        ):
                            group = next((g for g in defaults if g['id'] == gid), None)
                            if not group:
                                continue
                            match = next((g for g in groups if g['id'] == gid), None)
                            if not match:
                                match = next((g for g in groups if g['label'].casefold() in labels), None)
                            if match:
                                if gid == 'koa:docscope:medical':
                                    match['repository_ids'] = list(dict.fromkeys(
                                        match['repository_ids'] + group['repository_ids']))
                                else:
                                    match['repository_ids'] = list(group['repository_ids'])
                            else:
                                groups.append(group)
                    customized = True
                    if groups != doc['groups']:
                        warning = 'Saved groups were reconciled with the current catalogue. Unavailable repositories are omitted; former reference groups are retained as custom groups.'
                except (OSError,ValueError,UnicodeError):
                    warning = 'Saved groups could not be read. Defaults are shown; saving or restoring replaces the local group file.'
            revision = hashlib.sha256(json.dumps(defaults,ensure_ascii=False,sort_keys=True).encode()+b'\0'+raw).hexdigest()
            assigned = {r for g in groups for r in g['repository_ids']}
            return dict(groups=groups, defaults=defaults, customized=customized, revision=revision,
                        warning=warning, ungrouped=sorted(known-assigned))

    def save(self, body):
        with self.lock:
            current = self.public()
            if body.get('revision') != current['revision']:
                raise RuntimeError('Groups changed in another window. Cancel and refresh before editing again.')
            if self.path is None:
                raise RuntimeError('No writable workspace configured.')
            defaults = current['defaults']
            known = {r for g in defaults for r in g['repository_ids']}
            if body.get('reset') is True:
                self.path.unlink(missing_ok=True)
            else:
                groups = self._normalize(body.get('groups'),defaults,known)
                # A restored baseline should track future catalogue updates.
                if groups == defaults:
                    self.path.unlink(missing_ok=True)
                else:
                    self.path.parent.mkdir(parents=True,exist_ok=True)
                    raw = json.dumps(dict(format=FORMAT,groups=groups,text_based_group_initialized=True,medical_smartdump_groups_initialized=True),ensure_ascii=False,indent=2).encode('utf-8')+b'\n'
                    fd, name = tempfile.mkstemp(prefix='.explorer-groups-',suffix='.tmp',dir=self.path.parent)
                    try:
                        with os.fdopen(fd,'wb') as f:
                            f.write(raw)
                            f.flush()
                            os.fsync(f.fileno())
                        os.replace(name,self.path)
                    finally:
                        Path(name).unlink(missing_ok=True)
            return self.public()

    @staticmethod
    def effective(view):
        groups = list(view['groups'])
        if view['ungrouped']:
            groups.append(dict(id=UNGROUPED,label='Ungrouped repositories',repository_ids=view['ungrouped']))
        return groups
