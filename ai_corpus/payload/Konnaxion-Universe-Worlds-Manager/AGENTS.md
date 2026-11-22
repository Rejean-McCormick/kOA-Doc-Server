# Consignes agents — Konnaxion-Universe-Worlds-Manager

> Proposition rédigée à partir du SmartDump du 20 novembre 2026. Ce fichier ne remplace pas une décision, un contrat ni une politique du propriétaire. En cas de consigne plus récente, **la consigne propriétaire prévaut**.

- Commencer par [`docs/ai/INDEX.md`](docs/ai/INDEX.md), puis [`docs/ai/AI_CONTEXT.md`](docs/ai/AI_CONTEXT.md).
- Domaine : Interface locale de gestion des Universes et Worlds imbriqués de Konnaxion.
- Autorité : Les YAML sous Konnaxion_Worlds sont les sources du catalogue; les imports en base sont contrôlés et distincts de la simple prévisualisation.
- Précaution principale : Ne pas confondre « Load Universe », projection d’interface et activation d’un World; l’import n’actualise pas silencieusement les clés existantes.
- Avant de modifier, relire les sources propriétaire listées dans l'index, les éventuels locks et les tests du dépôt actif.
- Ne lancer ni effet distant, ni déploiement, ni publication, ni migration, ni promotion de preuves sans approbation explicite.
- Les rapports RepoSurveyor sont des **profils d'ingénierie**, pas des certificats de maturité. Ne pas les inventer.
- Le Framework Kristal v11 reste facultatif et non bloquant, sauf contrat adopté explicitement par ce propriétaire.
