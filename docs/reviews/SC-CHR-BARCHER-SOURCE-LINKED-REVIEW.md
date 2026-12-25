# Review Builder Archer projectile source-linked export — chr_barcher.sc

**Date:** 24/12/2026  
**Repository:** HUY-HOA/KHO-ID-COC  
**Branch:** audit/complete-apk-extraction-gaps-2026-12-23  
**APK:** clash-of-clans-19.32.4.apk  
**Game-data fingerprint:** 19.32.2  
**Container:** attachment-assets/files/sc/chr_barcher.sc

## Source evidence

One direct-source-field row in logic/projectiles maps to one exact movie-clip ExportName:
- Row 286, Arrow_small_Barcher → barcher_arrow_small (movie-clip row 5796, key 2a2874deb8314b8b994b7e83af14cca3).

The evidence preserves the source row/name, globalId: null, source field SWF and direct-source origin. No GlobalID was inferred or borrowed.

## Workflow and binary verification

Workflow [51433497236](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51433497236) — **SUCCESS**. Artifact [17705331164](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51433497236/artifacts/17705331164), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 6,320 bytes / 1ef3afe359284562b9b3699a88c98fb45fb02eee5de6bccb57021597f46d5b57 |
| SC header / parse | v6 / OK |
| Exact no-GlobalID source export | 1/1 |
| Source evidence rows retained | 1/1 |
| GlobalIDs assigned | 0 |
| Rendered resources / frames | 1 / 1 |
| Contact sheets | 1 |
| External SCTX dependencies | 1/1 verified |
| Dependency bytes | 91,571 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

The external texture chr_barcher_0.sctx passed exact path, byte size and SHA-256 verification.

## Visual review and caveat

The contact sheet and PNG were opened. The exported image is only 9×20 RGBA pixels. It has a non-empty alpha bounding box, but the visible content is a very small arrow-like mark with little detail at the rendered scale.

Keep barcher_arrow_small marked VISUAL_REVIEW_REQUIRED for semantic identification and usable display scale. Do not approve it as the canonical Builder Archer arrow artwork based only on this small preview.

SC-Studio 0.6.2 is an approximate offline renderer, not Titan Engine or Android game rendering. The tiny output could be the intended projectile source or a transform/scale limitation of the offline renderer; this preview does not distinguish those possibilities.

## Integrity and limits

- The exact ExportName was found and rendered.
- The source row retains globalId=null and direct-source provenance.
- The canonical asset remains NEEDS_REVIEW; Base/role remain UNKNOWN and no artwork mapping was promoted to VERIFIED.
- Source SC/SCTX bytes, manifests and runtime approvals were unchanged.

**Conclusion:** chr_barcher.sc passes SC v6 parsing, integrity and dependency validation. Its one source-linked projectile export produces a non-empty but very small 9×20 preview. Semantic artwork approval remains outstanding; overall catalog coverage remains partial.
