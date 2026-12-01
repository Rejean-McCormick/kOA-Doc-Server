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
| `POST /api/diagnostics/run` | `{confirm:"EXECUTER DIAGNOSTIC"}`; bounded local kOADiag task |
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
