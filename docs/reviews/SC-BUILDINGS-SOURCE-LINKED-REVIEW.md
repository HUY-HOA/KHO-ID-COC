# Review village buildings and source-linked assets — buildings.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/buildings.sc`

## Source-linked evidence

This container has two separate provenance sets; neither is used to fabricate or overwrite the other.

| Evidence group | Source evidence rows | Unique GlobalIDs / export names |
|---|---:|---:|
| Direct GlobalID source references | 233 | 228 GlobalIDs / 180 exact export names |
| Rows with no direct GlobalID and exact direct source field | 1,020 matched rows | 325 exact export names |
| Shared export names between the groups | — | 18 |
| **Unique export names in the union** | **1,253 evidence rows** | **487** |

The 1,020 no-GlobalID matched rows retain `globalId: null`, `identityContextStatus=no_direct_global_id` and `referenceOrigin=direct_source_field`. Their own logic table, source row, source field, Name/TID and exact assetdata references are retained. The 233 direct-GID evidence rows retain their 228 distinct source GlobalIDs.

### References not resolved to a current exact movie-clip export

There are 1,106 no-GlobalID direct source references to this SC path in the current logic inventory:
- 1,020 have at least one exact movie-clip export and are included in the preview evidence.
- 56 have no movie-clip export evidence in the current assetdata cross-reference.
- 30 have movie-clip evidence but no exact ExportName match, representing 18 distinct unresolved export names.

Those 86 references remain in the source-link inventory and are not substituted with visually similar or similarly named exports. The exact names and source rows remain queryable in the logic-asset-link records.

## Workflow and binary verification

Workflow [51406396282](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51406396282) — **SUCCESS**. Artifact [17694360733](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51406396282/artifacts/17694360733), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 2,400,268 bytes / `a811e5c247bcbed4e48c56d9e2eb2fc9432be4a846e50192b071dff34172592a` |
| SC header / parse | v6 / OK |
| Exact direct GlobalID exports found | 180/180 |
| Exact no-GlobalID source exports found | 325/325 |
| Unique source-linked exports rendered | 487/487 |
| Evidence rows retained | 1,253 (233 direct-GID + 1,020 no-GID) |
| No-GID evidence with `globalId=null` | 1,020/1,020 |
| Rendered resources / sampled frames | 487 / 731 |
| Contact sheets | 25 |
| External SCTX dependencies | 79/79 verified |
| Dependency bytes | 77,709,984 (~74.1 MiB) |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / mappings created / runtime approval changed | No / 0 / No |

## Visual review

All 25 contact sheets were opened and reviewed in five overview montages. The previews cover village buildings and defenses, barracks, spell factories, resource buildings, traps, projectiles, environmental assets and special event decorations. No blank contact sheet or obvious batch-wide rendering failure was observed.

The renderer is SC-Studio 0.6.2, an approximate offline preview. It is not the Titan Engine or Android game runtime. The visual review does not certify every tile's semantic identity, level/form variant, material/UV behavior or final in-game appearance.

## Integrity and limits

- All 487 exact source-linked export names were found and rendered.
- The 18 name overlaps between direct-GID and no-GID provenance are rendered once in the union while both evidence groups are retained separately.
- The 86 source references without exact movie-clip resolution remain unresolved; no fuzzy replacement was made.
- The no-GlobalID group remains `globalId=null`; no anchor GlobalID was borrowed.
- Canonical artwork candidates remain `NEEDS_REVIEW`; no artwork mapping was promoted to VERIFIED.
- Source SC/SCTX binaries, catalog manifests and runtime approvals were not changed.

**Conclusion:** `buildings.sc` now has successful exact source-linked previews across both direct GlobalID and no-GlobalID evidence groups. It contributes 487 unique rendered exports from this one container. It does not close the separate unresolved source references or the overall archive's remaining binary gaps; overall coverage remains `partial`.
