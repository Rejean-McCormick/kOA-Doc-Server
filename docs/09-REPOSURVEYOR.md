# RepoSurveyor 1.0 connector — optional native engine

## Ownership and scope

RepoSurveyor is an **independent local tool** that measures engineering scale and creates an AI navigation brief. It is not a secret scanner, Git history analyzer, release certifier, maturity assessor, or replacement for kOADiag/GitHub Audit.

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
