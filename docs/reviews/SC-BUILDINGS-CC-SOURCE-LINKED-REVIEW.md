# Review source-linked Clan Capital SC exports without direct GlobalID

**Date:** 23/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/buildings_cc.sc`

## Why this separate mode exists

Some canonical logic rows contain an exact asset source field but no direct GlobalID. These rows must remain queryable by their own source table, row, Name, TID and InfoTID. They must not inherit a neighboring/anchor GlobalID. The preview mode accepts only:
- `identity_context.status = no_direct_global_id`;
- `reference_origin = direct_source_field`;
- exact matched movie-clip export and the one explicitly selected canonical SC storage path.

Continuation-row path candidates are excluded. Evidence records store `globalId: null`.

## Source inventory for buildings_cc.sc

The selected path occurs in 264 source references across five logic tables. All selected references have `no_direct_global_id` identity status and direct source-field origin.

| Logic table | Source rows referencing this path |
|---|---:|
| `logic/capital_buildings` | 212 |
| `logic/capital_projectiles` | 33 |
| `logic/capital_traps` | 5 |
| `logic/projectiles` | 10 |
| `logic/special_abilities` | 4 |
| **Total** | **264** |

There are 102 exact movie-clip evidence rows representing **85 unique ExportNames**. Multiple source rows may refer to the same export; they are kept as separate provenance evidence, not counted as additional images.

Examples:
- `logic/capital_buildings` row 3: `Name=Capital Hall`, `TID=TID_CAPBUILD_CAPHQ`, `InfoTID=TID_CAPBUILD_CAPHQ_INFO` → `d0_HQ_lvl01`.
- `logic/capital_buildings` row 13: `Name=District Hall`, `TID=TID_CAPBUILD_DISHQ`, `InfoTID=TID_CAPBUILD_DISHQ_INFO` → `d1_HQ_lvl01`.

Twelve source export references (eight distinct ExportName values) did not have an exact movie-clip export match. They remain unresolved and were not substituted or inferred.

## Workflow and binary verification

Workflow [51381165512](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51381165512) — **SUCCESS**. Artifact [17683545768](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51381165512/artifacts/17683545768), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 492,092 bytes / `38818e6ea411e286945235e94a4b622b6d32e616dd7c3da4fb7fc9a3cb6c35e8` |
| SC header / parse | v6 / OK |
| Exact external texture dependencies | 11/11 verified |
| Missing / unsupported external textures | 0 / 0 |
| Source-linked exports requested | 85 unique |
| Source-linked exports found and rendered | 85/85 |
| Rendered resources / sampled frames | 85 / 213 |
| Contact sheets | 8 |
| Parse / dependency / render failures | 0 / 0 / 0 |
| Direct GlobalID candidates claimed | 0 |
| No-GlobalID source-linked candidates | 85 |
| GlobalIDs assigned to no-ID evidence | 0 |
| Source files modified / artwork mappings created / runtime approval changed | No / 0 / No |

The 11 exact SCTX dependencies total 15,877,968 bytes (~15.14 MiB) and passed exact catalog path, size and SHA-256 checks.

## Contact-sheet review

All eight contact sheets were opened and reviewed at overview level. They show Clan Capital building, barrack, spell factory, defense, trap and projectile previews. No blank contact sheet or obvious batch-wide rendering failure was observed.

This is an overview check of SC-Studio 0.6.2 offline renders. It does not validate every tile's semantic identity, Base/role/level/form classification, UV/material/shader dependency behavior, animation completeness, or Titan Engine/Android runtime output.

## Data integrity and limits

- All 102 source evidence rows retain `globalId: null`, `identityContextStatus=no_direct_global_id` and `referenceOrigin=direct_source_field`.
- TID/Name/source table/source row/field and exact movie-clip row/key remain attached to the evidence.
- The 85 rendered exports are source-linked visual previews, not item-to-artwork approvals.
- Canonical artwork candidates remain `NEEDS_REVIEW`; no artwork mapping was created and runtime approval was not changed.
- Twelve unmatched references remain unresolved. No GlobalID, ExportName or binary was fabricated.

**Conclusion:** the current APK's stored `buildings_cc.sc` can now be queried and previewed for 85 exact source-linked Clan Capital exports, even when their logic rows lack direct GlobalIDs. This extends the archive's traceable data coverage without corrupting identity semantics. It does not imply full Clan Capital data coverage or overall community-archive completeness.
