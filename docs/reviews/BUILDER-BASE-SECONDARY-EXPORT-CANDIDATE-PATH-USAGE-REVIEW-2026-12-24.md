# Builder Base secondary export alternate-path candidate review

## Scope and source boundary

This review covers the 45 source \`(container_reference, export_name)\` pairs that had no exact match in the declared Builder Base container path when all 26,675 movie-clip SCINDEX records were scanned. The movie-clip index contains every candidate export name, but only at one or more other SWF paths.

Evidence files:

- \`data/exports/19.32.2/builder-base-secondary-export-crosswalk.csv\` — 335 source-reference rows, 228 unique pairs, 183 exact path/name matches, 45 unmatched exact pairs.
- \`data/exports/19.32.2/builder-base-secondary-export-path-candidates.csv\` — 51 alternate-path candidate rows. Some source pairs have more than one alternate path candidate, hence 51 rows for 45 missing pairs.
- \`data/exports/19.32.2/builder-base-secondary-export-candidate-usage-evidence.csv\` — source-index usage evidence for each candidate path/export pair.
- \`asset-reference-index.csv\` remains the source for logic-to-container reference evidence. A candidate that only shares an export name is not an exact mapping.

## Alternate-path preview validation

Workflow [51635963615 — Preview Builder Base alternate-path candidates (unapproved)](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51635963615) completed successfully.

- Two candidate SC v6 containers had their stored binary size and SHA-256 verified and parsed.
- All 51 candidate export names were found and rendered.
- 51 resources and 64 sampled frames were rendered into 3 contact sheets.
- Both containers reported exact external texture verification.
- Parse failures, dependency-blocked containers, partial renders, and resource render failures: 0.
- All candidate evidence remained \`exactPairStatus=NO_EXACT_PAIR\`, \`decisionStatus=UNREVIEWED_DO_NOT_MAP\`, and \`runtimeMappingStatus=NOT_CREATED\`.
- No artwork mapping or runtime approval was created.

Per-container split:

| Candidate container | Candidate rows | Rendered resources | Direct SWF declarations in source index |
|---|---:|---:|---:|
| \`sc/buildings.sc\` | 24 | 24 | 559 |
| \`sc/building_bases.sc\` | 27 | 27 | 1 |
| **Total** | **51** | **51** | **560** |

The direct SWF declaration for \`sc/building_bases.sc\` is from \`logic/obstacles.csv\`, row 121, GlobalID \`8000118\`, entity \`DeployAreaMarker\`. That establishes that the SC container is referenced by APK logic; it does not establish the 27 Builder Base building-base relationships.

## Exact source-use cross-check

The candidate usage evidence file joins each candidate path/export pair back to the complete source reference index using exact container path and exact export name. It does not use name-only or basename joins.

| Source field | Candidate rows | Candidate pairs with exact same-path source use | Without same-path use |
|---|---:|---:|---:|
| \`ExportNameConstruction\` | 5 | 5 | 0 |
| \`ExportNameBuildAnim\` | 5 | 5 | 0 |
| \`ExportNameDamaged\` | 8 | 6 | 2 |
| \`ExportNameBase\` | 33 | 6 | 27 |
| **Total** | **51** | **22** | **29** |

Across the 22 candidate rows with same-path exact source use, the source index contains 212 matching reference rows, associated with other GlobalIDs/entities. This is useful corroboration that those export/path pairs are used by other logic entries. It is **not** proof that the candidate path is the intended binding for the particular Builder Base source row.

### Interpretation by container

**\`sc/buildings.sc\` — 24 candidate entries**

- 22/24 candidate pairs also appear as exact path/export references in other logic rows.
- This includes construction, upgrade-animation, damaged-artwork, and some base names reused by other buildings.
- Two candidate pairs have no other exact source-use row in the reference index.
- The preview images include construction/upgrade elements and damaged-building artwork. They render, but visual similarity is not a substitute for an authoritative field-to-container relation.

**\`sc/building_bases.sc\` — 27 candidate entries**

- All 27 are source-field \`ExportNameBase\` candidates.
- None of the 27 exact path/export pairs has another exact source-reference row in the current asset reference index.
- The container itself is declared once by the unrelated \`DeployAreaMarker\` obstacle reference described above.
- Contact-sheet previews show small, diamond-shaped sprites rather than complete buildings. They may be base/foundation components, but that role is not confirmed by the current SCINDEX relation alone.

## Important limitations

- The original 45 unmatched rows remain \`NO_EXACT_SCINDEX_PAIR\` for their source-declared container. The alternate path is candidate evidence, not an exact mapping.
- A successful SC-Studio 0.6.2 offline render proves that the candidate export can be parsed/rendered from that container; it does not prove the game uses it for the selected Builder Base field.
- The contact-sheet pass is a visual sanity check, not a Titan Engine/Android comparison or final human asset-role approval.
- \`runtime_mapping_status\` remains \`NOT_CREATED\`; \`asset_role_status\` remains \`UNKNOWN\`.
- No candidate was promoted, no source identity was changed, and no runtime or production configuration was changed.

## Next investigation

1. Trace the 27 \`ExportNameBase\` candidates against the relevant asset/source structures for \`sc/building_bases.sc\`, especially the container's payload and any non-movie-clip tables or field-specific path relation.
2. Resolve the two damaged-art candidates without another same-path logic use.
3. For the 22 pairs corroborated by other logic rows, inspect the exact source rows and preview frames before considering any field-specific mapping rule.

PR [#14](https://github.com/HUY-HOA/KHO-ID-COC/pull/14) remains open and unmerged. No APK build or deployment was performed.
