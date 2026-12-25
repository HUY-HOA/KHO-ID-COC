# Review SC v6 — building_bases.sc exact GlobalID export

**Date:** 23/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`

## Exact source evidence

The direct source row in `logic/obstacles` identifies one exact export:

| Field | Value |
|---|---|
| Source row | 121 |
| GlobalID | `8000118` |
| Name | `DeployAreaMarker` |
| TID | `TID_OBSTACLE_DEPLOY_AREA_MARKER` |
| Source field/path | `SWF` = `sc/building_bases.sc` |
| Movie-clip export | `ground_endTop` |
| assetdata table row | `assetdata.scindex/movie-clip`, row 308 |
| assetdata key | `5f5a704f4f884f40a8d60b2ac3d7432a` |
| Asset UUID | `4b18244b-6f50-75d6-afbd-cecae55f9a3c` |

This is a direct GlobalID → exact SWF path + ExportName → exact movie-clip row relation. No fuzzy or filename-only matching was used.

## Preview workflow

Workflow [51377925959](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51377925959) — **SUCCESS**. Artifact [17680913104](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51377925959/artifacts/17680913104), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Selected SC container | 1 |
| Container bytes | 45,100 |
| Container SHA-256 | `6c80a63cec32993169e1f5c3d9380fe11e38e3d6f21b4b9c0253a65c69965c8c` |
| SC version / parse | v6 / OK |
| Requested direct exports | 1 |
| Exact export found / rendered | 1/1 |
| Contact sheets / frame samples | 1 / 1 |
| Dependency status | `EXACT_EXTERNAL_TEXTURES_VERIFIED` |
| Missing / dependency-blocked / render failures | 0 / 0 / 0 |
| Source modified | No |
| Artwork mappings created | 0 |
| Runtime approval changed | No |

The container has 511 indexed resources and 421 unique export names; this workflow intentionally rendered only the one exact referenced export, not all exports.

### External textures checked

- `building_bases_0.sctx`: 641,627 bytes; SHA-256 `6bc35b86398b457643446ed8d86e24a1fe68d1daadf9155cfe94e13c4840d9fd`.
- `building_bases_1.sctx`: 26,827 bytes; SHA-256 `75f551d435a50aac33730eab5037b6155571e9dfbeefebd0bcecdf8147dd4ebc`.

Both were found at exact catalog paths and passed size/SHA-256 verification.

## Visual review and limits

The single contact sheet and the source preview image were opened. The `ground_endTop` export renders as a small brown terrain/ground fragment. This confirms that the selected export produced visible preview pixels; its small size does not support a semantic claim about the final game object or its correct artwork role.

The renderer is pinned SC-Studio 0.6.2 (offline approximate preview), not Titan Engine or the Android game runtime. This review does not approve an item-to-artwork mapping, infer Base/role/level/form, or establish full renderer readiness. The asset candidate remains `NEEDS_REVIEW`.

**Conclusion:** one exact direct GlobalID export and both external SCTX dependencies passed the read-only SC v6 parse, integrity and render checks. No source binary, canonical mapping or runtime approval was changed.
