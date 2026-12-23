# Review Lavaloon projectile source-linked exports — chr_lavaloon.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/chr_lavaloon.sc`

## Source evidence

The exact container path is referenced by 26 rows in `logic/projectiles`. They resolve to two unique exact movie-clip ExportNames:
- `lavaloon_pup_projectile` — source rows 287 (`Lavaloon Pup Projectile`) and 342 (`GW_Lavaloon Pup Projectile`).
- `lavaloon_sour_ground_crack` — source rows 273–279 (`LavaloonProjectile1` through `LavaloonProjectile7`).

All 26 evidence rows retain their own source row/name and `globalId: null`; the rows are not collapsed even where they share one exact ExportName.

## Workflow and binary verification

Workflow [51410874027](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51410874027) — **SUCCESS**. Artifact [17696130887](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51410874027/artifacts/17696130887), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 16,704 bytes / `0494211ea468f98c7704806f1dbb571cddcd42888dd19b82e62e703b8a72b1c1` |
| SC header / parse | v6 / OK |
| Exact source-linked exports | 2/2 |
| Source evidence rows retained | 26/26 |
| GlobalIDs assigned | 0 |
| Rendered resources / sampled frames | 2 / 4 |
| Contact sheets | 1 |
| External SCTX dependencies | 1/1 verified |
| Dependency bytes | 681,109 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / renderer failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

The external texture `chr_lavaloon_0.sctx` passed exact catalog path, size and SHA-256 verification.

## Visual review and unresolved-looking output

The contact sheet was opened. The `lavaloon_sour_ground_crack` export has three sampled frames showing a progression from a faint streak to a small ground-crack/impact effect.

The second export, `lavaloon_pup_projectile`, technically produced a PNG, but the output file is only **5×5 RGBA pixels with an empty alpha bounding box**. It appears visually blank. This is not a parser or renderer-reported failure, but the image is not usable as verified artwork. Keep this source-linked export as **VISUAL_REVIEW_REQUIRED / unresolved display**, do not promote it to a usable image mapping, and do not infer a replacement from another asset.

SC-Studio 0.6.2 is an approximate offline renderer, not Titan Engine or Android game rendering. The transparent result could be an empty/placeholder source export or a limitation of the offline renderer; the available evidence does not distinguish those possibilities.

## Integrity and limits

- All 26 logic rows retain `globalId=null` and their exact source provenance.
- Both exact ExportNames are present in the SC bundle and the workflow reported 2/2 matched, but only the ground-crack export has visible non-empty image samples.
- `lavaloon_pup_projectile` remains a visual-review gap despite technical render completion.
- The canonical SC asset remains `NEEDS_REVIEW`; no artwork mapping was promoted to VERIFIED.
- No source SC/SCTX bytes, manifests or runtime approvals were changed.

**Conclusion:** `chr_lavaloon.sc` passes SC v6 parsing, integrity and dependency validation. Its ground-crack export has a usable offline preview; the Lavaloon Pup projectile export yields a fully transparent 5×5 image and must remain unresolved for visual use. Overall catalog coverage remains `partial`.
