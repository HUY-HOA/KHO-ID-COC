# Builder Base secondary export references — exact SCINDEX audit

## Scope

This audit covers all non-empty export-name fields for the 13 Builder Base defenses in APK 19.32.4 / catalog fingerprint 19.32.2. It includes the 125 primary \`ExportName\` rows as the baseline and every additional export field present in the same source records.

Machine-readable evidence:

- Primary level crosswalk: \`data/exports/19.32.2/builder-base-level-export-crosswalk.csv\`
- Complete primary + secondary export crosswalk: \`data/exports/19.32.2/builder-base-secondary-export-crosswalk.csv\`
- Source reference index: \`data/exports/19.32.2/asset-reference-index.csv\`
- SCINDEX source: \`data/generated/19.32.2/assetdata-links/tables/movie-clip/part-0001.json\` through \`part-0027.json\`

## Complete-table exact matching

The source reference index contains **335 export-reference rows** for these 13 buildings (the 13 SWF container declarations are excluded from this count). Those 335 rows reduce to **228 unique exact pairs** of \`(container_reference, export_name)\`.

All 27 movie-clip SCINDEX chunks were examined. The manifest declares 26,675 records in total:

- 183 of 228 source pairs have exactly one exact \`(swf_path, export_name)\` match.
- 45 of 228 source pairs have no exact pair anywhere in the complete 26,675-row movie-clip table.
- No source pair has multiple SCINDEX matches.
- The 183 exact pairs are linked to their source row index, 128-bit key, checksum, payload offset, payload size, payload SHA-256, path evidence, SWF asset mapping status, and stored-container identity when available.
- The 45 unmatched pairs are preserved with \`NO_EXACT_SCINDEX_PAIR\`; they are not silently dropped or fuzzy-matched.

A source reference marked \`matched\` in \`asset-reference-index.csv\` means the source container path was paired. It does **not** prove that the export name itself exists in SCINDEX. This audit keeps those two facts in separate columns.

## Results by source field

| Source field | Source rows | Unique path + export pairs | Exact SCINDEX pairs | No exact SCINDEX pair |
|---|---:|---:|---:|---:|
| \`ExportName\` | 125 | 125 | 125 | 0 |
| \`ExportNameConstruction\` | 13 | 8 | 3 | 5 |
| \`ExportNameLocked\` | 2 | 2 | 2 | 0 |
| \`ExportNameBuildAnim\` | 49 | 9 | 4 | 5 |
| \`ExportNameDamaged\` | 18 | 12 | 4 | 8 |
| \`ExportNameBase\` | 93 | 45 | 18 | 27 |
| \`AlternateExportName\` | 15 | 15 | 15 | 0 |
| \`ExportNameTriggered\` | 10 | 10 | 10 | 0 |
| \`ExportNameUpgradeAnim\` | 5 | 5 | 5 | 0 |
| \`AlternateUpgradeExportName\` | 5 | 5 | 5 | 0 |
| **Total source-reference rows** | **335** | **228 unique across fields** | **183 unique across fields** | **45 unique across fields** |

The field totals overlap: a shared exact path/export pair may be referenced by more than one source field. Therefore, summing the per-field exact counts does not equal the number of unique exact pairs.

At source-row occurrence level, 202 of 335 references point to a pair found exactly in SCINDEX; 133 source-reference rows point to one of the 45 unmatched pairs.

## What remains unresolved

All 45 unmatched pairs are in four fields:

- \`ExportNameConstruction\`: 5 pairs.
- \`ExportNameBuildAnim\`: 5 pairs.
- \`ExportNameDamaged\`: 8 pairs.
- \`ExportNameBase\`: 27 pairs.

This is a precise statement about the current movie-clip SCINDEX table and the exact path/name relation. It does **not** prove that the corresponding art is absent from the APK. The next audit must determine whether these fields use a different SWF container, another asset/table representation, or different semantics. No basename-only, fuzzy, or guessed match is accepted.

## Mapping and approval boundaries

- The crosswalk preserves the source row, parent GlobalID context, building level, source field, container and export name for every reference.
- The GlobalID is the item association from the source index; it is not a newly inferred GlobalID for continuation rows.
- \`runtime_mapping_status\` remains \`NOT_CREATED\`.
- \`asset_role_status\` remains \`UNKNOWN\`.
- The 125 primary levels were preview-rendered in workflow run 51617478357; secondary exports were not automatically promoted to visually approved assets by that run.
- Unmatched rows remain explicitly unresolved; no artwork mapping or runtime approval was created.

## PR state

The crosswalk is committed to branch \`audit/complete-apk-extraction-gaps-2026-12-23\` under PR #14. The PR remains open and unmerged. No APK build or production deployment was performed.

## Reproducible CI verification

- Workflow: [51632602181 — Audit Builder Base secondary export SCINDEX coverage](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51632602181)
- Result: **SUCCESS**.
- Three focused regression tests passed: exact pair matching with unmatched-row retention, duplicate-pair rejection, and unsafe chunk-path rejection.
- The script scanned all 26,675 movie-clip rows and regenerated the 335-row CSV.
- The regenerated CSV passed a byte-for-byte \`cmp\` against the committed \`builder-base-secondary-export-crosswalk.csv\`.
- The CI artifact contains the regenerated CSV and machine-readable summary: [builder-base-secondary-export-scindex-audit](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51632602181/artifacts/17787128351).
- Workflow head commit: \`6c5afb7954d379fd9834ff130c6ba141466d1657\`.

## Alternate-path candidate analysis — not approved

A second exact-name pass scanned the **same complete 26,675-row movie-clip table** for the 45 source pairs that did not match their source-declared \`sc/buildings2.sc\` path.

Result:

- All 45 missing pairs have the same export name somewhere else in the movie-clip table.
- 0 export names are absent everywhere from movie-clip SCINDEX.
- Those 45 source pairs produce 51 alternate-path SCINDEX candidate records because 6 names occur in both candidate containers.
- All 51 candidate records have their own exact SCINDEX SWF path evidence and an exact stored-container mapping; however, the candidate path differs from the source reference path. The source pair therefore remains \`NO_EXACT_PAIR\`.

| Candidate container | Candidate records | Source-field pattern |
|---|---:|---|
| \`sc/building_bases.sc\` | 27 | All 27 belong to \`ExportNameBase\` |
| \`sc/buildings.sc\` | 24 | 6 \`ExportNameBase\` candidates plus 5 Construction, 5 BuildAnim and 8 Damaged candidates |
| **Total** | **51** | 45 distinct source pairs |

For the 27 missing \`ExportNameBase\` pairs:

- 21 have a same-name candidate only in \`sc/building_bases.sc\`.
- 6 have candidates in both \`sc/building_bases.sc\` and \`sc/buildings.sc\`.
- None has a candidate only in \`sc/buildings.sc\`.

This pattern is evidence for a **field-specific container hypothesis**: \`ExportNameBase\` may intentionally resolve through the separate base-art container, while construction/build-animation/damaged exports may reuse symbols from the main buildings container. It is not yet proof of the runtime lookup rule, because the logic row's \`SWF\` field still points to \`sc/buildings2.sc\` and does not provide a separate explicit path for those secondary fields.

The 51 candidate rows are preserved separately in:

- \`data/exports/19.32.2/builder-base-secondary-export-path-candidates.csv\`

Each row includes the source field, source rows, parent GlobalID/entity/level context, alternate SCINDEX row/key, candidate SWF path, candidate stored-container path and SHA-256. Every row is explicitly tagged:

- \`exact_pair_status=NO_EXACT_PAIR\`
- \`decision_status=UNREVIEWED_DO_NOT_MAP\`
- \`runtime_mapping_status=NOT_CREATED\`

No candidate has been promoted into the exact secondary crosswalk or runtime mappings.

## Latest reproducible CI verification

- Workflow: [51635052824 — Audit Builder Base secondary export SCINDEX coverage](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51635052824)
- Result: **SUCCESS**.
- Three focused regression tests passed.
- All 26,675 movie-clip records were rescanned.
- Both the 335-row exact-reference crosswalk and the separate 51-row alternate-path candidate CSV passed byte-for-byte comparison against the committed files.
- The run verified 335 source rows, 228 unique exact source pairs, 183 exact SCINDEX pairs, 45 exact-path gaps, 0 ambiguous pairs, and candidate distribution of 27 \`sc/building_bases.sc\` plus 24 \`sc/buildings.sc\`.
- CI artifact: [builder-base-secondary-export-scindex-audit](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51635052824/artifacts/17788261244).
- Workflow head commit: \`125feb2dad424cb71a1cfcb737e64e3d0b9ecc6c\`.

## Next audit boundary

The next step is to establish the semantic/runtime container rule for \`ExportNameBase\` and the shared construction/build-animation/damaged symbols. Candidate images may be previewed and compared, but alternate-path name matches alone must not create an approved artwork mapping. The 45 source path/name pairs remain explicitly unresolved until the container selection has independent evidence.

## Alternate-path candidate preview — technical pass, visual limitation retained

The 51 candidate exports were opened and rendered using the same pinned SC-Studio 0.6.2 offline preview pipeline.

- Workflow: [51635963615 — Preview Builder Base alternate-path candidates (unapproved)](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51635963615)
- Result: **SUCCESS**.
- Both alternate containers passed registry size/SHA-256 verification and parsed as SC v6.
- All 51 candidate export names were found in their candidate containers and rendered: 51 resources, 64 sampled frames, 3 contact sheets.
- No external texture dependency was missing or unsupported; no parser or renderer failures occurred.
- Artifact: [builder-base-path-candidate-preview](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51635963615/artifacts/17786734946), 588,166 bytes, SHA-256 \`87d02b11ad7d3f6a04cc58ae14326e9ce511e0dca34ca4f4054423899e427620\`.

### Contact-sheet inspection

The downloaded three contact sheets and representative PNGs were inspected separately from the automated job checks:

| Candidate source container | Rendered resources | Visual appearance |
|---|---:|---|
| \`sc/building_bases.sc\` | 27 | All 27 previews contain only black RGB pixels with varying alpha; they appear as dark translucent silhouettes and do not provide usable color/artwork confirmation. |
| \`sc/buildings.sc\` | 24 | 18 non-base candidates (Construction, BuildAnim and Damaged fields) show visible colored artwork; 6 \`ExportNameBase\` candidates render as black-only translucent silhouettes. |
| **Total** | **51** | 18 visually informative previews; 33 black-only previews. |

The black-only images are not empty PNG files: they contain non-zero alpha values, but their visible RGB channels are all black. The offline renderer therefore produced image files without providing readable base artwork for those 33 candidates. Both containers have exact external SCTX dependencies registered and verified, so this is not currently attributable to a missing external texture file. It may reflect a render-path limitation, mask/shape semantics, or runtime behavior not represented by this offline renderer; the evidence does not distinguish those explanations.

### Approval decision

- The 18 visibly rendered Construction/BuildAnim/Damaged candidates may be used as visual references for further investigation, but remain unapproved.
- The 33 black-only \`ExportNameBase\` previews are **not visually confirmed**. They require a different rendering/inspection method or independent in-game reference.
- All 51 candidate rows retain \`exact_pair_status=NO_EXACT_PAIR\`, \`decision_status=UNREVIEWED_DO_NOT_MAP\`, \`runtime_mapping_status=NOT_CREATED\`, and \`asset_role_status=UNKNOWN\`.
- The workflow explicitly verified that \`globalId\` remained null for every candidate, no artwork mapping was created, and runtime approval was unchanged.

The technical render pass establishes that the candidate names exist in and can be opened from the alternate SC containers. It does **not** establish that the source logic resolves those alternate paths at runtime, or that the 33 black-only previews represent the intended in-game base art. The container-selection rule remains unresolved.

## Next verification step

Investigate the \`ExportNameBase\` symbols and their shape/texture references inside both \`sc/building_bases.sc\` and \`sc/buildings.sc\`, including whether the output is an alpha mask or requires a runtime blend/material operation. Keep candidate status unchanged until the visual content and runtime path semantics can be independently established.

## SC6 base-container SCTX texture inspection

To distinguish missing/corrupt texture payloads from an offline symbol-rendering issue, the two external SCTX dependencies referenced by \`sc/building_bases.sc\` were decoded independently by exact storage path.

- Workflow: [51636849204 — Preview exact Builder Base SC6 external textures](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51636849204)
- Result: **SUCCESS**; seven SCTX regression tests passed, exactly two files selected, both size/SHA-256 verified, both ASTC mip-0 payloads decoded, zero decode failures.
- Artifact: [builder-base-exact-sctx-preview](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51636849204/artifacts/17789105924), 100,580 bytes.

| SCTX asset | Size | SHA-256 | Pixel format | Dimensions |
|---|---:|---|---|---:|
| \`building_bases_0.sctx\` | 641,627 B | \`6bc35b86398b457643446ed8d86e24a1fe68d1daadf9155cfe94e13c4840d9fd\` | ASTC_RGBA8_6x6 | 1464 × 1470 |
| \`building_bases_1.sctx\` | 26,827 B | \`75f551d435a50aac33730eab5037b6155571e9dfbeefebd0bcecdf8147dd4ebc\` | ASTC_RGBA8_6x6 | 256 × 378 |

The decoded contact sheet visibly contains colored texture atlases (green terrain patches, blue-toned and brown material tiles, and decorative fragments). These files are not empty or uniformly black, and their ASTC mip-0 payloads decode without failure.

This narrows the unresolved issue: the 33 black-only candidate PNGs are not explained by absent or undecodable SCTX files. The current evidence cannot determine whether the offline renderer fails to apply the relevant texture/material/shape relationship, or whether the export symbols intentionally produce mask-like output that requires additional runtime composition. Do not infer a corrected path or assign an approved artwork role from this evidence alone.

Preview was read-only: no source SCTX bytes, artwork mapping, runtime mapping, or approval state changed.

## Reproducible candidate source-use and symbol/texture verification

- Latest exact secondary-export crosswalk audit: [workflow 51638032602](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51638032602) — SUCCESS on the later PR head. It reran the three regression tests, scanned all 26,675 movie-clip rows, and byte-compared all three committed CSVs (secondary crosswalk, path candidates, and candidate usage evidence).
- Candidate MovieClip/Shape/texture trace: [workflow 51638032575](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51638032575) — SUCCESS. All 51 candidate export names were found, all 51 had Shape commands, zero graph traversal errors, zero sampled all-zero RGB multiplier exports, and nine texture indices were used.
- Alternate-path candidates remain separate evidence only; no exact source pair, artwork mapping, runtime mapping, or approval was created.
