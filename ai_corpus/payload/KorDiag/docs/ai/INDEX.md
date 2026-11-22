<!-- kOA Doc Server · Docs IA · lot 03 · projet : KorDiag · proposition dérivée à valider -->
# Navigation IA — KorDiag

**Objet constaté :** Diagnostic indépendant du client/service Kor (mobile, offline, capture, attention et contrats kor.surface).

**Frontière de responsabilité :** KorDiag rend des verdicts sur le comportement Kor; les décisions d’admission et de publication restent externes.

**Source :** `SmartDump_20261120_221507.zip` → `KorDiag_Code_snapshot.zip` (20 novembre 2026). Le chemin Windows est une déclaration de snapshot, pas une vérification de l'état actuel.

**Statut :** Documentation de navigation dérivée de sources propriétaires, à revoir. Ce document ne vaut ni profil d'ingénierie mesuré, ni certification, ni permission d'exécution.

## Ordre de lecture — fichiers réellement présents dans la capture

1. [`README.md`](../../README.md) — SHA-256 `902e4f739ccc26f0…` dans la capture.
2. [`docs/ARCHITECTURE.md`](../../docs/ARCHITECTURE.md) — SHA-256 `25145318ba1452ab…` dans la capture.
3. [`docs/SECURITY_MODEL.md`](../../docs/SECURITY_MODEL.md) — SHA-256 `43ec28047fe87e15…` dans la capture.
4. [`pyproject.toml`](../../pyproject.toml) — SHA-256 `8c84989e595ff6a5…` dans la capture.

## Parcours recommandé pour une intervention assistée par IA

1. Identifier la question, le sous-système concerné et les responsabilités du propriétaire.
2. Lire les documents ci-dessus **dans cet ordre**; consulter les contrats et consignes propriétaires plus récents si le checkout a évolué.
3. Identifier le profil ciblé, démarrer la campagne de validation sur un environnement contrôlé, lire les résultats et conserver les preuves liées à la révision.
4. Établir les vérifications effectivement disponibles dans la révision locale, consigner les résultats et ne conclure qu'à l'intérieur du périmètre couvert.
5. Proposer les changements; demander une décision explicite avant toute écriture à effet, déploiement, publication ou promotion de preuves.

## Risque propre à ce dépôt

Un test de client Android, du service Kor ou d’intégration Orgo/IK ne prouve pas le déploiement réel d’un appareil ou sa politique d’accès.

## Compléments

- [`AI_CONTEXT.md`](AI_CONTEXT.md) : règles de travail et frontières de confiance.
- `AGENTS.md` : s'il existe déjà chez le propriétaire, ses consignes priment sur ces propositions; sinon l'overlay peut en ajouter un sans remplacement.
- `PROFIL_INGENIERIE.md` : optionnel, uniquement après exécution réelle de RepoSurveyor sur un dépôt local et accord explicite pour sa copie.
- Le Framework Kristal v11 est un standard documentaire **facultatif** : lire le profil réellement verrouillé, sans imposer de migration.
