<!-- kOA Doc Server · Docs IA · lot 03 · projet : SemantiK_Phrase_Ops_Console · proposition dérivée à valider -->
# Navigation IA — SemantiK_Phrase_Ops_Console

**Objet constaté :** Console locale Phrase Ops pour exercices et politiques de capacités SemantiK, avec handoff vérifiable vers GF WordBench.

**Frontière de responsabilité :** SemantiK Architect gouverne la sémantique des demandes; Phrase Ops produit des candidats; WordBench décide de la validation GF et Runtime Orchestrator de l’activation.

**Source :** `SmartDump_20261120_221507.zip` → `SemantiK_Phrase_Ops_Console_Code_snapshot.zip` (20 novembre 2026). Le chemin Windows est une déclaration de snapshot, pas une vérification de l'état actuel.

**Statut :** Documentation de navigation dérivée de sources propriétaires, à revoir. Ce document ne vaut ni profil d'ingénierie mesuré, ni certification, ni permission d'exécution.

## Ordre de lecture — fichiers réellement présents dans la capture

1. [`README.md`](../../README.md) — SHA-256 `46601119ad645e00…` dans la capture.
2. [`docs_ALIGNMENT.md`](../../docs_ALIGNMENT.md) — SHA-256 `ccabd833a5cfaea9…` dans la capture.
3. [`bundle/multilingual_core_lab/README.md`](../../bundle/multilingual_core_lab/README.md) — SHA-256 `6ec0dbc8070f1530…` dans la capture.
4. [`SemantiK_Phrase_Ops_Console.pyw`](../../SemantiK_Phrase_Ops_Console.pyw) — SHA-256 `649dfaeb79fcb5c2…` dans la capture.

## Parcours recommandé pour une intervention assistée par IA

1. Identifier la question, le sous-système concerné et les responsabilités du propriétaire.
2. Lire les documents ci-dessus **dans cet ordre**; consulter les contrats et consignes propriétaires plus récents si le checkout a évolué.
3. Exécuter les auto-tests et doctor, valider les capacités et schémas, exporter un handoff avec empreintes puis faire vérifier par WordBench.
4. Établir les vérifications effectivement disponibles dans la révision locale, consigner les résultats et ne conclure qu'à l'intérieur du périmètre couvert.
5. Proposer les changements; demander une décision explicite avant toute écriture à effet, déploiement, publication ou promotion de preuves.

## Risque propre à ce dépôt

Ne pas considérer les sorties GF comme certifiées; le corpus local doit être choisi explicitement, sans chemin historique présumé.

## Compléments

- [`AI_CONTEXT.md`](AI_CONTEXT.md) : règles de travail et frontières de confiance.
- `AGENTS.md` : s'il existe déjà chez le propriétaire, ses consignes priment sur ces propositions; sinon l'overlay peut en ajouter un sans remplacement.
- `PROFIL_INGENIERIE.md` : optionnel, uniquement après exécution réelle de RepoSurveyor sur un dépôt local et accord explicite pour sa copie.
- Le Framework Kristal v11 est un standard documentaire **facultatif** : lire le profil réellement verrouillé, sans imposer de migration.
