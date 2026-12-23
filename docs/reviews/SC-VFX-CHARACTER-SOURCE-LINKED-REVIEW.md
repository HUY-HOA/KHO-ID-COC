# Review character VFX source-linked exports — vfx_character.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/vfx_character.sc`

## Source evidence

There are 15 exact direct-source-field rows in `logic/projectiles`, all with `identity_context.status=no_direct_global_id`. They link to 11 unique exact movie-clip ExportNames. All 15 evidence rows retain their original source row and projectile Name, `globalId: null`, source field `SWF`, direct-source origin, and exact assetdata row/key.

Distinct source rows include:
- `ps_chr_WizardAttack_Projectile` and its level 2–4 variants, plus the tower projectile variants → four exact `fx_chr_WizardAttack_Projectile_Lvl*` exports.
- `vfx_chr_gw_Fireball_lvl1` through `lvl3` → `vfx_chr_GW_Flames01` through `03`.
- `TurboStartProjectile` → `projectile_chr_mp_PowerPump`.
- `pet_sneezy_projectile_ShockWave` → `vfx_pet_sneezy_ShockWave_Projectile`.
- `GuardianRangedProjectile` → `vfx_chr_th18guardianRanged_Projectile`.
- `ddreversalcardprojectile` → `vfx_dd_reversalcard_card_projectile`.

No GlobalID was inferred from projectile names or from another row.

## Workflow and binary verification

Workflow [51408943031](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51408943031) — **SUCCESS**. Artifact [17695580431](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51408943031/artifacts/17695580431), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 165,604 bytes / `e06424bead2a45789e8de245f088f3a6d496d461fc7b979aff141eaf2c9f70f9` |
| SC header / parse | v6 / OK |
| Exact no-GlobalID source exports | 11/11 |
| Source evidence rows retained | 15/15 |
| GlobalIDs assigned to these rows | 0 |
| Rendered resources / frame samples | 11 / 33 |
| Contact sheets | 2 |
| External SCTX dependencies | 14/14 verified |
| Dependency bytes | 5,620,643 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

Each of the 14 external SCTX references was checked against the exact canonical path, byte size and SHA-256 recorded in the artwork registry.

## Visual preview review

Both contact sheets were opened and reviewed:
- The first shows the Town Hall 18 Guardian ranged projectile, Dragon Duke reversal-card projectile, Grand Warden flame VFX, Minion Prince power-pump projectile and Wizard attack projectile VFX.
- The second contains the Sneezy pet shockwave. Its sampled frames are very faint/highly transparent, but the renderer emitted all three samples without error. This subtle appearance is not counted as a missing or failed render.

The renderer is SC-Studio 0.6.2 approximate offline preview, not Titan Engine or Android game rendering. This review does not validate final in-game shader, blend mode, animation timing or runtime behavior.

## Integrity and limits

- All 15 no-GlobalID rows retain `globalId=null` and direct-source provenance.
- All 11 exact ExportNames were found and rendered.
- The SC asset's canonical registry record remains `NEEDS_REVIEW` with Base and role UNKNOWN. No artwork mapping was promoted to VERIFIED.
- Source SC/SCTX bytes, catalog manifests and runtime approvals were not changed.

**Conclusion:** `vfx_character.sc` has a successful read-only preview for 11 exact character/projectile VFX exports, with 15 source rows preserved and all 14 external SCTX dependencies verified. This is targeted coverage for one container, not runtime artwork approval; overall catalog coverage remains `partial`.
