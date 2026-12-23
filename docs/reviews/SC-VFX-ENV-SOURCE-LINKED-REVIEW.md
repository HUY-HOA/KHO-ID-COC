# Review environmental VFX source-linked exports — vfx_env.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/vfx_env.sc`

## Source evidence

Five exact direct-source-field rows in `logic/projectiles` have `identity_context.status=no_direct_global_id`. They map to five unique exact movie-clip ExportNames:

| Logic source row | Source Name | Exact ExportName | assetdata row |
|---:|---|---|---:|
| 466 | `RevengeTowerProjectile1` | `vfx_revengetower_Projectile` | 26098 |
| 467 | `RevengeTowerProjectile2` | `vfx_revengetower_Projectile_02` | 26099 |
| 468 | `RevengeTowerProjectile3` | `vfx_revengetower_Projectile_03` | 26100 |
| 496 | `Inferno Candle Projectile` | `vfx_hotcandle_fire_02` | 26078 |
| 543 | `SpikyTowerProjectile` | `vfx_env_building_logspinner_Projectile` | 26050 |

All rows preserve `globalId: null`, `identityContextStatus=no_direct_global_id`, direct source-field provenance, and the exact assetdata key. No GlobalID was inferred.

## Workflow and binary verification

Workflow [51410043771](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51410043771) — **SUCCESS**. Artifact [17696620010](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51410043771/artifacts/17696620010), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 85,892 bytes / `ef98ba3854453aa4ae5e714acd3605e56e0c3c29ef2321775ec2d868844bcc90` |
| SC header / parse | v6 / OK |
| Exact no-GlobalID source exports | 5/5 |
| Source evidence rows retained | 5/5 |
| GlobalIDs assigned to these rows | 0 |
| Rendered resources / sampled frames | 5 / 15 |
| Contact sheets | 1 |
| External SCTX dependencies | 9/9 verified |
| Dependency bytes | 2,367,417 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

All nine external SCTX entries passed exact canonical path, size and SHA-256 verification.

## Visual preview review

The contact sheet was opened. Visible previews include the three Revenge Tower projectile effects, Inferno Candle flame and Log Spinner projectile. Animation samples show multiple states of the same export. No blank tile or batch-wide rendering failure was observed.

The renderer is SC-Studio 0.6.2 approximate offline preview, not Titan Engine or Android game rendering. Visual appearance does not certify final in-game shader, blend mode, animation timing or exact gameplay behavior.

## Integrity and limits

- All five direct source rows retain `globalId=null`.
- All five exact ExportNames were found and rendered.
- The canonical registry entry remains `NEEDS_REVIEW` with Base and role UNKNOWN.
- No artwork mapping was promoted to VERIFIED; source SC/SCTX bytes and runtime approvals were unchanged.

**Conclusion:** `vfx_env.sc` has a successful read-only preview for five exact environmental VFX exports, preserving all five source rows and verifying all nine external SCTX dependencies. This closes the targeted preview for this one container only; overall catalog coverage remains `partial`.
