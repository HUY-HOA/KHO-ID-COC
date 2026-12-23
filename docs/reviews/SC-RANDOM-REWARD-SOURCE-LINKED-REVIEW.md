# Review random reward chest source-linked exports — random_reward.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/random_reward.sc`

## Source evidence

Five exact direct-source-field rows from `logic/random_reward_boxes` map to two unique ExportNames:
- Rows 253–255: `HeroOreChestCommon`, `HeroOreChestRare`, `HeroOreChestEpic` → `ore_chest_main` via `ChestSwf`.
- Rows 334 and 337: `StarBonusChestSmall`, `StarBonusChestLarge` → `starbonus_reward_main` via `ChestMainSWF`.

All five rows preserve their individual source row/name and `globalId: null`; no GlobalID was inferred or borrowed.

## Workflow and binary verification

Workflow [51420453402](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51420453402) — **SUCCESS**. Artifact [17699877014](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51420453402/artifacts/17699877014), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 1,288,736 bytes / `8ec1d41ef7a5c17d750c8a8af6bfdc274b258820c7b8884d4b8fea8fac2bd498` |
| SC header / parse | v6 / OK |
| Exact source-linked exports | 2/2 |
| Source evidence rows retained | 5/5 |
| GlobalIDs assigned | 0 |
| Rendered resources / sampled frames | 2 / 6 |
| Contact sheets | 1 |
| External SCTX dependencies | 3/3 verified |
| Dependency bytes | 15,608,656 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / renderer-reported failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

All three external SCTX textures passed exact path, byte size and SHA-256 checks.

## Visual review and animation caveat

The contact sheet and all six exported PNGs were opened:
- `starbonus_reward_main` shows a detailed Star Bonus chest/table scene in all three sampled frames.
- `ore_chest_main` shows a visible chest icon in its first sample. Its middle and final sampled PNGs are 1,202×626 RGBA images with empty alpha bounding boxes. The workflow renderer did not report a failure, but those two samples are visually empty.

Keep `ore_chest_main` marked **VISUAL_REVIEW_REQUIRED** for animation/display completeness. The available evidence does not distinguish an intentional empty timeline/fade state from an offline-renderer limitation. Do not use the blank samples as verified artwork or substitute guessed assets.

SC-Studio 0.6.2 is an approximate offline renderer, not Titan Engine or Android game rendering. No claim is made that the blank Ore Chest samples reflect the live game animation.

## Integrity and limits

- Both exact source-linked ExportNames were found and generated; all five source rows keep `globalId=null`.
- `starbonus_reward_main` has visible output in all three samples.
- `ore_chest_main` has one visible sample and two transparent samples; its visual completeness remains unresolved despite technical render completion.
- The canonical asset remains `NEEDS_REVIEW`; Base/role UNKNOWN, no artwork mapping promoted to VERIFIED.
- Source SC/SCTX bytes, manifests and runtime approvals were unchanged.

**Conclusion:** `random_reward.sc` passes SC v6 parsing, integrity and dependency checks; two exact reward chest exports are linked to five source rows. Star Bonus imagery is visibly rendered, while Ore Chest animation samples 2–3 remain a visual-review gap. Overall catalog coverage remains `partial`.
