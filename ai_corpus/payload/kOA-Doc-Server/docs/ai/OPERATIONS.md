<!-- kOA Doc Server · Docs IA · lot 04 · proposition non certifiante -->
# Procédure IA — kOA-Doc-Server

**Objet :** Lecture locale, export et orchestration sans autorité déplacée.

**Source de rédaction :** `kOA_Doc_Server_1.2.0_Windows.zip` (capture datée). Ce document ne déclare pas que les commandes ont été exécutées sur le poste local.

## Parcours recommandé

1. Contrôler `koa_docserver/core.py` pour la résolution des dépôts et les exclusions documentaires.
2. Pour chaque ZIP, assurer budget, anti-traversée, provenance, manifeste des fichiers absents et empreintes SHA-256.
3. Lire les profils RepoSurveyor sur demande; ne jamais convertir ces observations en qualification de maturité.
4. L’intégration des Wikis doit rester en lecture ou génération locale explicite, sans publication GitHub.
5. Le Framework v11 est un repère de documentation évolutif, pas une condition de démarrage ou d’export.

## Documents propriétaires à consulter

`docs/01-ARCHITECTURE.md`, `koa_docserver/core.py`, `koa_docserver/exporter.py`, `koa_docserver/surveyor.py`, `koa_docserver/wikis.py`.

## Vérifications avant effet

- Confirmer la racine, la révision et les versions du dépôt réellement installé.
- Ne pas substituer la présente fiche aux `AGENTS.md`, contrats, ADR et validations propriétaires.
- Ne pas copier de secrets, données privées, rapports de maturité ou sauvegardes dans un ZIP public.
- Exécuter tout diagnostic, synchronisation ou publication **seulement après décision explicite**; préserver les rapports existants.
- Le Framework v11 demeure **facultatif et non bloquant** pour Doc Server.
