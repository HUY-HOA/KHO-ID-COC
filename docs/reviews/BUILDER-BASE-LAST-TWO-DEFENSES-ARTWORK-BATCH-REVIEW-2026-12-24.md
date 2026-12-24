# Builder Base final two defense artwork batch review — 2026-12-24

## Executive result

This batch closes the source-review pass for the two remaining Builder Base defense entities in the current defenses entity-index inventory:

| Item | GlobalID | `VillageType` | Logic source row | Container | Level-1 `ExportName` | SCINDEX movie-clip row | Source level rows |
|---|---:|---:|---:|---|---|---:|---:|
| BB Cannon | `1000044` | `1` | 656 | `sc/buildings.sc` | `basic_turret_lvl1` | 818 | 10 |
| BB Hidden Tesla | `1000043` | `1` | 706 | `sc/buildings.sc` | `teslatower_lvl1_setup` | 3125 | 10 |

Both entities have exact direct-GlobalID source rows and exact SCINDEX movie-clip links. **Both exports are shared with another source identity**, so a path/export-only lookup must not pretend that either binary is exclusive to the Builder Base entity. The preview images are evidence from the shared container, not separate Builder Base-only files. Both records remain candidates; no canonical artwork mapping or runtime approval is created.

Together with the earlier Builder Base defense reviews, the APK-derived defenses index contains 13 entities with `VillageType=1`; this batch addresses the last two not yet covered by a dedicated item review.

## 1. Base identity evidence

For both rows, the direct `logic/buildings.csv` record contains `VillageType=1`. The APK-decoded `sig-csv-decoded/csv/deeplinks.csv` specifies `0==Home, 1==BuilderBase` for the numeric `village` selector in both `OpenShop` and `OpenLayoutEditor`. The canonical artwork registry already records `base=BUILDER` using this APK-derived enum evidence.

| GlobalID | Item | TID | InfoTID | Source row | Registry reviewStatus | coverageStatus |
|---|---|---|---|---:|---|---|
| `1000044` | BB Cannon | `TID_BUILDING_CANNON2` | `TID_CANNON2_INFO` | 656 | `NOT_REVIEWED` | `UNKNOWN` |
| `1000043` | BB Hidden Tesla | `TID_BUILDING_TESLA_TOWER2` | `TID_TESLA_TOWER2_INFO` | 706 | `NOT_REVIEWED` | `UNKNOWN` |

## 2. BB Cannon — shared cannon export

### Exact source-to-export chain

- Item: **BB Cannon**; GlobalID / dataId: `1000044`.
- Source: `logic/buildings.csv`, row `656`; TID `TID_BUILDING_CANNON2`; InfoTID `TID_CANNON2_INFO`.
- Base: `BUILDER`; direct row `VillageType=1`.
- Level: `BuildingLevel=1`.
- Direct SWF field: `sc/buildings.sc`.
- Direct ExportName: `basic_turret_lvl1`.
- ExportNameBase: `basic_cannon_lvl1_base`.
- ExportNameBuildAnim: `goldmine_upg`.
- SCINDEX table: `assetdata.scindex/movie-clip`.
- SCINDEX row: `818`.
- SCINDEX key: `0349e101ba5f48389a4f1ad5624d6d22`.
- SCINDEX payload: 64 bytes; SHA-256 `00831ef0ba38c22711e714f8f1b5267f9b9f7d37a3d6b7c82c7c543e295febf9`.
- Asset key: `uuid:4b18244b-4080-fcdd-00cb-8a4990dfdfd8`.
- Candidate IDs:
  - Direct SC container: `candidate:sha256:b07b3502d6407c44d822a29ce76143527b6a9e3013e3cf8b885218efaff6d47c`.
  - Exact SC export: `candidate:sha256:5bd50b7de9e5527f94a5043562fb1462e422940fd39dda753741e74e683199e8`.

### Shared-export collision and identity context

The source-linked `sc/buildings.sc` preview report contains **nine** evidence rows for `basic_turret_lvl1`:

- Eight direct GlobalID rows: `1000008` (Cannon), `1000060` (Tutorial Cannon), `1000087` (Unused2), `1000088` (Unused3), `1000094` (Unused4), `1000095` (Unused5), `1000096` (Unused6), and `1000044` (BB Cannon).
- One no-direct-GlobalID task icon row: `logic/starter_pass_tasks` row `10`, field `IconSWF/IconExportName`, entity `TH2_Home_BuildCannon`.

