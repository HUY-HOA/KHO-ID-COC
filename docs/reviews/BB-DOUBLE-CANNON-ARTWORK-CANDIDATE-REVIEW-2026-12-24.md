# BB Double Cannon artwork candidate review — 2026-12-24

## Conclusion

Reviewed one exact Builder Base defense export candidate:

- Item: **BB Double Cannon**
- GlobalID / dataId: `1000041`
- Base: `BUILDER`, supported by the exact `VillageType=1` source value and APK deeplink enum.
- Source row: `logic/buildings.csv`, row index `676`.
- Entity index coverage: 10 levels; this review certifies source-to-export evidence only for level 1.
- Direct level-1 export: `doubleCannon_lvl1` in `sc/buildings2.sc`.
- SCINDEX movie-clip row: `3880`.

The level-1 source chain is exact and unique in the existing source-linked preview report. The sprite preview is visually consistent with a double-barrel defensive turret. This remains a **candidate**, not a runtime-approved artwork mapping.

## 1. Identity and Base

Canonical artwork-registry item:

| Field | Value |
|---|---|
| Name | `BB Double Cannon` |
| GlobalID / dataId | `1000041` |
| Category | `buildings` |
| TID | `TID_BUILDING_DOUBLE_CANNON` |
| InfoTID | `TID_DOUBLE_CANNON_INFO` |
| Source table | `logic/buildings` |
| Source row index | `676` |
| VillageType | `1` |
| Canonical Base | `BUILDER` |
| Registry reviewStatus | `NOT_REVIEWED` |
| Registry coverageStatus | `UNKNOWN` |

Base evidence is explicit:

- The exact source row for GlobalID `1000041` has `VillageType=1`.
- The APK-decoded `sig-csv-decoded/csv/deeplinks.csv` defines the numeric `village` selector as `0==Home, 1==BuilderBase` for both `OpenShop` and `OpenLayoutEditor`.
- The canonical item record already stores `base=BUILDER` with this APK-derived evidence.

The app entity index `app-entity-index/defenses/part-0001.json` lists 10 source level rows for this item (levels 1–10). This document reviews level 1 only; it does not certify all ten levels' artwork.

## 2. Exact source-to-export chain

| Step | Exact evidence |
|---|---|
| Logic source | `logic/buildings.csv`, row index `676` |
| GlobalID / item | `1000041` / `BB Double Cannon` |
| Level | `BuildingLevel=1` |
| SWF field | `sc/buildings2.sc` |
| ExportName field | `doubleCannon_lvl1` |
| ExportNameBase field | `basic_cannon2_lvl1_base` |
| ExportNameBuildAnim | `goldmine_upg` |
| SCINDEX table | `assetdata.scindex/movie-clip` |
| SCINDEX row index | `3880` |
| SCINDEX key | `eb890bb4c2de439cb7f71ae4c319f65a` |
| Asset key | `uuid:4b18244b-43b7-38f5-0316-595037545d00` |
| Stored binary | `attachment-assets/files/sc/buildings2.sc` |

The mapping-candidates report contains two direct links for the same item:
- Exact direct SC container path candidate: `candidate:sha256:9172e051984151ea8970526511e964fbe16949c6460fe79a6c8e9b5e89be89bf`.
- Exact SC export candidate: `candidate:sha256:5a4b705d914ea517560be000f46a67fd95a1901a037ec2d28f2aec1915fce6e1`.

The selected export candidate is:
- Candidate type: `EXACT_SC_EXPORT_ARTWORK_BINARY_CANDIDATE`.
- Identity context: `direct_global_id`.
- Source level field: `BuildingLevel=1`.
- Relation: exact `(sc/buildings2.sc, doubleCannon_lvl1)` movie-clip link.

In the existing source-linked preview report, the requested export evidence contains exactly one row with `exportName=doubleCannon_lvl1`; that row is the direct GlobalID `1000041` source row. No fuzzy or basename matching was used.

### Important level-name caveat

Preserve the literal `ExportName` values from the APK instead of generating them from the level number. In the entity index, the first entries are:

| BuildingLevel | ExportName |
|---:|---|
| 1 | `doubleCannon_lvl1` |
| 2 | `doubleCannon_lvl2` |
| 3 | `doubleCannon_lvl3` |
| 4 | `doubleCannon_lvl4` |
| 5 | `doubleCannon_lvl6` |
| 6 | `doubleCannon_lvl8` |
| 7 | `doubleCannon_lvl9` |
| 8 | `doubleCannon_lvl10` |
| 9 | `doubleCannon_lvl11` |
| 10 | `doubleCannon_lvl12` |

