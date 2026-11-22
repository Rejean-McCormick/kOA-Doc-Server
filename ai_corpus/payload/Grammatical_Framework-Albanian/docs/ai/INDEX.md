<!-- kOA Doc Server · Docs IA · lot 03 · projet : Grammatical_Framework-Albanian · proposition dérivée à valider -->
# Navigation IA — Grammatical_Framework-Albanian

**Objet constaté :** Implémentation albanaise (Sqi) des interfaces GF Resource Grammar Library : morphologie, syntaxe, lexique et validation linguistique.

**Frontière de responsabilité :** Les données et contrats grammaticaux albanais priment sur les analogies avec une autre langue; le compilateur GF et les cas requis arbitrent la conformité technique.

**Source :** `SmartDump_20261120_221507.zip` → `Grammatical_Framework-Albanian_Code_snapshot.zip` (20 novembre 2026). Le chemin Windows est une déclaration de snapshot, pas une vérification de l'état actuel.

**Statut :** Documentation de navigation dérivée de sources propriétaires, à revoir. Ce document ne vaut ni profil d'ingénierie mesuré, ni certification, ni permission d'exécution.

## Ordre de lecture — fichiers réellement présents dans la capture

1. [`README.md`](../../README.md) — SHA-256 `3f9bb361c9f0254e…` dans la capture.
2. [`docs/README.md`](../../docs/README.md) — SHA-256 `2f103770fffdb143…` dans la capture.
3. [`validation/README.md`](../../validation/README.md) — SHA-256 `5ec3aa9622b0fe96…` dans la capture.
4. [`validation/c9/README.md`](../../validation/c9/README.md) — SHA-256 `2ef81069b36e36b1…` dans la capture.
5. [`docs/c9_governance/README.md`](../../docs/c9_governance/README.md) — SHA-256 `a40657edf91f02d2…` dans la capture.

## Parcours recommandé pour une intervention assistée par IA

1. Identifier la question, le sous-système concerné et les responsabilités du propriétaire.
2. Lire les documents ci-dessus **dans cet ordre**; consulter les contrats et consignes propriétaires plus récents si le checkout a évolué.
3. Identifier la catégorie et l’interface Sqi touchées, consulter les tests et références de cas, appliquer une modification locale puis relancer WordBench et les validations pertinentes.
4. Établir les vérifications effectivement disponibles dans la révision locale, consigner les résultats et ne conclure qu'à l'intérieur du périmètre couvert.
5. Proposer les changements; demander une décision explicite avant toute écriture à effet, déploiement, publication ou promotion de preuves.

## Risque propre à ce dépôt

Le snapshot rapporte 58/58 cibles compilées mais 51/52 scénarios requis PASS : le scénario C0369 reste ouvert; pas de certification R4.

## Compléments

- [`AI_CONTEXT.md`](AI_CONTEXT.md) : règles de travail et frontières de confiance.
- `AGENTS.md` : s'il existe déjà chez le propriétaire, ses consignes priment sur ces propositions; sinon l'overlay peut en ajouter un sans remplacement.
- `PROFIL_INGENIERIE.md` : optionnel, uniquement après exécution réelle de RepoSurveyor sur un dépôt local et accord explicite pour sa copie.
- Le Framework Kristal v11 est un standard documentaire **facultatif** : lire le profil réellement verrouillé, sans imposer de migration.
