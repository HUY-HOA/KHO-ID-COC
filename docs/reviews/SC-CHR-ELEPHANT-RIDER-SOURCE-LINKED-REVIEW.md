# Review Elephant Rider projectile source-linked export — chr_elephant_rider.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/chr_elephant_rider.sc`

## Source evidence

Eighteen direct-source-field rows from `logic/projectiles` point to one exact movie-clip ExportName:
- Source rows 487 and 517–533: `ElephantJumpingRiderProjectile1` through `ElephantJumpingRiderProjectile18`.
- All 18 resolve to `rider_dismount_projectile1` in `assetdata.scindex/movie-clip`.

Every evidence row retains its own logic source row and Name, `globalId: null`, `SWF` source field and direct-source origin. No GlobalID is inferred or borrowed.

## Workflow and binary verification

Workflow [51417034434](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51417034434) — **SUCCESS**. Artifact [17697763097](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51417034434/artifacts/17697763097), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 33,820 bytes / `9e1fab2f2268bd65ee5f5476ab6c763262fdde559ca74f4f67343813f819515e` |
| SC header / parse | v6 / OK |
| Exact source-linked exports | 1/1 |
| Source evidence rows retained | 18/18 |
| GlobalIDs assigned | 0 |
| Rendered resources / sampled frames | 1 / 3 |
| Contact sheets | 1 |
| External SCTX dependencies | 1/1 verified |
| Dependency bytes | 6,633,408 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

The external texture `chr_elephant_rider_0.sctx` passed exact path, size and SHA-256 verification.

## Visual review

The contact sheet was opened. Three samples show the `rider_dismount_projectile1` animation; the projectile sprite is visible in each sample and the image is non-empty. No apparent blank image or decode failure was observed.

This is SC-Studio 0.6.2 approximate offline preview, not Titan Engine or Android game rendering. It does not establish final in-game shader/blend behavior or runtime timing.

## Integrity and limits

- All 18 source rows remain `globalId=null` and direct-source provenance.
- One exact ExportName was found and rendered.
- The canonical asset remains `NEEDS_REVIEW`; Base/role remain UNKNOWN and no artwork mapping was promoted to VERIFIED.
- Source SC/SCTX bytes, manifests and runtime approvals were not changed.

**Conclusion:** `chr_elephant_rider.sc` passes SC v6 parsing, integrity and dependency checks. Its one source-linked projectile export has a visible three-sample preview with all 18 logic rows preserved. Overall catalog coverage remains `partial`.
