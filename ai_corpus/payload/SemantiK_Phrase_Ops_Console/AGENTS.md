# Consignes agents — SemantiK_Phrase_Ops_Console

> Proposition rédigée à partir du SmartDump du 20 novembre 2026. Ce fichier ne remplace pas une décision, un contrat ni une politique du propriétaire. En cas de consigne plus récente, **la consigne propriétaire prévaut**.

- Commencer par [`docs/ai/INDEX.md`](docs/ai/INDEX.md), puis [`docs/ai/AI_CONTEXT.md`](docs/ai/AI_CONTEXT.md).
- Domaine : Console locale Phrase Ops pour exercices et politiques de capacités SemantiK, avec handoff vérifiable vers GF WordBench.
- Autorité : SemantiK Architect gouverne la sémantique des demandes; Phrase Ops produit des candidats; WordBench décide de la validation GF et Runtime Orchestrator de l’activation.
- Précaution principale : Ne pas considérer les sorties GF comme certifiées; le corpus local doit être choisi explicitement, sans chemin historique présumé.
- Avant de modifier, relire les sources propriétaire listées dans l'index, les éventuels locks et les tests du dépôt actif.
- Ne lancer ni effet distant, ni déploiement, ni publication, ni migration, ni promotion de preuves sans approbation explicite.
- Les rapports RepoSurveyor sont des **profils d'ingénierie**, pas des certificats de maturité. Ne pas les inventer.
- Le Framework Kristal v11 reste facultatif et non bloquant, sauf contrat adopté explicitement par ce propriétaire.
