<!-- kOA Doc Server · Docs IA · lot 03 · projet : UCKK_Publisher · proposition dérivée à valider -->
# Navigation IA — UCKK_Publisher

**Objet constaté :** Outil de publication contrôlée des releases Moodle UCKK avec deploy-agent et restauration transactionnelle.

**Frontière de responsabilité :** Les contrôles du publisher et de l’agent root-owned admettent la release; un script IA ne peut déployer en contournant les prévols.

**Source :** `SmartDump_20261120_221507.zip` → `UCKK_Publisher_Code_snapshot.zip` (20 novembre 2026). Le chemin Windows est une déclaration de snapshot, pas une vérification de l'état actuel.

**Statut :** Documentation de navigation dérivée de sources propriétaires, à revoir. Ce document ne vaut ni profil d'ingénierie mesuré, ni certification, ni permission d'exécution.

## Ordre de lecture — fichiers réellement présents dans la capture

1. [`README.md`](../../README.md) — SHA-256 `3fbb62f5d3bc67ac…` dans la capture.
2. [`DROP_IN_README.txt`](../../DROP_IN_README.txt) — SHA-256 `79dfb47418da1774…` dans la capture.
3. [`server/README.md`](../../server/README.md) — SHA-256 `d870fcefeb75e12e…` dans la capture.
4. [`deploy_remote.py`](../../deploy_remote.py) — SHA-256 `abb5a77f97f82500…` dans la capture.

## Parcours recommandé pour une intervention assistée par IA

1. Identifier la question, le sous-système concerné et les responsabilités du propriétaire.
2. Lire les documents ci-dessus **dans cet ordre**; consulter les contrats et consignes propriétaires plus récents si le checkout a évolué.
3. Épingler la release, vérifier la version d’agent exigée, contrôler les remounts et les bind mounts dans un test, puis documenter la restauration.
4. Établir les vérifications effectivement disponibles dans la révision locale, consigner les résultats et ne conclure qu'à l'intérieur du périmètre couvert.
5. Proposer les changements; demander une décision explicite avant toute écriture à effet, déploiement, publication ou promotion de preuves.

## Risque propre à ce dépôt

Ne pas contacter le VPS ni lancer install_deploy_agent.sh/deploy_remote.py sans autorisation explicite et environnement vérifié.

## Compléments

- [`AI_CONTEXT.md`](AI_CONTEXT.md) : règles de travail et frontières de confiance.
- `AGENTS.md` : s'il existe déjà chez le propriétaire, ses consignes priment sur ces propositions; sinon l'overlay peut en ajouter un sans remplacement.
- `PROFIL_INGENIERIE.md` : optionnel, uniquement après exécution réelle de RepoSurveyor sur un dépôt local et accord explicite pour sa copie.
- Le Framework Kristal v11 est un standard documentaire **facultatif** : lire le profil réellement verrouillé, sans imposer de migration.