The numeric suffix is therefore not a safe substitute for the source `BuildingLevel`. Keep both fields as separate source data.

Also, the preview report contains seven no-GlobalID task/pass-task source rows referencing `doubleCannon_lvl2` as a task icon. Those references are not independent building identities and were not used to establish the level-1 link. Their presence is a reason to preserve source table, source row, and field provenance for every export reference.

## 3. Source binary and preview evidence

Source SC container:

- Storage path: `attachment-assets/files/sc/buildings2.sc`.
- Original APK attachment member: `assets/base-attachments/7896eace5831557c161e3297f085a088.scattachment`.
- Size: `256,960` bytes.
- SHA-256: `0420cc3fe04f99a0fcafcdf68b5fc730bfaf4b81344c0e5bcb5866bdf0d72ef6`.
- SC version: `6`.
- Parse status: `OK`.
- External SCTX dependencies: 4/4 exact binaries verified.
- Container asset verification status: `NEEDS_REVIEW`.

Existing validation:
- Workflow: [51405068448](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51405068448) — SUCCESS.
- Artifact: [17694145997](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51405068448/artifacts/17694145997).
- Whole-container source-linked preview: 83/83 requested exports rendered, 149 sampled frames, 5 contact sheets, 0 missing requested exports, 0 dependency-blocked containers, and 0 parse/render failures.
- This run was an offline preview; it created no artwork mapping and changed no runtime approval.

The inspected level-1 PNG is `doubleCannon_lvl1__id2966__f0000.png` from artifact `17694145997`.

Conversation-retained preview:
- Pixel size: 60 × 43 (RGBA).
- PNG size: 4,217 bytes.
- SHA-256: `5852de5196abd13b4c72f56a070768fa4bcc7fd34ad26ba1512dce2973e37f63`.
- Nearest-neighbor inspection copy: 480 × 344; SHA-256 `df939743fbadb1f335a7340c337ca345e5b9c79b238d084fb79b84ddd240313c`.

Visual inspection: the low-resolution sprite shows a compact defensive turret with two prominent barrel-like forms, consistent with the direct item/export identity **BB Double Cannon**. The image is generated by SC-Studio 0.6.2's approximate offline renderer. It is not the native SC binary, a Titan Engine render, or an Android runtime screenshot. Treat it as visual review evidence only, not as a production asset.

## 4. Registry decision

**Keep as candidate; do not promote to VERIFIED.**

Current canonical registry facts:
- Item Base is `BUILDER`.
- Item reviewStatus remains `NOT_REVIEWED`.
- Item coverageStatus remains `UNKNOWN`.
- The `sc/buildings2.sc` binary asset record has `assetRole=UNKNOWN`, `declaredBase=UNKNOWN`, `verifiedBase=UNKNOWN`, and `assetVerificationStatus=NEEDS_REVIEW`.
- The mapping-candidates report marks `mappingVerified=false` and `requiresVisualReview=true`.
- No runtime mapping is created by this review.

Reason: the stored binary asset is the whole `buildings2.sc` container, not an independently stored `doubleCannon_lvl1` export file. Although item identity, Base, level-1 source export, SCINDEX relation, container integrity and preview align, the per-export asset representation and approved role are not established. SC-Studio's renderer is approximate.

Do not:
- register the preview PNG as an APK source binary;
- assign an approved artwork role solely from this preview;
- expose this candidate through the runtime resolver;
- mark the asset or mapping `VERIFIED`; or
- claim that levels 2–10 have completed visual review.

## 5. Files and reports used

- `data/generated/19.32.2/sig-csv-decoded/logic/buildings.csv`
- `data/generated/19.32.2/sig-csv-decoded/csv/deeplinks.csv`
- `data/generated/19.32.2/app-entity-index/defenses/part-0001.json`
- `data/generated/19.32.2/artwork-registry/registry.json`
- `data/generated/19.32.2/artwork-registry/mapping-candidates.json`
- `data/generated/19.32.2/assetdata-links/manifest.json`
- `docs/reviews/SC-BUILDINGS2-SOURCE-LINKED-REVIEW.md`
- Workflow artifact `17694145997`

**Scope:** one level-1 Builder Base defense export candidate reviewed. This does not certify the other nine levels, other Builder Base items, Home Village items, or the complete artwork archive.
