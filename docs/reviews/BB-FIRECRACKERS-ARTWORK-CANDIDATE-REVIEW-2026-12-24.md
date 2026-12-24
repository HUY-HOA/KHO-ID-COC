# BB Firecrackers artwork candidate review — 2026-12-24

## Conclusion

Reviewed one exact Builder Base defense export candidate:

- Item: **BB Firecrackers**
- GlobalID / dataId: `1000050`
- Base: `BUILDER`, supported by the exact `VillageType=1` source value and the APK deeplink enum.
- Source row: `logic/buildings.csv`, row index `686`.
- Entity index coverage: 10 source levels (1–10); this review verifies the exact source-to-export relation for level 1 only.
- Direct level-1 export: `airDefence_box_lvl1` in `sc/buildings2.sc`.
- SCINDEX movie-clip row: `3845`.

The level-1 identity/export chain is exact and unique in the existing source-linked preview report. The inspected sprite is visually consistent with a compact multi-rocket air-defense building. This remains a **candidate**, not a runtime-approved artwork mapping.

## 1. Identity and Base

Canonical artwork-registry item:

| Field | Value |
|---|---|
| Name | `BB Firecrackers` |
| GlobalID / dataId | `1000050` |
| Category | `buildings` |
| TID | `TID_BUILDING_AIR_DEFENSE_SMALL` |
| InfoTID | `TID_AIR_DEFENSE_SMALL_INFO` |
| Source table | `logic/buildings` |
| Source row index | `686` |
| VillageType | `1` |
| Canonical Base | `BUILDER` |
| Registry reviewStatus | `NOT_REVIEWED` |
| Registry coverageStatus | `UNKNOWN` |

Base evidence is explicit:

- The exact source row for GlobalID `1000050` has `VillageType=1`.
- The APK-decoded `sig-csv-decoded/csv/deeplinks.csv` defines the numeric `village` selector as `0==Home, 1==BuilderBase` for both `OpenShop` and `OpenLayoutEditor`.
- The canonical item record stores `base=BUILDER` with this APK-derived evidence.

The app entity index `app-entity-index/defenses/part-0001.json` contains 10 level rows for this item. The source ExportName sequence is:

| BuildingLevel | Source ExportName |
|---:|---|
| 1 | `airDefence_box_lvl1` |
| 2 | `airDefence_box_lvl2` |
| 3 | `airDefence_box_lvl3` |
| 4 | `airDefence_box_lvl4` |
| 5 | `airDefence_box_lvl5` |
| 6 | `airDefence_box_lvl6` |
| 7 | `airDefence_box_lvl7` |
| 8 | `airDefence_box_lvl8` |
| 9 | `airDefence_box_lvl9` |
| 10 | `airDefence_box_lvl10` |

This table records the literal source rows; it does not claim that all ten exports have been independently resolved to the stored SC binary or visually reviewed. The exact direct GlobalID-to-SCINDEX export evidence established in this review is for level 1.

## 2. Exact source-to-export chain

| Step | Exact evidence |
|---|---|
| Logic source | `logic/buildings.csv`, row index `686` |
| GlobalID / item | `1000050` / `BB Firecrackers` |
| Level | `BuildingLevel=1` |
| SWF field | `sc/buildings2.sc` |
| ExportName field | `airDefence_box_lvl1` |
| ExportNameBase field | `airdefence_box_base_lvl1` |
| ExportNameBuildAnim | `teslatower_upg` |
| SCINDEX table | `assetdata.scindex/movie-clip` |
| SCINDEX row index | `3845` |
| SCINDEX key | `ba6ec77f454d4676a73776bde0503d86` |
| SCINDEX payload size | `60` bytes |
| SCINDEX payload SHA-256 | `fbe6af36ee2e020ad77e16588ef63d24ffcfe17cb1f3c26b14339d9cc42f9f48` |
| Asset key | `uuid:4b18244b-43b7-38f5-0316-595037545d00` |
| Stored binary | `attachment-assets/files/sc/buildings2.sc` |

Selected exact export candidate:

- Candidate ID: `candidate:sha256:310783f76166ad404ee95c38a717cfc26c1a1f6c3f30fa6decae90d6eabe6063`.
- Candidate type: `EXACT_SC_EXPORT_ARTWORK_BINARY_CANDIDATE`.
- Identity context: `direct_global_id`.
- Source level field: `BuildingLevel=1`.
- Relation: exact `(sc/buildings2.sc, airDefence_box_lvl1)` SCINDEX movie-clip link.

The existing source-linked preview report contains exactly one requested-export evidence row with `exportName=airDefence_box_lvl1`; it identifies GlobalID `1000050`, source row `686`, and the direct source field `ExportName`. No fuzzy, basename, neighboring-ID, or continuation-row inference was used for this level-1 link.

### Important distinction: task icon references are not building level mappings

The same preview report also contains no-direct-GlobalID source rows for task/pass-task icon references:

