# Consignes agents — UCKK_SecurityDiag

> Proposition rédigée à partir du SmartDump du 20 novembre 2026. Ce fichier ne remplace pas une décision, un contrat ni une politique du propriétaire. En cas de consigne plus récente, **la consigne propriétaire prévaut**.

- Commencer par [`docs/ai/INDEX.md`](docs/ai/INDEX.md), puis [`docs/ai/AI_CONTEXT.md`](docs/ai/AI_CONTEXT.md).
- Domaine : Diagnostic de sécurité en lecture seule du code Moodle UCKK, de Publisher et de la cible Linux de production.
- Autorité : SecurityDiag collecte des observations; les responsables du service et des politiques décident de la remédiation et de l’admission.
- Précaution principale : Aucune remédiation SSH, Docker, UFW, cron ou base de données n’est effectuée ni autorisée par ce diagnostic.
- Avant de modifier, relire les sources propriétaire listées dans l'index, les éventuels locks et les tests du dépôt actif.
- Ne lancer ni effet distant, ni déploiement, ni publication, ni migration, ni promotion de preuves sans approbation explicite.
- Les rapports RepoSurveyor sont des **profils d'ingénierie**, pas des certificats de maturité. Ne pas les inventer.
- Le Framework Kristal v11 reste facultatif et non bloquant, sauf contrat adopté explicitement par ce propriétaire.
