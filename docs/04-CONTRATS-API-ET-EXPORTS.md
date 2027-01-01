# Local API and export contracts

Base URL: `http://127.0.0.1:<port>`. Read-only `GET` requests and static resources are available only on the local host. Every `POST` requires a bounded JSON body, an approved loopback `Origin`, and the `X-KOA-CSRF` session token from the application bootstrap. **Endpoint names, parameters, and confirmation tokens below are stable protocol values, not translated UI labels.**

| Endpoint | Purpose |
| --- | --- |
| `GET /api/state` | Catalog origin, categories, local availability, runtime settings, CSRF token |
| `GET /api/documents?repo=<id>&q=<text>&profile=<profile>` | Bounded listing of allowed repository documents |
| `GET /api/document?repo=<id>&path=<relative>` | Read an allowed document, not arbitrary disk content |
| `GET /api/diagnostics` | Existing native diagnostic observations |
| `GET /api/framework` | Local Framework and Integration Pack versions; nonqualifying |
| `GET /api/survey` | RepoSurveyor discovery; no execution |
| `POST /api/survey/run` | `{repo:"<id>",confirm:"EXAMINER REPOSURVEYOR"}`; explicit native survey |
| `GET /api/survey/jobs/<uuid>` | Current or finished survey status |
| `GET /api/survey/jobs/<uuid>/content?kind=profile|brief` | Bounded profile / brief reader |
| `GET /api/survey/download/<uuid>` | Survey report ZIP |
| `GET /api/kompiler` | Local Kompiler discovery |
| `POST /api/export` | `{repositories:[id],categories:[id],profile:"essential|technical|full",context:boolean,compression:"store|fast",max_mb:int,include_wikis?:boolean}` |
| `GET /api/download/<uuid>` | Download session-created ZIP from the export workspace |
| `POST /api/diagnostics/run` | `{confirm:"EXECUTER DIAGNOSTIC"}`; bounded local kOA-Diag task |
| `GET /api/jobs/<id>` | Diagnostic job status |
| `POST /api/kompiler/capabilities` | `{confirm:"CAPACITES KOMPILER"}`; read capabilities |
| `POST /api/kompiler/run` | `{confirm:"EXECUTER LECTURE KOMPILER",query:{...}}`; validated read-only execution |
| `GET /api/wikis` | Local wiki checkouts and MkDocs status |
| `GET /api/wikis/pages?repo=<id>&origin=local|generated` | Available bounded wiki page list |
| `GET /api/wikis/page?repo=<id>&origin=...&name=<page.md>` | Local page reader with checksum |
| `POST /api/wikis/register` | `{repo,path,confirm:"ENREGISTRER WIKI"}`; private local path mapping |
| `POST /api/wikis/prepare-c0` | `{confirm:"PREPARER MIROIR C0"}`; owner script, no publishing |
| `GET /api/ai-docs` | Bundled AI-documentation catalog summary |
| `GET /api/ai-docs/documents?key=<component>` | Component document status |
| `GET /api/ai-docs/content?key=<component>&path=<relative>&origin=proposal|local` | Bundled or installed-document reader |
| `GET /api/ai-docs/profile?key=<component>&kind=profile|brief|fr` | Single current RepoSurveyor profile with checksum validation |

## Export structure

`MANIFEST.json` (`koa.doc-server.export.v1`) records `generated_at`, `type`, `catalog`, `selection`, observed `framework`, file entries with SHA-256, `repositories`, `snapshot_registry`, `skipped`, `missing_repositories`, `summary`, `limits`, and `maturity: NOT_QUALIFIED`.

`SELECTION.json` records the requested categories, unique repository identifiers, document profile and options. `README_CONTEXT.md` provides limitations, provenance and usage guidance. Documentary AI exports additionally include `CONTEXT.md` and `CONTEXT_MANIFEST.json` with included / truncated excerpt references. Wiki pages require explicit opt-in, are stored under `WIKIS/`, and are marked as derived views; unavailable requested checkouts can result in `PARTIAL`.

## Error model

HTTP 400: invalid parameters or JSON; 403: origin/CSRF restrictions; 404: unavailable resource; 409: busy adapter; 413: oversized request/budget; 500: operation failed. Mutating endpoints return `{error,details?}` on failures. Partial ZIP results are valid exports with explicit `skipped` and `missing_repositories` sections, not a qualification claim.

There are no GitHub publishing endpoints.


## Export total structuré pour IA (mode autonome)

Ce mode est **distinct** de l'export `CONTEXT.md` limité. Il accepte `POST /api/export/structured` avec le jeton CSRF et la confirmation `EXPORT TOTAL STRUCTURE`. Exemple de corps :

