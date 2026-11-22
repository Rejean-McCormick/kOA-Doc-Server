<!-- kOA Doc Server · Docs IA · lot 03 · projet : KeyFlow(formulaires) · proposition dérivée à valider -->
# Navigation IA — KeyFlow(formulaires)

**Objet constaté :** Spécification de moteur de formulaires multilingues, blocs réutilisables, lexique et workflows de soumission.

**Frontière de responsabilité :** La structure canonique de formulaire et ses identifiants de champs conditionnent les projections Web/PDF/Google Forms; la capture est surtout documentaire.

**Source :** `SmartDump_20261120_221507.zip` → `KeyFlow(formulaires)_Code_snapshot.zip` (20 novembre 2026). Le chemin Windows est une déclaration de snapshot, pas une vérification de l'état actuel.

**Statut :** Documentation de navigation dérivée de sources propriétaires, à revoir. Ce document ne vaut ni profil d'ingénierie mesuré, ni certification, ni permission d'exécution.

## Ordre de lecture — fichiers réellement présents dans la capture

1. [`README.md`](../../README.md) — SHA-256 `aabc6fc791e70d29…` dans la capture.
2. [`docs/01-architecture/00-architecture-overview.md`](../../docs/01-architecture/00-architecture-overview.md) — SHA-256 `db27bad633b80237…` dans la capture.
3. [`docs/02-domain/02-form-blueprints.md`](../../docs/02-domain/02-form-blueprints.md) — SHA-256 `5dcc84ecf965827d…` dans la capture.
4. [`docs/05-ai-integration/01-form-blueprint-concept.md`](../../docs/05-ai-integration/01-form-blueprint-concept.md) — SHA-256 `4394412adb6a9278…` dans la capture.

## Parcours recommandé pour une intervention assistée par IA

1. Identifier la question, le sous-système concerné et les responsabilités du propriétaire.
2. Lire les documents ci-dessus **dans cet ordre**; consulter les contrats et consignes propriétaires plus récents si le checkout a évolué.
3. Lire la vision et le plan des Form Blueprints, aligner blocs et lexique, définir les validations et frontières des soumissions avant toute implémentation.
4. Établir les vérifications effectivement disponibles dans la révision locale, consigner les résultats et ne conclure qu'à l'intérieur du périmètre couvert.
5. Proposer les changements; demander une décision explicite avant toute écriture à effet, déploiement, publication ou promotion de preuves.

## Risque propre à ce dépôt

Aucun moteur de publication exécutable n’est attesté par ce snapshot minimal; un schéma proposé n’est pas une intégration déployée.

## Compléments

- [`AI_CONTEXT.md`](AI_CONTEXT.md) : règles de travail et frontières de confiance.
- `AGENTS.md` : s'il existe déjà chez le propriétaire, ses consignes priment sur ces propositions; sinon l'overlay peut en ajouter un sans remplacement.
- `PROFIL_INGENIERIE.md` : optionnel, uniquement après exécution réelle de RepoSurveyor sur un dépôt local et accord explicite pour sa copie.
- Le Framework Kristal v11 est un standard documentaire **facultatif** : lire le profil réellement verrouillé, sans imposer de migration.
