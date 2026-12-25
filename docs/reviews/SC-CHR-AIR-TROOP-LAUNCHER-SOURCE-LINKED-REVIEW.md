# Review Air Troop Launcher projectile source-linked export — chr_air_troop_launcher.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/chr_air_troop_launcher.sc`

## Source evidence

Four direct-source-field rows from `logic/projectiles` map to one exact movie-clip ExportName:
- Row 492: `Air Troop Launcher Barrel1`;
- Row 493: `Air Troop Launcher Barrel2`;
- Row 494: `Air Troop Launcher Barrel3`;
- Row 495: `Air Troop Launcher Barrel4`;
- all four use `SWF` and resolve to `sm_air_troop_launcher_projectile_lvl1` (movie-clip row 5013, key `3dad56c7f4844689a744b376c3f7a841`).

Each evidence row retains its own source row and Name, `globalId: null`, `logic/projectiles` table and direct-source-field origin. No GlobalID was inferred or borrowed.

## Workflow and binary verification

Workflow [51427105408](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51427105408) — **SUCCESS**. Artifact [17703326063](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51427105408/artifacts/17703326063), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 47,160 bytes / `1d9b824c083616844a570fde55901e579e18e7fadaaded60d387dae231b54da9` |
| SC header / parse | v6 / OK |
| Exact source-linked ExportNames | 1/1 |
| Source evidence rows retained | 4/4 |
| GlobalIDs assigned | 0 |
| Rendered resources / sampled frames | 1 / 3 |
| Contact sheets | 1 |
| External SCTX dependencies | 4/4 verified |
| Dependency bytes | 2,665,586 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

All four external textures passed exact catalog path, byte size and SHA-256 checks:
- `chr_air_troop_launcher_0.sctx`: 171,405 bytes.
- `chr_air_troop_launcher_1.sctx`: 191,274 bytes.
- `chr_air_troop_launcher_2.sctx`: 204,359 bytes.
- `chr_air_troop_launcher_3.sctx`: 2,098,548 bytes.

## Visual review

The contact sheet and three PNG samples were opened. All three frames show the Air Troop Launcher projectile: a small crate/barrel carried by red balloons. The images are 40×79–80 RGBA pixels, all with non-empty alpha bounds. No blank frame or obvious decode failure was observed.

SC-Studio 0.6.2 is an approximate offline renderer, not Titan Engine or Android game rendering. This review does not certify exact in-game scale, physics, shadow, shader or animation timing.

## Integrity and limits

- All four source rows keep `globalId=null` and exact direct-source provenance.
- The one exact ExportName was found and rendered in all three requested samples.
- The canonical asset remains `NEEDS_REVIEW`; Base/role remain UNKNOWN and no artwork mapping was promoted to VERIFIED.
- Source SC/SCTX bytes, manifests and runtime approvals were unchanged.

**Conclusion:** `chr_air_troop_launcher.sc` passes SC v6 parsing, integrity and dependency validation. Its one projectile export is linked to all four logic rows and has three visible preview samples. Overall catalog coverage remains `partial`.
