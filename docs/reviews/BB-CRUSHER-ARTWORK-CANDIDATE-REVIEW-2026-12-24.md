# BB Crusher artwork candidate review — 2026-12-24

## Conclusion

Reviewed one exact Builder Base defense export candidate:

- Item: **BB Crusher**
- GlobalID / dataId: `1000055`
- Base: `BUILDER`, supported by the exact `VillageType=1` source value and the APK deeplink enum.
- Source row: `logic/buildings.csv`, row index `696`.
- Entity index coverage: 10 source levels (1–10); this review verifies the exact source-to-export relation and inspects the preview for level 1 only.
- Direct level-1 export: `Crusher_lvl1` in `sc/buildings2.sc`.
- SCINDEX movie-clip row: `3695`.

The level-1 identity/export chain is exact and unique in the existing source-linked preview report. The inspected sprite shows a heavy top block supported by a narrow structure, consistent with the BB Crusher concept. This remains a **candidate**, not a runtime-approved artwork mapping.

## 1. Identity and Base

Canonical artwork-registry item:

| Field | Value |
|---|---|
| Name | `BB Crusher` |
| GlobalID / dataId | `1000055` |
| Category | `buildings` |
| TID | `TID_BUILDING_CRUSHER` |
| InfoTID | `TID_BUILDING_CRUSHER_INFO` |
| Source table | `logic/buildings` |
| Source row index | `696` |
| VillageType | `1` |
| Canonical Base | `BUILDER` |
| Registry reviewStatus | `NOT_REVIEWED` |
| Registry coverageStatus | `UNKNOWN` |

Base evidence is explicit:

- The exact source row for GlobalID `1000055` has `VillageType=1`.
- The APK-decoded `sig-csv-decoded/csv/deeplinks.csv` defines the numeric `village` selector as `0==Home, 1==BuilderBase` for both `OpenShop` and `OpenLayoutEditor`.
- The canonical item record stores `base=BUILDER` with this APK-derived evidence.

The app entity index contains 10 source level rows for BB Crusher. The literal `ExportName` sequence is:

| BuildingLevel | Source ExportName |
|---:|---|
| 1 | `Crusher_lvl1` |
| 2 | `Crusher_lvl2` |
| 3 | `Crusher_lvl3` |
| 4 | `Crusher_lvl4` |
| 5 | `Crusher_lvl5` |
| 6 | `Crusher_lvl6` |
| 7 | `Crusher_lvl7` |
| 8 | `Crusher_lvl8` |
| 9 | `Crusher_lvl9` |
| 10 | `Crusher_lvl10` |

The table records the literal APK-derived source names; it does not certify that all ten exports have been independently resolved to an individual stored binary or visually reviewed. This document verifies the direct GlobalID-to-SCINDEX chain for level 1 only.

## 2. Exact source-to-export chain

| Step | Exact evidence |
|---|---|
| Logic source | `logic/buildings.csv`, row index `696` |
| GlobalID / item | `1000055` / `BB Crusher` |
| Level | `BuildingLevel=1` |
| SWF field | `sc/buildings2.sc` |
| ExportName field | `Crusher_lvl1` |
| ExportNameBase field | `basic_cannon_lvl1_base` |
| ExportNameBuildAnim | `tower_turret_upg` |
| SCINDEX table | `assetdata.scindex/movie-clip` |
| SCINDEX row index | `3695` |
| SCINDEX key | `9cba749f31d44731a791d43101d2e037` |
| SCINDEX payload size | `56` bytes |
| SCINDEX payload SHA-256 | `80ee2429ecd9aa8b44d97246288eccdc1f958bb309dcf5ba781d0c42b70a9c68` |
| Asset key | `uuid:4b18244b-43b7-38f5-0316-595037545d00` |
| Stored binary | `attachment-assets/files/sc/buildings2.sc` |

Selected exact export candidate:

- Candidate ID: `candidate:sha256:0048ea23a4090dc4c5df17ae927a6822ff5c9bb1190e03d28863c67d341c433d`.
- Candidate type: `EXACT_SC_EXPORT_ARTWORK_BINARY_CANDIDATE`.
- Identity context: `direct_global_id`.
- Source level field: `BuildingLevel=1`.
- Relation: exact `(sc/buildings2.sc, Crusher_lvl1)` SCINDEX movie-clip link.

