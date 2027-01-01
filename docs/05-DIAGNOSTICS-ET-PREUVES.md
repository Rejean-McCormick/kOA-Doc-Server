# Diagnostics and historical evidence

## Independent authorities

- **kOA-Diag:** reads native `reports/Diagnostic-kOA-Digital-Ecosystem/latest/summary.json` and, when available, `cloture.json`. An explicit opt-in may run `Diagnostic-kOA-Digital-Ecosystem-CLI.py run validation-integrale --root C:\mycode --jobs 2`. The flags `--network`, `--remote`, `--runtime-local`, `--audit` and `--start-test-stack` are not supplied.
- **GitHub Audit:** reads available aggregates such as `docs/data/dashboard.json` and `docs/data/publication-current.json`; it does not expose private evidence directories through the public-facing viewer.
- **Kristal Manager:** `READY/PRESENT` indicates discovery status, not certification. `DISCOVERY_STALE` is an owner-side historical warning, not something Doc Server edits.
- **KristalDiag:** remains an independent build diagnostic. An arbitrary executable is never inferred from the presence of its directory.

## Observation is not qualification

Keep separate: (1) a dated run and its environment; (2) historical evidence; (3) progression through **Specified, Implemented, Qualified, Integrated, Verified in operation**; and (4) a human-owned publication or promotion decision. **There is no automatic Promote button.** New native kOA-Diag runs generate *new observations*, not upgrades to historical proof.

A `PARTIAL` run with all 55 repositories detected can still have exclusions or unproven boundaries. It must not be presented as full success or global failure.

## Historical observation (November 20, 2026)

User-provided `kOA-Diag 5.6.0`, run `20261120T154115Z-11b659c7`: `PARTIAL`; 55 repositories found; 10 oversized files skipped; zero unreadable files; zero of four required boundaries proven. These values describe that **historical run**, not current or hardcoded application state. Older screenshots may show 53/49, which must not be mistaken for the then-current 55-project inventory.