```json
{"confirm":"EXPORT TOTAL STRUCTURE","scope":"all","include_wikis":true,"max_mb":2048}
```

`scope=selected` prend une liste explicite `repositories`. La réponse HTTP 202 contient `id`. Lire `GET /api/export/structured/<id>` jusqu'au statut `COMPLETE`, `PARTIAL` ou `FAILED`, puis utiliser `result.download_url` pour télécharger l'archive.

À l'intérieur : `START_HERE.md`, `INDEX_GLOBAL.json`, `TABLE_DES_MATIERES.md`, `projets/*/INDEX.md`, `wikis/*/INDEX.md`, `navigation/*`, `MANIFEST.json`, `EXCLUSIONS.json`. Les documents admissibles sont conservés intégralement avec SHA-256; aucun `CONTEXT.md` aplati n'est produit.

Il n'y a plus de plafond logiciel à 5 000 documents dans ce mode. Limites de sécurité : 16 Mio par fichier, budget cumulatif au choix (256 Mio à 8 Gio), au plus 200 000 fichiers. Les sources absentes et les fichiers exclus sont indiqués; `PARTIAL` ne signifie jamais « export complet ». Les limites de sûreté restent intentionnelles. Les wikis KinCity de référence conservent leur identité distincte.

## Périmètre documentaire courant et historique (overlay du 26 novembre 2026)

Les deux API d'export acceptent `include_history` (booléen strict, défaut `false`). Le profil courant écarte `docs/publications/releases/**` avant parcours, et les sous-dossiers `raw`/`details` ainsi que les fichiers `*.err.txt`, `*.out.txt`, `*.scan.txt` sous les campagnes datées `run_YYYYMMDD_HHMMSS`. Les résumés admissibles restent inclus. `true` rétablit uniquement les candidats historiques auparavant admissibles : pas d'extension des racines, extensions ou règles de sécurité. Les wikis restent indépendants.

`selection.include_history` fixe le périmètre; `scope_policy.format` vaut `koa.doc-server.document-scope.v1`. Les chemins volontairement écartés sont dans `MANIFEST.json.scope_policy.excluded` (ZIP classique) ou `EXCLUSIONS.json.scope_policy.excluded` (structuré). Les compteurs `summary.scope_excluded_directories` et `summary.scope_excluded_files` distinguent dossiers non parcourus et fichiers écartés individuellement; aucun décompte des descendants n'est prétendu. Ces exclusions intentionnelles ne rendent pas seules un export PARTIAL. Les vrais rejets, budgets et sources absentes gardent leur comportement. COMPLETE est relatif au périmètre choisi.

La source locale GF Audit conserve sa liste fermée de rapports de premier niveau dans les campagnes datées, dans les deux modes. Le mode historique ne réintroduit ni ses détails bruts ni ses binaires. Les métadonnées `source_kind` et `inventory_source` de la réconciliation locale restent présentes.

### 1.3.7 — Documentary context and coverage (compatible v1)

`CONTEXT.md` is generated from archived originals, using project round-robin selection, prioritizing installed AI_CONTEXT, root README and architecture/index files. The 400,000-character limit includes all headers and separators; each excerpt is at most 16,000 characters. `CONTEXT_MANIFEST.json` retains its v1 format and adds `strategy`, `actual_chars`, `coverage` (one record per selected repository) and per-excerpt `repo_id`. A project with no eligible nonempty source is explicitly reported, not fabricated. `summary.archive_status` describes the capture independently of `summary.status` (the legacy aggregate status). `security_exclusions` counts redacted exclusion events, including pruned directories, not individual files inside them. Existing classic and structured limits, history policy, formats, names and endpoints remain unchanged.

The same structured filename/path confidentiality heuristic now applies to classic documentary exports and wiki exports. Names of newly reported sensitive paths are redacted. Existing directory exclusions still apply; this is not a secret-content scanner and does not change SmartDump's code filter or browser access.

### 1.3.8 — File navigation index (additive v1)

Existing export names, payload files, manifests, APIs and context budgets remain compatible.
All new exports include `navigation/FILE_INDEX.json` and `navigation/FILES.jsonl`.
The existing `MANIFEST.json` or `DELIVERY_MANIFEST.json` adds `navigation_index`, with format
`koa.doc-server.file-index.v1`, row count, independent status and SHA-256 of both index files.
Original manifest `files` arrays and capture status are unchanged.

