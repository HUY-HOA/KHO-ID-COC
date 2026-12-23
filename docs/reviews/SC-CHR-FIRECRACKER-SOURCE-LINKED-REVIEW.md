# Review Firecracker projectile source-linked export — chr_firecracker.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/chr_firecracker.sc`

## Source evidence

Thirteen direct-source-field rows from `logic/projectiles` point to one exact movie-clip ExportName:
- Rows 290–302: `Firecracker Projectile 1` through `Firecracker Projectile 13`.
- All 13 resolve to `firecracker_projectile` in `assetdata.scindex/movie-clip`.

Every row preserves its own source name/row and `globalId: null`; no GlobalID is inferred or borrowed.

## Workflow and binary verification

Workflow [51418189463](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51418189463) — **SUCCESS**. Artifact [17698613594](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51418189463/artifacts/17698613594), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 20,456 bytes / `7071b5598ecf9e671a85953802565406b5fc7068b6250dfe8323ef9658b88822` |
| SC header / parse | v6 / OK |
| Exact source-linked exports | 1/1 |
| Source evidence rows retained | 13/13 |
| GlobalIDs assigned | 0 |
| Rendered resources / sampled frames | 1 / 3 |
| Contact sheets | 1 |
| External SCTX dependencies | 1/1 verified |
| Dependency bytes | 271,954 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

The external texture `chr_firecracker_0.sctx` passed exact path, size and SHA-256 verification.

## Visual review

The contact sheet was opened. All three samples show the Firecracker projectile. The rendered PNGs are small (10×16 RGBA pixels) but have non-empty alpha bounds; they are not blank or fully transparent.

SC-Studio 0.6.2 is an approximate offline renderer, not Titan Engine or Android game rendering. The preview does not establish final in-game scale, glow/shader behavior, blend mode or runtime timing.

## Integrity and limits

- All 13 source rows retain `globalId=null` and direct-source provenance.
- The exact ExportName was found and rendered in all requested samples.
- The canonical asset remains `NEEDS_REVIEW`; Base/role remain UNKNOWN and no artwork mapping was promoted to VERIFIED.
- Source SC/SCTX bytes, manifests and runtime approvals were not changed.

**Conclusion:** `chr_firecracker.sc` passes SC v6 parsing, integrity and dependency checks. Its one source-linked projectile export has three non-empty preview samples with all 13 logic rows preserved. Overall catalog coverage remains `partial`.
