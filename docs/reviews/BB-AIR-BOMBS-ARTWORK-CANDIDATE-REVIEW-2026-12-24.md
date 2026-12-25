# BB Air Bombs artwork candidate review — 2026-12-24

## Conclusion

Reviewed one exact Builder Base defense export candidate:

- Item: **BB Air Bombs**
- GlobalID / dataId: `1000054`
- Base: `BUILDER`, supported by the exact `VillageType=1` source value and the APK deeplink enum.
- Source row: `logic/buildings.csv`, row index `726`.
- Entity index coverage: 10 source levels (1–10); this review verifies the direct source-to-SCINDEX chain and inspects the preview for level 1 only.
- Direct level-1 export: `airDefence_factory_lvl1` in `sc/buildings2.sc`.
- SCINDEX movie-clip row: `3855`.

The level-1 identity/export chain is exact and appears exactly once in the existing source-linked preview report. The sprite preview shows a compact structure carrying two blue balloon-like objects, visually consistent with the BB Air Bombs concept. This remains a **candidate**, not a runtime-approved artwork mapping.

## 1. Identity and Base

Canonical artwork-registry item:

| Field | Value |
|---|---|
| Name | `BB Air Bombs` |
| GlobalID / dataId | `1000054` |
| Category | `buildings` |
| TID | `TID_BUILDING_AIR_DEFENSE2` |
| InfoTID | `TID_AIR_DEFENSE2_INFO` |
| Source table | `logic/buildings` |
| Source row index | `726` |
| VillageType | `1` |
| Canonical Base | `BUILDER` |
| Registry reviewStatus | `NOT_REVIEWED` |
| Registry coverageStatus | `UNKNOWN` |

Base evidence is explicit:

- The exact source row for GlobalID `1000054` has `VillageType=1`.
- The APK-decoded `sig-csv-decoded/csv/deeplinks.csv` defines the numeric `village` selector as `0==Home, 1==BuilderBase` for both `OpenShop` and `OpenLayoutEditor`.
- The canonical item record stores `base=BUILDER` with this APK-derived evidence.

The app entity index contains 10 source level rows for BB Air Bombs. The literal `ExportName` sequence is:

| BuildingLevel | Source ExportName |
|---:|---|
| 1 | `airDefence_factory_lvl1` |
| 2 | `airDefence_factory_lvl2` |
| 3 | `airDefence_factory_lvl3` |
| 4 | `airDefence_factory_lvl4` |
| 5 | `airDefence_factory_lvl5` |
| 6 | `airDefence_factory_lvl6` |
| 7 | `airDefence_factory_lvl7` |
| 8 | `airDefence_factory_lvl8` |
| 9 | `airDefence_factory_lvl9` |
| 10 | `airDefence_factory_lvl10` |

This table records the literal APK-derived level source rows. It does not certify that all ten exports have been resolved to independent stored binaries or visually reviewed. The exact direct GlobalID-to-SCINDEX export evidence established here is for level 1 only.

## 2. Exact source-to-export chain

| Step | Exact evidence |
|---|---|
| Logic source | `logic/buildings.csv`, row index `726` |
| GlobalID / item | `1000054` / `BB Air Bombs` |
| Level | `BuildingLevel=1` |
| SWF field | `sc/buildings2.sc` |
| ExportName field | `airDefence_factory_lvl1` |
| ExportNameBase field | `airDefence_factory_lvl1` |
| ExportNameBuildAnim | `tower_turret_upg` |
| SCINDEX table | `assetdata.scindex/movie-clip` |
| SCINDEX row index | `3855` |
| SCINDEX key | `94908239bac64b349b88c41117c025ac` |
| SCINDEX payload size | `68` bytes |
| SCINDEX payload SHA-256 | `847fca18ac369cb41528f68dc7c2607e6cc8e9d68997e8ac6de341db24a2670c` |
| Asset key | `uuid:4b18244b-43b7-38f5-0316-595037545d00` |
| Stored binary | `attachment-assets/files/sc/buildings2.sc` |

Selected exact export candidate:

- Candidate ID: `candidate:sha256:893874b159bd39da9be2891e80b786c6205426804afda1e2e9e6a771914963cc`.
- Candidate type: `EXACT_SC_EXPORT_ARTWORK_BINARY_CANDIDATE`.
- Identity context: `direct_global_id`.
- Source level field: `BuildingLevel=1`.
- Relation: exact `(sc/buildings2.sc, airDefence_factory_lvl1)` SCINDEX movie-clip link.

The existing source-linked preview report contains exactly one `requestedExportEvidence` row with `exportName=airDefence_factory_lvl1`. It identifies GlobalID `1000054`, source row `726`, direct source field `ExportName`, SCINDEX row `3855`, and the same asset key. No fuzzy, basename, neighboring-ID, or continuation-row inference was used for this level-1 link.

### Important distinction: task icon references are not building level mappings

The same preview report also contains no-direct-GlobalID source rows using `IconExportName`:

