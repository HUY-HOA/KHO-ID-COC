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

