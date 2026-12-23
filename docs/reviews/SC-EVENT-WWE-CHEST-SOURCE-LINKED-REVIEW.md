# Review WWE event chest source link — event_wwe_chest.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/event_wwe_chest.sc`

## Source evidence

Three direct-source-field rows in `logic/random_reward_boxes` resolve to one exact movie-clip ExportName:
- Row 320: `EventChestRandom`;
- Row 329: `EventChestTicket`;
- Row 330: `EventChestConsumable`;
- all three use `ChestMainSWF` and resolve to `event_wwe_chest_main` (movie-clip row 12016, key `074a1ed3ab5e44d18d11a7e010949cb9`).

All three rows retain their own source row/name/TID, direct-source origin and `globalId: null`. No GlobalID was inferred or borrowed.

## Read-only parser compatibility and workflow

The initial attempt encountered a newer unknown `DataStorage` field. A second attempt allowed read-only decoding of unknown vtable slots in `DataStorage` and `CompressedMovieClip` only; other tables retain strict unknown-field checks. This shim patches the pinned SC-Studio 0.6.2 package in the ephemeral GitHub Actions runner only. It does not alter the repository's SC/SCTX data or write a reconstructed container.

Workflow [51425271646](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51425271646) — **SUCCESS (audit checks passed; image render remains blocked)**. Artifact [17701607289](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51425271646/artifacts/17701607289), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 4,701,208 bytes / `0491eaeeca4573268d4b500e98ec1aa0ae909b2a8dd5df80e9f17a7ca6ed0504` |
| SC header / parse | v6 / OK |
| Resources / export names in container | 184 / 14 |
| Exact source-linked ExportNames | 1/1 |
| Source evidence rows retained | 3/3 |
| GlobalIDs assigned | 0 |
| Dependency status | `EXACT_EXTERNAL_TEXTURES_VERIFIED` |
| External SCTX texture dependencies | 0 (one texture record is not external) |
| Renderer output | 0 resources / 0 frames / 0 contact sheets |
| Renderer failures | 1 known `CompressedMovieClip` load failure |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

## Exact render blocker

Parsing and source matching complete, but opening resource ID 219 (`movieclips`, ExportName `event_wwe_chest_main`) fails inside SC-Studio 0.6.2:
`unpack_from requires a buffer of at least 16 bytes for unpacking 8 bytes at offset 8 (actual buffer size is 0)`.

The failure occurs in `sc_studio/packed.py::compressed_frame` while reading the compressed frame bank. The catalog does not report a missing SCTX dependency; the dependency check is ready. This is a renderer/container compressed-frame compatibility gap, not a missing binary, source-link mismatch or GlobalID issue.

No image or contact sheet was generated. Do not represent this workflow as a successful visual render and do not synthesize frame data, identity transforms or placeholder artwork.

## Integrity and limits

- All three logic rows keep `globalId=null` and exact direct-source provenance.
- The exact source ExportName is resolved to the stored SC container and all 184 resources / 14 exports are inventoried by the SC parser.
- The movie-clip cannot currently be rendered by the pinned offline renderer because its compressed-frame data buffer is empty at the expected location.
- The canonical asset remains `NEEDS_REVIEW`; no artwork mapping was promoted to VERIFIED.
- Source SC/SCTX bytes, manifests and runtime approvals were unchanged.

**Conclusion:** `event_wwe_chest.sc` passes source integrity, SC v6 parse and exact source matching, but the pinned renderer cannot load its compressed movie-clip frame. It remains metadata-queryable and visually unresolved. Overall catalog coverage remains `partial`.
