# Review SC v6 — april25.sc exact GlobalID exports

**Date:** 23/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`

## Exact source evidence

The direct `logic/obstacles` source rows link two GlobalIDs to one exact SC container:

| GlobalID | Source entity | Source row | SWF path | Exact ExportName | Movie-clip row | assetdata key |
|---|---|---:|---|---|---:|---|
| `8000129` | `obstacle_april25` | 132 | `sc/april25.sc` | `obstacle_april25` | 11 | `5f151adba49a425a8e90edd8c58d3a1d` |
| `8000130` | `April25TombStone` | 133 | `sc/april25.sc` | `tombstone_april25` | 13 | `d69b82167c8f494ca3d7f3e99af4aeb8` |

Both exact joins point to asset UUID `4b18244b-d09a-61d0-30ce-2e6cf4f180b2` and storage path `attachment-assets/files/sc/april25.sc`. No fuzzy, basename-only or visual-similarity join was used.

## Preview workflow

Workflow [51378710645](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51378710645) — **SUCCESS**. Artifact [17683240529](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51378710645/artifacts/17683240529), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Selected SC container | 1 |
| Container bytes | 52,716 |
| Container SHA-256 | `4559a222f77b966bf9fb1b07e02934f9a8a0add0166a26851fe8a173af1f7c01` |
| SC version / parse | v6 / OK |
| Exact requested exports found | 2/2 |
| Exports rendered | 2/2 |
| Rendered frame samples | 4 |
| Contact sheets | 1 |
| Dependency status | `EXACT_EXTERNAL_TEXTURES_VERIFIED` |
| Missing / dependency-blocked / render failures | 0 / 0 / 0 |
| Source modified | No |
| Artwork mappings created | 0 |
| Runtime approval changed | No |

The bundle has 195 indexed resources and 19 unique ExportNames. Only the two exact GlobalID-linked exports were rendered; the workflow did not render every export in the bundle.

### External texture checked

- `april25_0.sctx`: 467,078 bytes; SHA-256 `e8f8b27b4bbb90feb9ab876cc07291a1db39dae9621c665b63b2a75f56377996`.

The dependency was found at the exact catalog path and passed size/SHA-256 verification.

## Visual review and limits

The single contact sheet and all four exported frame samples were opened:
- `obstacle_april25`: one visible sprite preview.
- `tombstone_april25`: three sampled frames (first, middle and last) of the animation.

All previews contain visible image content; no obvious blank or decode-failure tile was observed. This does not establish a complete semantic classification or confirm in-game rendering. SC-Studio 0.6.2 is an approximate offline renderer, not Titan Engine or the Android game runtime.

Both asset candidates remain `NEEDS_REVIEW`. No item-to-artwork mapping, Base/role/level/form classification or runtime approval was changed.

**Conclusion:** the two exact source-linked exports from `april25.sc` and their SCTX dependency passed read-only SC v6 parse, integrity and preview rendering. Source bytes and canonical mappings remain unchanged.
