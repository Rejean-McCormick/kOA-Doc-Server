<!-- kOA Doc Server · Docs IA · lot 03 · projet : editorial-figure-engine · proposition dérivée à valider -->
# Navigation IA — editorial-figure-engine

**Objet constaté :** Moteur de figures éditoriales déclaratives à rendu SVG déterministe, avec export PNG/PDF facultatif.

**Frontière de responsabilité :** La spécification de figure YAML/JSON, les templates, les règles de routage et les tests locaux gouvernent le rendu; ce n’est pas un moteur général de graphes.

**Source :** `SmartDump_20261120_221507.zip` → `editorial-figure-engine_Code_snapshot.zip` (20 novembre 2026). Le chemin Windows est une déclaration de snapshot, pas une vérification de l'état actuel.

**Statut :** Documentation de navigation dérivée de sources propriétaires, à revoir. Ce document ne vaut ni profil d'ingénierie mesuré, ni certification, ni permission d'exécution.

## Ordre de lecture — fichiers réellement présents dans la capture

1. [`README.md`](../../README.md) — SHA-256 `ff25e7772fdd453c…` dans la capture.
2. [`AI_GUIDE.md`](../../AI_GUIDE.md) — SHA-256 `23efc5064066aa24…` dans la capture.
3. [`ARROW_RULES.md`](../../ARROW_RULES.md) — SHA-256 `6fde11ef3712ee45…` dans la capture.
4. [`figure.schema.json`](../../figure.schema.json) — SHA-256 `6a02221cb6d63077…` dans la capture.
5. [`pyproject.toml`](../../pyproject.toml) — SHA-256 `8d8bd13d84b088fa…` dans la capture.

## Parcours recommandé pour une intervention assistée par IA

1. Identifier la question, le sous-système concerné et les responsabilités du propriétaire.
2. Lire les documents ci-dessus **dans cet ordre**; consulter les contrats et consignes propriétaires plus récents si le checkout a évolué.
3. Choisir un template adapté au sens, écrire une spécification minimale, valider par le schéma puis générer et contrôler les collisions et la géométrie.
4. Établir les vérifications effectivement disponibles dans la révision locale, consigner les résultats et ne conclure qu'à l'intérieur du périmètre couvert.
5. Proposer les changements; demander une décision explicite avant toute écriture à effet, déploiement, publication ou promotion de preuves.

## Risque propre à ce dépôt

Ne pas confondre qualité visuelle automatique, fidélité éditoriale humaine et certification d’un document publié.

## Compléments

- [`AI_CONTEXT.md`](AI_CONTEXT.md) : règles de travail et frontières de confiance.
- `AGENTS.md` : s'il existe déjà chez le propriétaire, ses consignes priment sur ces propositions; sinon l'overlay peut en ajouter un sans remplacement.
- `PROFIL_INGENIERIE.md` : optionnel, uniquement après exécution réelle de RepoSurveyor sur un dépôt local et accord explicite pour sa copie.
- Le Framework Kristal v11 est un standard documentaire **facultatif** : lire le profil réellement verrouillé, sans imposer de migration.
