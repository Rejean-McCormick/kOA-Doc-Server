<!-- kOA Doc Server · Docs IA · lot 02 · rédaction dérivée d’une capture, à valider par le propriétaire -->
# Navigation IA — LevelUpDiag_Skope

**Rôle observé :** Diagnostique autonome réservé à Skope, sans code métier EncyK.

**Autorité :** Le dépôt diagnostique est distinct du logiciel Skope et de ses données Wikidata.

**Provenance :** `SmartDump_20261120_221507.zip` → `LevelUpDiag_Skope_Code_snapshot.zip` (20 novembre 2026). Cette capture ne prouve ni la présence actuelle du dossier Windows, ni un déploiement, ni une qualification.

## Ordre de lecture fondé sur les sources

1. [`README.md`](../../README.md) — source propriétaire présente dans le snapshot.
2. [`VALIDATION.md`](../../VALIDATION.md) — source propriétaire présente dans le snapshot.
3. [`LEVELUPDIAG_SKOPE.pyw`](../../LEVELUPDIAG_SKOPE.pyw) — source propriétaire présente dans le snapshot.
4. [`levelupdiag.py`](../../levelupdiag.py) — source propriétaire présente dans le snapshot.

## Pour une intervention IA

1. Définir le changement envisagé et relire les documents propriétaires ci-dessus.
2. Définir le chemin du dépôt Skope, lancer Quick ou Standard, conserver le rapport de lecture.
3. Identifier les tests de la révision locale et préserver les traces avant de proposer une modification.
4. Présenter les limites de couverture et demander l’accord du propriétaire avant une opération à effet.

## Limites à ne pas perdre

- Ne pas écrire dans Skope ni régénérer les index externes pendant un diagnostic.
- L’overlay ne certifie pas le produit et n’autorise pas une écriture distante.
- Les contrats et `AGENTS.md` propriétaires priment sur cet index dérivé.
- Le Framework Kristal v11 est une cible documentaire facultative; toute adoption exige un profil explicitement épinglé.

## Aides complémentaires

- [`AI_CONTEXT.md`](AI_CONTEXT.md) — workflow et frontières de confiance propres au dépôt.
- `PROFIL_INGENIERIE.md` — facultatif, mesuré par RepoSurveyor sur le checkout local avec confirmation.
