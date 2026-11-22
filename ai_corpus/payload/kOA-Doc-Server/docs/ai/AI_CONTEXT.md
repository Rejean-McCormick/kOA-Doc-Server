<!-- kOA Doc Server · Docs IA · lot 01 · source datée, non-certifiante -->
# Documentation IA — kOA Doc Server 1.2

**Périmètre :** Centre local de sélection documentaire : catalogue Kristal, lecture, ZIP attribué, wikis, RepoSurveyor, diagnostics et standard facultatif.

**Origine :** snapshot local documenté (20 novembre 2026, ou archive complémentaire). Les chemins et versions actifs sont à vérifier sur le poste avant toute modification.

**Autorité :** Doc Server orchestre et lit. Chaque dépôt, Framework, RepoSurveyor, Kompiler, GitHub Audit et kOADiag demeurent autorités de leurs produits et preuves.

## Méthode de travail IA

1. Sélectionner des domaines/dépôts à partir du catalogue en conservant les identités et les chemins issus des snapshots.
2. Lire uniquement les chemins autorisés, exclure secrets/sauvegardes et signaler les documents omis.
3. Garder RepoSurveyor, Kompiler, kOADiag et les wikis comme moteurs/sources externes, déclenchés explicitement.
4. Exporter ZIP et manifests en conservant empreintes, provenance et statut partiel si applicable.

## Entrées et validations attestées par les sources

- `VERIFIER_DOC_SERVER.cmd  # Windows`
- `LANCER_DOC_SERVER.cmd  # Windows`

*Avant exécution, vérifier les préconditions locales et les effets possibles de la commande. Les commandes sont des points d’entrée documentés, pas des validations effectuées par cet overlay.*

## Frontières à ne jamais franchir

- Les Context Packs de Kompiler ne sont pas identiques aux ZIP documentaires Doc Server.
- Le standard v11 ne bloque ni le lecteur ni l’export sur les projets historiques.
- Les rapports d’ingénierie et diagnostics ne sont pas des qualifications de maturité.

## Incertitudes et limites explicites

- Les sources du SmartDump sont des chemins déclarés, à vérifier sur le poste.
- La génération de docs IA complète est un travail de lot révisable, non une conséquence automatique du scan RepoSurveyor.

## Sources à relire

- [`README.md`](../../README.md) — Installation et fonctionnalités.
- [`docs/01-ARCHITECTURE.md`](../../docs/01-ARCHITECTURE.md) — Frontières d’autorité.
- [`docs/02-STANDARD-KRISTAL-FRAMEWORK-V11.md`](../../docs/02-STANDARD-KRISTAL-FRAMEWORK-V11.md) — Standard facultatif.
- [`docs/09-REPOSURVEYOR.md`](../../docs/09-REPOSURVEYOR.md) — Intégration du moteur externe.
- [`docs/11-WIKIS-ET-MIROIRS.md`](../../docs/11-WIKIS-ET-MIROIRS.md) — Lecture des Wikis.
- [`koa_docserver/exporter.py`](../../koa_docserver/exporter.py) — Manifestes et exports.
- [`koa_docserver/surveyor.py`](../../koa_docserver/surveyor.py) — Emplois RepoSurveyor.
- [`koa_docserver/wikis.py`](../../koa_docserver/wikis.py) — Index wiki.
- [`tests/test_doc_server.py`](../../tests/test_doc_server.py) — Tests du noyau.
