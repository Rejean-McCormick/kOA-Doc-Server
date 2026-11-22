<!-- kOA Doc Server · Docs IA · lot 04 · proposition non certifiante -->
# Procédure IA — RepoSurveyor

**Objet :** Ingénierie observée, pas document normatif.

**Source de rédaction :** `RepoSurveyor_Code_snapshot.zip` (capture datée). Ce document ne déclare pas que les commandes ont été exécutées sur le poste local.

## Parcours recommandé

1. Vérifier la racine exacte du projet et les exclusions dans `reposurveyor/scope.py`; ne pas traiter les résultats comme un inventaire exhaustif sans vérifier le périmètre.
2. Exécuter le moteur natif `reposurveyor/survey.py` sur le checkout local pour obtenir les faits; la navigation est produite séparément dans `reposurveyor/navigation.py`.
3. Afficher et relire `ENGINEERING_PROFILE.md` puis `AI_NAVIGATION_BRIEF.md`. `PROFIL_INGENIERIE.md` peut être un alias local, pas une nouvelle mesure.
4. Ne pas générer ou remplacer `AGENTS.md` automatiquement : la validation des consignes et leur adoption appartiennent au dépôt.
5. Conserver les profils dans les données locales Doc Server, hors du dépôt, jusqu’à une approbation explicite.

## Documents propriétaires à consulter

`QUICKSTART.md`, `docs/ARCHITECTURE.md`, `reposurveyor/scope.py`, `reposurveyor/profile.py`, `reposurveyor/navigation.py`.

## Vérifications avant effet

- Confirmer la racine, la révision et les versions du dépôt réellement installé.
- Ne pas substituer la présente fiche aux `AGENTS.md`, contrats, ADR et validations propriétaires.
- Ne pas copier de secrets, données privées, rapports de maturité ou sauvegardes dans un ZIP public.
- Exécuter tout diagnostic, synchronisation ou publication **seulement après décision explicite**; préserver les rapports existants.
- Le Framework v11 demeure **facultatif et non bloquant** pour Doc Server.
