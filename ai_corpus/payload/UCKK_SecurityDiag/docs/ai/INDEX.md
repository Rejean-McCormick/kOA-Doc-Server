<!-- kOA Doc Server · Docs IA · lot 03 · projet : UCKK_SecurityDiag · proposition dérivée à valider -->
# Navigation IA — UCKK_SecurityDiag

**Objet constaté :** Diagnostic de sécurité en lecture seule du code Moodle UCKK, de Publisher et de la cible Linux de production.

**Frontière de responsabilité :** SecurityDiag collecte des observations; les responsables du service et des politiques décident de la remédiation et de l’admission.

**Source :** `SmartDump_20261120_221507.zip` → `UCKK_SecurityDiag_Code_snapshot.zip` (20 novembre 2026). Le chemin Windows est une déclaration de snapshot, pas une vérification de l'état actuel.

**Statut :** Documentation de navigation dérivée de sources propriétaires, à revoir. Ce document ne vaut ni profil d'ingénierie mesuré, ni certification, ni permission d'exécution.

## Ordre de lecture — fichiers réellement présents dans la capture

1. [`README.md`](../../README.md) — SHA-256 `b60c4dd6fe640f22…` dans la capture.
2. [`docs/SECURITY_MODEL.md`](../../docs/SECURITY_MODEL.md) — SHA-256 `5d99e083d00e2eed…` dans la capture.
3. [`pyproject.toml`](../../pyproject.toml) — SHA-256 `cb500f2099ba26ec…` dans la capture.
4. [`securitydiag.config.local.example.json`](../../securitydiag.config.local.example.json) — SHA-256 `82721ca16a36b4a3…` dans la capture.

## Parcours recommandé pour une intervention assistée par IA

1. Identifier la question, le sous-système concerné et les responsabilités du propriétaire.
2. Lire les documents ci-dessus **dans cet ordre**; consulter les contrats et consignes propriétaires plus récents si le checkout a évolué.
3. Choisir les cibles et profils, lire les règles d’opt-in réseau, lancer les probes read-only et comparer les preuves à la révision exacte.
4. Établir les vérifications effectivement disponibles dans la révision locale, consigner les résultats et ne conclure qu'à l'intérieur du périmètre couvert.
5. Proposer les changements; demander une décision explicite avant toute écriture à effet, déploiement, publication ou promotion de preuves.

## Risque propre à ce dépôt

Aucune remédiation SSH, Docker, UFW, cron ou base de données n’est effectuée ni autorisée par ce diagnostic.

## Compléments

- [`AI_CONTEXT.md`](AI_CONTEXT.md) : règles de travail et frontières de confiance.
- `AGENTS.md` : s'il existe déjà chez le propriétaire, ses consignes priment sur ces propositions; sinon l'overlay peut en ajouter un sans remplacement.
- `PROFIL_INGENIERIE.md` : optionnel, uniquement après exécution réelle de RepoSurveyor sur un dépôt local et accord explicite pour sa copie.
- Le Framework Kristal v11 est un standard documentaire **facultatif** : lire le profil réellement verrouillé, sans imposer de migration.
