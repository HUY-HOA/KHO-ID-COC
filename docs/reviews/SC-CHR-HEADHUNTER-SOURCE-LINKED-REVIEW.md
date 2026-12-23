# Review Headhunter card source-linked export — chr_headhunter.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/chr_headhunter.sc`

## Source evidence

Five direct-source-field rows from `logic/projectiles` map to one exact movie-clip ExportName:
- Rows 202–205: `Headhunter_Card_lvl1` through `Headhunter_Card_lvl4`.
- Row 535: `HeadhunterTower Card lvl4 Backup`.
- All five resolve to `card_lvl1` in `assetdata.scindex/movie-clip`.

All five source rows retain their own source Name/row, `globalId: null`, source field `SWF` and direct-source provenance. No GlobalID was inferred or borrowed.

## Workflow and binary verification

Workflow [51418806173](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51418806173) — **SUCCESS**. Artifact [17699910911](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51418806173/artifacts/17699910911), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 23,760 bytes / `2c0834b7573e8c5fb2c622e0dbfb3fd0ca97d19461c5cd527f95caeff83df109` |
| SC header / parse | v6 / OK |
| Exact source-linked exports | 1/1 |
| Source evidence rows retained | 5/5 |
| GlobalIDs assigned | 0 |
| Rendered resources / sampled frames | 1 / 3 |
| Contact sheets | 1 |
| External SCTX dependencies | 6/6 verified |
| Dependency bytes | 370,285 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

All six external textures passed exact canonical path, byte size and SHA-256 checks.

## Visual review

The contact sheet was opened. Three samples show the `card_lvl1` image. Each PNG is 14×14 RGBA pixels with a non-empty alpha bounding box, so the renderer produced visible pixels rather than a fully transparent tile. The sprite is extremely small in this preview and needs semantic review before it can be used as an approved Headhunter card image.

SC-Studio 0.6.2 is an approximate offline renderer, not Titan Engine or Android game rendering. This review does not establish how the card is scaled/composed in the live UI.

## Integrity and limits

- All five source rows retain `globalId=null` and exact direct-source provenance.
- The exact ExportName was found and rendered in all three requested samples.
- The canonical asset remains `NEEDS_REVIEW`; Base/role remain UNKNOWN and no artwork mapping was promoted to VERIFIED.
- Source SC/SCTX bytes, manifests and runtime approvals were unchanged.

**Conclusion:** `chr_headhunter.sc` passes SC v6 parsing, integrity and dependency checks. One exact card export is linked to five source rows and has three non-empty but very small preview samples. Keep semantic artwork use under review; overall catalog coverage remains `partial`.
