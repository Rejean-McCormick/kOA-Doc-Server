# Connected inventory — SmartDump, November 20, 2026

## Source and provenance

- Archive: `SmartDump_20261120_221507.zip` ; archive SHA-256: `41c314eb32866a807612bb93524345d03ec978ffa82b3461cf2678f0c06a3adc`.
- 81 selected snapshots from 82 original snapshots with `source_root` and `file_count` values in separate `*_Index_Code_snapshot.txt` index files.
- 51 retained projects match a catalog name or an explicit alias; 30 are retained as **local snapshot identities**, not invented official GitHub repositories.
- The dated upstream C0 inventory had 55 declared roles; this local fallback is a filtered editorial projection. The eight Kristal categories are preserved. Two local language contexts and the remaining SmartDump group are documentary only, **not new C0 roles**.
- A mapping does not establish current folder availability, the Git commit or remote identity. Doc Server checks `is_dir()` at runtime and reports missing locations.
- `HomePage\docs-initkoa-org` and some C0 records are **not in this SmartDump**. Documented historical mappings remain available, but their current availability must be checked on the actual PC.

## Resolution logic

1. `data/smartdump-roots.v1.json` retains selected literal snapshot paths and upstream provenance.
2. `Registry` prefers SmartDump paths, then historical C0 mappings for known identities. No recursive scan of all `C:\mycode` is needed.
3. `Catalog` retains eight Kristal categories, adds two local language contexts, then adds “Additional projects · SmartDump” for still-unmatched local projects (24 in the bundled snapshot). The 30 original local identities are preserved; six are now classified in the language contexts.
4. Backups, staging data, private sources and historical evidence remain excluded from documentary exports.
5. To refresh, run `IMPORTER_SMARTDUMP.cmd`, preview, confirm, and **restart** Doc Server. Paths are stored in `%USERPROFILE%\Downloads\kOA_DocServer\smartdump-roots.v1.json`, never in source repositories.
6. The newer ZIP is never extracted or executed: only its index files are read. Entries missing from a newer snapshot are retained from the existing registry.

## Counts by parent workspace

| Parent workspace | Snapshots |
|---|---:|
| `BoKristal` | 1 |
| `Editorial-figure-engine` | 1 |
| `Ekole` | 11 |
| `EncyKlopedia` | 4 |
| `Grammatical-Framework` | 5 |
| `Interaction-Kernel` | 2 |
| `Kamel` | 1 |
| `Kin_City` | 1 |
| `Konductor` | 1 |
| `Konfid` | 1 |
| `Konnaxion` | 5 |
| `Konstellation` | 4 |
| `Kor` | 2 |
| `Kristal` | 12 |
| `LevelUpDiag` | 1 |
| `Orgo` | 3 |
| `RepoSurveyor` | 1 |
| `SemantiK_Architect` | 3 |
| `SenTient` | 1 |
| `Skope` | 2 |
| `Spek_Semantic-publishing` | 1 |
| `UCKK` | 7 |
| `diK` | 1 |
| `kOA-Digital-Ecosystem-GitHub-Audit` | 1 |
| `kOA-Linux` | 5 |
| `kOA_Digital_Ecosystem` | 2 |
| `kOA_Mediatheque` | 2 |

## Complete snapshot source index

