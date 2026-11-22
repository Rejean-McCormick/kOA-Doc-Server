<!-- kOA Doc Server · Docs IA · lot 03 · projet : uckk-moodle · proposition dérivée à valider -->
# Navigation IA — uckk-moodle

**Objet constaté :** Code et modules du campus Moodle UCKK, intégrations institutionnelles et documentation de parcours.

**Frontière de responsabilité :** L’installation Moodle reste propriétaire des données apprenants, rôles et permissions; publisher et console d’opérations ont des frontières distinctes.

**Source :** `SmartDump_20261120_221507.zip` → `uckk-moodle_Code_snapshot.zip` (20 novembre 2026). Le chemin Windows est une déclaration de snapshot, pas une vérification de l'état actuel.

**Statut :** Documentation de navigation dérivée de sources propriétaires, à revoir. Ce document ne vaut ni profil d'ingénierie mesuré, ni certification, ni permission d'exécution.

## Ordre de lecture — fichiers réellement présents dans la capture

1. [`README.md`](../../README.md) — SHA-256 `0346c4a1e35ffa20…` dans la capture.
2. [`docs/02_distribution_architecture.md`](../../docs/02_distribution_architecture.md) — SHA-256 `073fa12248815426…` dans la capture.
3. [`docs/05_roles_permissions_and_security.md`](../../docs/05_roles_permissions_and_security.md) — SHA-256 `c500955a9ea5f31e…` dans la capture.
4. [`docs/09_integrations_reporting_delivery.md`](../../docs/09_integrations_reporting_delivery.md) — SHA-256 `9aab3e9a2bc609b9…` dans la capture.

## Parcours recommandé pour une intervention assistée par IA

1. Identifier la question, le sous-système concerné et les responsabilités du propriétaire.
2. Lire les documents ci-dessus **dans cet ordre**; consulter les contrats et consignes propriétaires plus récents si le checkout a évolué.
3. Choisir le module et le contrat Moodle concernés, faire les tests sur staging, vérifier les rôles et approbations avant toute projection institutionnelle.
4. Établir les vérifications effectivement disponibles dans la révision locale, consigner les résultats et ne conclure qu'à l'intérieur du périmètre couvert.
5. Proposer les changements; demander une décision explicite avant toute écriture à effet, déploiement, publication ou promotion de preuves.

## Risque propre à ce dépôt

Ne pas publier des données d’apprenants, manipuler la base réelle ou présumer qu’une documentation de site prouve un déploiement actuel.

## Compléments

- [`AI_CONTEXT.md`](AI_CONTEXT.md) : règles de travail et frontières de confiance.
- `AGENTS.md` : s'il existe déjà chez le propriétaire, ses consignes priment sur ces propositions; sinon l'overlay peut en ajouter un sans remplacement.
- `PROFIL_INGENIERIE.md` : optionnel, uniquement après exécution réelle de RepoSurveyor sur un dépôt local et accord explicite pour sa copie.
- Le Framework Kristal v11 est un standard documentaire **facultatif** : lire le profil réellement verrouillé, sans imposer de migration.
