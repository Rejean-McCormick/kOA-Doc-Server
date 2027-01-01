# RepoSurveyor 1.0 connector — optional native engine

## Ownership and scope

RepoSurveyor is an **independent local tool** that measures engineering scale and creates an AI navigation brief. It is not a secret scanner, Git history analyzer, release certifier, maturity assessor, or replacement for kOA-Diag/GitHub Audit.

Doc Server locates the existing `reposurveyor/survey.py` installation under a recognized local root (commonly `C:\mycode\RepoSurveyor`, possibly with a versioned subfolder). No RepoSurveyor engine is copied into Doc Server.

## Provided workflow

1. Detect the installed engine and list locally present, selectable repositories.
2. Ask for explicit confirmation before scanning a chosen repository. Only one survey runs at a time.
3. Invoke native functions `reposurveyor.survey.survey_project`, `profile.render_profile`, `navigation.build_navigation_brief` and `validate.validate_navigation` in a separate Python worker.
4. Save `survey.json`, `ENGINEERING_PROFILE.md`, `AI_NAVIGATION_BRIEF.md` and `SURVEY_SUMMARY.json` to Doc Server's workspace, then make a ZIP available.
5. Display the engineering profile and AI brief directly in the browser, with bounded reads and SHA-256 checksums.

The subprocess has a ten-minute timeout. Optional `scc`, Ctags and Lizard utilities may be invoked by RepoSurveyor when installed; Doc Server does not impersonate those measurements.

## Safety and authority limits

- AI briefs may include source excerpts. Review them before providing them to an assistant or third party.
- A browser survey does **not** install `AGENTS.md`, `docs/ai/INDEX.md`, or profiles into source repositories.
- Reports remain outside Git checkout roots. Historical evidence and backups are not modified.
- Neither report establishes C1/C2/C3 qualification, deployment status, security or Framework v11 compatibility.
- Framework v11 is optional and nonblocking.
- Invoking a locally trusted third-party Python engine is **not a security sandbox**; verify its installation before running it.
- The standalone overlay's batch launcher may keep a **single current** profile per project; no historical comparison dashboard is provided.

## Local endpoints

`GET /api/survey`; `POST /api/survey/run` with `{repo:"<id>",confirm:"EXAMINER REPOSURVEYOR"}`; `GET /api/survey/jobs/<uuid>`; `GET /api/survey/jobs/<uuid>/content?kind=profile|brief`; `GET /api/survey/download/<uuid>`.

The confirmation token is a protocol constant and remains French even in the English UI; users never have to type it, since the browser sends it after approval.

## UI batch generation — bounded current profiles (Batch UI FIX2)

The RepoSurveyor tab now includes a **Generate engineering profiles in batches** panel. Filter the AI documentation project catalogue, tick up to **5, 10, or 20 available local projects**, review the selection, and click **Generate selected profiles**. The browser requests an explicit confirmation before starting. The local server queues the native RepoSurveyor worker **sequentially**, displays PENDING / RUNNING / SUCCESS / FAILED per project, and offers **Retry failed only** after the batch completes. Successful projects expose **View profile** and **View brief** without leaving the tab.

Batch output is the **same `profiles-current` directory used by the separately installed Docs IA Lot 04 overlay**, under `%LOCALAPPDATA%\kOA\DocServer-AI-Overlay\profiles-current` on Windows. It stores `ENGINEERING_PROFILE.md`, `AI_NAVIGATION_BRIEF.md`, `survey.json`, `PROFIL_INGENIERIE.md` and a SHA-256-checked `CURRENT_PROFILE.json` for each key. AI documentation can read them using its existing **Current RepoSurveyor Profile** view. No historical comparison or archival profile timeline is created. A previously validated current profile is atomically replaced on success and preserved if scanning fails. Invalid existing folders are never silently overwritten.

This is a new **native UI and localhost API** integration; the old `GENERER_PROFILS_LOT.cmd` remains optional and is **not executed by the browser**. Do not run a separate overlay batch concurrently with a UI batch. Neither path writes to source repositories or qualifies evidence. Use 5/10/20 for small runs, or **All available** for the entire known local AI project catalogue in one sequential run. Existing current profiles are replaced only after a validated successful scan; failed projects keep previous profiles. Full batches have no automatic persistence across server restarts. A batch is not resumed after restarting Doc Server; previously committed *current* profiles remain intact.

### Batch API (loopback-only, CSRF and same-origin required for POST)

- `GET /api/survey/batch/catalog` — the known AI project keys, local availability, existing current-profile status, and supported limits.
- `GET /api/survey/batch` and `GET /api/survey/batch/<uuid>` — current in-memory job and per-project status. No historical index.
- `POST /api/survey/batch` with `{"keys":["Kompiler","kOA-Diag"],"limit":5,"confirm":"GENERATE REPOSURVEYOR BATCH"}` — explicit bounded batch request.
- `GET /api/ai-docs/profile?key=<key>&kind=profile|brief` — existing current-profile reader, already checksum validated.

The UI sends its confirmation token only after browser confirmation. Remote clients, arbitrary paths, unrecognized AI keys, duplicate selections, and concurrent single/batch RepoSurveyor runs are refused.

### Full catalogue mode (FIX4)

The **Select all available** action selects every locally verified AI project (including the current kOA Doc Server checkout when its known path is verified). The server processes entries sequentially, and the browser displays per-project progress. A `survey.json` may now contain up to **64,000,000 bytes**, consistently in the producer and the AI profile reader. Oversize errors include the actual size and accepted limit. The engine is not a security sandbox, and no source checkout is modified.

### Live C0 profile catalogue

C0 is the authority for active batch roots. Historical AI keys remain bound
to explicit repository identities so their validated current profiles and
bundled guidance stay readable. Every additional validated live C0 identity
gets a profile-only catalogue entry in memory, without a second path register,
invented documentation, installation, or automatic scan. The derived folder
key is stable across case changes and checkout movement and is bound to the
full identity; its current-profile marker records that identity. An absent,
unknown, unregistered, inactive or unsafe root cannot be surveyed. Restart
Doc Server after updating C0. Removing a live-only identity from C0 hides
that catalogue row without deleting its local profile files.

Use **Select missing profiles** to select only available projects without
a validated current profile (including newly registered C0 projects), then
explicitly confirm **Generate selected profiles**. A current profile is
checksum-validated, not a guarantee of freshness or engineering qualification.