The existing source-linked preview report contains exactly one requested-export evidence row with `exportName=Crusher_lvl1`. It identifies GlobalID `1000055`, source row `696`, the direct `ExportName` source field, SCINDEX row `3695`, and the same asset key. No fuzzy, basename, neighboring-ID, or continuation-row inference was used for this level-1 link.

### Shared base export caveat

The source row declares `ExportNameBase=basic_cannon_lvl1_base`; the entity index retains that same literal base export name on the Crusher level rows. This is a separate source field from the Crusher-specific `ExportName`. Do not rename it, infer an asset identity from the word "cannon", or treat the shared base export as an independently verified Crusher artwork mapping. The inspected preview is rendered from the direct `Crusher_lvl1` movie-clip export.

## 3. Source binary and preview evidence

Source SC container:

- Storage path: `attachment-assets/files/sc/buildings2.sc`.
- Original APK attachment member: `assets/base-attachments/7896eace5831557c161e3297f085a088.scattachment`.
- Extracted SC binary size: `256,960` bytes.
- Attachment size: `257,008` bytes.
- SC binary SHA-256: `0420cc3fe04f99a0fcafcdf68b5fc730bfaf4b81344c0e5bcb5866bdf0d72ef6`.
- SC version: `6`.
- Parse status: `OK`.
- External SCTX dependencies: 4/4 exact binaries verified.
- Container asset verification status: `NEEDS_REVIEW`.

Existing validation:

- Workflow: [51405068448](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51405068448) — SUCCESS.
- Artifact: [17694145997](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51405068448/artifacts/17694145997).
- Whole-container source-linked preview: 83/83 requested exports rendered, 149 sampled frames, 5 contact sheets, 0 missing requested exports, 0 dependency-blocked containers, and 0 parse/render failures.
- The container report records 3029 SC resources and 545 export names.
- The run was preview-only: `sourceModified=false`, `runtimeApprovalChanged=false`, and `artworkMappingsCreated=0`.

Inspected level-1 preview:

- Artifact path: `sc-buildings2-source-linked-preview/sc6-0001-buildings2/Crusher_lvl1__id2978__f0000.png`.
- SC preview resource identifier in the file name: `2978` (not a GlobalID).
- Pixel size: 107 × 104 (RGBA).
- PNG size: 11,809 bytes.
- SHA-256: `71cc6cc21053731ed205f74f40bc03f9d4e111b21ca7f8d32595fa5ffde3c316`.
- Conversation-retained nearest-neighbor inspection copy: 856 × 832; SHA-256 `9809aab694a796a245b54ba4f1166c89cf860d4849c3c4477e20b1c2e32eed11`.

Visual inspection: the sprite shows a substantial block-like head supported above a central pillar/base, visually consistent with the BB Crusher identity. The image is generated by SC-Studio 0.6.2's approximate offline renderer. It is not the native SC binary, a Titan Engine render, or an Android runtime screenshot. Treat it as visual review evidence only, not as a production asset.

## 4. Registry decision

**Keep as candidate; do not promote to VERIFIED.**

Current canonical registry facts:

- Item Base is `BUILDER`.
- Item reviewStatus remains `NOT_REVIEWED`.
- Item coverageStatus remains `UNKNOWN`.
- The `sc/buildings2.sc` binary asset record has `assetRole=UNKNOWN`, `declaredBase=UNKNOWN`, `verifiedBase=UNKNOWN`, and `assetVerificationStatus=NEEDS_REVIEW`.
- The exact SC export candidate has `mappingVerified=false` and `requiresVisualReview=true`.
- No runtime mapping is created by this review.

Reason: the stored binary is the whole `buildings2.sc` container, not an independently stored `Crusher_lvl1` export file. Although item identity, Base, level-1 source export, SCINDEX relation, container integrity, dependency checks, and preview align, the per-export asset representation and approved role are not established. SC-Studio's renderer is approximate. The remaining nine source level rows are not certified by this review.

Do not:

- register the preview PNG as an APK source binary;
- assign an approved artwork role solely from this preview;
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
