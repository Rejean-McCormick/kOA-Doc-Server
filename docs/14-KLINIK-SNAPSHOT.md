# Klinik snapshot

The canonical C0 klinik-local-scope.v1.json defines the exact group. Run
python klinik_snapshot.py group once to register it using the existing ExplorerGroups
store (default data location: Downloads/kOA_DocServer). Other groups are retained.
Restart an already running Doc Server to refresh its live C0 catalogue.
The check action verifies the group and all authorized physical roots.

The operator CMD calls the snapshot action with its own directory as output.
The CLI delegates to the native selected SmartDump delivery (code, documentation
and associated wikis), stages outside the portfolio, then adds index-only
ReferenceData, Sources and Pathos inventories plus an allowlist of engineering
receipts. Its outer ZIP contains the unmodified Doc Server delivery and a
separate digest manifest. Partial coverage exits 2 with a clearly marked manifest;
failure exits 1. The output checksum is adjacent to the ZIP.

No data acquisition, source writes, Git network operations, clinical admission,
or automatic upload. Native code filters are retained; inspect private contents
before sharing. Large data and database contents are not copied by the inventory.
The snapshot is not a transactional disk backup.

When a valid saved group file needs native catalogue reconciliation, the exact
old file is backed up in Klinik-group-reconciliation-backups. Obsolete reference
groups are retained as custom groups and unavailable repository IDs are omitted
from the active view by the native normalization. An unreadable or corrupt file
still blocks installation without resetting user groups.