| Local snapshot | Declared `source_root` | Referenced files | Doc Server classification |
|---|---|---:|---|
| `Akor` | `C:\mycode\Ekole\Akor` | 152 | Catalog |
| `Arketype` | `C:\mycode\Kristal\Arketype` | 850 | Catalog |
| `ars-magna-defluens` | `C:\mycode\Grammatical-Framework\ars-magna-defluens` | 1140 | Additional |
| `Atelier-Images` | `C:\mycode\Ekole\Atelier-Images` | 9176 | Catalog |
| `BoKristal` | `C:\mycode\BoKristal\BoKristal` | 74 | Additional |
| `Daat` | `C:\mycode\Interaction-Kernel\Daat` | 265 | Catalog |
| `diK` | `C:\mycode\diK\diK` | 263 | Catalog |
| `ecole-pastorale` | `C:\mycode\Ekole\ecole-pastorale` | 1629 | Catalog |
| `editorial-figure-engine` | `C:\mycode\Editorial-figure-engine\editorial-figure-engine` | 61 | Additional |
| `ekole` | `C:\mycode\Ekole\ekole` | 2969 | Catalog |
| `ekole-calendrier` | `C:\mycode\Ekole\ekole-calendrier` | 27 | Additional |
| `ekole-quebec` | `C:\mycode\Ekole\ekole-quebec` | 9380 | Catalog |
| `EncyK-Publication-Orchestrator` | `C:\mycode\EncyKlopedia\EncyK-Publication-Orchestrator` | 74 | Additional |
| `EncyKlopedia` | `C:\mycode\EncyKlopedia\EncyKlopedia` | 5358 | Catalog |
| `GF_Observatory` | `C:\mycode\Grammatical-Framework\GF_Observatory` | 95 | Additional |
| `GF_RGL_AI_Compendium` | `C:\mycode\Grammatical-Framework\GF_RGL_AI_Compendium` | 148 | Additional |
| `GF_Wordbench` | `C:\mycode\Grammatical-Framework\GF_Wordbench` | 2036 | Additional |
| `Grammatical_Framework-Albanian` | `C:\mycode\Grammatical-Framework\Grammatical_Framework-Albanian` | 1134 | Additional |
| `Inkuisite` | `C:\mycode\Ekole\Inkuisite` | 269 | Additional |
| `interaction_kernel` | `C:\mycode\Interaction-Kernel\interaction_kernel` | 169 | Catalog |
| `Kamel` | `C:\mycode\Kamel\Kamel` | 647 | Additional |
| `Karacter` | `C:\mycode\Ekole\Karacter` | 220 | Catalog |
| `KeyFlow(formulaires)` | `C:\mycode\UCKK\KeyFlow(formulaires)` | 13 | Additional |
| `KinCityV36` | `C:\mycode\Kin_City\KinCityV36` | 827 | Additional |
| `kOA-D-E-GitHub-Audit` | `C:\mycode\kOA-Digital-Ecosystem-GitHub-Audit\kOA-D-E-GitHub-Audit` | 29568 | Catalog |
| `koa-linux` | `C:\mycode\kOA-Linux\koa-linux` | 1652 | Catalog |
| `kOA_Digital_Ecosystem` | `C:\mycode\kOA_Digital_Ecosystem\kOA_Digital_Ecosystem` | 260 | Catalog |
| `kOA-Diag` | `C:\mycode\kOA_Digital_Ecosystem\kOA-Diag` | 679 | Additional |
| `Koali-Control-Panel` | `C:\mycode\kOA-Linux\Koali-Control-Panel` | 62 | Catalog |
| `koali-spaces` | `C:\mycode\kOA-Linux\koali-spaces` | 367 | Catalog |
| `Koali_Scenario_Mosaic` | `C:\mycode\kOA-Linux\Koali_Scenario_Mosaic` | 288 | Catalog |
| `Kolor` | `C:\mycode\Ekole\Kolor` | 83 | Catalog |
| `Kompiler` | `C:\mycode\Kristal\Kompiler` | 224 | Catalog |
| `Kompose` | `C:\mycode\Ekole\Kompose` | 158 | Catalog |
| `Konductor` | `C:\mycode\Konductor\Konductor` | 12 | Catalog |
| `konfid` | `C:\mycode\Konfid\konfid` | 105 | Catalog |
| `Konnaxion` | `C:\mycode\Konnaxion\Konnaxion` | 1185 | Catalog |
| `Konnaxion-Universe-Worlds-Manager` | `C:\mycode\Konnaxion\Konnaxion-Universe-Worlds-Manager` | 26 | Additional |
| `Konnaxion_Capsule_Manager` | `C:\mycode\Konnaxion\Konnaxion_Capsule_Manager` | 369 | Catalog |
| `Konnaxion_Worlds` | `C:\mycode\Konnaxion\Konnaxion_Worlds` | 512 | Catalog |
| `KonnaxionDiag` | `C:\mycode\Konnaxion\KonnaxionDiag` | 133 | Catalog |
| `Konstellation` | `C:\mycode\Konstellation\Konstellation` | 355 | Catalog |
| `Konstellation-Light` | `C:\mycode\Konstellation\Konstellation-Light` | 258 | Catalog |
| `Konstellation-Publisher` | `C:\mycode\Konstellation\Konstellation-Publisher` | 31 | Catalog |
| `Kontainer` | `C:\mycode\Kristal\Kontainer` | 66 | Catalog |
| `Kontexte` | `C:\mycode\Ekole\Kontexte` | 289 | Catalog |
| `kor` | `C:\mycode\Kor\kor` | 320 | Additional |
| `KorDiag` | `C:\mycode\Kor\KorDiag` | 121 | Additional |
| `Kristal-Authoring-Kit` | `C:\mycode\Kristal\Kristal-Authoring-Kit` | 293 | Catalog |
| `Kristal-Framework` | `C:\mycode\Kristal\Kristal-Framework` | 631 | Catalog |
| `Kristal-GitHub-Bootstrap` | `C:\mycode\Kristal\Kristal-GitHub-Bootstrap` | 35 | Additional |
| `Kristal-Integration-Pack` | `C:\mycode\Kristal\Kristal-Integration-Pack` | 68 | Catalog |
| `Kristal-Manager` | `C:\mycode\Kristal\Kristal-Manager` | 873 | Catalog |
| `kristal-public` | `C:\mycode\Kristal\kristal-public` | 8043 | Catalog |
| `KristalDiag` | `C:\mycode\Kristal\KristalDiag` | 359 | Catalog |
| `Kristalizer` | `C:\mycode\Kristal\Kristalizer` | 57 | Catalog |
| `LevelUpDiag` | `C:\mycode\LevelUpDiag\LevelUpDiag` | 109 | Additional |
| `LevelUpDiag-Koali` | `C:\mycode\kOA-Linux\LevelUpDiag-Koali` | 78 | Additional |
| `LevelUpDiag-Kristal-Navigation` | `C:\mycode\Kristal\LevelUpDiag-Kristal-Navigation` | 55 | Additional |
| `LevelUpDiag-Orgo` | `C:\mycode\Orgo\LevelUpDiag-Orgo` | 120 | Catalog |
| `LevelUpDiag_EncyK` | `C:\mycode\EncyKlopedia\LevelUpDiag_EncyK` | 70 | Additional |
| `LevelUpDiag_SemantiK_Architect` | `C:\mycode\SemantiK_Architect\LevelUpDiag_SemantiK_Architect` | 78 | Catalog |
| `LevelUpDiag_Skope` | `C:\mycode\Skope\LevelUpDiag_Skope` | 32 | Additional |
| `mediatheque` | `C:\mycode\kOA_Mediatheque\mediatheque` | 419 | Catalog |
| `mediatheque-blank` | `C:\mycode\kOA_Mediatheque\mediatheque-blank` | 64 | Catalog |
| `mediatheque-references` | `C:\mycode\EncyKlopedia\mediatheque-references` | 71 | Additional |
| `Orgo` | `C:\mycode\Orgo\Orgo` | 367 | Catalog |
| `Orgo_Worlds` | `C:\mycode\Orgo\Orgo_Worlds` | 224 | Catalog |
| `RepoSurveyor` | `C:\mycode\RepoSurveyor` | 16 | Additional |
| `SemantiK_Architect` | `C:\mycode\SemantiK_Architect\SemantiK_Architect` | 348 | Catalog |
| `SemantiK_Phrase_Ops_Console` | `C:\mycode\Konstellation\SemantiK_Phrase_Ops_Console` | 1500 | Additional |
| `SemantiK_Runtime_Orchestrator` | `C:\mycode\SemantiK_Architect\SemantiK_Runtime_Orchestrator` | 69 | Catalog |
| `SenTient` | `C:\mycode\SenTient\SenTient` | 567 | Catalog |
| `Skope` | `C:\mycode\Skope\Skope` | 504 | Catalog |
| `Spek` | `C:\mycode\Spek_Semantic-publishing\Spek` | 439 | Catalog |
| `uckk-moodle` | `C:\mycode\UCKK\uckk-moodle` | 1075 | Additional |
| `UCKK_Assets` | `C:\mycode\UCKK\UCKK_Assets` | 62 | Catalog |
| `UCKK_ops_console` | `C:\mycode\UCKK\UCKK_ops_console` | 55 | Catalog |
| `UCKK_Publisher` | `C:\mycode\UCKK\UCKK_Publisher` | 26 | Additional |
| `UCKK_SecurityDiag` | `C:\mycode\UCKK\UCKK_SecurityDiag` | 56 | Additional |
| `Univers-Cite-Catho` | `C:\mycode\UCKK\Univers-Cite-Catho` | 1 | Additional |

Counts come from the snapshot indexes, **not from a live filesystem measurement**.
