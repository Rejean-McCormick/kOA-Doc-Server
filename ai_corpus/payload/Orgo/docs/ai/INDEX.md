<!-- kOA Doc Server · Docs IA · lot 02 · rédaction dérivée d’une capture, à valider par le propriétaire -->
# Navigation IA — Orgo

**Rôle observé :** Workflows opérationnels multi-tenant, Signals, Cases, Tasks et résultats corrélés.

**Autorité :** Orgo seul détient la logique métier, les règles tenant, la boîte d'envoi et l'exécution des tâches.

**Provenance :** `SmartDump_20261120_221507.zip` → `Orgo_Code_snapshot.zip` (20 novembre 2026). Cette capture ne prouve ni la présence actuelle du dossier Windows, ni un déploiement, ni une qualification.

## Ordre de lecture fondé sur les sources

1. [`README.md`](../../README.md) — source propriétaire présente dans le snapshot.
2. [`docs/Integration-Verification-2026-10-27.md`](../../docs/Integration-Verification-2026-10-27.md) — source propriétaire présente dans le snapshot.
3. [`docs/README.md`](../../docs/README.md) — source propriétaire présente dans le snapshot.
4. [`docs/Technical-Reference/ARCHITECTURE_TO_CODE.md`](../../docs/Technical-Reference/ARCHITECTURE_TO_CODE.md) — source propriétaire présente dans le snapshot.
5. [`docs/Technical-Reference/Architecture upgrade(to do)/OPS-001_AI_Resilience_Strategy.md`](../../docs/Technical-Reference/Architecture upgrade(to do)/OPS-001_AI_Resilience_Strategy.md) — source propriétaire présente dans le snapshot.
6. [`docs/Technical-Reference/Architecture upgrade(to do)/REF-001_Configuration_Manifest.md`](../../docs/Technical-Reference/Architecture upgrade(to do)/REF-001_Configuration_Manifest.md) — source propriétaire présente dans le snapshot.
7. [`docs/Technical-Reference/Architecture upgrade(to do)/RFC-001_Nervous_System_Upgrade.md`](../../docs/Technical-Reference/Architecture upgrade(to do)/RFC-001_Nervous_System_Upgrade.md) — source propriétaire présente dans le snapshot.
8. [`docs/Technical-Reference/Architecture upgrade(to do)/SPEC-001_Input_SenTient_ACL.md`](../../docs/Technical-Reference/Architecture upgrade(to do)/SPEC-001_Input_SenTient_ACL.md) — source propriétaire présente dans le snapshot.

## Pour une intervention IA

1. Définir le changement envisagé et relire les documents propriétaires ci-dessus.
2. Lire contrats et architecture-to-code, tester l'idempotence, l'autorisation et les retours terminaux.
3. Identifier les tests de la révision locale et préserver les traces avant de proposer une modification.
4. Présenter les limites de couverture et demander l’accord du propriétaire avant une opération à effet.

## Limites à ne pas perdre

- Ne pas exécuter de tâche réelle depuis une simulation ou une vue hébergée.
- L’overlay ne certifie pas le produit et n’autorise pas une écriture distante.
- Les contrats et `AGENTS.md` propriétaires priment sur cet index dérivé.
- Le Framework Kristal v11 est une cible documentaire facultative; toute adoption exige un profil explicitement épinglé.

## Aides complémentaires

- [`AI_CONTEXT.md`](AI_CONTEXT.md) — workflow et frontières de confiance propres au dépôt.
- `PROFIL_INGENIERIE.md` — facultatif, mesuré par RepoSurveyor sur le checkout local avec confirmation.
