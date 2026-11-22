<!-- kOA Doc Server · Docs IA · lot 03 · projet : Konnaxion-Universe-Worlds-Manager · proposition dérivée à valider -->
# Contexte IA — Konnaxion-Universe-Worlds-Manager

## Identité et périmètre observés

Interface locale de gestion des Universes et Worlds imbriqués de Konnaxion.

**Limite d'autorité :** Les YAML sous Konnaxion_Worlds sont les sources du catalogue; les imports en base sont contrôlés et distincts de la simple prévisualisation.

**Provenance :** `SmartDump_20261120_221507.zip` → `Konnaxion-Universe-Worlds-Manager_Code_snapshot.zip` (20 novembre 2026). Les sources citées sont celles de cette capture; le propriétaire du dépôt conserve l'autorité sur les révisions présentes et futures.

## Avant toute proposition de modification

1. Déterminer si le travail demandé porte sur **un document, un contrat, une donnée, un exécutable ou un résultat dérivé**.
2. Consulter les fichiers propriétaires, dans cet ordre :
   - [`README.md`](../../README.md)
   - [`README_NESTED_MANAGER_V3.md`](../../README_NESTED_MANAGER_V3.md)
   - [`docs/STANDARD_OVERVIEW.md`](../../docs/STANDARD_OVERVIEW.md)
   - [`Konnaxion_Universe_Worlds_Manager.pyw`](../../Konnaxion_Universe_Worlds_Manager.pyw)

3. Vérifier les éventuels `AGENTS.md`, manifests, locks, schémas ou décisions de ce checkout; ne pas traiter cette fiche dérivée comme un substitut.
4. Cartographier producteur, consommateur, format, version et permissions pour chaque frontière franchie.

## Procédure adaptée

**Tâche type :** Choisir le dépôt Worlds local, rafraîchir les manifestes, vérifier les validations puis prévisualiser les effets avant un import explicite.

**Éviter précisément :** Ne pas confondre « Load Universe », projection d’interface et activation d’un World; l’import n’actualise pas silencieusement les clés existantes.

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
