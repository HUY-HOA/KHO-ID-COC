# Review environmental VFX source-linked exports — vfx_env.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/vfx_env.sc`

## Source evidence

Five exact direct-source-field rows from `logic/projectiles` point to `sc/vfx_env.sc`. All five have `identity_context.status=no_direct_global_id`, and the preview evidence preserves `globalId: null`, original source row, projectile name, `SWF` field and exact assetdata movie-clip tuple.

| Logic source row | Projectile | Exact ExportName |
|---:|---|---|
| 466 | `RevengeTowerProjectile1` | `vfx_revengetower_Projectile` |
| 467 | `RevengeTowerProjectile2` | `vfx_revengetower_Projectile_02` |
| 468 | `RevengeTowerProjectile3` | `vfx_revengetower_Projectile_03` |
| 496 | `Inferno Candle Projectile` | `vfx_hotcandle_fire_02` |
| 543 | `SpikyTowerProjectile` | `vfx_env_building_logspinner_Projectile` |

No GlobalID was inferred or borrowed.

## Workflow and binary verification

Workflow [51410043771](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51410043771) — **SUCCESS**. Artifact [17696620010](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51410043771/artifacts/17696620010), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 85,892 bytes / `ef98ba3854453aa4ae5e714acd3605e56e0c3c29ef2321775ec2d868844bcc90` |
| SC header / parse | v6 / OK |
| Exact no-GlobalID source exports | 5/5 |
| Source evidence rows retained | 5/5 |
| GlobalIDs assigned | 0 |
| Rendered resources / sampled frames | 5 / 15 |
| Contact sheets | 1 |
| External SCTX dependencies | 9/9 verified |
| Dependency bytes | 2,366,417 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

All nine external texture records passed exact catalog path, size and SHA-256 checks.

## Visual review

The one contact sheet was opened. It shows the hot-candle projectile/fire, the three Revenge Tower projectile variants and the Log Spinner projectile. The VFX sprites are small and/or highly transparent in the approximate offline renderer, but all five requested exports produced visible samples and the renderer reported no failure.

This is SC-Studio 0.6.2 approximate offline preview, not Titan Engine or Android game rendering. No judgment is made about exact in-game brightness, shader, blend mode or animation behavior.

## Integrity and limits

- All five source rows retain `globalId=null` and direct-source-field provenance.
- All five exact ExportNames were found and rendered.
- The canonical asset record remains `NEEDS_REVIEW`, with Base/role UNKNOWN. No artwork mapping was promoted to VERIFIED.
- Source SC/SCTX binaries, manifests and runtime approval were not changed.

**Conclusion:** `vfx_env.sc` has a successful read-only preview for five environment/projectile VFX exports with all nine external texture dependencies verified. The faintness of several sprites is a renderer/visual-review caveat, not a parse or render failure. Overall catalog coverage remains `partial`.
