<!-- kOA Doc Server · Docs IA · lot 03 · projet : kor · proposition dérivée à valider -->
# Navigation IA — kor

**Objet constaté :** Couche d’accès mobile personnel à des surfaces autorisées Konnaxion et Orgo, avec navigation et capture locale.

**Frontière de responsabilité :** Konnaxion/Orgo gardent l’autorité métier; Kor possède l’expérience mobile, les états offline et l’attention; Interaction Kernel gouverne l’échange adopté.

**Source :** `SmartDump_20261120_221507.zip` → `kor_Code_snapshot.zip` (20 novembre 2026). Le chemin Windows est une déclaration de snapshot, pas une vérification de l'état actuel.

**Statut :** Documentation de navigation dérivée de sources propriétaires, à revoir. Ce document ne vaut ni profil d'ingénierie mesuré, ni certification, ni permission d'exécution.

## Ordre de lecture — fichiers réellement présents dans la capture

1. [`README.md`](../../README.md) — SHA-256 `ce72b3f87acfb4a0…` dans la capture.
2. [`AGENTS.md`](../../AGENTS.md) — SHA-256 `9b22acea5a315b27…` dans la capture.
3. [`docs/03_ARCHITECTURE.md`](../../docs/03_ARCHITECTURE.md) — SHA-256 `923da4af7d84b5e4…` dans la capture.
4. [`docs/18_SECURITY_THREAT_MODEL.md`](../../docs/18_SECURITY_THREAT_MODEL.md) — SHA-256 `89f98aadb2fdfe83…` dans la capture.
5. [`docs/21_API_AND_INTEGRATION.md`](../../docs/21_API_AND_INTEGRATION.md) — SHA-256 `f0a93d5550b0e610…` dans la capture.

## Parcours recommandé pour une intervention assistée par IA

1. Identifier la question, le sous-système concerné et les responsabilités du propriétaire.
2. Lire les documents ci-dessus **dans cet ordre**; consulter les contrats et consignes propriétaires plus récents si le checkout a évolué.
3. Partir des AGENTS et de la surface kor.surface, vérifier les règles de confidentialité, fraîcheur et attention, tester service et Android séparément.
4. Établir les vérifications effectivement disponibles dans la révision locale, consigner les résultats et ne conclure qu'à l'intérieur du périmètre couvert.
5. Proposer les changements; demander une décision explicite avant toute écriture à effet, déploiement, publication ou promotion de preuves.

## Risque propre à ce dépôt

Ne pas contourner l’OIDC/PKCE, les autorisations, la protection du cache chiffré ni convertir une capture locale en action propriétaire non validée.

## Compléments

- [`AI_CONTEXT.md`](AI_CONTEXT.md) : règles de travail et frontières de confiance.
- `AGENTS.md` : s'il existe déjà chez le propriétaire, ses consignes priment sur ces propositions; sinon l'overlay peut en ajouter un sans remplacement.
- `PROFIL_INGENIERIE.md` : optionnel, uniquement après exécution réelle de RepoSurveyor sur un dépôt local et accord explicite pour sa copie.
- Le Framework Kristal v11 est un standard documentaire **facultatif** : lire le profil réellement verrouillé, sans imposer de migration.
