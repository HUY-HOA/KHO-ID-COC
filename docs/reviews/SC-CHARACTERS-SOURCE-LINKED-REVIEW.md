# Review source-linked projectile and character exports without direct GlobalID

**Date:** 23/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/characters.sc`

## Exact source inventory

The path `sc/characters.sc` is referenced by 50 direct source-field rows, all with `identity_context.status=no_direct_global_id` and `reference_origin=direct_source_field`.

| Source table | Rows |
|---|---:|
| `logic/capital_projectiles` | 2 |
| `logic/projectiles` | 46 |
| `logic/village_objects` | 2 |
| **Total** | **50** |

Of the 50 source references:
- 48 rows have exact `assetdata.scindex/movie-clip` ExportName evidence.
- These resolve to 20 unique ExportNames; repeated projectile variants are retained as separate source-row evidence.
- Two source fields remain unresolved because the named exports are not present in the exact `characters.sc` movie-clip rows:
  - `logic/projectiles` row 208, `RollingLog` → `log_lvl1_run1`.
  - `logic/projectiles` row 486, `LoggerProjectile` → `logger_log_projectile_lvl1`.

No similar-looking export or filename was substituted for either unresolved name.

## Preview workflow

Workflow [51383334136](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51383334136) — **SUCCESS**. Artifact [17683487380](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51383334136/artifacts/17683487380), retained until 06/01/2027.

| Check | Result |
|---|---:|
| SC containers selected | 1 |
| Container size / SHA-256 | 59,056 bytes / `609d4b692b7d3c2023530b1fe7e498dce3990d020a2517e79ec105f80c4213ec` |
| SC header / parse | v6 / OK |
| External SCTX dependencies | 12/12 verified |
| Dependency bytes | 823,708 |
| Source evidence rows retained for exact exports | 48 |
| Unique exact source-linked exports | 20 |
| Exports found / rendered | 20/20 |
| Rendered frames / contact sheets | 46 / 2 |
| Missing / unsupported dependency / render failure | 0 / 0 / 0 |
| Direct GlobalID candidates | 0 |
| No-GlobalID source-linked exports | 20 |
| GlobalIDs assigned to evidence | 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

## Contact-sheet review

Both contact sheets were opened and reviewed. They show projectile sprite previews (arrows, bombs, spears, axes, pet projectiles and effects) and small character animation samples for `trader_idle1_2` and `strongman_idle1_2`. No blank sheet or obvious batch-wide decode failure was observed.

The small projectile sprites render at their natural preview scale and may appear as small marks on the overview sheet; this is not evidence of a broken file. Semantic identity, runtime appearance and animation timing still need game-level verification.

## Provenance rules and limits

- All 48 evidence records keep `globalId: null`, `identityContextStatus=no_direct_global_id` and `referenceOrigin=direct_source_field`.
- Exact table/row/Name, source field, movie-clip row/key and ExportName remain attached to each record.
- Two unresolved export names remain in the source audit; no fuzzy match, anchor GlobalID or substitute binary was introduced.
- All 20 previewed assets remain candidates for review, not VERIFIED canonical artwork mappings.
- Renderer is SC-Studio 0.6.2 offline preview, not Titan Engine or Android game runtime.

**Conclusion:** 20 exact projectile/character source-linked exports in `characters.sc` can be previewed with all 12 external SCTX dependencies verified. The two missing log-projectile names remain unresolved. This adds source-traceable content without inventing GlobalIDs or claiming full asset coverage.
