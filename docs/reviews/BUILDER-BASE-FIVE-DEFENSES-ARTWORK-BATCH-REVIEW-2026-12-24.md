# Builder Base five-defense artwork batch review — 2026-12-24

## Executive result

This batch reviewed five Builder Base defense candidates from the APK 19.32.2 data catalog:

| Item | GlobalID | `VillageType` | Logic source row | Container | Level-1 `ExportName` | SCINDEX movie-clip row | Source level rows |
|---|---:|---:|---:|---|---|---:|---:|
| BB Roaster | `1000056` | `1` | 746 | `sc/buildings2.sc` | `Flamer_lvl1` | 3706 | 10 |
| BB Giant Cannon | `1000057` | `1` | 756 | `sc/buildings2.sc` | `megaCannon_lvl1` | 3915 | 10 |
| BB Mega Tesla | `1000052` | `1` | 766 | `sc/buildings2.sc` | `mega_tesla_lvl1` | 3925 | 10 |
| BB Lava Launcher | `1000063` | `1` | 776 | `sc/buildings2.sc` | `Lava_Launcher_lvl1` | 3726 | 10 |
| BB X-Bow | `1000081` | `1` | 786 | `sc/buildings.sc` | `BB_xbow_lvl1` | 565 | 5 |

**All five level-1 relations have exact direct-GlobalID source evidence and matching SCINDEX movie-clip entries.** The exact export name appears once within the matching container's requested-export evidence for each selected item. All five remain artwork candidates only; this review creates no production mapping and does not change runtime approvals.

## 1. Base identity evidence

For all five entities, the direct `logic/buildings.csv` row records `VillageType=1`. The APK-decoded `sig-csv-decoded/csv/deeplinks.csv` documents the numeric `village` selector as `0==Home, 1==BuilderBase` for both `OpenShop` and `OpenLayoutEditor`. The canonical artwork registry already records `base=BUILDER` for each item using this APK-derived evidence.

| GlobalID | Item | TID | InfoTID | Source row | Registry reviewStatus | coverageStatus |
|---|---|---|---|---:|---|---|
| `1000056` | BB Roaster | `TID_BUILDING_FLAMER` | `TID_FLAMER_INFO` | 746 | `NOT_REVIEWED` | `UNKNOWN` |
| `1000057` | BB Giant Cannon | `TID_BUILDING_GIANT_CANNON` | `TID_GIANT_CANNON_INFO` | 756 | `NOT_REVIEWED` | `UNKNOWN` |
| `1000052` | BB Mega Tesla | `TID_BUILDING_MEGA_TESLA` | `TID_MEGA_TESLA_INFO` | 766 | `NOT_REVIEWED` | `UNKNOWN` |
| `1000063` | BB Lava Launcher | `TID_BUILDING_LAVA_LAUNCHER` | `TID_LAVA_LAUNCHER_INFO` | 776 | `NOT_REVIEWED` | `UNKNOWN` |
| `1000081` | BB X-Bow | `TID_BUILDING_XBOW2` | `TID_BUILDING_XBOW2_INFO` | 786 | `NOT_REVIEWED` | `UNKNOWN` |

## 2. Exact GlobalID-to-export links

### BB Roaster

- GlobalID: `1000056`; source row: `logic/buildings.csv:746`.
- Direct source fields: `SWF=sc/buildings2.sc`, `ExportName=Flamer_lvl1`, `BuildingLevel=1`.
- Export base field: `shadow_flamer_lvl1`; build animation: `tower_turret_upg`.
- SCINDEX: `assetdata.scindex/movie-clip`, row `3706`, key `cfcc7abfca9f46d8a6928834d412c78e`.
- SCINDEX payload: 52 bytes; SHA-256 `81f52045e46d49bdf777f047b9ae3c6b6d6de07ce6d25b6eea67025555f6fd94`.
- Candidate: `candidate:sha256:1e1e362b6d585e1c5fe240a0c2904a0a84402d3f2df0dec2efd25c80a01daa43`.
- Preview entry: `Flamer_lvl1__id2942__f0000.png`; 65 × 65 px; 4,858 bytes; SHA-256 `2ee1a7f3f0272329ebe44624adbc2bde89398505dc4524fbc778b0e5c6aaae5a`.

### BB Giant Cannon