- `DestroyAirDefenseMini` and related variants refer to `airDefence_box_lvl4`.
- Other task variants refer to `airDefence_box_lvl5` and `airDefence_box_lvl6`.

Those rows use `IconExportName`, have `identityContextStatus=no_direct_global_id`, and identify task/effect entities rather than BB Firecrackers building-level records. They must not be treated as independent proof that BB Firecrackers levels 4–6 have been mapped. This is why the report's rendered `lvl4`, `lvl5`, and `lvl6` PNGs are excluded from this building's level artwork approval.

The canonical mapping-candidates report also contains a direct container-path candidate and a separate exact SC-export candidate for this item. Neither candidate currently creates a verified mapping.

## 3. Source binary and preview evidence

Source SC container:

- Storage path: `attachment-assets/files/sc/buildings2.sc`.
- Original APK attachment member: `assets/base-attachments/7896eace5831557c161e3297f085a088.scattachment`.
- Extracted SC binary size: `256,960` bytes.
- Attachment size: `257,008` bytes.
- SC binary SHA-256: `0420cc3fe04f99a0fcafcdf68b5fc730bfaf4b81344c0e5bcb5866bdf0d72ef6`.
- SC version: `6`.
- Parse status in the source-linked preview run: `OK`.
- External SCTX dependencies: 4/4 exact binaries verified.
- Container asset verification status: `NEEDS_REVIEW`.

Existing validation:

- Workflow: [51405068448](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51405068448) — SUCCESS.
- Artifact: [17694145997](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51405068448/artifacts/17694145997).
- Whole-container source-linked preview: 83/83 requested exports rendered, 149 sampled frames, 5 contact sheets, 0 missing requested exports, 0 dependency-blocked containers, and 0 parse/render failures.
- The run was preview-only: it created no artwork mapping and changed no runtime approval.

Inspected level-1 preview:

- Artifact path: `sc-buildings2-source-linked-preview/sc6-0001-buildings2/airDefence_box_lvl1__id2988__f0000.png`.
- Pixel size: 58 × 58 (RGBA).
- PNG size: 4,602 bytes.
- SHA-256: `d49af8e5b0181a607e2ea055b92526ebcfe10d256971a7d03fe7778beabe7b2b`.
- Conversation-retained nearest-neighbor inspection copy: 580 × 580; SHA-256 `de96013a0367e7d1d6ca7414ebf1357fda5ef233c4ae5ee44ed2e4f340e720fd`.

Visual inspection: the sprite shows a small defensive platform with several upward-pointing rocket tubes, consistent with the BB Firecrackers identity and the exact level-1 source/export row. The image is generated by SC-Studio 0.6.2's approximate offline renderer. It is not the native SC binary, a Titan Engine render, or an Android runtime screenshot. Treat it as visual review evidence only, not as a production asset.

## 4. Registry decision

**Keep as candidate; do not promote to VERIFIED.**

Current canonical registry facts:

- Item Base is `BUILDER`.
- Item reviewStatus remains `NOT_REVIEWED`.
- Item coverageStatus remains `UNKNOWN`.
- The `sc/buildings2.sc` binary asset record has `assetRole=UNKNOWN`, `declaredBase=UNKNOWN`, `verifiedBase=UNKNOWN`, and `assetVerificationStatus=NEEDS_REVIEW`.
- The exact SC export candidate has `mappingVerified=false` and `requiresVisualReview=true`.
- No runtime mapping is created by this review.

Reason: the stored binary asset is the whole `buildings2.sc` container, not an independently stored `airDefence_box_lvl1` export file. Although item identity, Base, level-1 source export, SCINDEX relation, container integrity, dependency checks, and preview align, the per-export asset representation and approved role are not established. SC-Studio's renderer is approximate. The remaining nine source level rows are not certified by this review.

Do not:

- register the preview PNG as an APK source binary;
- assign an approved artwork role solely from this preview;
- treat no-GlobalID task-icon exports as BB Firecrackers level mappings;
- expose this candidate through the runtime resolver;
- mark the asset or mapping `VERIFIED`; or
- claim that levels 2–10 have completed artwork review.

## 5. Files and reports used

- `data/generated/19.32.2/sig-csv-decoded/logic/buildings.csv`
- `data/generated/19.32.2/sig-csv-decoded/csv/deeplinks.csv`
- `data/generated/19.32.2/app-entity-index/defenses/part-0001.json`
- `data/generated/19.32.2/artwork-registry/registry.json`
- `data/generated/19.32.2/artwork-registry/mapping-candidates.json`
- `data/generated/19.32.2/attachment-assets/manifest.json`
- `data/generated/19.32.2/scindex-catalog/data__assetdata.multitable/tables/movie-clip/part-0004.json`
- `docs/reviews/SC-BUILDINGS2-SOURCE-LINKED-REVIEW.md`
- Workflow artifact `17694145997`

**Scope:** one level-1 Builder Base defense export candidate reviewed. This does not certify the other nine levels, other Builder Base items, Home Village items, or the complete artwork archive.
