# Direct GlobalID-linked SC container coverage — APK 19.32.4

**Date:** 23/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**Catalog fingerprint:** `19.32.2`  
**Source APK:** `clash-of-clans-19.32.4.apk`  
**APK SHA-256:** `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`

## Scope and method

This review reconciles every row in the nine `logic-asset-links/inventory/part-*.json` chunks (8,456 rows), retaining only rows with:
- `identity_context_status=direct_global_id`;
- an SC path ending in `.sc`.

The review groups the direct references by exact SC path. It does not infer GlobalIDs from continuation rows, names, filenames or visual similarity.

## Inventory result

| Metric | Result |
|---|---:|
| Logic-asset inventory rows scanned | 8,456 |
| Direct GlobalID SC reference rows | 850 |
| Unique SC container paths with direct GlobalID references | 127 |
| `info_*.sc` paths with direct GlobalID references | 115 |
| Other SC paths with direct GlobalID references | 12 |
| Other paths with stored APK binary and completed targeted preview | 9 |
| Other paths referenced by source but absent from the supplied APK | 3 |

The 115 referenced `info_*.sc` paths are within the prior two-batch preview of 137 info containers. The nine stored non-info containers and three absent bundles are listed below.

## Nine stored non-info containers — targeted previews completed

| SC path | Direct source rows | Preview result |
|---|---:|---|
| `sc/buildings.sc` | 233 | 180/180 unique exact exports rendered; run [51378609601](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51378609601) |
| `sc/ui.sc` | 215 | 152/152 unique exact exports rendered; run [48731836905](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/48731836905) |
| `sc/decos_cc.sc` | 82 | 82/82 exports rendered; run [51292425521](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51292425521) |
| `sc/emotes.sc` | 40 | 35/35 unique exports rendered; run [51338714986](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51338714986) |
| `sc/buildings2.sc` | 28 | 27/27 unique exports rendered; run [51339085241](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51339085241) |
| `sc/decos2.sc` | 28 | 28/28 exports rendered; run [51338118523](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51338118523) |
| `sc/ui_cc.sc` | 9 | 1/1 unique export rendered; run [51339384394](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51339384394) |
| `sc/building_bases.sc` | 1 | 1/1 exact export rendered; run [51377925959](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51377925959) |
| `sc/april25.sc` | 2 | 2/2 exact exports rendered; run [51378710645](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51378710645) |

These are targeted source-linked previews, not exhaustive renders of every export in each bundle. Preview rendering does not approve artwork mappings or prove Titan Engine/Android runtime behavior. Existing registry candidates remain `NEEDS_REVIEW` unless separately reviewed with sufficient source evidence.

## Three direct GlobalID bundles with metadata only — absent from this APK

All three source rows have exact `assets.scdb` path/UUID metadata and exact `assetdata.scindex/movie-clip` references, but the asset map records `present_in_apk=false`, `stored_in_repository=false`, no `storage_path`, and no stored binary SHA-256. The repository tree contains no corresponding SC binary. They cannot be parsed or rendered from the provided APK snapshot.

| SC path | Direct GlobalIDs | Exact movie-clip evidence | UUID |
|---|---|---|---|
| `sc/hero_bk_lunar_dl_opt.sc` | `52000117`, `52000124`, `52000132`, `52000142` | `SWFTextureExportName=water`, row 14273 | `4b18244b-327c-b8d2-72d9-871e044d292c` |
| `sc/hero_aq_firetexture_dl_opt.sc` | `52000211` (`FireQueen`) | `SWFTextureExportName=vfx_chr_aqfire_hair`, row 12669 | `4b18244b-9a74-2d15-fa43-deaad3c19c16` |
| `sc/hero_mp_soundofclash_dl_opt.sc` | `52000265` (`SoundofClashMinion`) | `ShadowExportName=hero_shadow_4_piece_rotate_01`, row 17534 | `4b18244b-0ec5-b6b3-ee25-bf079cd6e6e5` |

The direct source evidence and identifiers are preserved. Do not fabricate placeholder binaries, substitute similarly named files or mark these references as stored. A future valid APK/build containing the exact paths can close these gaps.

## Coverage boundary

For direct GlobalID → SC path references in this APK inventory:
- all 115 referenced info containers fall within the prior info-container preview batches;
- all nine non-info containers with binary present in the repository have targeted previews;
- three non-info bundles have exact metadata references but no binary in the supplied APK.

This closes the targeted preview pass for available SC containers reached by direct GlobalID references. It does **not** mean all 342 APK SC containers have had full content/dependency previews: the remaining non-info SC files without direct GlobalID evidence still require separate inventory and prioritization. Nor does it close the larger 462 missing SWF bundle gap, missing movie-clip dependencies, artwork verification, or total community-archive coverage. Overall catalog coverage remains `partial`.

No source SC/SCTX bytes, canonical artwork mappings, Base/role/level/form classifications, or runtime approvals were changed.
