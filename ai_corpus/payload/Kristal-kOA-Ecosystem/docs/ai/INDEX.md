<!-- kOA Doc Server · Docs IA · lot 01 · source datée, non-certifiante -->
# Documentation IA — Kristal kOA Ecosystem 0.7.1

**Périmètre :** Graphe sémantique kOA conservant inventaires, identités, frontières et projection du catalogue de sélection Doc Server.

**Origine :** snapshot local documenté (20 novembre 2026, ou archive complémentaire). Les chemins et versions actifs sont à vérifier sur le poste avant toute modification.

**Autorité :** Le canon du Kristal est construit depuis `knowledge-base/sources/`. Doc Server lit `views/doc-server/catalog.v1.json` sans faire de sélection une preuve de maturité.

## Ordre de lecture conseillé à un agent

1. [`AGENTS.md`](../../AGENTS.md) — Consignes existantes — ne pas remplacer.
2. [`README.md`](../../README.md) — Version historique et responsabilités.
3. [`knowledge-base/sources/repositories.json`](../../knowledge-base/sources/repositories.json) — Répertoire éditorial.
4. [`knowledge-base/sources/relations.json`](../../knowledge-base/sources/relations.json) — Relations canoniques.
5. [`knowledge-base/tools/build.py`](../../knowledge-base/tools/build.py) — Builder natif.
6. [`knowledge-base/tools/validate.py`](../../knowledge-base/tools/validate.py) — Validateur natif.
7. [`views/doc-server/catalog.v1.json`](../../views/doc-server/catalog.v1.json) — Vue dérivée de sélection.
8. [`docs/DOC_SERVER_EVOLUTION_20261119.md`](../../docs/DOC_SERVER_EVOLUTION_20261119.md) — Journal de réconciliation.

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
