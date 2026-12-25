# Review SCTX visual attachments — 23/12/2026

**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Scope:** only `attachment-assets` namespace; no 2D direct bucket or 3D namespace mixed into this run.

## Workflow and binary verification

Workflow [51369806731](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51369806731) — **SUCCESS**. Artifact [apk-attachment-sctx-preview](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51369806731/artifacts/17678341726) contains the JSON evidence report and 40 contact sheets; retention expires 06/01/2027.

| Check | Result |
|---|---:|
| SCTX candidates in attachment namespace | 781 |
| File size + SHA-256 verified | 781/781 |
| Mipmap hash status | MATCH 781/781 |
| Mipmap size status | MATCH 781/781 |
| ASTC mipmap level 0 decoded | 781/781 |
| Decode failures | 0 |
| Contact sheets | 40 (39 sheets × 20 assets; final sheet has 1) |
| Source files modified | No |
| Artwork mappings created | 0 |
| Runtime approval changed | No |

The 781 binaries occupy 474,802,317 bytes (about 452.8 MiB). Their ASTC formats are 768 × `ASTC_RGBA8_6x6`, 12 × `ASTC_RGBA8_4x4`, and 1 × `ASTC_RGBA8_8x8`. Width and height range from 12 to 4096 pixels.

Path distribution: 562 files under `attachment-assets/files/sc/` and 219 under `attachment-assets/files/ui/`.

## Contact-sheet review

All 40 generated contact sheets were opened and visually checked as overview sheets. They show decodable texture atlases, character/building sprite fragments, effects, backgrounds and UI elements (icons, buttons and panels). No obvious batch-wide decode corruption or blank-sheet problem was observed.

This is an overview-level review of the rendered previews, not a per-tile semantic mapping review. Atlas tiles cannot safely be assigned to a GlobalID, item, Base, role, level or form solely from appearance or a filename. SCTX mip-0 decoding also does not validate SC export linkage, UV/material/shader dependencies, animation, or in-game Android rendering.

All 781 assets therefore remain `NEEDS_REVIEW`. No canonical artwork mapping or runtime approval was changed.

## Exact-byte duplicate groups

The report contains 772 unique payload SHA-256 values across 781 paths. Eight identical-payload groups account for nine repeated path references:

- `chr_healer_3.sctx` and `chr_healer_4.sctx`.
- `chr_lava_hound_8.sctx` and `chr_super_hound_0.sctx`.
- `ui/sc/backgrounds_48.sctx` and `ui/sc/backgrounds_50.sctx`.
- `ui/sc/backgrounds_49.sctx` and `ui/sc/backgrounds_51.sctx`.
- `ui/sc/icons_107.sctx` and `ui/sc/icons_14.sctx`.
- `ui/sc/icons_12.sctx`, `ui/sc/icons_34.sctx` and `ui/sc/icons_54.sctx`.
- `ui/sc/icons_21.sctx` and `ui/sc/icons_32.sctx`.
- `ui/sc/icons_51.sctx` and `ui/sc/icons_55.sctx`.

These are exact byte duplicates, not proof that the paths are semantically interchangeable. Preserve every path and its provenance; do not deduplicate the catalog or collapse references without exact source evidence.

## Remaining work

1. Link SCTX files to exact SC exports and logic/CSV source fields where a direct, verifiable relation exists.
2. Build dependency links between SC containers, SCTX textures and assetdata rows. Do not infer item mappings from visual similarity.
3. Keep the 781 SWF-texture opaque keys separate until an exact key/path/UUID crosswalk is demonstrated.
4. Continue with remaining 2D/UI and 3D dependency groups. The 1,257 3D metadata-only references and missing sound/SWF/movie-clip binaries cannot be reconstructed by re-extracting this same APK.
5. Keep all artwork identities `NEEDS_REVIEW` until item/Base/role/level/form mappings have direct source provenance and independent review.

**Conclusion:** all 781 selected attachment SCTX payloads are present, integrity-checked and mip-0 decodable. This closes the attachment-SCTX binary decode/integrity check for the current APK snapshot, not semantic artwork mapping, full asset dependency coverage, server-side content, or total community-archive completeness.
