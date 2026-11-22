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
  & wiki readers   context        kOADiag / Audit
          \          |            /
       Optional: Kompiler / RepoSurveyor / Kristal Framework v11
```

## Ownership boundaries

1. **Each source repository** owns its contracts, releases, versioning and distribution permissions.
2. **kOA Digital Ecosystem C0** owns the target architecture inventory. Its 55 declared roles are not proof of current execution.
3. **Kristal Framework** owns KQ/KP/KA/KS semantics. Kristal-kOA-Ecosystem 0.7.1 provides the documentary category catalog, not a universal semantic certification.
4. **initkoa-docs** remains an independent MkDocs portal. Doc Server can read its local files and link to its public site without copying its publishing implementation.
5. **Kompiler** owns the semantic `kompiler.context-pack/1.1` format; Doc Server's `koa.doc-server.document-context.v1` is a distinct, documentary format.
6. **kOADiag, GitHub Audit and KristalDiag** own their observations and historical evidence. Doc Server never promotes those observations.
7. **RepoSurveyor** owns engineering measurements and AI navigation briefs. It is invoked only on explicit request.

## Implementation

- Python 3.10+ standard library backend and bundled HTML/CSS/JavaScript; no CDN or external runtime service.
- `ThreadingHTTPServer` bound to `127.0.0.1`; JSON endpoints and UUID-scoped download tickets.
- The catalog and dated SmartDump/C0 inventory determine candidate roots; no unrestricted drive-wide crawl.
- Bounded on-demand document indexing of eligible root documents and designated documentary directories. No document database or source-code copy.
- ZIPs, generated wiki mirrors and profiles remain in Doc Server's workspace, not in source repositories.

## Coverage and accuracy

A catalog entry may be selectable even if its local directory is absent. Missing repositories and skipped documents are reported in the export manifest; size and security exclusions can make an export `PARTIAL`. Catalog membership, an export, or a survey is **never proof of maturity, integration or certification**.