- GlobalID: `1000057`; source row: `logic/buildings.csv:756`.
- Direct source fields: `SWF=sc/buildings2.sc`, `ExportName=megaCannon_lvl1`, `BuildingLevel=1`.
- Export base field: `basic_cannon_lvl9_base`; build animation: `goldmine_upg`.
- SCINDEX: `assetdata.scindex/movie-clip`, row `3915`, key `fb159a9829bd4cd59a48c2cb2e092630`.
- SCINDEX payload: 60 bytes; SHA-256 `bac24642e6f28af6b72244f067bb08f7df4b41d02c55f3a3a0754cbc8d2f40a9`.
- Candidate: `candidate:sha256:8b7fb872dff733a4bc19aac5807c7f527a210bbbee45bc16dda37cff9dc60145`.
- Preview entry: `megaCannon_lvl1__id2849__f0000.png`; 60 × 52 px; 5,058 bytes; SHA-256 `8b54aeeb62bf7328452972ea4cba3510f6da5931d4dc2ad5bd313662ea635d5b`.

### BB Mega Tesla

- GlobalID: `1000052`; source row: `logic/buildings.csv:766`.
- Direct source fields: `SWF=sc/buildings2.sc`, `ExportName=mega_tesla_lvl1`, `BuildingLevel=1`.
- Export base field: `defense_tower_turret_base`; build animation: `tower_turret_upg`.
- SCINDEX: `assetdata.scindex/movie-clip`, row `3925`, key `f4b06980a68640d79338245a954a755d`.
- SCINDEX payload: 56 bytes; SHA-256 `7d05e48428634b7f1ef24045384179b8197a9f51227f8583f98281abd934d924`.
- Candidate: `candidate:sha256:cb224dd4667506fd418e197fcc135be2c839b04e3ed20da9255dcfc8ff91fd5d`.
- Preview entry: `mega_tesla_lvl1__id2868__f0000.png`; 79 × 80 px; 9,650 bytes; SHA-256 `242d63901e626c5682b142a6b1e235dcb5fb6e4c7cb119e98d3b903380391caf`.

### BB Lava Launcher

- GlobalID: `1000063`; source row: `logic/buildings.csv:776`.
- Direct source fields: `SWF=sc/buildings2.sc`, `ExportName=Lava_Launcher_lvl1`, `BuildingLevel=1`.
- Export base field: `mortar_base`; build animation: `mortar_upg`.
- SCINDEX: `assetdata.scindex/movie-clip`, row `3726`, key `d7ee5c5d555940ada058d811405b8ded`.
- SCINDEX payload: 60 bytes; SHA-256 `b77d4b85ec2cfef5a1ee6d1f32a76975c0edaeedd4b6e68dc8b2923f4467d787`.
- Candidate: `candidate:sha256:6d1daf87c55ce21f4f24c1b04e7d55d3b75339929637abe650a03daa90a0e7dd`.
- Preview entry: `Lava_Launcher_lvl1__id2901__f0000.png`; 96 × 90 px; 7,786 bytes; SHA-256 `d9c51d9e0fb1152e84ccd056ce76f6237485bd93c5fdac84b87618655fe30a95`.

### BB X-Bow

- GlobalID: `1000081`; source row: `logic/buildings.csv:786`.
- Direct source fields: `SWF=sc/buildings.sc`, `ExportName=BB_xbow_lvl1`, `BuildingLevel=1`.
- Export base field: `rapidfire_base`; build animation: `tower_turret_upg`.
- The same level-1 row also declares `AlternateExportName=BB_xbow_lvl1_air`; retain this as a separate source field for the air-targeting form.
- SCINDEX: `assetdata.scindex/movie-clip`, row `565`, key `74897fccaca246268eb395c47eb6c6a1`.
- SCINDEX payload: 56 bytes; SHA-256 `17d74b86bbeb80160df87505d27c9dc06e45298894b1ba05f68802519f14a026`.
- Candidate: `candidate:sha256:e27cb8ca71198304e350e44ee2e42b7ab6645498596ab2bcd94f5b48608e47ae`.
- Preview entry: `BB_xbow_lvl1__id23554__f0000.png`; 75 × 70 px; 7,145 bytes; SHA-256 `b3e664e525ac3b0b71fcc93b5b599fa387dcfc4ffa647a50b5b243883ce0fbd3`.

## 3. Source level coverage captured from entity index

