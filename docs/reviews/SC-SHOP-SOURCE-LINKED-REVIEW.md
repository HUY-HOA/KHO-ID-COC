# Review source-linked shop resource and shield icons without direct GlobalID

**Date:** 23/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/shop.sc`

## Source evidence

The exact `sc/shop.sc` path is referenced by 39 direct source-field rows in three logic tables. All rows have `identity_context.status=no_direct_global_id`; no GlobalID exists in these row contexts.

| Logic table | Source rows |
|---|---:|
| `logic/random_rewards` | 24 |
| `logic/resources` | 6 |
| `logic/shields` | 9 |
| **Total** | **39** |

The rows resolve to 24 unique exact movie-clip ExportNames. Multiple resource/reward rows intentionally reuse the same icon export. The preview evidence retains all 39 source rows rather than collapsing the provenance.

Representative exact TID links:
- `TID_GOLD` / `Gold` → `icon_gold_medium`.
- `TID_ELIXIR` / `Elixir` → `icon_elixir_medium`.
- `TID_DARK_ELIXIR` / `DarkElixir` → `icon_dark_elixir_medium`.
- `TID_SHOP_SHIELD_1D` / `Shield 1D` → `icon_shield_1`.
- `TID_SHOP_GUARD_2H` / `Guard 2H` → `icon_shield_4`.
- `TID_SHOP_MAGIC_SHIELD_1D` / `Magic Shield 1D` → `shield_standard_angle`.
- `TID_SHOP_LEGENDS_SHIELD_1D` / `Legend Shield 1D` → `shield_legend_angle`.

## Workflow and binary verification

Workflow [51382464556](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51382464556) — **SUCCESS**. Artifact [17682453442](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51382464556/artifacts/17682453442), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC containers selected | 1 |
| Container size / SHA-256 | 204,408 bytes / `e181fd9feaa9bb0b68531638b452d2315f5e989266437cbe12ec3cdad2a07852` |
| SC header / parser | v6 / OK |
| Exact external SCTX dependencies | 4/4 verified |
| Dependency bytes | 5,666,480 |
| Missing / unsupported external textures | 0 / 0 |
| Direct-source evidence rows retained | 39 |
| Unique source-linked exports | 24 |
| Exports found / rendered | 24/24 |
| Rendered frames / contact sheets | 24 / 1 |
| Parse / dependency / render failures | 0 / 0 / 0 |
| Direct GlobalID candidates claimed | 0 |
| No-GlobalID source-linked exports | 24 |
| GlobalIDs assigned to evidence | 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

The four exact external textures under `attachment-assets/files/sc/` passed path, size and SHA-256 checks.

## Visual preview review

The one generated contact sheet was opened. It contains resource icons for gold, elixir, dark elixir, builder/capital resources, ores, standard shields, guard and legend shields. No blank preview or obvious decode failure was observed.

This is a preview-image review only. It does not confirm all UI states, scale variants, language-specific layouts, store composition, or in-game rendering.

## Integrity and limits

- Every one of the 39 evidence rows remains `globalId: null`, `identityContextStatus=no_direct_global_id` and `referenceOrigin=direct_source_field`.
- Exact source table, row, field, Name/TID, movie-clip row/key and export name are retained.
- No anchor GlobalID is borrowed; continuation candidates are excluded by the code path.
- The 24 rendered exports are not automatically registered as VERIFIED artwork mappings. Canonical candidates remain `NEEDS_REVIEW`.
- No source bytes or runtime approvals were changed.

**Conclusion:** the current APK contains 24 exact, source-linked shop/resource/shield exports in `shop.sc`; all were rendered with their four external texture dependencies verified. This adds traceable resource/shop icon data without inventing GlobalIDs. It does not certify item artwork semantics or full archive completeness.
