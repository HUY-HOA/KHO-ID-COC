# Review Super Minion projectile and shadow source-linked exports — chr_super_minion.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/chr_super_minion.sc`

## Source evidence

Two direct-source-field logic rows in `logic/projectiles` link to three unique exact movie-clip ExportNames:
- Row 206, `super_gargoyle_projectile`:
  - `SWF` → `minion_rocket`;
  - `ShadowSWF` → `gargoyle_arrow_shadow`.
- Row 207, `super_gargoyle_projectile_big`:
  - `SWF` → `minion_rocket_big`;
  - `ShadowSWF` → `gargoyle_arrow_shadow`.

The assetdata matches are exact:
- `minion_rocket`: movie-clip row 10514, key `e7ebde3a84084e0fb13d906d417b1f6f`.
- `minion_rocket_big`: row 10515, key `786d4c9f70274a0cae8d66ffc14cc264`.
- `gargoyle_arrow_shadow`: row 10513, key `01696d5228da4d7582f093852185d8c0`.

All four evidence records preserve their logic source row, field, Name and exact movie-clip row/key. Every record keeps `globalId: null`; no GlobalID was inferred or borrowed.

## Workflow and binary verification

Workflow [51426195412](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51426195412) — **SUCCESS**. Artifact [17702696757](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51426195412/artifacts/17702696757), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 5,600 bytes / `508247a91200fa581af5cf4acbb7ae9f73c5647e4aa8df8f3587d27682257132` |
| SC header / parse | v6 / OK |
| Exact no-GlobalID source exports | 3/3 |
| Source evidence records retained | 4/4 |
| GlobalIDs assigned | 0 |
| Rendered resources / sampled frames | 3 / 3 |
| Contact sheets | 1 |
| External SCTX dependencies | 1/1 verified |
| Dependency bytes | 98,592 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / renderer-reported failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

The external texture `chr_super_minion_0.sctx` passed exact path, size and SHA-256 verification.

## Visual review

The contact sheet and all three PNGs were opened:
- `minion_rocket`: 10×19 RGBA pixels; non-empty alpha bounds and a visible narrow projectile.
- `minion_rocket_big`: 10×27 RGBA pixels; non-empty alpha bounds and a visible larger projectile.
- `gargoyle_arrow_shadow`: 17×16 RGBA pixels; non-empty alpha bounds, but maximum alpha is only 91/255, so the shadow appears very faint.

The two projectile previews are technically visible but small. The shadow is present but faint. Keep the shadow's semantic use under review; do not promote it to a verified artwork mapping based on this preview alone.

SC-Studio 0.6.2 is an approximate offline renderer, not Titan Engine or Android game rendering. No claim is made about exact in-game scale, composite placement, shader or shadow opacity.

## Integrity and limits

- The 3 exact ExportNames were found and rendered.
- All four source evidence records keep `globalId=null` and their distinct SWF/ShadowSWF field provenance.
- The canonical asset remains `NEEDS_REVIEW`; Base/role remain UNKNOWN and no artwork mapping was promoted to VERIFIED.
- Source SC/SCTX binaries, manifests and runtime approvals were unchanged.

**Conclusion:** `chr_super_minion.sc` passes SC v6 parsing, integrity and dependency checks. Two projectile exports and one shadow export have non-empty offline preview images. The projectile sprites are small, and the shadow is very faint, so semantic artwork approval remains outstanding. Overall catalog coverage remains `partial`.
