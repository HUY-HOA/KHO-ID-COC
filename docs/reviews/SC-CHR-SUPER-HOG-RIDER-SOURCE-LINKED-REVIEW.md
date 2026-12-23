# Review Super Hog Rider projectile source-linked export — chr_super_hog_rider.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/chr_super_hog_rider.sc`

## Source evidence

Thirteen direct-source-field rows from `logic/projectiles` link to one exact movie-clip ExportName:
- Rows 251–262: `JumpingRiderProjectile1` through `JumpingRiderProjectile12`.
- Row 556: `JumpingRiderProjectile13`.
- All 13 resolve to `super_h_rider_fly_projectile1` in `assetdata.scindex/movie-clip`.

Every row retains its source record/name and `globalId: null`; no GlobalID is inferred or borrowed.

## Workflow and binary verification

Workflow [51417649248](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51417649248) — **SUCCESS**. Artifact [17696764328](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51417649248/artifacts/17696764328), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 21,056 bytes / `6973ad28bb54a56487d50fcba9c746cc2a198b88e7ab7128e974d2912d4bb191` |
| SC header / parse | v6 / OK |
| Exact source-linked exports | 1/1 |
| Source evidence rows retained | 13/13 |
| GlobalIDs assigned | 0 |
| Rendered resources / sampled frames | 1 / 3 |
| Contact sheets | 1 |
| External SCTX dependencies | 1/1 verified |
| Dependency bytes | 1,358,242 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

The external texture `chr_super_hog_rider_0.sctx` passed exact path, size and SHA-256 verification.

## Visual review

The contact sheet was opened. The three sampled frames show the same small airborne Super Hog Rider projectile sprite at different animation points. Each PNG is 22×19–21 RGBA pixels with a non-empty alpha bounding box. The image is small, but it is not blank or fully transparent.

SC-Studio 0.6.2 is an approximate offline renderer, not Titan Engine or Android game rendering. The preview does not certify exact in-game scale, shader/blend behavior or runtime timing.

## Integrity and limits

- All 13 source rows keep `globalId=null` and direct-source provenance.
- The exact ExportName was found and rendered in all requested samples.
- The canonical asset remains `NEEDS_REVIEW`; Base/role remain UNKNOWN and no artwork mapping was promoted to VERIFIED.
- Source SC/SCTX bytes, manifests and runtime approvals were unchanged.

**Conclusion:** `chr_super_hog_rider.sc` passes SC v6 parse, integrity, dependency and preview validation. One exact projectile export is linked to all 13 logic rows and has three non-empty visual samples. Overall catalog coverage remains `partial`.
