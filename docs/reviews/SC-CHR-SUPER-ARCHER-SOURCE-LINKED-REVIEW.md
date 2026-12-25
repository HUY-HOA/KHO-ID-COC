# Review Super Archer projectile source-linked export — chr_super_archer.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/chr_super_archer.sc`

## Source evidence

One direct-source-field row from `logic/projectiles` maps to one exact movie-clip ExportName:
- Row 201, `magic_archer_projectile` → `superArcher_projectile` (movie-clip row 10426, key `6781806dce21494fbed47e5ec2c8c59a`).

The evidence preserves its source row/name, `globalId: null`, source field `SWF` and direct-source origin. No GlobalID was inferred or borrowed.

## Workflow and binary verification

Workflow [51430594096](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51430594096) — **SUCCESS**. Artifact [17704311477](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51430594096/artifacts/17704311477), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 6,744 bytes / `fbeb4fab7cef231857250c6afb1418bf34baa10e6522b6fdda4b372a332f5ac9` |
| SC header / parse | v6 / OK |
| Exact no-GlobalID source export | 1/1 |
| Source evidence rows retained | 1/1 |
| GlobalIDs assigned | 0 |
| Rendered resources / sampled frames | 1 / 1 |
| Contact sheets | 1 |
| External SCTX dependencies | 1/1 verified |
| Dependency bytes | 57,842 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

The external texture `chr_super_archer_0.sctx` passed exact path, byte size and SHA-256 verification.

## Visual review and caveat

The contact sheet and PNG were opened. The PNG is 6×24 RGBA pixels with a non-empty alpha bounding box, but the visible output is only a very thin cyan streak. The renderer emitted a non-empty image, yet this is insufficient to confidently identify or approve it as the final Super Archer projectile artwork.

Keep this image marked **VISUAL_REVIEW_REQUIRED** for semantic identification and usable display scale. Do not approve or substitute a similar-looking asset solely from the source name.

SC-Studio 0.6.2 is an approximate offline renderer, not Titan Engine or Android game rendering. The tiny output may represent an actual narrow projectile streak or an offline-renderer limitation; this preview does not distinguish those possibilities.

## Integrity and limits

- The exact ExportName was found and rendered.
- The source row retains `globalId=null` and direct-source provenance.
- The canonical asset remains `NEEDS_REVIEW`; Base/role remain UNKNOWN and no artwork mapping was promoted to VERIFIED.
- Source SC/SCTX bytes, manifests and runtime approvals were unchanged.

**Conclusion:** `chr_super_archer.sc` passes SC v6 parsing, integrity and dependency checks. One source-linked projectile export produces a non-empty but extremely thin 6×24 preview. Keep the artwork mapping unresolved pending semantic visual review; overall catalog coverage remains `partial`.
