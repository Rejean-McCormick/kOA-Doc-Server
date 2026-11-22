<!-- kOA Doc Server · Docs IA · lot 01 · source datée, non-certifiante -->
# Documentation IA — RepoSurveyor

**Périmètre :** Mesure déterministe d’ingénierie et préparation d’un brief de navigation IA pour un projet local.

**Origine :** snapshot local documenté (20 novembre 2026, ou archive complémentaire). Les chemins et versions actifs sont à vérifier sur le poste avant toute modification.

**Autorité :** RepoSurveyor est propriétaire des mesures de périmètre, du profil d’ingénierie et du brief; les consignes AGENTS et la sémantique relèvent du propriétaire du dépôt. Il ne certifie ni la sécurité ni la maturité.

## Méthode de travail IA

1. Enquêter sur le périmètre actif avant de mesurer; distinguer dépendances, sauvegardes, fichiers générés et données privées.
2. Générer `ENGINEERING_PROFILE.md` depuis les faits obtenus, sans inventer de score.
3. Générer `AI_NAVIGATION_BRIEF.md` pour revue; rédiger les fichiers `AGENTS.md` et `docs/ai/INDEX.md` après interprétation humaine.
4. Contrôler la navigation avec `reposurveyor/validate.py`; ne pas écrire dans le dépôt sans autorisation explicite.

## Entrées et validations attestées par les sources

- `python tests/run_tests.py`

*Avant exécution, vérifier les préconditions locales et les effets possibles de la commande. Les commandes sont des points d’entrée documentés, pas des validations effectuées par cet overlay.*

## Frontières à ne jamais franchir

- Ne pas transformer un profil de taille ou complexité en certification ou audit de sécurité.
- Aucun appel IA, opération Git, sauvegarde ou publication automatique.
- Les sorties de survey restent hors du dépôt tant que l’installation n’est pas explicitement choisie.

## Incertitudes et limites explicites

- `scc`, Ctags et Lizard sont optionnels; leur absence change la précision disponible, pas le niveau de maturité.
- Le code de capture provient de RepoSurveyor v1.0; valider contre les fichiers locaux avant d’affirmer une version active.

## Sources à relire

- [`README.md`](../../README.md) — Périmètre du produit et limites.
- [`docs/ARCHITECTURE.md`](../../docs/ARCHITECTURE.md) — Cartographie des modules et classification des fichiers.
- [`QUICKSTART.md`](../../QUICKSTART.md) — Parcours opérateur.
- [`reposurveyor/scope.py`](../../reposurveyor/scope.py) — Sélection du périmètre et exclusions.
- [`reposurveyor/survey.py`](../../reposurveyor/survey.py) — Extraction des faits.
- [`reposurveyor/profile.py`](../../reposurveyor/profile.py) — Format du profil.
- [`reposurveyor/navigation.py`](../../reposurveyor/navigation.py) — Brief de navigation.
- [`reposurveyor/validate.py`](../../reposurveyor/validate.py) — Contrôles de navigation.
- [`tests/run_tests.py`](../../tests/run_tests.py) — Exécution des tests.
