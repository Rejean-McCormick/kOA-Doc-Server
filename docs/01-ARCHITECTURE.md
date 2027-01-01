# Architecture and responsibilities

## Purpose

kOA Doc Server is a **local-first, read-only documentation workspace** for the kOA ecosystem. It selects documents by domain and repository, prepares traceable exports, and displays optional observations. It does **not** own semantic standards, qualification decisions, repository content, or publishing rights.

```text
Kristal-kOA-Ecosystem 0.7.1      kOA Digital Ecosystem C0
  8 catalog domains                55 declared portfolio roles
               \                 /
                  kOA Doc Server
          /          |            \
  Local documents  ZIP / AI       Observations
  & wiki readers   context        kOA-Diag / Audit
          \          |            /
       Optional: Kompiler / RepoSurveyor / Kristal Framework v11
```

## Ownership boundaries

1. **Each source repository** owns its contracts, releases, versioning and distribution permissions.
2. **kOA Digital Ecosystem C0** owns the target architecture inventory. Its dated 55-role primary inventory and live supplemental/companion declarations are not proof of current execution. Only exact C0-authorized local roots enter the native code plan.
3. **Kristal Framework** owns KQ/KP/KA/KS semantics. Kristal-kOA-Ecosystem 0.7.1 provides the documentary category catalog, not a universal semantic certification.
4. **initkoa-docs** remains an independent MkDocs portal. Doc Server can read its local files and link to its public site without copying its publishing implementation.
5. **Kompiler** owns the semantic `kompiler.context-pack/1.1` format; Doc Server's `koa.doc-server.document-context.v1` is a distinct, documentary format.
6. **kOA-Diag, GitHub Audit and KristalDiag** own their observations and historical evidence. Doc Server never promotes those observations.
7. **RepoSurveyor** owns engineering measurements and AI navigation briefs. It is invoked only on explicit request.

## Implementation

- Python 3.10+ standard library backend and bundled HTML/CSS/JavaScript; no CDN or external runtime service.
- `ThreadingHTTPServer` bound to `127.0.0.1`; JSON endpoints and UUID-scoped download tickets.
- The catalog and dated SmartDump/C0 inventory determine candidate roots; no unrestricted drive-wide crawl.
- Bounded on-demand document indexing of eligible root documents and designated documentary directories. No document database; native SmartDump can explicitly capture authorized code into the output workspace.
- ZIPs, generated wiki mirrors and profiles remain in Doc Server's workspace, not in source repositories.

## Coverage and accuracy

A catalog entry may be selectable even if its local directory is absent. Missing repositories and skipped documents are reported in the export manifest; size and security exclusions can make an export `PARTIAL`. Catalog membership, an export, or a survey is **never proof of maturity, integration or certification**.


## Stable export pipeline (1.4.2)

```text
Native capture: documents / structured IA / wikis / SmartDump
  -> R2 navigation index (exact occurrence and provenance)
  -> R3 advisory classification (21 categories)
  -> optional R4 Unified Corpus (five profiles, verified copied bytes)
  -> 1.4.2 bounded, profile-specific AI_CONTEXT.md
```

Capture, indexing, classification, composition and context coverage are separate concerns. Unified composition reads existing local captures, not live owner repositories; it does not add to C0 authorization. Native SmartDump continues to own its filters, inventories, report collection and read-only provenance behavior. The R1 documentary context remains separate from the unified context and Kompiler. Exact SHA-256 duplicates are reported but not physically removed; every selected occurrence is retained. An index can be complete while capture is partial. See the API and validation guides.
