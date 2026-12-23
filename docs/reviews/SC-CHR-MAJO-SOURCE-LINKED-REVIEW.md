# Review Majo witch-spirit and courier projectile exports — chr_majo.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/chr_majo.sc`

## Source evidence

Two direct-source-field rows from `logic/projectiles` map to two distinct exact movie-clip ExportNames:
- Row 329, `Witch_spirit_Jump1` → `witchsprite_idle1_1` (movie-clip row 8633, key `3d88c0f011fd4befb321aa0bb6ec38e8`).
- Row 330, `Courier Projectile` → `courier_projectile` (movie-clip row 8625, key `49579cf713e2416081cda455976122f0`).

Both evidence records preserve their source row/name, `globalId: null`, `SWF` field and direct-source origin. No GlobalID was inferred or borrowed.

## Workflow and binary verification

Workflow [51429855003](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51429855003) — **SUCCESS**. Artifact [17703816583](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51429855003/artifacts/17703816583), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 18,580 bytes / `32ed977ccb85c356ba019d120ea9805692eda4c9284e7a7075e067d8a13f807f` |
| SC header / parse | v6 / OK |
| Exact no-GlobalID source exports | 2/2 |
| Source evidence rows retained | 2/2 |
| GlobalIDs assigned | 0 |
| Rendered resources / sampled frames | 2 / 4 |
| Contact sheets | 1 |
| External SCTX dependencies | 1/1 verified |
| Dependency bytes | 418,677 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

The external texture `chr_majo_0.sctx` passed exact canonical path, byte size and SHA-256 verification.

## Visual review

The contact sheet and all four PNG samples were opened:
- `witchsprite_idle1_1` has three 44×45 RGBA animation frames, showing a small magenta/purple spirit-like projectile with a visible glow.
- `courier_projectile` has one 54×57 RGBA frame, showing a small blue/cyan courier projectile with a visible glow.
- All samples have non-empty alpha bounds; no blank image or decode failure was observed.

The sprites are legible in the contact sheet but remain small. SC-Studio 0.6.2 is an approximate offline renderer, not Titan Engine or Android game rendering. This does not prove exact in-game scale, animation timing, shader or composite behavior.

## Integrity and limits

- Both exact ExportNames were found and rendered.
- Both source rows retain `globalId=null` and exact direct-source provenance.
- The canonical asset remains `NEEDS_REVIEW`; Base/role remain UNKNOWN and no artwork mapping was promoted to VERIFIED.
- Source SC/SCTX bytes, manifests and runtime approvals were unchanged.

**Conclusion:** `chr_majo.sc` passes SC v6 parsing, integrity and dependency checks. Its witch-spirit and courier projectile exports have visible non-empty previews. Semantic artwork approval remains outstanding; overall catalog coverage remains `partial`.
