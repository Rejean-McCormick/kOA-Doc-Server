# SmartDump delivery — Doc Server 1.3.6

Doc Server embeds a headless copy of MULTiSmartDump, which remains the owner of snapshot selection, filters, inventories and report collection. Existing documentation exports are unchanged.

The engine and `Profil_Reprise_kOA` are bundled under `C:\mycode\DocServer\kOA-Doc-Server\MULTiSmartDump`. No external installation, `KOA_SMARTDUMP_ROOT` override or global path lists are required. The profile controls filters, data inventories and reports, not application membership. Each code plan reads the live C0 registry at `C:/mycode/kOA_Digital_Ecosystem/kOA_Digital_Ecosystem/docs/inventory/repositories.json` and the explicitly declared `additional-repositories.v1.json` and `companion-tools.v1.json` if present. A missing or invalid main registry blocks the plan; no stale fallback or directory discovery. The runner contract adds `--portfolio-root`. The exact declared checkout is used, never its workspace parent; nested distinct Git checkouts and `_references` are excluded. Registry hashes are recorded in the plan and delivery manifest.

In Exports & AI packs, choose **Code, documentation & data inventories**, refresh profiles, select one, choose contents, preview scope, then confirm Build combined ZIP. The preview shows both kinds of roots and missing paths. Combined documentation is restricted to catalog identities with exact matching C0 paths. Optional wikis are restricted to those associated with declared checkouts; the documentation exporter has independent confidentiality/history filters and a separate document budget. SmartDump filters, file limits and `.smartignore` rules are applied by SmartDump. Profiles now live inside Doc Server.

The job runs in a local subprocess with the current Python executable and no shell, with progress messages by phase. Profile files and resolved scope are checked against the preview and final report. Do not edit profiles or sources during a snapshot. No atomic filesystem snapshot, cancellation UI or automatic upload. Keep Doc Server running until packaging completes. Staging and final ZIP require disk space outside source roots.

## Bundle

- `START_HERE.md` and `DELIVERY_MANIFEST.json`: component hashes, profile hashes, status and document summary.
- `smartdump/REPRISE_MANIFEST.json`, individual code ZIPs and indexes, data inventories and selected metadata/report ZIPs according to the chosen mode.
- `documentation/*.zip`: unchanged structured document export, if requested and available.

`COMPLETE` refers to the requested filtered scope. Missing roots, scan errors, changes, oversize omissions or incomplete documentation yield `PARTIAL`. Failed or interrupted runs do not publish a bundle. The profile's reports are the detailed source of exclusions. Data inventories list database/archive paths without copying their content. Review confidential paths, code, reports and documentation before sharing.

## API

- GET `/api/smartdump/profiles`: bundled compatible profiles.
- POST `/api/smartdump/preview`: `{profile}` returns plan, fingerprints, plan SHA-256, matching catalog IDs.
- POST `/api/smartdump/delivery`: `{confirm:"BUILD SMARTDUMP DELIVERY",profile,fingerprints,plan_sha256,mode,documents,include_wikis,max_mb}`. Modes: `tout`, `code`, `donnees`. Documents: `profile`, `all`, `none`. `max_mb` applies to documentation only. Existing origin/CSRF safeguards apply.
- GET `/api/smartdump/jobs/<id>`: phase and state; completed result uses existing local `/api/download/<id>` route. Job tickets are in memory; ZIPs remain in exports.

The standard standalone document exports keep their existing scope. No clone/pull/push, acquisition, compiler jobs or source repository modifications. This is a packaging bridge to the bundled snapshot engine, not a new implementation.

## Background execution and progress (1.3.6)

Windows subprocesses launched by DocServer and the embedded profile use CREATE_NO_WINDOW; pipes and exit statuses are retained. The normal CMD server launcher can remain open for server logs. External programs may launch their own windows independently. The export panel displays measured progress per phase, not an estimated global percent. A root is counted when processed, even if excluded or failed; final COMPLETE/PARTIAL/FAILED remains authoritative. Scans with unknown totals use an indeterminate bar.