This section preserves the ExportName values exactly as found in the app entity index. It is a source-data inventory, not a claim that every level has a verified artwork binary.

| Item | Source level exports |
|---|---|
| BB Roaster (10) | `Flamer_lvl1`, `Flamer_lvl2`, `Flamer_lvl3`, `Flamer_lvl4`, `Flamer_lvl5`, `Flamer_lvl6`, `Flamer_lvl7`, `Flamer_lvl8`, `Flamer_lvl9`, `Flamer_lvl10` |
| BB Giant Cannon (10) | `megaCannon_lvl1`, `megaCannon_lvl2`, `megaCannon_lvl3`, `megaCannon_lvl4`, `megaCannon_lvl5`, `megaCannon_lvl6`, `megaCannon_lvl7`, `megaCannon_lvl8`, `megaCannon_lvl9`, `megaCannon_lvl10` |
| BB Mega Tesla (10) | `mega_tesla_lvl1`, `mega_tesla_lvl2`, `mega_tesla_lvl3`, `mega_tesla_lvl4`, `mega_tesla_lvl5`, `mega_tesla_lvl6`, `mega_tesla_lvl7`, `mega_tesla_lvl8`, `mega_tesla_lvl9`, `mega_tesla_lvl10` |
| BB Lava Launcher (10) | `Lava_Launcher_lvl1`, `Lava_Launcher_lvl2`, `Lava_Launcher_lvl3`, `Lava_Launcher_lvl4`, `Lava_Launcher_lvl5`, `Lava_Launcher_lvl6`, `Lava_Launcher_lvl7`, `Lava_Launcher_lvl8`, `Lava_Launcher_lvl9`, `Lava_Launcher_lvl10` |
| BB X-Bow (5) | `BB_xbow_lvl1`, `BB_xbow_lvl2`, `BB_xbow_lvl3`, `BB_xbow_lvl4`, `BB_xbow_lvl5` |

Notable source field distinctions:

- BB Giant Cannon changes its `ExportNameBase` from `basic_cannon_lvl9_base` at level 1 to `basic_cannon_lvl10_base` at level 2 and `basic_cannon_lvl11_base` from level 3 onward. Preserve the exact per-level field.
- BB Roaster's level 9 and 10 rows still use `shadow_flamer_lvl8` for `ExportNameBase`; do not synthesize a new base name.
- BB Mega Tesla level 1 declares `defense_tower_turret_base`; later rows omit `ExportNameBase`. Omitted fields must remain omitted, not copied forward automatically.
- BB Lava Launcher uses `mortar_base` across its source level rows.
- BB X-Bow declares `AlternateExportName` for the air mode at each source level; this is separate from the primary level export.

## 4. Asset container and existing renderer validation

### `sc/buildings2.sc` — BB Roaster, BB Giant Cannon, BB Mega Tesla, BB Lava Launcher

- APK attachment member: `assets/base-attachments/7896eace5831557c161e3297f085a088.scattachment`.
- Stored path: `attachment-assets/files/sc/buildings2.sc`.
- SC size: 256,960 bytes.
- SC SHA-256: `0420cc3fe04f99a0fcafcdf68b5fc730bfaf4b81344c0e5bcb5866bdf0d72ef6`.
- SC v6 parse: PASS in existing source-linked preview workflow.
- External SCTX dependencies: 4/4 exact binaries verified.
- Existing workflow [51405068448](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51405068448): SUCCESS.
- Artifact [17694145997](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51405068448/artifacts/17694145997): 83/83 requested exports rendered, 149 sampled frames, 5 contact sheets, 0 missing requested exports, 0 dependency-blocked containers, 0 render failures.

Within this `sc/buildings2.sc` report, each of the four selected exact names occurs once and maps to the corresponding direct GlobalID source row shown above.

### `sc/buildings.sc` — BB X-Bow

- APK attachment member: `assets/base-attachments/1792e731def8e89f62852ea81f635246.scattachment`.
- Stored path: `attachment-assets/files/sc/buildings.sc`.
- SC size: 2,400,268 bytes.
- SC SHA-256: `a811e5c247bcbed4e48c56d9e2eb2fc9432be4a846e50192b071dff34172592a`.
- SC v6 parse: PASS in existing source-linked preview workflow.
- External SCTX dependencies: 79/79 exact binaries verified in the earlier container review.
- Existing workflow [51406396282](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51406396282): SUCCESS.
- Artifact [17767074194](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51406396282/artifacts/17767074194): 487/487 requested exports rendered, 731 sampled frames, 25 contact sheets, 0 missing requested exports, 0 dependency-blocked containers, 0 parse/render failures.

