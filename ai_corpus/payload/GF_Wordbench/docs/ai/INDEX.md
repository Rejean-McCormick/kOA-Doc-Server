<!-- kOA Doc Server · Docs IA · lot 03 · projet : GF_Wordbench · proposition dérivée à valider -->
# Navigation IA — GF_Wordbench

**Objet constaté :** Atelier d’ingénierie et de qualification de grammaires GF/RGL, y compris réception contrôlée de candidats SemantiK et campagne Defluens.

**Frontière de responsabilité :** WordBench garde la validation technique GF par langue; les preuves candidates en provenance de Phrase Ops ou Defluens ne deviennent pas automatiquement une release.

**Source :** `SmartDump_20261120_221507.zip` → `GF_Wordbench_Code_snapshot.zip` (20 novembre 2026). Le chemin Windows est une déclaration de snapshot, pas une vérification de l'état actuel.

**Statut :** Documentation de navigation dérivée de sources propriétaires, à revoir. Ce document ne vaut ni profil d'ingénierie mesuré, ni certification, ni permission d'exécution.

## Ordre de lecture — fichiers réellement présents dans la capture

1. [`README.md`](../../README.md) — SHA-256 `952b5d5a83efe940…` dans la capture.
2. [`docs/00_START_HERE.md`](../../docs/00_START_HERE.md) — SHA-256 `db853f26c2f45c44…` dans la capture.
3. [`docs/architecture/ARCHITECTURE_OVERVIEW.md`](../../docs/architecture/ARCHITECTURE_OVERVIEW.md) — SHA-256 `b26a5faa51e17620…` dans la capture.
4. [`docs/integration/ARS_MAGNA_DEFLUENS.md`](../../docs/integration/ARS_MAGNA_DEFLUENS.md) — SHA-256 `a87110d1476070b9…` dans la capture.
5. [`pyproject.toml`](../../pyproject.toml) — SHA-256 `12731bd3883a7bba…` dans la capture.

## Parcours recommandé pour une intervention assistée par IA

1. Identifier la question, le sous-système concerné et les responsabilités du propriétaire.
2. Lire les documents ci-dessus **dans cet ordre**; consulter les contrats et consignes propriétaires plus récents si le checkout a évolué.
3. Vérifier les sources GF et le profil de validation, effectuer le contrôle du handoff avec empreintes, lancer les campagnes ciblées puis examiner les résultats par langue et cas.
4. Établir les vérifications effectivement disponibles dans la révision locale, consigner les résultats et ne conclure qu'à l'intérieur du périmètre couvert.
5. Proposer les changements; demander une décision explicite avant toute écriture à effet, déploiement, publication ou promotion de preuves.

## Risque propre à ce dépôt

Ne pas interpréter une compilation candidate, un rapport machine ou une sélection de langue comme certification humaine.

## Compléments

- [`AI_CONTEXT.md`](AI_CONTEXT.md) : règles de travail et frontières de confiance.
- `AGENTS.md` : s'il existe déjà chez le propriétaire, ses consignes priment sur ces propositions; sinon l'overlay peut en ajouter un sans remplacement.
- `PROFIL_INGENIERIE.md` : optionnel, uniquement après exécution réelle de RepoSurveyor sur un dépôt local et accord explicite pour sa copie.
- Le Framework Kristal v11 est un standard documentaire **facultatif** : lire le profil réellement verrouillé, sans imposer de migration.
