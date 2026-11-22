# Documentation portal and Context Packs

## Integration without merging ownership

The GitHub repository `initkoa-docs` corresponds to the local checkout `C:\mycode\HomePage\docs-initkoa-org`. Its MkDocs publication pipeline and public site at <https://docs.initkoa.org> remain owned by that project. Doc Server reads eligible local documents, offers documentary exports and provides a portal link. It does not copy, deploy or replace the portal.

The portal's `sync_koa_target.py` and `sync_wikis.py` scripts retain their own responsibilities for attributed C0 and wiki mirrors. They are not silently replicated or executed by Doc Server.

## Two distinct AI delivery formats

**Doc Server documentary context:** a ZIP containing `CONTEXT.md`, `CONTEXT_MANIFEST.json`, `MANIFEST.json` and `SELECTION.json`. Bounded Markdown excerpts come from selected local documents with provenance references. Format: `koa.doc-server.document-context.v1`. This is text context, **not** a Kompiler semantic artifact.

**Kompiler semantic Context Pack:** the separate `kompiler.context-pack/1.1` protocol owned by Kompiler. It requires an installed native engine and dependencies, validated `kompiler.query` request and approved read-only operations. Doc Server does not generate `context_pack_id`, `semantic_hash` or epistemic assertions on Kompiler's behalf.

Kompiler or v11 adapter unavailability must never disable ordinary document browsing and ZIP exports.

## Provenance and redistribution

Exports record relative document paths, repository identities, SHA-256 hashes and sizes. Manifests distinguish included, skipped and unavailable files without disclosing absolute Windows paths. Private proofs and historic reports are excluded by default. Operators must review licenses and sensitive content before distributing a ZIP.
