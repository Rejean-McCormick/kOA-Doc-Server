# Agent navigation — RepoSurveyor

Ce fichier ajoute des consignes de navigation. Il ne remplace aucun contrat ni preuve propriétaire.

## Avant de modifier quoi que ce soit

1. Lire [`docs/ai/INDEX.md`](docs/ai/INDEX.md) et [`docs/ai/AI_CONTEXT.md`](docs/ai/AI_CONTEXT.md).
2. Identifier le fichier propriétaire de l’autorité, le profil adopté et le périmètre exact.
3. Ne jamais traiter une capture SmartDump comme un état de déploiement ou un commit vérifié.
4. Séparer observation, validation native, qualification indépendante, publication et activation.
5. Préserver sources, preuves, versions et sauvegardes; ne pas promouvoir les nouveaux résultats sans revue explicite.

**Périmètre spécifique :** RepoSurveyor est propriétaire des mesures de périmètre, du profil d’ingénierie et du brief; les consignes AGENTS et la sémantique relèvent du propriétaire du dépôt. Il ne certifie ni la sécurité ni la maturité.

**Vérifications pertinentes :**
- `python tests/run_tests.py`

Les règles historiques et consignes de portée plus étroite du dépôt priment sur cet index généré.