Each JSONL row records `container` (null for outer ZIP), `path`, `source_relpath`, `kind`,
`entity_id`, `repository`, `bytes`, `sha256`, `hash_basis`, `crc32`, `member_index` and
`path_occurrences`. Use the exact `container` then `path`; for a non-null `member_index`,
open `ZipFile.infolist()[member_index]` (zero-based, including directory entries). This
preserves all occurrences even when ZIP paths are repeated. `capture_manifest` means a
SHA-256 inherited from the document manifest; `captured_bytes` means recalculated from
the nested member. Null hash is not proof of equality. No filesystem extraction is needed.

The summary groups rows by known identity and role, counts exact-hash duplicate occurrences,
and declares issues and warnings. `COMPLETE` here means index construction completed, not
that source capture or semantic classification is complete. No omitted or redacted document
is rediscovered. Generated navigation files are not counted as source payloads.


### 1.3.9 — R3 content classification (additive to R2)

Every `navigation/FILES.jsonl` row adds a `classification` object with `category`, `basis`, `rule` and `tags`. `kind` remains the original R2 capture role, not the inferred content category. `navigation/FILE_INDEX.json` adds a `classification` summary with format `koa.doc-server.content-classification.v1`, counts and bytes by category and entity, basis/rule frequencies and path tags. The existing file-index format and descriptor are unchanged; their SHA-256 values cover the enriched bytes automatically. Totals count indexed occurrences, not unique files or disk usage.

Labels derive from capture role, exact filenames, path conventions and extensions. `basis` is `capture_role`, `path_hint`, `extension_hint` or `unknown`; this is not a semantic or content analysis. `UNKNOWN` is intentional. Historical and generated tags are only hints; they do not modify exclusion policy. In particular, generic JSON is not automatically semantic data, and metadata describing inventories is not live data. No file is added to or removed from an export because of its classification. R1 context budgets and R2 navigation limits are unchanged.


### 1.4.0 — Unified Corpus (R4, opt-in)

The existing exporters remain unchanged. R4 is a composition stage, not a new capture engine. It reads 1–8 explicitly selected existing DocServer ZIPs from the configured local export directory, with a COMPLETE R2 navigation index and R3 classification. Older ZIPs must be regenerated; a PARTIAL original capture is allowed and reported, but a PARTIAL index is refused. No automatic source discovery or new repository read. Source scopes are not expanded: a documentation-only capture cannot provide code, a code-only capture cannot provide uncaptured wikis, and inventories are not live data. The same captures can produce multiple profiles without another source scan.

- `orientation`: at most three distinct eligible text documentary files (up to 2 MiB each) per indexed identity or unidentified source group, with balanced R1 excerpts. Groups without documents are reported.
- `knowledge`: documentary/wiki capture roles plus document, AI documentation, wiki, schema and contract categories, including those in code snapshots.
- `engineering`: source code, tests, fixtures, configuration, contracts, schemas, AI documentation and the per-group orientation selection.
- `data`: semantic/structured data, datasets, schema/contract, inventory metadata/index and diagnostic reports.
- `total`: all indexed payload occurrences, including UNKNOWN. Optional UNKNOWN inclusion for targeted profiles except Orientation. Classification is path/role heuristic, not content validation or secret filtering.

Output format `koa.docserver.corpus.v2`:
`START_HERE.md`, `AI_CONTEXT.md`, `CONTEXT_MANIFEST.json`, `MANIFEST.json`, `SELECTION.json`, `COVERAGE.json`, `EXCLUSIONS.jsonl`, `index/FILES.jsonl`, `payload/`, `collisions/` when needed, and `evidence/`. No native delivery ZIP wrappers are copied; an original indexed ZIP file may itself be a real payload and is preserved. The original generated navigation and native delivery layout are not reproduced in full. Use the legacy exports for archival fidelity. Per-file `output_path` and `output_sha256` identify exact copied bytes, alongside original container/path/ordinal and classification. Source manifests, index summaries and available capture exclusion metadata are preserved as evidence, not rewritten; they may include local paths. No physical deduplication. A collision or non-portable/long path may be mapped to a distinct output name; always use the index. The original R4 context used R1; since 1.4.2 the unified context is generated by the profile-specific strategy described below. It remains derived, not a Kompiler Context Pack. Groups without eligible samples are explicit.

New loopback API (existing POST CSRF/Origin checks apply):
- GET `/api/export/unified/sources`: local candidate filenames, no arbitrary path input.
- POST `/api/export/unified/preview`: `{sources:[names],profile,include_unknown:false}`; returns counts, source status, and `plan_sha256`.
- POST `/api/export/unified/build`: same fields, `plan_sha256` from preview and `confirm:"BUILD UNIFIED CORPUS"`; returns 202 job ID. The plan is revalidated and selected payload SHA-256 checked during streaming copy; a changed source or invalid checksum aborts without publishing a corpus.
- GET `/api/export/unified/jobs/{id}`: progress and, on completion, existing `/api/download/{ticket}` link.

