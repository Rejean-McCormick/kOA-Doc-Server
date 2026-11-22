# Kristal Framework v11 — optional, nonblocking compatibility

**Inspected reference:** `Kristal-Framework` **11.0.0-draft.4**, from the supplied repository snapshot. This is a **draft reference**, not certification and not a retroactive requirement for existing content.

## Semantic model

- Canonical internal identities use **KQ** (entities/qualifiers), **KP** (predicates), **KA** (assertions) and **KS** (sources), with `namespace_id` in the logical key. Wikidata `Q` and `P` identifiers are *external references*, not internal identity keys.
- Lexical dictionaries hold language-specific labels and translations separately from canonical identities. A translation never replaces an identity; a missing translation must not be invented.
- Wikidata alignment uses an explicit, versioned and approved crosswalk, not automatically accepted mappings.
- Versioned lexical layers include SHA-256 provenance, precedence and fallback rules, and distinguish `direct`, `fallback` and `missing` coverage.
- `Kristal-Integration-Pack` **0.3.0-alpha.1** can read derived views and perform a preflight against 11.0.0-draft.4. It does not authorize, activate, approve or publish the source graph.
- `Kristal-Authoring-Kit` draft.4 remains an authoring tool; migration from the historical 0.7.1 catalog requires separate approval.

## Doc Server behavior

| Component | Behavior | Blocks documentary exports? |
| --- | --- | --- |
| Kristal-kOA-Ecosystem 0.7.1 | Reads `views/doc-server/catalog.v1.json` in its native format | No |
| Framework 11.0.0-draft.4 | Reports local version and presence of v11 schemas | No; warning only |
| Integration Pack | Reads declared version and pin metadata; no execution without a validated artifact | No |
| Document viewer and ZIP | Keeps relative paths and SHA-256; never invents KQ/KP/KA/KS identities | No |
| Documentary AI ZIP | Labels content as derived and uses its own format | No |
| Kompiler semantic Context Pack | Invokes native Kompiler only for an explicitly approved read-only request | Only the requested optional operation |
| Legacy-to-v11 migration | Not implemented or initiated | No |

The Standard panel surfaces backend states `DISPONIBLE`, `ABSENT`, `VERSION_DIFFERENTE` or `INCOMPLET` as observational labels only. File presence is not comprehensive schema validation or Framework qualification.

## Evidence and future integration

The kOA progression **Specified → Implemented → Qualified → Integrated → Verified in operation** cannot be advanced by a file-presence preflight. Preserve revision pins, provenance and owner-issued validation results. Future adapters may include an optional `framework_profile` in ZIP manifests, validated derived v11 views, source-owned crosswalk references and explicitly approved qualification workflows. Doc Server must never manufacture semantic claims.

**Reference sources:** `Kristal-Framework/README.md`, `spec/v11/`, `schemas/v11/`, `tools/v11/`; `Kristal-Integration-Pack/docs/ALIGNMENT_V11.md` and `contracts/v11-framework-pin.json`; Kompiler's v11 derived-context and context-pack contract documentation.
