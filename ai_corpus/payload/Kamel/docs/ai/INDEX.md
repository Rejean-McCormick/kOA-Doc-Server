<!-- kOA Doc Server · Docs IA · lot 03 · projet : Kamel · proposition dérivée à valider -->
# Navigation IA — Kamel

**Objet constaté :** Outils et données de composition de cartes, modules et parcours kOA; code, schémas et scripts coexistent avec un corpus important.

**Frontière de responsabilité :** Les schémas et données propriétaires de Kamel gouvernent chaque transformation; les sorties construites et caches ne sont pas des sources canoniques.

**Source :** `SmartDump_20261120_221507.zip` → `Kamel_Code_snapshot.zip` (20 novembre 2026). Le chemin Windows est une déclaration de snapshot, pas une vérification de l'état actuel.

**Statut :** Documentation de navigation dérivée de sources propriétaires, à revoir. Ce document ne vaut ni profil d'ingénierie mesuré, ni certification, ni permission d'exécution.

## Ordre de lecture — fichiers réellement présents dans la capture

1. [`README.md`](../../README.md) — SHA-256 `2b4acdb4398ae652…` dans la capture.
2. [`package.json`](../../package.json) — SHA-256 `3af4203b93898b36…` dans la capture.
3. [`docs/00-contrat-et-index-kamel.md`](../../docs/00-contrat-et-index-kamel.md) — SHA-256 `e70e4f4b9d11b6df…` dans la capture.
4. [`INTEGRITY_DEV_TOGGLE_README.md`](../../INTEGRITY_DEV_TOGGLE_README.md) — SHA-256 `064543ca94b45582…` dans la capture.

## Parcours recommandé pour une intervention assistée par IA

1. Identifier la question, le sous-système concerné et les responsabilités du propriétaire.
2. Lire les documents ci-dessus **dans cet ordre**; consulter les contrats et consignes propriétaires plus récents si le checkout a évolué.
3. Repérer le modèle et les schémas applicables, vérifier les scripts producteurs et leurs jeux d’essai avant de proposer une modification de données ou de rendu.
4. Établir les vérifications effectivement disponibles dans la révision locale, consigner les résultats et ne conclure qu'à l'intérieur du périmètre couvert.
5. Proposer les changements; demander une décision explicite avant toute écriture à effet, déploiement, publication ou promotion de preuves.

## Risque propre à ce dépôt

Le README racine de la capture est succinct : ne pas inférer une API stable, une release ni une autorité inter-produit sans contrat dans le dépôt.

## Compléments

- [`AI_CONTEXT.md`](AI_CONTEXT.md) : règles de travail et frontières de confiance.
- `AGENTS.md` : s'il existe déjà chez le propriétaire, ses consignes priment sur ces propositions; sinon l'overlay peut en ajouter un sans remplacement.
- `PROFIL_INGENIERIE.md` : optionnel, uniquement après exécution réelle de RepoSurveyor sur un dépôt local et accord explicite pour sa copie.
- Le Framework Kristal v11 est un standard documentaire **facultatif** : lire le profil réellement verrouillé, sans imposer de migration.
