# APK extraction gap audit — final evidence batch — 25/12/2026

**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**Evidence commit:** `e8710d6f4fbeb3f42bf330330c26badab55f391a`  
**APK build:** `19.32.4`  
**Game-data fingerprint:** `19.32.2`  
**APK SHA-256:** `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`

## Executive result

The 12 GitHub Actions checks attached to evidence commit `e8710d6f4fbeb3f42bf330330c26badab55f391a` completed **12/12 PASS**. This closes the focused audit/test batch, not the archive's known coverage gaps. The archive remains `partial`.

The batch added stronger source/dependency diagnostics and a reproducible Grand Warden static preview. It did **not** create canonical artwork mappings, change runtime approvals, modify APK/SC/SCTX/GLB payload bytes, merge the PR, or publish a release.

## 1. Global ExportNameBase exact SCINDEX coverage

Workflow [51758246605](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51758246605) PASS. Artifact [17838200283](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51758246605/artifacts/17838200283).

| Metric | Result |
|---|---:|
| Source reference rows scanned | 619 |
| Unique source-container + ExportName pairs | 195 |
| Exact SCINDEX pairs | 102 |
| Pairs with no exact path + name match | 93 |
| Missing pairs with an exact name in `sc/building_bases.sc` candidate | 93 |
| Missing pairs with no name anywhere in scanned movie-clip rows | 0 |
| Ambiguous exact pairs | 0 |
| Movie-clip rows scanned / declared | 26,675 / 26,675 |

The rule remains exact and case-sensitive: source container path must equal SCINDEX SWF path **and** ExportName must equal the SCINDEX export name. The 93 `sc/building_bases.sc` rows are **name-only alternate-path candidates**, not resolved source relations. No runtime mapping or asset-role approval was created.

## 2. Builder Base secondary export references

Workflow [51758246709](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51758246709) PASS. Artifact [17837148676](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51758246709/artifacts/17837148676).

- 26,675/26,675 movie-clip rows were scanned.
- 335 source reference occurrences were checked: 202 have an exact SCINDEX path + ExportName pair; 133 do not.
- The `ExportNameBase` field has 93 source rows and 45 unique source pairs; 18 unique pairs match exactly and 27 do not.
- A separate candidate-use crosswalk retains 51 name-only candidate rows. 22 have same-path exact source use elsewhere and 29 do not; 22 are also used by other GlobalIDs. These facts are contextual evidence, not proof that the candidate row belongs to the source object being reviewed.
- No fuzzy, basename-only, or guessed matches were used.

## 3. Builder Base candidate symbol and texture graph

Workflow [51758246602](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51758246602) PASS. Artifact [17836869504](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51758246602/artifacts/17836869504).

- All 51 candidate export pairs were found across two stored SC containers.
- All 51 exports have shape commands.
- Nine distinct texture indices are referenced.
- Zero resource-graph traversal errors.
- Source files were not modified; zero artwork mappings or runtime approvals were created.

This confirms candidate symbol/shape/texture usage can be traced. It does not provide the missing source-container field for each candidate.

## 4. All-game candidate symbol and texture graph

Workflow [51758246595](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51758246595) PASS. Artifact [17837494875](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51758246595/artifacts/17837494875).

- 93 candidate source pairs and 89 unique candidate export symbols.
- All 89 symbols were found in the candidate container; 87 have shape commands.
- One texture index is referenced; zero traversal errors.
- The only candidate container is the stored `sc/building_bases.sc`.
- No mapping or approval was created.

This remains candidate evidence. It does not justify substituting `sc/building_bases.sc` for the exact `source_container_path` in the original source rows.

## 5. Builder Base BaseGfx source-field audit

Workflow [51758246597](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51758246597) PASS. Artifact [17836709224](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51758246597/artifacts/17836709224).

- 13 Builder Base buildings and 125 primary level rows were checked.
- Only one non-empty `BaseGfx` field occurs; GlobalID `1000043` is a sentinel, not a usable export mapping.
- The other 12 building GlobalIDs have blank `BaseGfx`.
- No runtime mapping or asset-role approval was created.

Conclusion: `BaseGfx` does not supply the missing Builder Base source path or a reliable per-level artwork relation in this APK snapshot.

## 6. Grand Warden Default exact-source static 3D preview

Workflow [51758246582](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51758246582) PASS. Artifact [17838425414](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51758246582/artifacts/17838425414), SHA-256 `4375abc1ace6be7ea45ebd05f43a2446563f0e5ce822716c6823ee0b4c2e8f1a`.

