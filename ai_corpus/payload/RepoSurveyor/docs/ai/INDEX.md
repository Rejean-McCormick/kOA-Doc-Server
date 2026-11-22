<!-- kOA Doc Server · Docs IA · lot 01 · source datée, non-certifiante -->
# Documentation IA — RepoSurveyor

**Périmètre :** Mesure déterministe d’ingénierie et préparation d’un brief de navigation IA pour un projet local.

**Origine :** snapshot local documenté (20 novembre 2026, ou archive complémentaire). Les chemins et versions actifs sont à vérifier sur le poste avant toute modification.

**Autorité :** RepoSurveyor est propriétaire des mesures de périmètre, du profil d’ingénierie et du brief; les consignes AGENTS et la sémantique relèvent du propriétaire du dépôt. Il ne certifie ni la sécurité ni la maturité.

## Ordre de lecture conseillé à un agent

1. [`README.md`](../../README.md) — Périmètre du produit et limites.
2. [`docs/ARCHITECTURE.md`](../../docs/ARCHITECTURE.md) — Cartographie des modules et classification des fichiers.
3. [`QUICKSTART.md`](../../QUICKSTART.md) — Parcours opérateur.
4. [`reposurveyor/scope.py`](../../reposurveyor/scope.py) — Sélection du périmètre et exclusions.
5. [`reposurveyor/survey.py`](../../reposurveyor/survey.py) — Extraction des faits.
6. [`reposurveyor/profile.py`](../../reposurveyor/profile.py) — Format du profil.
7. [`reposurveyor/navigation.py`](../../reposurveyor/navigation.py) — Brief de navigation.
8. [`reposurveyor/validate.py`](../../reposurveyor/validate.py) — Contrôles de navigation.
9. [`tests/run_tests.py`](../../tests/run_tests.py) — Exécution des tests.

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
