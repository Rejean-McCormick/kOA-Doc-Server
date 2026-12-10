# Operations and security

## Paths and data ownership

The default portfolio root is `C:\mycode` (override with `--root`). Declared C0 and SmartDump paths are validated for existence before reading. Known optional repositories, such as initkoa-docs, GitHub Audit, Kompiler and Kristal, may be resolved by explicit mappings. Doc Server does **not** clone projects or crawl arbitrary drives.

The default output directory is `%USERPROFILE%\Downloads\kOA_DocServer` (override with `--data`). It remains separate from application binaries, owners' repositories, vestibule `backup` directories and `koa_upgrade_runs` staging areas.

## Safe document selection

- Reject symlink escapes, path traversal (`..`) and arbitrary browser-supplied filesystem paths.
- Exclude `.git`, `.kristal`, `.venv`, `.next`, `node_modules`, `vendor`, `backup`, `backups`, `sauvegardes`, `koa_upgrade_runs`, `reports`, `evidence`, `private` and data/media directories except explicitly eligible documentation.
- Exclude `.env*`, keys, credentials, tokens, private logs, binaries, executables, archives and non-document media. Filtering cannot guarantee the absence of sensitive text **inside** otherwise eligible Markdown; review content before sharing.
- The `essential`, `technical` and `full` profiles adjust eligible extensions and directories; none grants arbitrary disk access.
- Classic document export: 50 MiB default, API range 5–200 MiB, up to 5,000 files and 2 MiB per file. Structured IA: 256 MiB–8 GiB selectable budget, 200,000 files and 16 MiB per file. These are distinct from native SmartDump limits and Unified Corpus limits (see API guide). Documentary context is bounded further by character limits.

## Routine workflow

1. Run `VERIFIER_DOC_SERVER.cmd`, then `LANCER_DOC_SERVER.cmd`.
2. Review **Local sources**, **Kristal Standard**, and **Diagnostics** for nonblocking warnings.
3. Select one or two repositories, export a ZIP and inspect its `MANIFEST.json` and exclusions.
4. Increase the selection gradually. `PARTIAL` means review is required, not approval.
5. Run Kompiler or RepoSurveyor only with a trusted local installation and explicit user consent.
6. Use the Wikis tab only to read local pages or prepare a derived C0 mirror; no automatic publishing.

## Stopping and recovery

Close the server console or press `Ctrl+C`. No system service is installed. Removing the app directory does not delete owners' projects or saved ZIPs. Generated files remain in the chosen Doc Server data directory; optional diagnostic runs remain under the source tool's authority.

For an installed **1.3.1 → English UI** update, use the separately supplied guarded updater: it verifies original hashes, creates a backup and updates only the application files. It does not reapply the already installed AI overlay.


## Operating the stable export pipeline (1.4.2 and later)

- Since 1.4.3, routine exports start in the simple panel; expand Mode avancé for the original controls. Reuse indexed captures for multiple unified profiles. Start with Orientation or Engineering rather than Total unless the task truly requires all indexed files. A structured-only capture cannot provide uncaptured code. Inventories are not raw database copies.
- Keep `include_history` off unless historical material is needed; wiki inclusion is a separate option. Inspect scope, source status, missing roots and security exclusions before sharing. C0 `LOCAL_ROOT_UNKNOWN` is an identity-only declaration, not a reason to invent a path.
- Allow local jobs to finish before stopping the process. Ensure sufficient free space for captures, staged nested ZIPs and outputs. Forced termination may leave temporary artifacts. Do not remove working files while a job is active.
- Review payloads, context excerpts and evidence for confidential content, license restrictions and local paths. SHA-256 provides integrity, not authenticity or proof of safety. Profile classification is not a secret scanner.
- Retain native exports for reference. The unified format keeps selected indexed occurrences, not every wrapper or native layout. Physical duplicates are intentional; do not manually delete them from an archive.
- For a guarded update, stop Doc Server, run the preflight and retain its local backup. Documentation-only maintenance keeps `VERSION` unchanged and refreshes only the release hashes for changed guides. Use the supplied rollback if needed. The operator alone manages repository synchronization; update packs do not invoke Git. Native tools may read Git provenance during explicitly requested operations.
