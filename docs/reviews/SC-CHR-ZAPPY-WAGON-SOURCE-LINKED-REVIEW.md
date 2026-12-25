# Review Zappy Wagon electrical projectile source-linked export — chr_zappy_wagon.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/chr_zappy_wagon.sc`

## Source evidence

One direct-source-field row in `logic/capital_projectiles` maps to one exact movie-clip ExportName:
- Row 55, `sparky_lightning_projectile` → `sparky_attack_projectile` (movie-clip row 10,392, key `0210807bc4f9408bafd7080346a7754f`).

The evidence preserves the source row/name, `globalId: null`, source field `SWF` and direct-source origin. No GlobalID was inferred or borrowed.

## Workflow and binary verification

Workflow [51432350781](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51432350781) — **SUCCESS**. Artifact [17702754674](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51432350781/artifacts/17702754674), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 60,864 bytes / `0b383aff4abefe82d9ad6a306ed8b4d8ebfd53d4cd7dc4d7450ea987fed7e793` |
| SC header / parse | v6 / OK |
| Exact no-GlobalID source export | 1/1 |
| Source evidence rows retained | 1/1 |
| GlobalIDs assigned | 0 |
| Rendered resources / sampled frames | 1 / 1 |
| Contact sheets | 1 |
| External SCTX dependencies | 1/1 verified |
| Dependency bytes | 3,004,476 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

The external texture `chr_zappy_wagon_0.sctx` passed exact path, byte size and SHA-256 verification.

## Visual review and caveat

The contact sheet and PNG were opened. The rendered output is a 113×40 RGBA electric projectile with non-empty alpha bounds. It appears as a thin, dark-blue lightning/electric streak. It is technically visible, but its low contrast makes it difficult to inspect at normal contact-sheet scale.

Keep its semantic artwork mapping under review until it can be compared with a trusted in-game reference or a runtime render. SC-Studio 0.6.2 is an approximate offline renderer, not Titan Engine or Android game rendering; the preview does not certify final in-game brightness, glow, blend mode or animation.

## Integrity and limits

- The exact ExportName was found and rendered.
- The source row retains `globalId=null` and direct-source provenance.
- The canonical asset remains `NEEDS_REVIEW`; Base/role remain UNKNOWN and no artwork mapping was promoted to VERIFIED.
- Source SC/SCTX bytes, manifests and runtime approvals were unchanged.

**Conclusion:** `chr_zappy_wagon.sc` passes SC v6 parsing, integrity and dependency checks. Its one source-linked electric projectile has a non-empty 113×40 preview, but the output is dark and thin, so semantic artwork approval remains outstanding. Overall catalog coverage remains `partial`.
