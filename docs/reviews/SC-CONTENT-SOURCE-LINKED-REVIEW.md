# Review source-linked village objects — content.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/content.sc`

## Source evidence

The selected SC path has 15 exact direct-source-field evidence rows across:
- `logic/capital_village_objects`
- `logic/village_objects`

All 15 source rows have `identity_context.status=no_direct_global_id` and retain `globalId: null`. They map to 12 unique exact movie-clip ExportNames. Examples include:
- `BalloonBus` / `TID_BALLOON_BUS` → `balloon_bus1_broken`;
- `Shipyard` / `TID_VILLAGE_OBJECT_SHIP` → `northwestern_wreck`;
- `Shipyard2` / `TID_VILLAGE_OBJECT_SHIP` → `northwestern`;
- `Rowboat` and `Rowboat2` / `TID_VILLAGE_ROWBOAT` → the exact rowboat idle exports;
- `StageGateNext` and `StageGatePrev` retain their source TID and exact stage-gate exports.

No GlobalID was assigned or borrowed from another row.

## Workflow and binary verification

Corrected workflow [51408031478](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51408031478) — **SUCCESS**. Artifact [17692769281](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51408031478/artifacts/17692769281), retained until 06/01/2027.

The initial attempt [51407443772](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51407443772) rendered successfully but failed a validation assertion expecting a `TraderCharacter` row that does not belong to this container. The assertion was corrected to check the actual source TID `TID_VILLAGE_OBJECT_SHIP`; no data or rendering code was changed.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 29,856 bytes / `5df0c0660357793e3cbf9556f3ffff8e33f85b5314c43e3c1287d6910de701d6` |
| SC header / parse | v6 / OK |
| Exact no-GlobalID source exports | 12/12 |
| Source evidence rows retained | 15/15 |
| GlobalIDs assigned to these rows | 0 |
| Rendered resources / sampled frames | 12 / 22 |
| Contact sheets | 1 |
| External SCTX dependencies | 1/1 verified |
| Dependency bytes | 228,528 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

## Visual review

The one contact sheet was opened. It shows boat/shipyard objects, rowboats, stage gates, the Builder Base harbor and the balloon bus. No blank export tile or obvious render failure was observed.

This is an approximate SC-Studio 0.6.2 offline preview, not Titan Engine or Android game rendering. The sheet does not approve every visual-to-item relationship or certify in-game behavior.

## Integrity and limits

- All 15 evidence rows retain `globalId=null` and direct source-field provenance.
- All 12 exact source-linked exports were found and rendered.
- The canonical artwork registry was not promoted to VERIFIED; source bytes were unchanged and runtime approval was unchanged.

**Conclusion:** `content.sc` now has a successful source-linked preview for 12 exact village-object exports with 15 preserved no-GlobalID source rows. Overall archive coverage remains `partial`.
