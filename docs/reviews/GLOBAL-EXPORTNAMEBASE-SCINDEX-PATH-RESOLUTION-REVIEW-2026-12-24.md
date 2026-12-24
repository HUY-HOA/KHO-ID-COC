# Global ExportNameBase SCINDEX path-resolution review

## Scope and reproducible sources

This review covers every non-empty \`ExportNameBase\` reference in the 19.32.2 source reference index, not only Builder Base.

Machine-readable crosswalk committed to this PR:

- \`data/exports/19.32.2/global-exportnamebase-scindex-crosswalk.csv\` — 619 source rows.
- Reproducer: \`scripts/audit-global-exportnamebase-scindex-coverage.py\`.
- Regression tests: \`tests/test-audit-global-exportnamebase-scindex-coverage.py\`.
- Workflow: \`.github/workflows/audit-global-exportnamebase-scindex-coverage.yml\`.

Workflow [51641195851 — Audit all-game ExportNameBase SCINDEX coverage](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51641195851) completed successfully. It passed focused regression tests, scanned all 26,675 movie-clip SCINDEX rows, rebuilt the crosswalk, verified the row/pair baselines, and committed the generated CSV to the PR branch. Artifact [17790482447](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51641195851/artifacts/17790482447) contains the summary and generated CSV, retained until 2027-01-07.

The follow-up workflow [51641195851 retry on updated head](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51641195851) was successful for generation and commit. The workflow now also has a post-commit \`cmp\` step so subsequent runs verify the repository copy byte-for-byte against the newly generated file.

## Global exact-match result

| Measure | Count |
|---|---:|
| Source \`ExportNameBase\` reference rows | 619 |
| Unique declared \`(container_reference, export_name)\` pairs | 195 |
| Exact SCINDEX path + name pairs | 102 |
| Pairs without an exact match at the declared path | 93 |
| Missing pairs with the same export name elsewhere in SCINDEX | 93 |
| Missing pairs with no same-name movie-clip record anywhere | 0 |
| Duplicate exact SCINDEX pairs | 0 |
| Movie-clip SCINDEX records scanned | 26,675 / 26,675 |

There are 321 source-reference occurrences backed by an exact path/name pair and 298 occurrences whose declared source path does not match the SCINDEX path. The repeated references within the same source pair account for the difference between occurrence and pair counts.

### By source logic table

| Logic table | Source rows | Unique pairs | Exact pairs | Path-mismatched pairs |
|---|---:|---:|---:|---:|
| \`logic/buildings\` | 405 | 140 | 80 | 60 |
| \`logic/capital_buildings\` | 122 | 22 | 0 | 22 |
| \`logic/capital_obstacles\` | 10 | 5 | 0 | 5 |
| \`logic/hero_flags\` | 1 | 1 | 0 | 1 |
| \`logic/obstacles\` | 81 | 27 | 22 | 5 |
| **Total unique pairs** | **619 rows** | **195** | **102** | **93** |

### By declared source container

| Declared container | Source rows | Unique pairs | Exact pairs | Path-mismatched pairs |
|---|---:|---:|---:|---:|
| \`sc/buildings.sc\` | 346 | 114 | 94 | 20 |
| \`sc/buildings2.sc\` | 132 | 50 | 8 | 42 |
| \`sc/buildings_cc.sc\` | 122 | 22 | 0 | 22 |
| \`sc/decos2.sc\` | 8 | 3 | 0 | 3 |
| \`sc/decos_cc.sc\` | 10 | 5 | 0 | 5 |
| \`sc/april25.sc\` | 1 | 1 | 0 | 1 |

## Important cross-container pattern

**Every one of the 93 path-mismatched source pairs has the same export name in \`sc/building_bases.sc\`.** Some also have a same-name occurrence in \`sc/buildings.sc\`. There are 117 name-only alternate-path edges across the 93 pairs because 24 pairs have a second candidate path.

| Declared source path | Candidate path | Number of missing source pairs with this candidate |
|---|---|---:|
| \`sc/buildings2.sc\` | \`sc/building_bases.sc\` | 42 |
| \`sc/buildings_cc.sc\` | \`sc/building_bases.sc\` | 22 |
| \`sc/buildings.sc\` | \`sc/building_bases.sc\` | 20 |
| \`sc/decos_cc.sc\` | \`sc/building_bases.sc\` | 5 |
| \`sc/decos2.sc\` | \`sc/building_bases.sc\` | 3 |
| \`sc/april25.sc\` | \`sc/building_bases.sc\` | 1 |
| \`sc/buildings2.sc\` | \`sc/buildings.sc\` | 12 |
| \`sc/buildings_cc.sc\` | \`sc/buildings.sc\` | 5 |
| \`sc/decos_cc.sc\` | \`sc/buildings.sc\` | 3 |
| \`sc/decos2.sc\` | \`sc/buildings.sc\` | 3 |
| \`sc/april25.sc\` | \`sc/buildings.sc\` | 1 |

This is a strong systemic signal that \`ExportNameBase\` may be resolved through a field-specific base-art container (\`sc/building_bases.sc\`) rather than inheriting the object's main \`SWF\` path. It explains the Builder Base base-export pattern and extends beyond Builder Base to Clan Capital, obstacles, and other buildings.

## Mapping decision boundary

This is a **field-specific container candidate rule**, not yet a confirmed client/runtime mapping rule. The source reference index currently derives \`container_reference\` from the owning row's \`SWF\` value. The SCINDEX rows show the exact name under a different path, but the current source table/reference index does not itself declare \`sc/building_bases.sc\` as the \`ExportNameBase\` container.

Therefore:

- The original exact crosswalk preserves the declared source path and reports \`MATCHED_EXACT\` or \`NO_EXACT_PAIR\` strictly by exact path + name.
- The alternate-path record remains a candidate, not a silently promoted exact match.
- Do not alter all GlobalID/artwork mappings to \`sc/building_bases.sc\` solely on this evidence.
- Keep \`runtime_mapping_status=NOT_CREATED\` and \`asset_role_status=UNKNOWN\`.

## Next investigation

1. Inspect the game/client logic or resource-loading contract that consumes \`ExportNameBase\` to prove whether it uses \`sc/building_bases.sc\` independently from \`SWF\`.
2. If the field-specific rule is confirmed, encode it explicitly as a separate resolver rule for \`ExportNameBase\`; do not reuse or overwrite the ordinary \`SWF\` path association.
3. Re-evaluate base candidates after the rule is proven, including the shared Shape/UV groups documented in \`builder-base-candidate-shape-texture-groups.csv\`.

PR [#14](https://github.com/HUY-HOA/KHO-ID-COC/pull/14) remains open and unmerged. No APK build, merge, deployment, or runtime mapping was performed.

## Latest branch-side byte verification

The updated workflow [51641516065 — Audit all-game ExportNameBase SCINDEX coverage](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51641516065) completed successfully on the PR merge snapshot.

- Regression tests: PASS.
- Full 26,675 movie-clip SCINDEX scan: PASS.
- 619-row / 195-pair crosswalk regenerated: PASS.
- PR branch commit step: PASS (the generated file was already present and unchanged).
- Post-commit byte-for-byte comparison of the generated CSV against \`data/exports/19.32.2/global-exportnamebase-scindex-crosswalk.csv\`: PASS.
- Artifact: [global-exportnamebase-scindex-audit #17790766494](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51641516065/artifacts/17790766494), retained until 2027-01-07.

## Dedicated \`sc/building_bases.sc\` candidate crosswalk

The global audit now emits a separate file:

\`data/exports/19.32.2/global-exportnamebase-building-bases-candidates.csv\`

It contains **93 unique source path/export pairs**, one for each pair lacking an exact match at its declared container path. All 93 have exactly one SCINDEX MovieClip record with the same export name under \`sc/building_bases.sc\`; the candidate rows retain:

- the original declared source container and export name;
- source-reference row count, source tables, GlobalIDs, entity names and source row indices;
- candidate SCINDEX row/key/checksum and payload offset/size/SHA-256;
- candidate SWF path evidence and exact SWF asset-map status;
- stored container path and container SHA-256;
- explicit \`UNREVIEWED_DO_NOT_MAP\`, \`runtime_mapping_status=NOT_CREATED\`, and \`asset_role_status=UNKNOWN\`.

The global audit workflow [51642204583](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51642204583) passed the two regression tests, scanned all 26,675 movie-clip rows, generated both CSVs, committed them to the PR branch, and byte-compared both committed files against their regenerated outputs. The candidate crosswalk has 93 rows / 47,937 bytes; the all-game crosswalk has 619 rows / 400,170 bytes. Artifact [17791621079](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51642204583/artifacts/17791621079) is retained until 2027-01-07.

This strengthens the field-specific container hypothesis: each path-mismatched \`ExportNameBase\` pair resolves exactly in \`sc/building_bases.sc\`, with binary and payload provenance. It remains an unapproved resolver candidate until the client/runtime contract is verified. The ordinary \`SWF\` path and the \`ExportNameBase\` path must remain distinct source fields; do not rewrite the owning building's \`SWF\` path.

## Existing asset-link builder contract check

A source-code review was performed before considering any field-specific resolver change:

- `scripts/build-logic-asset-links.py::export_fields_for_swf()` pairs a `*SWF` path field with its explicit sibling `*ExportName` field. The unprefixed `SWF` field selects `ExportName` and `SWFTextureExportName`; it does not select a generic `ExportNameBase`.
- The helper contains named special cases, including `HeroFlagBaseExportName` under `HeroFlagSWF`. This is an explicit exception, not a general rule for every `ExportNameBase` field.
- `resolve_movie_exports()` looks up the exact tuple `(source SWF path, export name)`; it does not search another container by name and silently substitute the path.
- `data/generated/19.32.2/asset-map/mapping-rules.json` likewise documents exact paired export references and the exact unique SCINDEX/SWF path rule. It contains no general field-specific `ExportNameBase` resolver.

This confirms that the **current repository asset-link pipeline does not implement a generic `ExportNameBase` → `sc/building_bases.sc` mapping rule**. Adding such a rule would be a new, separate resolver behavior, not a correction to the existing `SWF` mapping. Preserve this distinction.

The repository archive documentation also states that platform binaries are excluded from the published APK resource archive. The extracted catalog therefore provides source tables, SC/SCTX payloads, and crosswalk evidence, but not the game client implementation needed to prove Titan Engine's runtime loader semantics. The 93-name pattern is strong asset/container evidence; it is not proof of the client lookup rule. Keep candidate rows unreviewed and runtime mapping absent until independent client/runtime evidence is available.

## Global candidate MovieClip → Shape → texture trace

The new read-only all-game diagnostic was added with focused regression tests and workflow:

- `scripts/audit-global-exportnamebase-candidate-symbol-texture-usage.py`
- `tests/test-audit-global-exportnamebase-candidate-symbol-texture-usage.py`
- `.github/workflows/audit-global-exportnamebase-candidate-symbol-texture-usage.yml`

Workflow [51650924730 — Audit global ExportNameBase candidate symbol and texture usage](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51650924730) completed successfully. Its focused tests passed, it verified the one canonical SC v6 container's size/SHA-256, traced all 93 source pairs, passed the strict candidate/read-only checks, and uploaded artifact [17794198491](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51650924730/artifacts/17794198491), retained until 2027-01-07.

### Results

| Measure | Result |
|---|---:|
| Distinct declared source path/export pairs | 93 |
| Unique export symbols after deduplicating repeated names across source paths | 89 |
| Candidate symbols found in `sc/building_bases.sc` | 89 / 89 |
| Candidate symbols with at least one Shape command | 87 / 89 |
| Candidate symbols without Shape commands | 2 |
| Unique Shape resource IDs reached | 23 |
| Total Shape commands traversed | 105 |
| Total Shape vertices observed | 806 |
| MovieClip resource IDs reached | 98 |
| Texture indexes used | 1 (index 0) |
| Resource graph traversal errors | 0 |
| Placements with all RGB multipliers zero | 0 |
| Artwork mappings created / runtime approvals changed | 0 / 0 |

All candidates use the same stored SC container, `attachment-assets/files/sc/building_bases.sc`, whose SHA-256 is `6c80a63cec32993169e1f5c3d9380fe11e38e3d6f21b4b9c0253a65c69965c8c`. The container is SC v6 and has 511 indexed resources, 421 exported names and two texture records. The only texture index reached by the 87 Shape-bearing candidate exports is index 0, external texture `building_bases_0.sctx`, 1464×1470. The second texture record was not reached by these candidates.

The 93 source pairs collapse to 89 unique symbols because four symbols each occur against two declared source paths. By declared source path, the unique symbols are: `sc/buildings2.sc` 42, `sc/buildings_cc.sc` 22, `sc/buildings.sc` 20, `sc/decos_cc.sc` 5, `sc/decos2.sc` 3 and `sc/april25.sc` 1. These remain source-reference contexts, not runtime container assignments.

The two found MovieClip exports without Shape commands are `adv_fireplace_lvl1_base` (MovieClip resource 364; no placements) and `cc_deco_base_quarry` (MovieClip resources 229/287; one placement but no Shape reached). Keep these as symbol-found / no-Shape diagnostic cases; do not infer a renderable sprite from their names.

For the other 87 symbols, the graph contains real Shape commands and reaches the same SCTX atlas. Across the traced placements, observed color transforms have nonzero RGB multipliers; some have reduced alpha multipliers. The diagnostic is based on SC-Studio's SC v6 reader and two-frame sampling (the set contains one 176-frame MovieClip); it is not a Titan Engine render, does not prove exact sprite masks or in-game compositing, and does not validate that each candidate is the correct entity's base artwork.

### Mapping decision remains unchanged

The audit confirms that the alternate container is a physically stored, hash-verified SC resource and that 89 distinct candidate names are present in its MovieClip name index. This is stronger binary/resource evidence than a name-only search, but it still does not establish the client rule for consuming `ExportNameBase`, nor does it assign GlobalID/base semantics to the candidate export.

Therefore all 93 source-pair rows remain `UNREVIEWED_DO_NOT_MAP`; no runtime mapping, artwork mapping, entity role or approval was created. The ordinary `SWF` path remains unchanged. The repository does not include the game client implementation needed to prove the Titan Engine lookup contract, so this item remains blocked on independent runtime/client evidence.

