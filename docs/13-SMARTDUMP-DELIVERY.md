# SmartDump delivery — introduced in 1.3.6, current in 1.4.3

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

In simple mode, the selected delivery request also passes `repositories`. `documents: "profile"` adds selected structured documentation; `documents: "none"` omits it. With selected repositories, `include_wikis: true` adds associated wiki pages even when `documents: "none"`. In that case the nested `documentation/*.zip` contains wiki pages but no structured repository documents. Native SmartDump filters are unchanged and may include repository documentation. Advanced deliveries without a repository selection keep their existing behavior.

## Background execution and progress (1.3.6)

Windows subprocesses launched by DocServer and the embedded profile use CREATE_NO_WINDOW; pipes and exit statuses are retained. The normal CMD server launcher can remain open for server logs. External programs may launch their own windows independently. The export panel displays measured progress per phase, not an estimated global percent. A root is counted when processed, even if excluded or failed; final COMPLETE/PARTIAL/FAILED remains authoritative. Scans with unknown totals use an indeterminate bar.

## 1.3.7 — Explicit document scope

The existing `include_wikis` opt-in is unchanged, and `include_history` (boolean, default false) is now available in delivery UI/API. Both apply only to the embedded structured documentation, never to the native snapshot engine. `DELIVERY_MANIFEST.json` records `document_options` (including whether documentation was requested) and `document_coverage` (matched catalog IDs and unmatched code-root IDs). Unmatched roots are informational because the documented scope is exact C0/catalog matches; no fallback crawl or scope expansion occurs. All existing modes, nested artifacts, profile verification, progress and C0 authority remain unchanged.

## 1.3.8 — Cross-artifact navigation (R2)

The existing delivery stays unchanged except for additive navigation files and metadata.
The new index reads staged ZIP members, not source roots. Exact C0 root matches map to
verified catalog identities when possible; otherwise use the C0 ID. Inventory metadata and
inventory index artifacts are distinct; an inventory index is not a copy of live data.
Unmatched snapshots (including reports without an identity in the plan) are explicitly
`unclassified_snapshot`. No semantic role is inferred from extension.

Nested hashes are streamed with an 8 GiB decompressed-read budget and 500,000 member
limit. Beyond these limits the navigation index is PARTIAL, with reasons, while native
artifacts and delivery status remain unchanged. Unreadable members, unsafe paths and
ambiguous artifact names are reported; no extraction or changes to captured files.
The native last `SMARTDUMP_INDEX.txt` is treated as generated metadata; earlier same-name
members are preserved as payload with distinct positions. Native snapshot layout and
existing profile engine are not modified.

The index adds an independent INDEX progress phase; its two files are compressed even
when the outer delivery uses ZIP_STORED for its original artifacts. Hash duplicates are
reported, not removed. No new Git calls or remote services are introduced.


## 1.3.9 — R3 content categories

The combined delivery retains native artifacts unchanged. Classification enriches the existing file-index entries, including nested ZIP member positions. Native generated index occurrences are classified from R2 capture roles; earlier same-name payloads are not assumed to be generated. Native report container names are path hints, not verified semantic diagnoses. Inventory roles take precedence over file extensions. No change to C0 authority, profiles, SmartDump code filters, Git provenance behavior, or legacy manifest file arrays. Classification is advisory and does not change capture status or selection. All totals are occurrences, including overlap with the embedded documentary corpus.


## 1.4.0 — Optional Unified Corpus composition

Native SmartDump mode, profiles, C0 authority, scope, legacy ZIPs and API are unchanged. Once a delivery has finished and has a COMPLETE classified R3 index (the capture itself may be PARTIAL), choose it in the Unified Corpus panel. The R4 engine reads the delivered ZIP and staged nested members, never rescans C0 roots or calls the native profile. Add a separate structured documentary or wiki capture when the delivery does not contain the desired wikis. Do not assume Total can restore content omitted by the original capture. Selected members are streamed and verified against captured SHA-256; duplicate member names are located by ordinal. An inventory index remains metadata; it does not yield raw database contents. The new corpus does not replace a native SmartDump for restoration.


## 1.4.1 — Supplemental identities with unknown local roots

A supplemental C0 identity (`additional-repositories.v1.json`) with a valid repository name and the exact string `local_root: "Unknown"` is recorded in the existing `plan.missing` list with `reason: "LOCAL_ROOT_UNKNOWN"`, `declared_local_root: "Unknown"` and `paths: []`. It has no code root and is never discovered by scanning, inferred by name, or added to the matched SmartDump documentation scope. All duplicate identity and path checks remain in force; other malformed paths and unknown roots in the primary or companion registry remain errors. Documentary lifecycle exclusions still apply. Registry bytes and their hashes are preserved; the existing PARTIAL capture status reports unavailable roots. Standalone documentary exports retain their independent policy. A composition may finish COMPLETE while the original capture remains PARTIAL.


## 1.4.2 — Using a delivery for specialized AI contexts

Reuse an existing eligible SmartDump and, if necessary, a broader structured documentary/wiki capture in the Unified Corpus panel. Select Orientation, Knowledge, Engineering, Data or Total; preview and confirm. The composer checks captured bytes, preserves exact indexed occurrences, and generates a profile-specific `AI_CONTEXT.md` (bounded text, structural summaries and metadata-only references). It does not rescan source roots, adjust the native size limits, change `LOCAL_ROOT_UNKNOWN` handling, or physically deduplicate payloads. Data inventories remain metadata, not raw databases. See the validation guide for the observed 1.4.1/1.4.2 campaigns and remaining limits.

## 1.4.3 — Selected simple delivery

The simple panel uses the same delivery API with exact selected catalog IDs and the bundled kOA code profile. Code roots are limited to selected C0 identities. External inventories and global reports are not scanned. Missing code roots are recorded; selected documents and optionally associated wiki checkouts still export. All original advanced controls and full-profile behavior remain available.
