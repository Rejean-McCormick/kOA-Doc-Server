<!-- kOA Doc Server · Docs IA · lot 01 · source datée, non-certifiante -->
# Documentation IA — kOA Doc Server 1.2

**Périmètre :** Centre local de sélection documentaire : catalogue Kristal, lecture, ZIP attribué, wikis, RepoSurveyor, diagnostics et standard facultatif.

**Origine :** snapshot local documenté (20 novembre 2026, ou archive complémentaire). Les chemins et versions actifs sont à vérifier sur le poste avant toute modification.

**Autorité :** Doc Server orchestre et lit. Chaque dépôt, Framework, RepoSurveyor, Kompiler, GitHub Audit et kOADiag demeurent autorités de leurs produits et preuves.

## Ordre de lecture conseillé à un agent

1. [`README.md`](../../README.md) — Installation et fonctionnalités.
2. [`docs/01-ARCHITECTURE.md`](../../docs/01-ARCHITECTURE.md) — Frontières d’autorité.
3. [`docs/02-STANDARD-KRISTAL-FRAMEWORK-V11.md`](../../docs/02-STANDARD-KRISTAL-FRAMEWORK-V11.md) — Standard facultatif.
4. [`docs/09-REPOSURVEYOR.md`](../../docs/09-REPOSURVEYOR.md) — Intégration du moteur externe.
5. [`docs/11-WIKIS-ET-MIROIRS.md`](../../docs/11-WIKIS-ET-MIROIRS.md) — Lecture des Wikis.
6. [`koa_docserver/exporter.py`](../../koa_docserver/exporter.py) — Manifestes et exports.
7. [`koa_docserver/surveyor.py`](../../koa_docserver/surveyor.py) — Emplois RepoSurveyor.
8. [`koa_docserver/wikis.py`](../../koa_docserver/wikis.py) — Index wiki.
9. [`tests/test_doc_server.py`](../../tests/test_doc_server.py) — Tests du noyau.

## Documents produits par cet overlay

- [`AI_CONTEXT.md`](AI_CONTEXT.md) — limites, parcours et points de contrôle.
- `PROFIL_INGENIERIE.md` — produit **sur demande** à partir d'un scan RepoSurveyor du code local; ce fichier n'est pas fourni par le lot rédactionnel.
- `AGENTS.md` à la racine — consignes de dépôt existantes conservées ou nouvelles si elles n'existaient pas.

## Règles transversales

- Une capture documentaire n'établit ni conformité, ni maturité, ni disponibilité en production.
- Ne pas remplacer contrats, ADR, README ou preuves propriétaires par cette aide de navigation.
- Nouveau Framework v11 : lire le profil effectivement adopté; ne jamais imposer une migration par défaut.

## Procédure opérationnelle proposée (lot 04)

- [`OPERATIONS.md`](OPERATIONS.md) — parcours concret et points de contrôle à vérifier avant tout effet.