`manifest.status=COMPLETE` denotes successful composition only; `source_status` retains capture incompleteness. Profile exclusions are recorded separately by indexed row. Limits: 8 sources, 500,000 combined indexed rows, 8 GiB selected payload, 16 GiB per input ZIP, 512 MiB per input index, 64 KiB per index line, 512 MiB copied evidence (each metadata file <=256 MiB). Temporary nested ZIPs are streamed to the export workspace, not extracted by member name. Output is atomic on normal completion; a forced process stop may leave temporary files. No authenticity/signature claim or secret scanner. Review before sharing.


## 1.4.2 — Contextual Intelligence (unified corpus only)

`AI_CONTEXT.md` is now profile-specific. `CONTEXT_MANIFEST.json` retains strategy, records, coverage, truncated and actual_chars and adds profile, SHA-256, budgets and sample kinds. Each sample names the exact output member, source row ID and SHA-256. `text_excerpt` is a bounded UTF-8 prefix; `structure_summary` is a limited structural observation (not full data validation); `metadata_only` contains no content preview. Per-group `status` distinguishes actual text/structure representation from `summary_status`, which also recognizes inventory or metadata-only representation. `archived_sources` counts unique selected hashes within a group; `selected_rows` and `selected_bytes` include all occurrences. `categories` and `category_bytes` describe selected inventory. No payload is removed by sample deduplication. The complete context is limited to 400,000 characters; per-sample reads at most 64 KiB and cumulative reads at most 16 MiB. Legacy documentary context retains R1 unchanged. `MANIFEST.json.context.sha256` binds the generated context. Source status remains independent of context coverage.


### Reading the status in 1.4.2

Check the native manifest for missing and rejected sources, the navigation descriptor for index completeness, `MANIFEST.json.status` and `source_status` for unified composition and original capture, and `CONTEXT_MANIFEST.json.coverage` for context representation. A complete composition can legitimately report partial sources. `summary_status` can reflect metadata-only coverage; it does not assert that content was read. `UNKNOWN` inclusion is not a security override. Original capture policy and all payload selection rules remain unchanged; no physical content deduplication or restoration of the native delivery wrapper is implemented.

## 1.4.3 — Simple export scope

Existing SmartDump preview and delivery routes accept optional `repositories` (1–200 distinct catalog IDs). When omitted, existing profile-wide behavior is unchanged. With this field, only bundled `Profil_Reprise_kOA` is supported, and delivery requires `mode: code` and `documents: profile`. Preview and execution resolve exact live C0 identities, exclude external inventories and bind the selection to the plan digest. Full C0 nested-root boundaries still apply. Missing/unregistered identities (`NO_AUTHORIZED_C0_ROOT` or existing C0 reasons) are explicit; all selected documentary IDs pass independently to the structured exporter. Wiki checkouts are restricted to selected owner roots. Delivery adds `selected_catalog_ids`, `code_unavailable`, and `code_roots_without_artifact`; other fields and index formats remain unchanged. Documentation-only simple mode uses the existing selected structured route with `include_wikis: false`, `include_history: false`, `max_mb: 2048`. The other modes use selected SmartDump delivery with the same documentary defaults and the requested wiki boolean. No new route or arbitrary client-supplied paths.

### Explicit local-only code capture (1.4.5 maintenance, 2026-12-17)

The live additional C0 inventory may contain a `local_snapshot_repositories` array. Only a validated `LocalSnapshot/<id>` row with `code_capture_authority: true`, null GitHub identity and URL, scope `UNKNOWN`, and a safe exact root under the portfolio can authorize local code. The plan identifies these rows with `root_kind: LOCAL_CODE`, and the catalogue exposes `C0_LOCAL_CODE_DECLARED`; both still use the same selected/advanced export pipeline and plan digest. No Git repository is created. If the local root or an ancestor gains a Git marker, the root is excluded with `LOCAL_CODE_GIT_SCOPE_CHANGED` pending C0 reconciliation. The live policy can explicitly expose a separate local documentary-only identity with `catalog_visible: true`, but never authorize its code. This supports independent GF Audit source and historical reports. All existing nested-root, path and filtering controls remain; backup-prefix directories are additionally excluded by the SmartDump profile. `audit_catalog.py` reports `root_kind` without changing existing code-scope status values.