All these records point to the same SCINDEX row/key `818 / 0349e101ba5f48389a4f1ad5624d6d22`. Therefore the exact BB Cannon source link is valid, but the sprite itself is a shared generic cannon export. The artwork binary cannot be described as unique to GlobalID `1000044`, nor should each entity receive a fabricated copy of the same binary.

### Source level names

The entity index contains 10 levels with the literal primary export sequence:

`basic_turret_lvl1` through `basic_turret_lvl10`.

These are source-level names only. They reuse the same generic cannon movie-clip naming family across several source identities, so per-GlobalID provenance must remain attached to each row.

### Preview evidence

- Preview entry: `basic_turret_lvl1__id4380__f0000.png`.
- Preview frame: 36 × 29 px (RGBA); 1,708 bytes.
- SHA-256: `1cd88fcc715e4ddbe5bf9f5116042e36415482d8f73f2446b933cc5ef977bf60`.
- This is one shared renderer resource preview, not a BB Cannon-exclusive PNG.
- Visual appearance: a small cannon/turret with a large barrel on a compact support, consistent with the shared `basic_turret_lvl1` export identity.

## 3. BB Hidden Tesla — shared setup export

### Exact source-to-export chain

- Item: **BB Hidden Tesla**; GlobalID / dataId: `1000043`.
- Source: `logic/buildings.csv`, row `706`; TID `TID_BUILDING_TESLA_TOWER2`; InfoTID `TID_TESLA_TOWER2_INFO`.
- Base: `BUILDER`; direct row `VillageType=1`.
- Level: `BuildingLevel=1`.
- Direct SWF field: `sc/buildings.sc`.
- Direct ExportName: `teslatower_lvl1_setup`.
- ExportNameConstruction: `teslatower_const`.
- ExportNameBuildAnim: `teslatower_upg`.
- Separate source field `ExportNameTriggered`: `teslatower_lvl1`.
- SCINDEX table: `assetdata.scindex/movie-clip`.
- SCINDEX row: `3125`.
- SCINDEX key: `e8a5cbb4b7a74053bf88a9318be8a3c2`.
- SCINDEX payload: 64 bytes; SHA-256 `1919c2d22dbd98316fdc5d1b7b2ce878657569d02f5f4bc95cda63c5eef62022`.
- Asset key: `uuid:4b18244b-4080-fcdd-00cb-8a4990dfdfd8`.
- Candidate IDs:
  - Direct SC container: `candidate:sha256:03371c43106f006f2928cee1f29ca3747f74820fec41da53809bb55a85df577e`.
  - Exact SC export: `candidate:sha256:3c7663b636fbd80879dbc3a5e8ebf1c5f3b3bd6b2929b331749610925c25b3c9`.

### Shared-export collision and setup/trigger distinction

The exact `teslatower_lvl1_setup` movie-clip row is referenced by two direct GlobalID source identities in the same source-linked preview report:

- `1000019` — `Hidden Tesla`, TID `TID_BUILDING_TESLA_TOWER`, source row `389`.
- `1000043` — `BB Hidden Tesla`, TID `TID_BUILDING_TESLA_TOWER2`, source row `706`.

Both point to SCINDEX row/key `3125 / e8a5cbb4b7a74053bf88a9318be8a3c2`. The direct BB GlobalID link is valid, but the export is shared with a second source identity. Do not claim this container resource is exclusive to Builder Base.

The APK source row also declares `ExportNameTriggered=teslatower_lvl1`. This is a distinct source field from `ExportName=teslatower_lvl1_setup`. The current direct SC_EXPORT candidate and inspected preview cover the setup export only. The triggered export is not certified by this review as a second binary or a separate runtime state. Preserve both field names and values without collapsing them.

### Source level names

The entity index contains 10 source levels. Primary `ExportName` values are:

`teslatower_lvl1_setup`, `teslatower_lvl2_setup`, `teslatower_lvl3_setup`, `teslatower_lvl4_setup`, `teslatower_lvl5_setup`, `teslatower_lvl6_setup`, `teslatower_lvl7_setup`, `teslatower_lvl8_setup`, `teslatower_lvl9_setup`, `teslatower_lvl10_setup`.