The exact `BB_xbow_lvl1` evidence occurs once as direct GlobalID `1000081` in this source-linked report.

### Cross-container seasonal export-name caution

The `sc/buildings.sc` report also contains no-direct-GlobalID seasonal-defense override rows with export names `Flamer_lvl1` and `Lava_Launcher_lvl1` (e.g. `SeasonalDefenseRoaster` and `SeasonalDefenseLavaLauncher`). Those are separate records in `sc/buildings.sc` using `OverrideSWF` / `OverrideExportName`; they are not the direct Builder Base building links from `sc/buildings2.sc`. Do not merge these into one path-independent export identity. Preserve container path, field origin, source row and GlobalID context.

## 5. Visual inspection notes

The five inspected frame-0 previews are visually consistent with the corresponding entities:

- BB Roaster: compact turret/heating barrel structure.
- BB Giant Cannon: large single-barrel cannon.
- BB Mega Tesla: tall Builder Base electric defense tower.
- BB Lava Launcher: low circular launcher with a visible molten/projectile opening.
- BB X-Bow: elevated rapid-fire bow/turret structure.

Preview generation is by SC-Studio 0.6.2. These are approximate offline renderer outputs; they are not Titan Engine renders or Android runtime screenshots. The file-name IDs (e.g. `id2942`, `id2849`, `id2868`, `id2901`, `id23554`) are renderer resource identifiers, not game GlobalIDs.

## 6. Registry and runtime decision

**All five remain candidates. Do not promote any to VERIFIED.**

For all five items:

- Canonical Base remains `BUILDER` with APK evidence.
- Item `reviewStatus` remains `NOT_REVIEWED`.
- Item `coverageStatus` remains `UNKNOWN`.
- The stored SC container asset record remains `assetRole=UNKNOWN`, `declaredBase=UNKNOWN`, `verifiedBase=UNKNOWN`, and `assetVerificationStatus=NEEDS_REVIEW`.
- The mapping-candidates report retains `mappingVerified=false` and `requiresVisualReview=true`.
- This batch creates no canonical artwork mapping and changes no runtime approval.

Reason: the APK archive stores the whole SC container, not a separately extracted binary for each movie-clip export. The direct identity, Base, source level-1 field, SCINDEX row/key/payload, container size/SHA-256, dependency checks, and preview have been cross-checked, but a per-export binary representation and approved runtime artwork role are not established. Approximate renderer output alone is not sufficient for production approval.

Do not:

- add the PNG previews to the source APK binary inventory;
- mark the SC container as a level-specific image;
- infer a verified artwork role from the preview alone;
- use renderer resource IDs as GlobalIDs;
- collapse repeated export names across separate SC containers; or
- mark any mapping `VERIFIED`.

## 7. Files reviewed

- `data/generated/19.32.2/artwork-registry/registry.json`
- `data/generated/19.32.2/artwork-registry/mapping-candidates.json`
- `data/generated/19.32.2/sig-csv-decoded/logic/buildings.csv`
- `data/generated/19.32.2/sig-csv-decoded/csv/deeplinks.csv`
- `data/generated/19.32.2/app-entity-index/defenses/part-0001.json`
- `data/generated/19.32.2/app-entity-index/defenses/part-0002.json`
- `data/generated/19.32.2/attachment-assets/manifest.json`
- `data/generated/19.32.2/scindex-catalog/data__assetdata.multitable/tables/movie-clip/part-0001.json`
- `data/generated/19.32.2/scindex-catalog/data__assetdata.multitable/tables/movie-clip/part-0004.json`
- `docs/reviews/SC-BUILDINGS-SOURCE-LINKED-REVIEW.md`
- `docs/reviews/SC-BUILDINGS2-SOURCE-LINKED-REVIEW.md`
- Preview artifacts `17694145997` and `17767074194`

**Scope:** five Builder Base defense items; one direct level-1 export per item. This does not certify all remaining levels, skins, seasonal forms, all Builder Base artwork, or the complete artwork archive.
