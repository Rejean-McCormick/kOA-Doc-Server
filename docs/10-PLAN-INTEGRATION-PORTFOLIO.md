# SmartDump portfolio integration plan

## Implemented

- Resolves projects from declared SmartDump paths, falling back to historical C0 mappings where needed. Actual local existence is checked at runtime.
- Supports unique selection and eligible-document exports for catalog and additional projects under the same exclusion rules.
- Calls independent tools (kOADiag, Kompiler and RepoSurveyor) only when recognized and explicitly requested.
- Reads the `initkoa-docs` checkout and links to its external portal; it does not merge or deploy that project.
- Treats Framework v11 as observational and optional: its absence does not block document browsing or ZIP creation.
- Displays bundled AI-documentation proposals separately from the local documents already installed in source projects.

## Explicit non-goals and limits

- No invented API, command or executor for the 82 snapshot projects. Snapshot files and paths do not define contracts for 82 independent services.
- Additional SmartDump projects are not automatically designated as official GitHub repositories or C0 architecture roles.
- The Kristal 0.7.1 catalog and historical evidence are not altered, synchronized or promoted.
- RepoSurveyor measurements do not replace the documented 26 target interfaces or any qualification proof.
- SmartDump code snapshots are never extracted or executed by the importer. There is no blanket auto-diagnostic campaign.

## Future integrations

Add adapters **one contract at a time**, with an identified owner, pinned version, approved read scope, explicit consent, output format, validation and safe rejection behavior. A directory's presence alone is not permission to execute it.
