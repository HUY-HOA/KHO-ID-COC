# Review Apprentice Warden projectile source-linked exports — chr_apprentice_warden.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/chr_apprentice_warden.sc`

## Source evidence

Two direct-source-field rows from `logic/projectiles` map to two distinct exact movie-clip ExportNames:
- Row 249, `ApprenticeWarden_small` → `apprentice_warden_projectile` (movie-clip row 5059, key `f32d0224c26a47e485c29fd7f1898e83`).
- Row 250, `ApprenticeWarden_small2` → `apprentice_warden_projectile_lvl3` (movie-clip row 5060, key `d19292be38834d6c86f60b93fdc8ec96`).

Both rows preserve their own source row/name, `globalId: null`, `SWF` field and direct-source-field origin. No GlobalID was inferred or borrowed.

## Workflow and binary verification

Workflow [51429000093](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51429000093) — **SUCCESS**. Artifact [17704070634](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51429000093/artifacts/17704070634), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 19,264 bytes / `d97db50e5fae0a0d045f1ec8d6c48d4ad419d7d276cda2bc435016391a2121a7` |
| SC header / parse | v6 / OK |
| Exact no-GlobalID source exports | 2/2 |
| Source evidence rows retained | 2/2 |
| GlobalIDs assigned | 0 |
| Rendered resources / sampled frames | 2 / 6 |
| Contact sheets | 1 |
| External SCTX dependencies | 2/2 verified |
| Dependency bytes | 165,128 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

Both external SCTX textures passed exact canonical path, byte size and SHA-256 checks:
- `chr_apprentice_warden_0.sctx`: 18,875 bytes.
- `chr_apprentice_warden_1.sctx`: 146,253 bytes.

## Visual review and caveat

The contact sheet and all six PNG samples were opened. Both exports produced three frames and have non-empty alpha bounds, but the visible projectiles are extremely small: approximately 6–9 pixels in each PNG. They appear as tiny colored points at the offline-rendered scale, not as detailed, readily identifiable projectile artwork.

Keep both source-linked previews marked **VISUAL_REVIEW_REQUIRED** for semantic identification and usable display scale. Do not approve them as representative artwork solely because the renderer completed successfully.

SC-Studio 0.6.2 is an approximate offline renderer, not Titan Engine or Android game rendering. The tiny output may reflect the source export's intended in-game transform/scale or a renderer limitation; this preview does not distinguish those possibilities.

## Integrity and limits

- Both exact ExportNames were found and rendered; both source rows keep `globalId=null`.
- All 6 animation samples were emitted with no parse, dependency or renderer-reported failure.
- The visual output is too small for confident semantic identification and requires a separate visual review.
- The canonical asset remains `NEEDS_REVIEW`; Base/role UNKNOWN; no artwork mapping promoted to VERIFIED.
- Source SC/SCTX bytes, manifests and runtime approvals were unchanged.

**Conclusion:** `chr_apprentice_warden.sc` passes SC v6 parsing, integrity and dependency validation, and produces two source-linked projectile previews. Their 6–9 pixel appearance is too small for artwork approval; keep both unresolved for visual use. Overall catalog coverage remains `partial`.
