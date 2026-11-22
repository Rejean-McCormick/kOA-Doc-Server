# Validation and test scope

Run `VERIFIER_DOC_SERVER.cmd` (SHA-256 distribution check, then Python tests), or run:

```cmd
py -3 -m unittest discover -s tests -v
```

Tests exercise catalog and inventory loading, multi-domain unique selection, local path resolution, exclusion of private data, symlink/traversal refusal, ZIP manifests and SHA-256, budgets, documentary AI context, optional Framework inspection, diagnostics, CSRF-gated API, and rejection of non-read Kompiler queries.

Additional tests cover the 82 SmartDump declarations, index-only import, local RepoSurveyor adapter, wiki path registration, opt-in wiki exports, refusal of incomplete C0 generation, bounded survey profile reading and the 246-document/85-component AI reader.

The suite runs in temporary directories and does not scan the user's `C:\mycode` tree. Some integration tests are **skipped** when RepoSurveyor fixtures or reference snapshots are absent. A passing suite does not certify live wiki publishing, Framework v11 compliance, native diagnostic correctness on the user's computer, or release maturity.

The original Windows 1.3.1 hotfix resolved case-insensitive document deduplication and newline-sensitive test fixture hashes. The English distribution includes those corrections and should be tested on Windows before replacing any running instance.
