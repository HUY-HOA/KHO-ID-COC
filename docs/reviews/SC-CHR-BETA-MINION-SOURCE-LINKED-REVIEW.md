# Review Beta Minion special projectile source-linked export — chr_beta_minion.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/chr_beta_minion.sc`

## Source evidence

Two direct-source-field rows from `logic/projectiles` map to the same exact movie-clip ExportName:
- Row 168: `gargoyle2_special_projectile` → `slimeball_special`.
- Row 356: `gargoyleGiant_projectile` → `slimeball_special`.

The exact assetdata evidence is movie-clip row 6051, key `d470c95aefe64be0a2e99ce1b16c5588`.

Both logic rows retain their own source row/name, `globalId: null`, source field `SWF` and `direct_source_field` origin. No GlobalID was inferred or borrowed.

## Workflow and binary verification

Workflow [51428125533](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51428125533) — **SUCCESS**. Artifact [17701613398](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51428125533/artifacts/17701613398), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC container selected | 1 |
| Container size / SHA-256 | 18,124 bytes / `ab79debf35cae5f4508f7353cc10fcb656031e073f14a974a89f21f6f3e82a91` |
| SC header / parse | v6 / OK |
| Exact source-linked exports | 1/1 |
| Source evidence rows retained | 2/2 |
| GlobalIDs assigned | 0 |
| Rendered resources / sampled frames | 1 / 3 |
| Contact sheets | 1 |
| External SCTX dependencies | 4/4 verified |
| Dependency bytes | 100,808 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

All four textures passed exact canonical path, byte size and SHA-256 checks:
- `chr_beta_minion_0.sctx`: 16,530 bytes.
- `chr_beta_minion_1.sctx`: 15,384 bytes.
- `chr_beta_minion_2.sctx`: 1,850 bytes.
- `chr_beta_minion_3.sctx`: 67,044 bytes.

## Visual review

The contact sheet and all three PNGs were opened. The three frames contain the same small, dark, spiky spherical projectile. The PNGs are 26×26, 30×28 and 26×26 RGBA pixels, each with a non-empty alpha bounding box. The preview is technically visible but has very little visual detail at this scale.

Keep the item/image relationship under semantic review before using this sprite as an approved Beta Minion projectile image. SC-Studio 0.6.2 is an approximate offline renderer, not Titan Engine or Android game rendering; this preview does not establish the in-game scale, color or visual role.

## Integrity and limits

- Both source rows keep `globalId=null` and exact direct-source provenance.
- One exact ExportName was found and rendered in all three requested samples.
- The canonical asset remains `NEEDS_REVIEW`; Base/role remain UNKNOWN and no artwork mapping was promoted to VERIFIED.
- Source SC/SCTX bytes, manifests and runtime approvals were unchanged.

**Conclusion:** `chr_beta_minion.sc` passes SC v6 parsing, integrity and dependency checks. Its one source-linked projectile export has three non-empty but very small preview samples. Semantic artwork approval remains outstanding; overall catalog coverage remains `partial`.
