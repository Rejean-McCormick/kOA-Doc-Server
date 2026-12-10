# Cumulative AI documentation — retained in Doc Server 1.4.2

## Scope and authority

The **AI documentation** tab reads **246 bundled proposed documents** for **85 components** (82 SmartDump projects and three complementary components), prepared in cumulative batches 01–04. These are editorial proposals derived from dated snapshots, **not** qualification or proof of the current state of local repositories.

The proposals live in `ai_corpus/` so they can be viewed offline before installing the overlay. Source repositories own their contracts, `AGENTS.md`, tests, and decisions. Opening Doc Server never installs any proposal.

## Reading mode

Choose a project and a document, then select one of two sources:

- **Bundled proposal**: an archived editorial document from the cumulative overlay, which may differ from today's source code.
- **Installed local file**: reads only a declared eligible local path. The UI shows whether content is `IDENTIQUE`, `DIFFERENT` or only `PROPOSE` in the bundled manifest. These backend state identifiers are deliberately not renamed.

The documents include `docs/ai/INDEX.md`, `AI_CONTEXT.md`, `OPERATIONS.md` for 13 central projects, and selectively proposed `AGENTS.md`. Existing owner documents must not be overwritten.

## Current RepoSurveyor profiles

RepoSurveyor remains the engineering measurement engine. Running the standalone overlay's `GENERER_PROFILS_LOT.cmd --confirmer` is an independent, opt-in workflow; merely opening the tab does not run it. The viewer may read the current `ENGINEERING_PROFILE.md`, `AI_NAVIGATION_BRIEF.md` and optional French-named `PROFIL_INGENIERIE.md`, provided the accompanying `CURRENT_PROFILE.json` hashes match.

Profiles are kept outside repositories under `%LOCALAPPDATA%\kOA\DocServer-AI-Overlay\profiles-current\<key>`, with **one current state per project** and no history or comparison. Review generated snippets before sharing them.

## Installed overlay and English interface

The user's cumulative batch 04 may already be installed. **Do not rerun the overlay just to switch the Doc Server UI to English.** The English UI/README/documentation update is restricted to the Doc Server application. The already-installed AI guidance in the 85 owner projects is intentionally preserved, as are the original dated French proposals inside `ai_corpus/`.

The product's API confirmation tokens, corpus manifest format, status enums and source file names are not translated because they are integration contracts. These details do not prevent an English user interface.

Framework v11.0.0-draft.4 remains optional and nonblocking; no maturity status or historical evidence is promoted.


## Relationship to Unified Corpus

The dated 246-document overlay is independent of the new `AI_CONTEXT.md` generated during Unified Corpus composition. The latter is a bounded derivative of selected verified capture payloads, not an update to the overlay, a RepoSurveyor profile, a qualification, or a replacement for owner-controlled `docs/ai/AI_CONTEXT.md`. The 1.4.2 documentation refresh does not modify `ai_corpus` or any owner repository.
