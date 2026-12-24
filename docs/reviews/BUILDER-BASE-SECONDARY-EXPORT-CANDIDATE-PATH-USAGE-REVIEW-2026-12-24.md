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

## SC v6 MovieClip → Shape → texture trace

Workflow [51638032575 — Audit Builder Base candidate symbol and texture usage](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51638032575) completed successfully.

- Three focused regression tests passed; both candidate SC v6 containers were size/SHA-256 verified and parsed.
- All 51 candidate export names resolved to MovieClip resources; all 51 had Shape commands; resource-graph traversal errors: 0.
- The diagnostic traversed sampled frames (frame 0 and last frame for long clips) and decoded the referenced SCTX atlases.
- Across the 51 candidate exports, nine texture indices were used. No sampled placement had an all-zero RGB multiplier.
- The 27 ExportNameBase candidates in sc/building_bases.sc all reference texture index 0, building_bases_0.sctx (1464 × 1470). They form only two shared Shape/UV groups: Shape 1 is used by seven export names; Shape 7 is used by twenty export names. Each export has one Shape command with eight vertices.
- Shape 1 uses UV bounds U=8326–12041, V=0–2541 (16-bit); Shape 7 uses U=0–2551, V=5706–9406. These are two small atlas regions, not 27 independent full-building images.
- The six ExportNameBase candidates found in sc/buildings.sc share Shape 2429, texture index 8 (buildings_8.sctx, 254 × 974), and the same UV bounds U=0–14706, V=15677–21261.
- The decoded building_bases_0.sctx atlas contains 1,274,695 visible non-black pixels and 722,502 transparent pixels. The atlas is not absent or uniformly black.
- Some Double Cannon base placements have reduced alpha multipliers (169, 195, or 220), but none have zero RGB multipliers. This may affect opacity, not RGB blackening.

Machine-readable grouping: data/exports/19.32.2/builder-base-candidate-shape-texture-groups.csv. The full diagnostic JSON is in [workflow artifact 17789431612](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51638032575/artifacts/17789431612), retained until 2027-01-07.

Interpretation remains bounded: repeated Shape IDs and UV regions strongly indicate shared base components/aliases. They do not prove that the current alternate SWF path is the one the game resolves for each Builder Base source field. Every row remains NO_EXACT_PAIR / UNREVIEWED_DO_NOT_MAP; no runtime mapping or approval was created.

## Next investigation

1. Compare the three shared Shape groups and their atlas crops against the actual in-game Builder Base building foundations, keeping the source path mismatch explicit.
2. Continue exact source-table investigation for the two damaged-art candidates without same-path usage.
3. Keep construction and upgrade-animation candidates separate from base components; do not infer a common mapping rule merely because their names resolve elsewhere.

## Source-level BaseGfx field check

The source table was re-audited across every declared level row for all 13 Builder Base defenses, not only the first/anchor row. The machine-readable evidence is \`data/exports/19.32.2/builder-base-basegfx-source-check.csv\`.

- 13 Builder Base defenses and 125 declared level rows were covered.
- \`BaseGfx\` has exactly one non-empty source-row value: \`-1\` on BB Hidden Tesla (GlobalID \`1000043\`).
- The other 12 defenses have \`BaseGfx\` blank on every level row.
- \`ExportNameBase\` is non-empty on 93 source level rows, with 93 corresponding source-reference-index rows. All 93 source references are marked as container-paired in the reference index; this does not itself resolve the 45 alternate-path candidate pairs.
- No alternative positive BaseGfx resource key was found in these 13 source groups.

Therefore, the current source-table snapshot provides no positive numeric \`BaseGfx\` key to resolve the Builder Base base/foundation assets. Keep each \`ExportNameBase\` candidate's declared source path and alternate candidate path separate, and keep runtime mapping/asset-role approval uncreated.

The dedicated audit workflow [51639586002 — Audit Builder Base BaseGfx source fields](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51639586002) completed successfully: two regression tests passed, the 13-building/125-level evidence was regenerated, and the CSV matched the committed file byte-for-byte. Artifact: [builder-base-basegfx-source-audit](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51639586002/artifacts/17790370953), retained until 2027-01-07.

## Atlas UV-region cross-check

The exact SCTX mip-0 previews for \`building_bases_0.sctx\` and \`building_bases_1.sctx\` were previously decoded successfully in workflow [51636849204](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51636849204). The contact sheet shows non-empty atlas content in both files. The candidate Shape/texture diagnostic ties the 27 base candidates to only two small UV regions in \`building_bases_0.sctx\`:

| Shared Shape | Candidate names | Texture | Approximate pixel bounds (x0,y0) to (x1,y1), max exclusive |
|---|---:|---|---|
| Shape 1 | 7 | \`building_bases_0.sctx\`, 1464×1470 | \`[185,0]–[269,57)\` |
| Shape 7 | 20 | \`building_bases_0.sctx\`, 1464×1470 | \`[0,127]–[57,211)\` |
| Shape 2429 | 6 | \`buildings_8.sctx\`, 254×974 | \`[0,232]–[57,316)\` |

Pixel bounds are calculated from the 16-bit normalized UV min/max using floor(min) and ceil(max), with exclusive upper edges. They are approximate atlas sampling rectangles; they are not exact sprite masks or asset approval. The 27 entries in \`sc/building_bases.sc\` therefore address two small shared regions, not 27 unique atlas regions.

The updated machine-readable group table includes both normalized UVs and pixel bounds at \`data/exports/19.32.2/builder-base-candidate-shape-texture-groups.csv\`.

## Related logic-table cross-check

The source tables most likely to contain an alternate building-part or variant relation were checked against all 13 Builder Base defense GlobalIDs and all 125 primary level export names:

| Logic table | Rows scanned | Relevant fields / content | Exact Builder Base ID or ExportNameBase matches |
|---|---:|---|---:|
| \`logic/building_parts\` | 170 | Player House part sprites and layouts | 0 |
| \`logic/building_parts_layout\` | 7 | Player House Ground/Foot/Roof/Deco slots | 0 |
| \`logic/building_variants\` | 6 | Wizard, Archer, and Barbarian Town Hall variants plus continuation rows | 0 |
| \`logic/building_classes\` | 15 | Class and shop-category metadata only | 0 |

All 170 \`building_parts\` rows belong to \`CcPlayerHouse\` or \`CcPlayerHouseUnoccupied\`; 168 sprites resolve to \`sc/buildings_cc.sc\` and two to \`sc/april25.sc\`. The seven layouts only define those Player House slots. The six variants are Town Hall 19 variants, and the class table contains no art reference field.

Machine-readable evidence: \`data/exports/19.32.2/builder-base-basegfx-related-logic-table-check.csv\`.

This cross-check did not find an alternate table relation that resolves the 45 source-path-mismatched pairs. It narrows the current source-table evidence but does not establish that no other runtime rule exists.