The corresponding `ExportNameTriggered` fields are `teslatower_lvl1` through `teslatower_lvl10`. Those are kept as separate source attributes; this report does not certify their independent movie-clip links or runtime selection behavior.

### Preview evidence

- Preview entry: `teslatower_lvl1_setup__id7316__f0000.png`.
- Preview frame: 52 × 64 px (RGBA); 3,774 bytes.
- SHA-256: `d6d9f7b41a13cae09dc10768676cc2938fd0ebe54ad5f7c57058f8abc015fe23`.
- Visual appearance: a narrow, vertical defensive tower structure, consistent with the hidden-tesla setup export.
- The image is an approximate offline renderer frame from SC-Studio 0.6.2, not a Titan Engine render or Android runtime screenshot.

## 4. Shared SC container and renderer validation

Both selected items use:

- Stored binary: `attachment-assets/files/sc/buildings.sc`.
- Original APK attachment member: `assets/base-attachments/1792e731def8e89f62852ea81f635246.scattachment`.
- SC binary size: 2,400,268 bytes.
- SC SHA-256: `a811e5c247bcbed4e48c56d9e2eb2fc9432be4a846e50192b071dff34172592a`.
- SC v6 parse: PASS in existing source-linked preview workflow.
- External SCTX dependencies: 79/79 exact binaries verified in the prior container review.
- Existing workflow [51406396282](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51406396282): SUCCESS.
- Artifact [17767074194](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51406396282/artifacts/17767074194): 487/487 requested exports rendered, 731 sampled frames, 25 contact sheets, 0 missing requested exports, 0 dependency-blocked containers, 0 parse/render failures.

The renderer report was preview-only and did not modify source SC bytes, artwork mappings, or runtime approvals.

## 5. Registry and runtime decision

**Keep both items as candidates; do not promote to VERIFIED.**

For both items:

- Canonical Base remains `BUILDER` with exact APK evidence.
- Item `reviewStatus` remains `NOT_REVIEWED`.
- Item `coverageStatus` remains `UNKNOWN`.
- Stored SC binary asset remains `assetRole=UNKNOWN`, `declaredBase=UNKNOWN`, `verifiedBase=UNKNOWN`, and `assetVerificationStatus=NEEDS_REVIEW`.
- Mapping candidate remains `mappingVerified=false` and `requiresVisualReview=true`.
- No runtime mapping is created.

The source-to-export relation is exact, but (a) BB Cannon's generic cannon sprite is shared by eight direct GlobalID source entities, (b) BB Hidden Tesla's setup export is shared with GlobalID `1000019`, and (c) the stored binary is the full `sc/buildings.sc` container rather than independent per-export binaries. The approximate preview cannot establish production artwork approval or exclusive identity.

Do not:

- register preview PNGs as APK source binaries;
- create duplicate binaries to make a shared export appear unique;
- assign an asset Base or role from the preview alone;
- use a renderer resource ID as a GlobalID;
- collapse `ExportName` and `ExportNameTriggered` for Hidden Tesla; or
- mark either item, asset or mapping `VERIFIED`.

## 6. Files and reports used

- `data/generated/19.32.2/artwork-registry/registry.json`
- `data/generated/19.32.2/artwork-registry/mapping-candidates.json`
- `data/generated/19.32.2/sig-csv-decoded/logic/buildings.csv`
- `data/generated/19.32.2/sig-csv-decoded/csv/deeplinks.csv`
- `data/generated/19.32.2/app-entity-index/defenses/part-0001.json`
- `data/generated/19.32.2/scindex-catalog/data__assetdata.multitable/tables/movie-clip/part-0001.json`
- `data/generated/19.32.2/scindex-catalog/data__assetdata.multitable/tables/movie-clip/part-0004.json`
- `data/generated/19.32.2/attachment-assets/manifest.json`
- `docs/reviews/CANNON-ARTWORK-CANDIDATE-REVIEW-2026-12-24.md`
- `docs/reviews/SC-BUILDINGS-SOURCE-LINKED-REVIEW.md`
- Workflow artifact `17767074194`

**Scope:** BB Cannon and BB Hidden Tesla; one direct primary level-1 source export per entity reviewed. This does not certify all level exports, triggered forms, base variants, seasonal forms, or runtime appearance.
