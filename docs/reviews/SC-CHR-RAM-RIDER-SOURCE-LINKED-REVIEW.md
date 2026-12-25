# Review Ram Rider projectile source-linked export — chr_ram_rider.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/chr_ram_rider.sc`

## Source evidence

One direct-source-field row from `logic/projectiles` maps to one exact movie-clip ExportName:
- Row 237, `RamRiderProjectile` → `ram_rider_projectile` (movie-clip row 9247, key `2505105e7e6644f4b2f9d6cdd009791a`).

The evidence preserves its source row/name, `globalId: null`, source field `SWF` and direct-source origin. No GlobalID was inferred or borrowed.

## Workflow and binary verification

Workflow [51431418065](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51431418065) — **SUCCESS**. Artifact [17705170046](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51431418065/artifacts/17705170046), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 9,772 bytes / `000cb826227146c7601ab49652083ac66a96ff5882bdf8cc5fac7200418aa09c` |
| SC header / parse | v6 / OK |
| Exact no-GlobalID source export | 1/1 |
| Source evidence rows retained | 1/1 |
| GlobalIDs assigned | 0 |
| Rendered resources / sampled frames | 1 / 1 |
| Contact sheets | 1 |
| External SCTX dependencies | 1/1 verified |
| Dependency bytes | 192,128 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

The external texture `chr_ram_rider_0.sctx` passed exact path, byte size and SHA-256 verification.

## Visual review

The contact sheet and PNG were opened. The output is a small, circular/oval disc-like Ram Rider projectile, 26×34 RGBA pixels, with a non-empty alpha bounding box. It is visibly rendered and not blank.

The sprite remains small and is not enough by itself to certify its exact in-game semantic role or appearance. SC-Studio 0.6.2 is an approximate offline renderer, not Titan Engine or Android game rendering.

## Integrity and limits

- The exact ExportName was found and rendered.
- The source row retains `globalId=null` and direct-source provenance.
- The canonical asset remains `NEEDS_REVIEW`; Base/role remain UNKNOWN and no artwork mapping was promoted to VERIFIED.
- Source SC/SCTX bytes, manifests and runtime approvals were unchanged.

**Conclusion:** `chr_ram_rider.sc` passes SC v6 parsing, integrity and dependency checks. Its one source-linked projectile export has a visible but small 26×34 preview. Semantic artwork approval remains outstanding; overall catalog coverage remains `partial`.
