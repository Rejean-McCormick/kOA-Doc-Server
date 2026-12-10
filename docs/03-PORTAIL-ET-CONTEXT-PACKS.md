# Documentation portal and Context Packs

## Integration without merging ownership

The GitHub repository `initkoa-docs` corresponds to the local checkout `C:\mycode\HomePage\docs-initkoa-org`. Its MkDocs publication pipeline and public site at <https://docs.initkoa.org> remain owned by that project. Doc Server reads eligible local documents, offers documentary exports and provides a portal link. It does not copy, deploy or replace the portal.

The portal's `sync_koa_target.py` and `sync_wikis.py` scripts retain their own responsibilities for attributed C0 and wiki mirrors. They are not silently replicated or executed by Doc Server.

## Distinct AI delivery formats

**Doc Server documentary context:** a ZIP containing `CONTEXT.md`, `CONTEXT_MANIFEST.json`, `MANIFEST.json` and `SELECTION.json`. Bounded Markdown excerpts come from selected local documents with provenance references. Format: `koa.doc-server.document-context.v1`. This is text context, **not** a Kompiler semantic artifact.

**Kompiler semantic Context Pack:** the separate `kompiler.context-pack/1.1` protocol owned by Kompiler. It requires an installed native engine and dependencies, validated `kompiler.query` request and approved read-only operations. Doc Server does not generate `context_pack_id`, `semantic_hash` or epistemic assertions on Kompiler's behalf.

**Unified Corpus (1.4.2):** optional `koa.docserver.corpus.v2` composition from verified indexed captures. Its `AI_CONTEXT.md` provides bounded profile-specific excerpts, structural summaries and metadata-only references; `CONTEXT_MANIFEST.json` binds the context and sample provenance. Full selected payloads remain accessible through `index/FILES.jsonl`. This is neither the legacy documentary `CONTEXT.md` nor the Kompiler semantic protocol. The separate structured IA export preserves whole eligible documents and wikis without a flattened context.

Kompiler or v11 adapter unavailability must never disable ordinary document browsing and ZIP exports.

## Provenance and redistribution

Exports record relative document paths, repository identities, SHA-256 hashes and sizes. Manifests distinguish included, skipped and unavailable files with relative payload paths; source evidence and provenance metadata in SmartDump and Unified Corpus may also contain local absolute paths. Private proofs and historic reports are excluded by default. Operators must review licenses and sensitive content before distributing a ZIP.

## Simple compilation (1.4.3)

Open **Exports & AI packs**. Select applications directly there, or in Explorer (the same selection). Choose **Documentation only**, **Documentation + Code**, or **Documentation + Code + Wikis** and compile one ZIP. The default is Documentation only. The **Mode avancé** disclosure is closed on page load; expand it to access all previous formats, budgets, history switches, native profiles, Unified Corpus and Kompiler.

Documentation only uses the existing selected structured export (2 GiB budget, history and wiki checkouts off). The two code options use bundled SmartDump `code` mode and selected structured documentation, with wiki checkouts off or on. Native code filters and size limits still apply; admitted repository-local data may be present. External inventory roots and global reports are not scanned in simple mode. Only exact C0-authorized identities may supply code; unavailable or undeclared roots are reported as PARTIAL, with available selected documentation retained. Wiki checkouts are limited to the existing local library associations for selected owners. Unified Corpus and AI_CONTEXT.md generation remain available in advanced mode.