- `airDefence_factory_lvl2` is referenced by `logic/tasks`, row `507`, entity `DestroyAirDefense2Small_`.
- `airDefence_factory_lvl3` is referenced by `logic/tasks`, row `508`, entity `DestroyAirDefense2_`.
- `airDefence_factory_lvl4` is referenced by several `logic/tasks` and `logic/pass_tasks` rows (including `DestroyAirDefense2`, `DestroyAirDefense2Epic`, and variants).

Those references identify task/pass-task icon fields, not independent BB Air Bombs building identities. They must not be treated as proof that the corresponding building-level artwork exports have been independently verified. The current source-linked preview artifact does not establish direct level artwork links for BB Air Bombs levels 2–10.

## 3. Source binary and preview evidence

Source SC container:

- Storage path: `attachment-assets/files/sc/buildings2.sc`.
- Original APK attachment member: `assets/base-attachments/7896eace5831557c161e3297f085a088.scattachment`.
- Extracted SC binary size: `256,960` bytes.
- Attachment size: `257,008` bytes.
- SC binary SHA-256: `0420cc3fe04f99a0fcafcdf68b5fc730bfaf4b81344c0e5bcb5866bdf0d72ef6`.
- SC version: `6`.
- Parse status: `OK`.
- External SCTX dependencies: 4/4 exact binaries verified in the existing source-linked preview run.
- Container asset verification status: `NEEDS_REVIEW`.

Existing validation:

- Workflow: [51405068448](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51405068448) — SUCCESS.
- Artifact: [17694145997](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51405068448/artifacts/17694145997).
- Whole-container source-linked preview: 83/83 requested exports rendered, 149 sampled frames, 5 contact sheets, 0 missing requested exports, 0 dependency-blocked containers, and 0 parse/render failures.
- The run was preview-only: `previewOnly=true`, `sourceModified=false`, `runtimeApprovalChanged=false`, and `artworkMappingsCreated=0`.
- Renderer: SC-Studio 0.6.2 approximate offline renderer; not Titan Engine.

Inspected level-1 preview:

- Artifact path: `sc-buildings2-source-linked-preview/sc6-0001-buildings2/airDefence_factory_lvl1__id2999__f0000.png`.
- SC preview resource identifier in the filename: `2999` (not a GlobalID).
- Pixel size: 78 × 98 (RGBA).
- PNG size: 10,202 bytes.
- SHA-256: `008560dd297edf76730619554d0613524d3939ae4c442416af3d1ff846318863`.
- Conversation-retained nearest-neighbor inspection copy: 624 × 784; SHA-256 `3427cbecccd8acfb181c61623429def612095eb29b5979e765142668c7e9656c`.

Visual inspection: the sprite shows a compact defensive base with a pair of large blue balloon-like objects mounted above it. This is semantically consistent with the BB Air Bombs identity and the exact level-1 source/export evidence. The preview is generated by SC-Studio 0.6.2 and is not the native SC binary, a Titan Engine render, or an Android runtime screenshot. Treat it as visual review evidence only, not a production asset.

## 4. Registry decision

**Keep as candidate; do not promote to VERIFIED.**

Current canonical registry facts:

- Item Base is `BUILDER`.
- Item reviewStatus remains `NOT_REVIEWED`.
- Item coverageStatus remains `UNKNOWN`.
- The `sc/buildings2.sc` binary asset record has `assetRole=UNKNOWN`, `declaredBase=UNKNOWN`, `verifiedBase=UNKNOWN`, and `assetVerificationStatus=NEEDS_REVIEW`.
- The exact SC export candidate has `mappingVerified=false` and `requiresVisualReview=true`.
- No runtime mapping is created by this review.

Reason: the stored binary is the whole `buildings2.sc` container, not an independently stored `airDefence_factory_lvl1` export file. Although item identity, Base, level-1 source export, SCINDEX relation, container integrity, dependency checks, and preview align, the per-export asset representation and approved role are not established. SC-Studio's renderer is approximate. The remaining nine source level rows are not certified by this review.

Do not:

- register the preview PNG as an APK source binary;
- assign an approved artwork role solely from this preview;
- treat no-direct-GlobalID task-icon references as BB Air Bombs level artwork mappings;
- expose this candidate through the runtime resolver;
- mark the asset or mapping `VERIFIED`; or
- claim levels 2–10 have completed artwork review.

## 5. Files and reports used

- `data/generated/19.32.2/sig-csv-decoded/logic/buildings.csv`
- `data/generated/19.32.2/sig-csv-decoded/csv/deeplinks.csv`
- `data/generated/19.32.2/app-entity-index/defenses/part-0002.json`
- `data/generated/19.32.2/artwork-registry/registry.json`
- `data/generated/19.32.2/artwork-registry/mapping-candidates.json`
- `data/generated/19.32.2/attachment-assets/manifest.json`
- `data/generated/19.32.2/scindex-catalog/data__assetdata.multitable/tables/movie-clip/part-0004.json`
- `docs/reviews/SC-BUILDINGS2-SOURCE-LINKED-REVIEW.md`
- Workflow artifact `17694145997`

**Scope:** one level-1 Builder Base defense export candidate reviewed. This does not certify the other nine levels, other Builder Base items, Home Village items, or the complete artwork archive.
