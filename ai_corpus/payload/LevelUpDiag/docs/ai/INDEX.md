<!-- kOA Doc Server · Docs IA · lot 03 · projet : LevelUpDiag · proposition dérivée à valider -->
# Navigation IA — LevelUpDiag

**Objet constaté :** Capture séparée de LevelUpDiag/OrgoDiag, avec console, profils de validation et résultats isolés.

**Frontière de responsabilité :** Les verdicts restent bornés au profil et à la cible analysée; la capture ne doit pas être confondue avec un dépôt propriétaire Orgo.

**Source :** `SmartDump_20261120_221507.zip` → `LevelUpDiag_Code_snapshot.zip` (20 novembre 2026). Le chemin Windows est une déclaration de snapshot, pas une vérification de l'état actuel.

**Statut :** Documentation de navigation dérivée de sources propriétaires, à revoir. Ce document ne vaut ni profil d'ingénierie mesuré, ni certification, ni permission d'exécution.

## Ordre de lecture — fichiers réellement présents dans la capture

1. [`README.md`](../../README.md) — SHA-256 `23d992ebccdb8517…` dans la capture.
2. [`docs/ARCHITECTURE.md`](../../docs/ARCHITECTURE.md) — SHA-256 `dfbb8e4c842aaf67…` dans la capture.
3. [`docs/LEVEL_CONTRACT.md`](../../docs/LEVEL_CONTRACT.md) — SHA-256 `2eacb2740c3f5b68…` dans la capture.
4. [`docs/SECURITY_MODEL.md`](../../docs/SECURITY_MODEL.md) — SHA-256 `0f654953376a2833…` dans la capture.

## Parcours recommandé pour une intervention assistée par IA

1. Identifier la question, le sous-système concerné et les responsabilités du propriétaire.
2. Lire les documents ci-dessus **dans cet ordre**; consulter les contrats et consignes propriétaires plus récents si le checkout a évolué.
3. Identifier précisément quel LevelUpDiag est installé, le profil et la version de la cible; exécuter ses commandes documentées et préserver `.levelupdiag/`.
4. Établir les vérifications effectivement disponibles dans la révision locale, consigner les résultats et ne conclure qu'à l'intérieur du périmètre couvert.
5. Proposer les changements; demander une décision explicite avant toute écriture à effet, déploiement, publication ou promotion de preuves.

## Risque propre à ce dépôt

Ne pas mélanger les rapports ou corriger des résultats en écrasant ceux du dépôt LevelUpDiag-Orgo distinct.

## Compléments

- [`AI_CONTEXT.md`](AI_CONTEXT.md) : règles de travail et frontières de confiance.
- `AGENTS.md` : s'il existe déjà chez le propriétaire, ses consignes priment sur ces propositions; sinon l'overlay peut en ajouter un sans remplacement.
- `PROFIL_INGENIERIE.md` : optionnel, uniquement après exécution réelle de RepoSurveyor sur un dépôt local et accord explicite pour sa copie.
- Le Framework Kristal v11 est un standard documentaire **facultatif** : lire le profil réellement verrouillé, sans imposer de migration.