For GlobalID `52000003` (`GrandWardenDefault`), the exact `logic/skins.csv` row 7 links one GLB geometry file and four SCTX maps. All five source files passed exact size/SHA-256 checks; all four SCTX maps decoded. Blender 5.2.5 and the pinned Odin importer produced:

- 18 mesh objects, 9,937 vertices, 15,216 polygons.
- One armature with 157 bones.
- One static PNG frame; validation and source-integrity checks PASS.

Limitations are retained: the material is an engine-informed PBR approximation, not an exact Supercell/Titan/Android runtime render; animation is not imported; the exact character sampler binding and emission sampler binding are not proven. A preview does not change artwork mapping status.

The three separate files `grandwarden_default_01.sctx`, `grandwarden_default_01_emission.sctx`, and `grandwarden_default_01_material.sctx` remain stored and UUID-indexed but have no direct source-field relation in the current `logic/skins` and `csv/3d` crosswalks. They are not assigned to GlobalID `52000003`.

## 7. Town Hall ambiguity is still unresolved

The source review [TOWNHALL-OVERRIDE-BASE-SOURCE-REVIEW.md](TOWNHALL-OVERRIDE-BASE-SOURCE-REVIEW.md) remains authoritative for the three rows:

- `logic/special_abilities` row 1964 — `ArcherTownHallVariantAbility`, `townhall_base`.
- Row 1966 — `BarbarianTownHallVariantAbility`, `townhall_lvl10_base`.
- Row 1968 — `WizardTownHallVariantAbility`, `townhall_base`.

The `OverrideSWF` fields are blank. Both `sc/buildings.sc` and `sc/building_bases.sc` contain exact, stored candidates. The related `building_variants.IconSWF` field is paired with `IconExportName`, not with `OverrideExportNameBase`. The source context makes `sc/buildings.sc` stronger, but it does not create a unique source-field relation. All three references therefore remain `unresolved`.

## 8. Remaining data gaps and disposition

| Gap | Current evidence-backed disposition |
|---|---|
| 462 SWF binaries | Metadata rows remain; no corresponding binary in the supplied APK snapshot. |
| 8,803 movie-clip rows | Referenced bundle binaries are absent from the supplied APK snapshot. |
| 1,739 sound rows | No exact file in the supplied APK audio inventories; 1,681 stored audio files passed size/SHA checks. |
| 1,257 3D references | Exact path/UUID metadata exists, but binary is not present in the APK snapshot. |
| 781 SWF-texture keys | Payload bounds/hash are audited; relation remains `opaque_unmapped`. |
| 857 artwork item identities | No candidate links currently exist; canonical registry has 0 `VERIFIED` item-to-artwork mappings. |
| Three Town Hall base references | Ambiguous between two valid containers; no source field distinguishes them. |
| Three Grand Warden `grandwarden_default_01*.sctx` | Stored and hash-verified, but no direct source-field link in current crosswalks. |
| Android/Titan runtime | No full renderer validation for the archive; the Grand Warden sample is an offline approximation only. |

The 781 SCTX attachment sidecars are not the same thing as the 781 opaque SCINDEX `swf-texture` keys. The SC → SCTX dependency graph is closed for the 341 SC attachment containers (781/781 exact external SCTX references, 0 unresolved, 0 unreferenced); this does not resolve the separate opaque-key table.

## 9. What is required to add the unavailable data

1. A new owner-supplied APK/game-data snapshot with a new version/fingerprint, if it contains assets missing from 19.32.4. Preserve the old snapshot and compare by exact path/hash; do not overwrite it.
2. An APK-side source field/schema relation that explicitly selects a container for the three Town Hall base refs.
3. Additional source schema or decoder evidence for the 781 opaque SWF-texture keys; do not infer a 1:1 mapping by matching record counts.
4. New authorized source files or documented permission for any content that is not in the supplied APK. Do not fill gaps from third-party repositories, wikis, private servers, mirrors, or unverified dumps.
5. Human visual review plus exact provenance for each artwork candidate before any mapping can become `VERIFIED`.

## Integrity and permissions boundary

All diagnostics are read-only. No APK/SC/SCTX/GLB source binary was modified; no existing data was deleted; no mapping was promoted based on name-only candidates. GitHub remains the canonical data source. Public redistribution rights are not established by this technical audit; see [COMMUNITY-RELEASE-STATUS.md](../../COMMUNITY-RELEASE-STATUS.md).
