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
