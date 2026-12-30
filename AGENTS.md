# Agent instructions for kOA Doc Server

Start with the [README](README.md), then open the owner document for the task:

| Task | Read first |
| --- | --- |
| Local paths, API or ZIP output | [API and export contracts](docs/04-CONTRATS-API-ET-EXPORTS.md) and [operations and security](docs/06-OPERATIONS-SECURITE.md) |
| Wiki reading or mirror generation | [Wikis and mirrors](docs/11-WIKIS-ET-MIROIRS.md) |
| Documentary AI access or package contents | [Cumulative AI documentation](docs/12-DOCUMENTATION-IA-CUMULATIVE.md) |
| Evidence and native tests | [Validation](docs/07-VALIDATION.md) |

- Treat owner repositories and their registered C0 sources as authoritative for their documents. Doc Server reads them and prepares derived views and exports. Keep generated corpus, historical receipts and current source distinguishable.
- Preserve loopback-only binding, declared source boundaries, privacy exclusions, export budgets and provenance. Validate file selection against the existing policy and tests. Use synthetic fixtures for new validation involving exports or filtering.
- Keep worktree test results and distribution manifests tied to their own revisions. Run `python -X utf8 -B -m unittest discover -s tests -v` locally for changes affecting Doc Server. Inspect a generated archive before sharing it. Publication, operations on owner repositories and transfers require express authorization.
