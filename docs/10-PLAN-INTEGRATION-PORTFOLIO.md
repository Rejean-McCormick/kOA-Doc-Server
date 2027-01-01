# SmartDump portfolio integration plan

## Implemented

- Resolves projects from declared SmartDump paths, falling back to historical C0 mappings where needed. Actual local existence is checked at runtime.
- Supports unique selection and eligible-document exports for catalog and additional projects under the same exclusion rules.
- Calls independent tools (kOA-Diag, Kompiler and RepoSurveyor) only when recognized and explicitly requested.
- Reads the `initkoa-docs` checkout and links to its external portal; it does not merge or deploy that project.
- Treats Framework v11 as observational and optional: its absence does not block document browsing or ZIP creation.
- Displays bundled AI-documentation proposals separately from the local documents already installed in source projects.

## Explicit non-goals and limits

- No invented API, command or executor for the 82 snapshot projects. Snapshot files and paths do not define contracts for 82 independent services.
- Additional SmartDump projects are not automatically designated as official GitHub repositories or C0 architecture roles.
- The Kristal 0.7.1 catalog and historical evidence are not altered, synchronized or promoted.
- RepoSurveyor measurements do not replace the documented 26 target interfaces or any qualification proof.
- SmartDump code snapshots are never extracted or executed by the importer. There is no blanket auto-diagnostic campaign.

## Maintenance policy — stable architecture since 1.4.2

The first refactoring cycle is complete. Native SmartDump delivery, classified navigation indexes, optional Unified Corpus composition and specialized contexts are implemented. Preserve existing formats and C0 authority. Physical deduplication, additional identity reconciliation and changes to large-file policy are deferred ideas, not committed releases. Prefer observed defects and demonstrated workflow needs over further architectural refactoring.

## Future integrations (only on demonstrated need)

Add adapters **one contract at a time**, with an identified owner, pinned version, approved read scope, explicit consent, output format, validation and safe rejection behavior. A directory's presence alone is not permission to execute it.

Version 1.4.3 addresses a demonstrated usability need only: three simple content choices and a closed advanced panel. Other deferred optimizations remain deferred.
