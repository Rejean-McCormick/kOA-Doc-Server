<!-- kOA Doc Server · Docs IA · lot 03 · projet : KeyFlow(formulaires) · proposition dérivée à valider -->
# Contexte IA — KeyFlow(formulaires)

## Identité et périmètre observés

Spécification de moteur de formulaires multilingues, blocs réutilisables, lexique et workflows de soumission.

**Limite d'autorité :** La structure canonique de formulaire et ses identifiants de champs conditionnent les projections Web/PDF/Google Forms; la capture est surtout documentaire.

**Provenance :** `SmartDump_20261120_221507.zip` → `KeyFlow(formulaires)_Code_snapshot.zip` (20 novembre 2026). Les sources citées sont celles de cette capture; le propriétaire du dépôt conserve l'autorité sur les révisions présentes et futures.

## Avant toute proposition de modification

1. Déterminer si le travail demandé porte sur **un document, un contrat, une donnée, un exécutable ou un résultat dérivé**.
2. Consulter les fichiers propriétaires, dans cet ordre :
   - [`README.md`](../../README.md)
   - [`docs/01-architecture/00-architecture-overview.md`](../../docs/01-architecture/00-architecture-overview.md)
   - [`docs/02-domain/02-form-blueprints.md`](../../docs/02-domain/02-form-blueprints.md)
   - [`docs/05-ai-integration/01-form-blueprint-concept.md`](../../docs/05-ai-integration/01-form-blueprint-concept.md)

3. Vérifier les éventuels `AGENTS.md`, manifests, locks, schémas ou décisions de ce checkout; ne pas traiter cette fiche dérivée comme un substitut.
4. Cartographier producteur, consommateur, format, version et permissions pour chaque frontière franchie.

## Procédure adaptée

**Tâche type :** Lire la vision et le plan des Form Blueprints, aligner blocs et lexique, définir les validations et frontières des soumissions avant toute implémentation.

**Éviter précisément :** Aucun moteur de publication exécutable n’est attesté par ce snapshot minimal; un schéma proposé n’est pas une intégration déployée.

**Contrôles attendus avant la conclusion :** identifier les tests, validateurs et rapports réellement présents sur le système cible; exécuter uniquement ceux qui sont non destructifs et appropriés; relier chaque résultat à une révision et un environnement précis. En absence de code/test (ou si les sources sont insuffisantes), écrire « non vérifié », jamais « PASS ».

## Utilisation par kOA Doc Server

- **Lecture et export :** n'inclure que les documents explicitement sélectionnés, avec chemins relatifs, empreintes et provenance.
- **RepoSurveyor :** profils mesurés séparément à partir du code local. Ne pas fabriquer `ENGINEERING_PROFILE.md` depuis cette fiche; l'alias français est `PROFIL_INGENIERIE.md` après génération réelle.
- **Diagnostics :** observations datées, preuves historiques et états certifiés restent distincts. Aucune promotion automatique.
- **Wikis et vues :** documents dérivés, jamais propriétaires des contrats ni des permissions.
- **Confidentialité :** filtrer secrets, données personnelles, médias sous droits, caches, backups et rapports privés avant un ZIP de contexte IA.
- **Standard Kristal Framework v11 :** si pertinent, consulter le cadre comme référence possible, sans l'exiger pour naviguer ni forcer une migration du profil historique du dépôt.

## État de cette fiche

`DOCUMENTATION_REDACTIONNELLE_A_REVOIR` : elle facilite le démarrage d'un agent, mais **ne prouve aucun état d'intégration, publication, conformité ni maturité**.
