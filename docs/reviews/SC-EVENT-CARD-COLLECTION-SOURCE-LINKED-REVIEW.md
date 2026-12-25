# Review event card collection and chest exports — event_card_collection.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/event_card_collection.sc`

## Source evidence

There are 20 direct-source-field references to this exact SC path across two logic tables:
- `logic/collection_item_seasons`: 2 rows, Season 1 and Season 2 popup fields.
- `logic/random_reward_boxes`: 18 field references across 9 collection chest rows.

All 20 are no-direct-GlobalID source references. Their own logic row/name/TID/field provenance remains in the canonical logic-asset-link data; no GlobalID is inferred.

### Exact movie-clip evidence available

Eleven of the 20 source-field references have exact movie-clip evidence, corresponding to three unique ExportNames:
- `card_collection_event_popup_info_screen` — Season 1 `InfoPopupSWF`.
- `card_collection_s2_event_popup_info_screen` — Season 2 `InfoPopupSWF`.
- `card_chest_main` — nine collection chest `ChestSceneSWF` field references (including common, elixir, dark elixir, super, Builder Base, and Season 2 collection chests).

The other nine source-field references are `ChestSwf` fields on the same nine collection chest rows and have **no movie-clip export evidence** in the current assetdata cross-reference. They remain queryable as source metadata but were not rendered or substituted using `ChestSceneSWF`; these are distinct fields with distinct semantics.

## Workflow and binary verification

Workflow [51419596085](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51419596085) — **SUCCESS**. Artifact [17700006553](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51419596085/artifacts/17700006553), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 200,780 bytes / `7573abe2adeb2229f2fd22e4e4f779d570eb343eb390699bc47b714ec6d6604a` |
| SC header / parse | v6 / OK |
| Exact movie-clip evidence rows | 11 |
| Unique exact ExportNames | 3/3 |
| Rendered resources / sampled frames | 3 / 9 |
| Contact sheets | 1 |
| External SCTX dependencies | 5/5 verified |
| Dependency bytes | 8,974,656 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| No-GlobalID evidence rows | All retain `globalId=null` |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

All five external SCTX textures passed exact path, byte size and SHA-256 verification.

## Visual review

The contact sheet was opened:
- `card_chest_main` shows a detailed collection chest and its animation states.
- The Season 1 and Season 2 popup exports produce visible UI components (including chest icons and a red header/bar) in their early/middle samples. Their final sampled frame is transparent/empty, consistent with a possible fade or transition; this is not treated as a render failure.
- The popup previews appear partial on a grey renderer canvas. This is not a full UI composition or in-game screenshot.

SC-Studio 0.6.2 is an approximate offline renderer, not Titan Engine or Android game rendering. No claim is made that the popup UI is complete or semantically verified.

## Integrity and limits

- The 11 source rows with exact movie-clip evidence map to 3 unique exports and all render.
- The other 9 `ChestSwf` references have no exact movie-clip evidence and remain unresolved; they are not silently replaced by the associated `ChestSceneSWF` export.
- All source rows keep `globalId=null`; no GlobalID was inferred or borrowed.
- The canonical asset remains `NEEDS_REVIEW`; no artwork mapping was promoted to VERIFIED.
- Source SC/SCTX binaries, manifests and runtime approvals were unchanged.

**Conclusion:** `event_card_collection.sc` passes SC v6 parsing, integrity and dependency checks. Three exact popup/chest exports have been rendered from 11 source-linked rows. Nine separate `ChestSwf` source fields remain metadata-only because no movie-clip exports are recorded for them. Overall catalog coverage remains `partial`.
