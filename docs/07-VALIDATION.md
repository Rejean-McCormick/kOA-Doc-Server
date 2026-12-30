# Validation and test scope

Run `VERIFIER_DOC_SERVER.cmd` (SHA-256 distribution check, then Python tests), or run:

```cmd
py -3 -m unittest discover -s tests -v
```

Tests exercise catalog and inventory loading, multi-domain unique selection, local path resolution, exclusion of private data, symlink/traversal refusal, ZIP manifests and SHA-256, budgets, documentary AI context, optional Framework inspection, diagnostics, CSRF-gated API, and rejection of non-read Kompiler queries.

Additional tests cover the 82 SmartDump declarations, index-only import, local RepoSurveyor adapter, wiki path registration, opt-in wiki exports, refusal of incomplete C0 generation, bounded survey profile reading and the 246-document/85-component AI reader.

The suite runs in temporary directories and does not scan the user's `C:\mycode` tree. Some integration tests are **skipped** when RepoSurveyor fixtures or reference snapshots are absent. A passing suite does not certify live wiki publishing, Framework v11 compliance, native diagnostic correctness on the user's computer, or release maturity.

The original Windows 1.3.1 hotfix resolved case-insensitive document deduplication and newline-sensitive test fixture hashes. The English distribution includes those corrections and should be tested on Windows before replacing any running instance.

## Local checkout and original distribution · 2026-12-30

On Windows the current checkout ran 207 tests, with 205 passes and two skips. The 357 manifest entries from the historical distribution were verified against the original archive and reference blobs. The working checkout already differed from that manifest on 22 files after subsequent changes. For a clean release, verify the distribution with its own manifest. For an active checkout, run the Python suite above and identify the revision and changes that were tested.


## 1.4.2 stable reference — December 8, 2026

The conservative refactoring cycle is closed. The following are observed campaign results, not universal guarantees or maturity certification. Windows PowerShell logs report 37/37 targeted tests for 1.4.1 and 44/44 targeted cumulative tests for 1.4.2 (seven additional context tests). The 44 tests are not the entire repository suite.

### Capture and composition baseline (1.4.1)

Both original captures were partial, with explicit omissions; the five unified compositions completed. All seven received archive SHA-256 values matched the campaign manifest. The two capture indexes contained 62,936 SmartDump and 7,314 structured occurrences; Total retained all 70,250. Byte comparison of those indexed occurrences with Total found no mismatches. This does not assert that files outside the capture scope were present.

| Profile | Selected occurrences | ZIP bytes (1.4.1) | Context characters (1.4.2) | Groups represented / selected groups |
| --- | ---: | ---: | ---: | ---: |
| Orientation | 437 | 4,091,152 | 389,505 | 147/147 |
| Knowledge | 34,173 | 120,861,849 | 390,894 | 147/147 |
| Engineering | 12,807 | 45,030,366 | 387,666 | 147/147 |
| Data | 18,759 | 177,562,534 | 381,583 | 86/86 |
| Total | 70,250 | 341,792,080 | 389,619 | 154/154 |

### Context validation (1.4.2)

The Windows validation reused the same two capture ZIPs, verified their SHA-256 hashes and regenerated the five profiles. Their index and exclusion SHA-256 values matched 1.4.1. The compact validation archive (`kOA_DocServer_1.4.2_Contextes_20261208_184823_7c72cfef.zip`, SHA-256 `7a39ae9454e30a93118834aace90caf60784ae8d6f37c35659a3d3f52a3f1414`) contained five contexts and four metadata files per profile plus the validation summary. All 25 declared file hashes matched, and the five contexts were distinct and within 400,000 characters. Data grew from 193 characters to 381,583, including 577 structural summaries, 41 text excerpts and 29 metadata-only references. Total had 153 groups with actual text/structure and one group represented by metadata only. The compact archive does not include the five regenerated full payloads; direct byte-by-byte validation of all those new archives was not repeated. The 1.4.1 full archive comparison and the 1.4.2 unchanged index/exclusion hashes are separate evidence.

### Known limits accepted for routine use

- Capture status remains PARTIAL: identity-only supplemental declarations (Kamel and Inkuisite), unavailable documentary sources and policy/size exclusions are reported. Native data-size limits omitted two large kristal-public files in the observed campaign. No automatic root invention or recovery of omitted files.
- The observed Total had 50,843 distinct output hashes and 19,407 repeated occurrences, representing about 110.91 MB of repeated uncompressed content. This is intentional for directly readable ZIPs. No physical deduplication is required for routine use.
- Some SmartDump roots are not reconciled to documentary catalogue identities. Do not infer an identity from a similar name or promote an observation into C0 authority.
- Contexts are representative, not exhaustive. Profile classification is heuristic; Engineering can include orientation documents and wiki pages. The 400,000-character ceiling is not a token limit.

No further refactoring is scheduled. Revisit optional deduplication, identity reconciliation or larger capture budgets only when a concrete workflow demonstrates the need. Keep the stable format and safeguards otherwise.
