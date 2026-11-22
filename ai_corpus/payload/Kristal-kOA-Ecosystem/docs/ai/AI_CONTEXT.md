<!-- kOA Doc Server · Docs IA · lot 01 · source datée, non-certifiante -->
# Documentation IA — Kristal kOA Ecosystem 0.7.1

**Périmètre :** Graphe sémantique kOA conservant inventaires, identités, frontières et projection du catalogue de sélection Doc Server.

**Origine :** snapshot local documenté (20 novembre 2026, ou archive complémentaire). Les chemins et versions actifs sont à vérifier sur le poste avant toute modification.

**Autorité :** Le canon du Kristal est construit depuis `knowledge-base/sources/`. Doc Server lit `views/doc-server/catalog.v1.json` sans faire de sélection une preuve de maturité.

## Méthode de travail IA

1. Modifier les données éditoriales sources seulement après revue de l’autorité concernée.
2. Reconstruire le canon et valider les invariants natifs avant de consulter la projection.
3. Conserver les preuves historiques comme référence; comparer les nouvelles observations sans promotion automatique.
4. Traiter la projection Doc Server comme une vue et non comme une nouvelle source canonique.

## Entrées et validations attestées par les sources

- `python knowledge-base/tools/build.py`
- `python knowledge-base/tools/validate.py`

*Avant exécution, vérifier les préconditions locales et les effets possibles de la commande. Les commandes sont des points d’entrée documentés, pas des validations effectuées par cet overlay.*

## Frontières à ne jamais franchir

- Pas de migration v11 forcée ni d’identifiants KQ/KP fabriqués.
- Pas de publication, activation ou qualification implicite.
- Différencier dépôt, autorité, hébergement et scénario.

## Incertitudes et limites explicites

- Le niveau Discovery peut être `stale`; une validation native réussie ne suffit pas à qualifier le Kristal.

## Sources à relire

- [`AGENTS.md`](../../AGENTS.md) — Consignes existantes — ne pas remplacer.
- [`README.md`](../../README.md) — Version historique et responsabilités.
- [`knowledge-base/sources/repositories.json`](../../knowledge-base/sources/repositories.json) — Répertoire éditorial.
- [`knowledge-base/sources/relations.json`](../../knowledge-base/sources/relations.json) — Relations canoniques.
- [`knowledge-base/tools/build.py`](../../knowledge-base/tools/build.py) — Builder natif.
- [`knowledge-base/tools/validate.py`](../../knowledge-base/tools/validate.py) — Validateur natif.
- [`views/doc-server/catalog.v1.json`](../../views/doc-server/catalog.v1.json) — Vue dérivée de sélection.
- [`docs/DOC_SERVER_EVOLUTION_20261119.md`](../../docs/DOC_SERVER_EVOLUTION_20261119.md) — Journal de réconciliation.
