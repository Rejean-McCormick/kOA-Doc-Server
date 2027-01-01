# kOA Doc Server

**Local-first documentation, AI navigation and provenance-aware exports for the kOA ecosystem.**

**Current maintenance release: 1.4.6 — Text-based Git documentary portfolio.**

Explorer includes full-height group cards and a Text-based Git group sourced from the existing C0 additional register or its bundled documentary fallback. The group covers 20 repository roots, 7 associated wikis, and 2 local dossiers with unverified Git status. Text-based documents in numbered folders and root Markdown are readable and exportable under the existing privacy, type and size filters; no text-based checkout is authorized for SmartDump code capture by this change. A legacy customized group layout gains the new group without losing existing groups; subsequent edits are respected. All reads use local paths. No automatic clone, pull or push.

**Previous maintenance (1.4.5): audited inventory and separate code/documentary scopes.** The advanced SmartDump panel can combine all registered code roots with the entire documentary catalogue without requesting code for documentary-only projects. Local-origin-only identities without an accessible GitHub repository are displayed without a broken link. The catalogue projects all three validated live C0 registers. Exact LocalSnapshot path aliases are reconciled with declared GitHub identities; documentary-only entries remain visible without gaining code export authorization. Current documentary root observations override obsolete SmartDump paths. The conservative refactoring cycle is closed. Maintain the existing architecture; implement further changes only for demonstrated operational needs. See [validation and remaining limits](docs/07-VALIDATION.md#142-stable-reference--december-8-2026).

**2026-12-17 local code reconciliation.** Live C0 supplementary declarations may explicitly authorize local-only code via `local_snapshot_repositories` and `code_capture_authority: true`. These entries are shown separately from GitHub identities and have no GitHub link. No code capture is inferred from snapshots, documentary policies or fallback data. An authorized local root that becomes a Git checkout is blocked pending reconciliation. GF Audit source and historical reports are independent catalogue entries. Existing secret-name, backup, symlink and nested-repository filters remain in force; review the archive before sharing. The local audit distinguishes local code from registered Git identities and documentary-only sources. The Univers-Cité Chrétienne reconciliation preserves an independent relational encyclopaedia as a local-only source. Christian heritage is its initial corpus, not its intellectual boundary. Separately, the Catholic calendar and Mediatheque-Catho have verified public Git identities, and the latter has an observed associated Wiki. Dated .bak_* copies are excluded from code captures.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](#requirements) [![Local](https://img.shields.io/badge/HTTP-127.0.0.1-1e6864)](#security-and-boundaries) [![Framework](https://img.shields.io/badge/Kristal%20v11-optional-1e6864)](docs/02-STANDARD-KRISTAL-FRAMEWORK-V11.md)

kOA Doc Server provides a single **browser-based workspace** for exploring the kOA repository portfolio, reading owner-controlled documentation and wikis, viewing AI documentation proposals, running trusted local RepoSurveyor scans, and exporting bounded ZIP packages with SHA-256 provenance.

**The application does not certify maturity, modify owner repositories, publish to GitHub, or promote historical evidence.** Its documentary AI context package is not the Kompiler semantic Context Pack.

## GitHub repository description (261/350 characters)

> Local-first documentation workspace for the kOA ecosystem. Browse repositories and wikis, read AI documentation and RepoSurveyor profiles, export provenance-aware ZIP packages, and inspect diagnostics without modifying source repositories or promoting evidence.

## At a glance

| Area | Capabilities | Explicit limits |
| --- | --- | --- |
| **Explorer** | Browse eight Kristal 0.7.1 domains, two language working contexts, and an additional SmartDump domain; select by domain or repository | Duplicate selections export only once; categories are not maturity levels |
| **Documents** | Search and preview allowed local Markdown, text, contracts and schemas | No arbitrary source-code browsing; sensitive paths excluded |
| **Exports & AI packs** | Documentary ZIPs, structured IA, SmartDump delivery, and five optional Unified Corpus profiles with specialized `AI_CONTEXT.md` | Documentary context is **not** a `kompiler.context-pack/1.1` |
| **Diagnostics** | Read native kOA-Diag and GitHub Audit summaries; optionally run local kOA-Diag | Observations do not qualify or promote evidence |
| **Kristal Standard** | Inspect local 11.0.0-draft.4 Framework and Integration Pack signals | **Optional, nonblocking, never a forced migration** |
| **Local sources** | Review declared and observed repository paths and availability | Missing paths are not invented or cloned |
| **RepoSurveyor** | Explicit local survey; read `ENGINEERING_PROFILE.md` and `AI_NAVIGATION_BRIEF.md`; download ZIP | No maturity/security score, automatic history or source-repo writes |
| **Wikis** | Read independent local `.wiki` checkouts, register a path and prepare a derived C0 mirror | No GitHub sync/publishing; C0 mirror requires complete canonical sources |
| **AI documentation** | Browse 246 snapshot-based proposals for 85 components and compare with installed local copies | Proposals are editorial, not qualifications; no installation from the reader |
| **App documentation** | Architecture, contracts, security and operating guides | English app-level guides; some newer export controls and historical sections are French; owner content retains its source language |

## Requirements

- **Windows:** Python 3.10 or later and an up-to-date browser; native `.cmd` launchers are included. No PowerShell scripts required.
- **Other OS:** Python 3.10+ with `python run.py` (source-root mappings may need `--root`).
- **Core runtime:** Python standard library only; no Node.js, CDN, Docker or database needed.
- **Optional tools:** local RepoSurveyor, Kompiler, kOA-Diag, Kristal Framework and owner wiki render script, each under its own contract.

## Quick start (Windows)

For a fresh standalone extraction, open the application directory and run:

```cmd
VERIFIER_DOC_SERVER.cmd
LANCER_DOC_SERVER.cmd
```

The first launcher verifies the release SHA-256 manifest and runs the Python test suite. The second starts the local HTTP server and opens the workspace in your browser. The server listens on **`127.0.0.1` only**, never on all network interfaces.

Alternatively:

```cmd
py -3 run.py --root "C:\mycode"
py -3 run.py --data "D:\DocServerData" --port 8765
```

The default workspace is `%USERPROFILE%\Downloads\kOA_DocServer` and ZIP exports are stored in `exports/`. Output is not written to source repositories.

### Historical update: already-installed 1.3.1 (not the 1.4.2 procedure)

**Use the accompanying English-language in-place updater, rather than reinstalling the cumulative AI overlay.** It is designed for the existing application directory:

```text
C:\mycode\DocServer\kOA-Doc-Server
```

The guarded update verifies original-file hashes and creates a backup in `C:\mycode\DocServer\backup`. Keep the Doc Server process stopped while updating. Your already-installed 244 owner-repository documents and two protected Konnaxion/Orgo index conflicts are **not touched**.

## Language working contexts

Explorer adds **Languages — Linguistic Engineering (GF)** (6 projects) and **Languages — Multilingual Production** (8 projects). Select either or both; the two shared projects (`GF_Wordbench` and `ars-magna-defluens`) are exported once, for a total of 12 distinct projects. These are Doc Server documentation groups, not C0 roles or maturity levels. Existing Kristal groups are preserved; six formerly unclassified snapshot projects are now classified under the language domains. The local extension is loaded independently of whether the native or fallback catalog is active. Native catalog files and source repositories are not modified. Restart Doc Server after updating.

## Normal workflow

1. Open **Explorer**, search or select one or more domains/repositories.
2. Go to **Documents** and inspect the source files and profile (`Essential`, `Technical`, `Extended`).
3. Open **Exports & AI packs**, select a documentary ZIP or bounded AI context, set the size budget, optionally include local wiki pages, and export.
4. Inspect `MANIFEST.json` and the excluded/missing entries before sharing the ZIP.
5. Use **RepoSurveyor** to survey an available repository and read the engineering profile or AI navigation brief in the browser. Reviews are on demand.
6. Browse **Wikis** and **AI documentation** independently. The AI reader does not install documents.

## 81 retained snapshots, 85 AI components

The dated November 20 SmartDump contains 82 original source-root snapshots; the local inventory retains 81. The documentation overlay provides **246 documents across 85 components** (81 retained, three supplemental, and the current Klinik snapshot). The catalog separately uses a filtered editorial fallback for C0 target roles, which should not be confused with 81 retained local snapshots or 85 AI-documentation components. A source folder's current availability is checked at runtime.

You can import a newer SmartDump **index only** with `IMPORTER_SMARTDUMP.cmd`; no nested code ZIP is extracted or executed. The optional overlay installer is a separate workflow and is **not needed** to view bundled proposals.

## Contracts and provenance

Documentary exports include `MANIFEST.json` and `SELECTION.json`; optional AI exports add `CONTEXT.md` and `CONTEXT_MANIFEST.json`. File entries include relative paths, repository identifiers, SHA-256 and sizes. Skipped files and unavailable repositories are reported, and overall status can be `PARTIAL`.

The native **Kompiler** semantic protocol is different (`kompiler.context-pack/1.1`). Doc Server validates and delegates explicit read-only operations to the actual Kompiler engine; it does not synthesize semantic identities, hashes or epistemic claims.

Native API endpoints and exact confirmation tokens are documented in [API and export contracts](docs/04-CONTRATS-API-ET-EXPORTS.md). These stable identifiers remain unchanged across the English UI edition.

## Security and boundaries

- Binds HTTP to **`127.0.0.1` only**; do not publish the port behind a proxy, tunnel or LAN listener.
- Mutating API calls require `X-KOA-CSRF`, valid loopback origin and bounded JSON.
- Excludes symlinks escaping the root, traversal, `.git`, backups, secrets, `.env`, private evidence, diagnostic data and executable artifacts from document exports.
- The exporter cannot guarantee sensitive phrases are absent **inside** permitted Markdown. Review before sharing.
- Exports are limited by file size, document count and budget; unavailable inputs are listed, not silently replaced.
- No automatic `git clone`, `pull`, `push`, GitHub publication, source-code overwrites, Framework migration, certification or historical proof promotion.
- RepoSurveyor briefs and generated profiles may contain code excerpts. Sharing is the operator's decision.

## Architecture and guides

Read these English guides in order:

1. [Architecture and responsibilities](docs/01-ARCHITECTURE.md)
2. [Kristal Framework v11: optional compatibility](docs/02-STANDARD-KRISTAL-FRAMEWORK-V11.md)
3. [Documentation portal and Context Packs](docs/03-PORTAIL-ET-CONTEXT-PACKS.md)
4. [Local API and export contracts](docs/04-CONTRATS-API-ET-EXPORTS.md)
5. [Diagnostics and historical evidence](docs/05-DIAGNOSTICS-ET-PREUVES.md)
6. [Operations and security](docs/06-OPERATIONS-SECURITE.md)
7. [Validation and tests](docs/07-VALIDATION.md)
8. [Filtered SmartDump inventory](docs/08-SMARTDUMP-INVENTAIRE.md)
9. [RepoSurveyor connector](docs/09-REPOSURVEYOR.md)
10. [Portfolio integration plan](docs/10-PLAN-INTEGRATION-PORTFOLIO.md)
11. [Wikis and derived mirrors](docs/11-WIKIS-ET-MIROIRS.md)
12. [Cumulative AI documentation](docs/12-DOCUMENTATION-IA-CUMULATIVE.md)
13. [SmartDump delivery](docs/13-SMARTDUMP-DELIVERY.md)
14. [Changelog](docs/CHANGELOG.md)

## Source ownership and localization scope

The README and app-level technical guides primarily use English. The application also includes French controls for newer export workflows. The embedded `ai_corpus` contains the retained dated proposals and current Klinik documentation and may contain French text: translating those would change the evidence-like snapshot corpus and no longer match the documents already deployed across owner repositories. The language edition does **not** replace those owner-controlled documents, including the two preexisting Konnaxion and Orgo indexes.

**License:** Use the terms supplied by the repository owner; this package does not infer or add a license not present in the source.

## RepoSurveyor — batch profiles in the browser

The RepoSurveyor tab has a **Batch engineering profiles** panel for explicitly selecting and surveying **5, 10, 20, or all available** local AI-documentation projects per run. It shows live progress per project and supports **Retry failed only**. Successful results are written only to the single current-profile folder used by the Docs IA overlay, and are immediately viewable in **AI documentation**. The separate `GENERER_PROFILS_LOT.cmd` remains available, but the UI does not execute the CMD script. No Git operations, owner-repository writes, history timeline, or maturity promotion are performed. See [batch scope and endpoints](docs/09-REPOSURVEYOR.md).

**Full batch FIX4:** Select all available projects directly in RepoSurveyor, then confirm once. The same native local engine scans sequentially and continues past individual project failures. `survey.json` is accepted up to 64 MB with explicit diagnostic errors when too large. No repository writes, automatic certification, or batch history.

## Local path reconciliation — 2026-11-26

At startup, a valid local C0 `docs/inventory/repositories.json` takes precedence over the bundled canonical path list; the bundled list remains the offline fallback. This is a read-only path resolution, not a certification or a change to Git identities.

The November reconciliation used `Grammatical-Framework-audit` as the documentary label for `C:\mycode\Grammatical-Framework\gf-audit`. The December reconciliation registers the source checkout at `C:\mycode\Grammatical-Framework\Grammatical-Framework-audit` and retains the earlier folder as `LocalSnapshot/gf-audit-reports`. Use the source checkout for current code and agent instructions. For the historical archive, the scan admits only allowlisted top-level reports in dated `run_YYYYMMDD_HHMMSS` directories. See the [C0 inventory and documentary policy](https://github.com/Rejean-McCormick/kOA-Digital-Ecosystem/blob/main/docs/inventory/README.md).

The C0 `docs/inventory/documentary-sources.v1.json` lifecycle policy (bundled copy offline) is applied after native/fallback catalogue and SmartDump declarations are combined. Archived `Kristal-Reference` (2026-10-03) is excluded; the two historical Konnaxion diagnostic views consolidate into KonnaxionDiag; `LevelUpDiag-Kristal` consolidates into the declared local Navigation diagnostic. Generic `UCKK` is a functional domain, not a checkout: its category includes the existing Assets, Moodle and Ops Console sources. Other declared UCKK projects remain available. Raw native and historical declarations are preserved; old IDs are no longer selectable. No Git rename or publication authority is inferred.

The reference fixture contains 87 active documentary sources (from 92 before path reconciliation). Availability remains a local runtime observation. Restart Doc Server after policy changes.

## Export scope: current documentation (November 26, 2026)

Both ordinary ZIP/AI-context and structured total exports default to current documentation. They prune `docs/publications/releases/` before walking it and skip raw/detail diagnostic subtrees and `.err.txt`, `.out.txt`, `.scan.txt` inside dated `run_YYYYMMDD_HHMMSS` directories. `summary.md` and `AI_READY.md` remain eligible under the existing document roots. Check **Include historical generated publications and admissible diagnostic details** (or the equivalent French checkbox) to opt back into those previously eligible files. The option never expands document roots, extensions or security limits: `.gfo`, `.pgf`, `.log`, private paths, backups, etc. stay excluded as before. GF Audit uses the separate allowlisted local report archive described above. Historical mode does not expand that allowlist, and no Git checkout identity is inferred. Browsing Documents and independent wiki exports is unchanged. No source file is deleted or edited.

Manifest `scope_policy` records intentional exclusions separately from errors; COMPLETE means complete within the requested scope, not all historical files. Pruned directories are counted as paths, not traversed to calculate descendant file counts.

## SmartDump delivery (1.3.6)

In Exports & AI packs, use the bundled MULTiSmartDump profile to deliver code, data inventories and reports alongside an optional structured documentation archive. See [SmartDump delivery](docs/13-SMARTDUMP-DELIVERY.md). Existing document exports remain unchanged. The engine and Reprise kOA profile are included under `MULTiSmartDump/`; no external installation or environment variable is needed.

Code roots are read exclusively from live C0 `docs/inventory/repositories.json`, plus its declared additional repositories and companion tools. No third-party clone discovery or workspace-parent fallback. Profiles control filters, inventories and reports only.


## Simple compilation (1.4.3)

Open **Exports & AI packs**. Select applications directly there, or in Explorer (the same selection). Check any combination of **Doc**, **Wiki**, and **Code** and compile one ZIP. Only Doc is checked by default; at least one content type must be selected. The **Mode avancé** disclosure is closed on page load; expand it to access all previous formats, budgets, history switches, native profiles, Unified Corpus and Kompiler.

Doc adds the selected structured documentation export. Wiki adds only the local wiki checkouts associated with selected applications, independently of Doc. Both use a 2 GiB budget with history off. Code uses bundled SmartDump `code` mode, with a separate structured archive added only if Doc or Wiki is checked. Native snapshots can still contain repository documentation. Native code filters and size limits still apply; admitted repository-local data may be present. External inventory roots and global reports are not scanned in simple mode. Only exact C0-authorized identities may supply code; unavailable or undeclared roots are reported as PARTIAL, with available selected documentation retained. Wiki checkouts are limited to the existing local library associations for selected owners. Unified Corpus and AI_CONTEXT.md generation remain available in advanced mode.

## Choosing an advanced export (formats retained from 1.4.2)

| Need | Export |
| --- | --- |
| A few projects, original documents | Documentation archive (Essential / Technical / Extended) |
| Bounded text overview of selected documents | Document-based AI context (`CONTEXT.md`) |
| Broad documentation and independent wikis | Export total structuré pour IA (`START_HERE.md`, `INDEX_GLOBAL.json`) |
| Authorized code, data inventories, reports and optional documentation | SmartDump delivery, mode `tout` (or `code` / `donnees`) |
| AI work on an existing captured corpus | Composer un corpus IA unifié: Orientation, Knowledge, Engineering, Data or Total |

**Recommended routine:** create a native SmartDump with the desired mode and documentation/wiki options, or a structured documentary capture when only documents are needed. Add a separate structured capture when broader catalogue/wiki coverage is required. In the Unified Corpus panel, click *Lister les captures locales*, select the desired existing captures, choose a profile, preview and confirm *Construire le corpus ZIP*. Reuse those captures for other profiles without scanning repositories again. Select only the scope required for the task. Older captures lacking a complete classified index must be regenerated for this workflow; their legacy formats remain usable.

Start a unified corpus with `START_HERE.md` and `AI_CONTEXT.md`; use `index/FILES.jsonl` for exact files and original provenance, and `COVERAGE.json`, `EXCLUSIONS.jsonl` and `evidence/` for limitations. The context is an orientation aid, not the entire corpus. Keep native archives as the capture reference. `COMPLETE` composition does not convert a `PARTIAL` capture into a complete one. See [contracts](docs/04-CONTRATS-API-ET-EXPORTS.md) and [operations](docs/06-OPERATIONS-SECURITE.md).


### Personnalisation des groupes de l’Explorer

Dans l’Explorer, ouvrir **Edit groups** pour créer, renommer ou supprimer des groupes, ajouter des dépôts connus au moyen du sélecteur filtrable, ou retirer un dépôt avec ×. **Apply to draft** modifie le brouillon ; **Save changes** enregistre l’ensemble, **Cancel** abandonne le brouillon et **Restore defaults** remet les groupes de référence dans le brouillon.

Les groupes sont des vues locales de sélection, y compris le portefeuille officiel et Konnaxion & Orgo. Le fichier `explorer-groups.v1.json` se trouve dans le répertoire de travail `--data` (par défaut `~/Downloads/kOA_DocServer`). Il est indépendant des fichiers distribués et du catalogue Kristal. Les dépôts sans groupe restent visibles dans **Ungrouped repositories** ; aucun dépôt n’est effacé. Les groupes peuvent se chevaucher sans doubler les dépôts à l’export. Une personnalisation enregistrée remplace l’organisation de référence dans l’Explorer ; les nouveaux dépôts restent accessibles dans la section sans groupe jusqu’à leur classement ou à la restauration des valeurs par défaut.

`GET /api/explorer/groups` fournit les groupes, les valeurs par défaut et une révision. `POST /api/explorer/groups` accepte `{revision, groups}` ou `{revision, reset: true}` avec le jeton CSRF habituel ; une révision obsolète est refusée. L’export documentaire classique conserve la révision et les groupes sélectionnés dans `SELECTION.json` / `MANIFEST.json`. Les autres compilations continuent à utiliser les identifiants uniques de dépôts et les métadonnées du catalogue de référence.

<!-- koa-public-audit-links:begin -->
**Public audit / Audit public** — [Validations / Validation dashboard](https://rejean-mccormick.github.io/kOA-Graph/index.html#validations) · [Dernier audit / Latest audit](https://rejean-mccormick.github.io/kOA-Graph/audits/latest/)
<!-- koa-public-audit-links:end -->

## SmartDump scope and replay checks · 2026-12-23

The integrated profile writes one `c0_coverage` row per canonical live inventory entry in REPRISE_MANIFEST.json. It distinguishes unselected, unavailable, incomplete and captured projects without expanding the selected roots. The code-only plan and the data-inventory scope stay separate. Each completed code snapshot carries a `replay` report based on actual ZIP members. NAMES_PRESENT only reports non-empty named prerequisites. NOT_ASSESSED and MISSING do not claim that tests can run. The distribution status and replay scope are distinct.

By default the profile preserves local exclusions. The optional CLI flag `--reviewed-v9` of `MULTiSmartDump/Profil_Reprise_kOA/reprise.py` permits only three Arketype model receipts and three Pastorale fixture states in their exact v9 directories after local review. It does not expand the repository selection, override local ignore rules or enable general build capture. Verify their contents before choosing this option. Keep personal content outside shared exports. The profile reports missing Workflow PDF/handouts and the Klinik lockfile without automatically adding them.

The inventory owner's script `scripts/validate_reprise_scope.py` checks an extracted archive separately. The new fields do not repair older ZIPs. Never infer a complete portfolio from a total count.

## Explorer working groups - 2026-12-23

The dated SmartDump group contains exactly the 55 captured repository identities from the supplied delivery. The Medical (Médical) group contains Klinik, Pathos and Klinik-Pathos-Diag. Existing saved layouts receive these working groups on first reconciliation, preserving unrelated custom groups and extra medical dependencies; subsequent explicit edits are respected. Both obsolete MediKristal identities and historical snapshot aliases are excluded by the C0 documentary lifecycle policy (also in the bundled offline fallback). Live C0 is still the sole source of code-capture authority. Restart after applying both source overlays. No GitHub repository is archived or deleted.
