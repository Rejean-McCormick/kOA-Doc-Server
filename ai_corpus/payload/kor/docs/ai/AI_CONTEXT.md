<!-- kOA Doc Server · Docs IA · lot 03 · projet : kor · proposition dérivée à valider -->
# Contexte IA — kor

## Identité et périmètre observés

Couche d’accès mobile personnel à des surfaces autorisées Konnaxion et Orgo, avec navigation et capture locale.

**Limite d'autorité :** Konnaxion/Orgo gardent l’autorité métier; Kor possède l’expérience mobile, les états offline et l’attention; Interaction Kernel gouverne l’échange adopté.

**Provenance :** `SmartDump_20261120_221507.zip` → `kor_Code_snapshot.zip` (20 novembre 2026). Les sources citées sont celles de cette capture; le propriétaire du dépôt conserve l'autorité sur les révisions présentes et futures.

## Avant toute proposition de modification

1. Déterminer si le travail demandé porte sur **un document, un contrat, une donnée, un exécutable ou un résultat dérivé**.
2. Consulter les fichiers propriétaires, dans cet ordre :
   - [`README.md`](../../README.md)
   - [`AGENTS.md`](../../AGENTS.md)
   - [`docs/03_ARCHITECTURE.md`](../../docs/03_ARCHITECTURE.md)
   - [`docs/18_SECURITY_THREAT_MODEL.md`](../../docs/18_SECURITY_THREAT_MODEL.md)
   - [`docs/21_API_AND_INTEGRATION.md`](../../docs/21_API_AND_INTEGRATION.md)

3. Vérifier les éventuels `AGENTS.md`, manifests, locks, schémas ou décisions de ce checkout; ne pas traiter cette fiche dérivée comme un substitut.
4. Cartographier producteur, consommateur, format, version et permissions pour chaque frontière franchie.

## Procédure adaptée

**Tâche type :** Partir des AGENTS et de la surface kor.surface, vérifier les règles de confidentialité, fraîcheur et attention, tester service et Android séparément.

**Éviter précisément :** Ne pas contourner l’OIDC/PKCE, les autorisations, la protection du cache chiffré ni convertir une capture locale en action propriétaire non validée.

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
