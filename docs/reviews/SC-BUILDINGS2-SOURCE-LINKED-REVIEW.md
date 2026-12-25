# Review Builder Base source-linked SC exports — buildings2.sc

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Container:** `attachment-assets/files/sc/buildings2.sc`

## Source evidence

The exact SC path has two independently valid reference sets:
1. 27 exact direct GlobalID-linked exports already in the direct-ID catalog.
2. 160 rows with `identity_context.status=no_direct_global_id`, each with `reference_origin=direct_source_field`, spanning four logic tables.

The no-GlobalID source rows resolve to 57 unique exact movie-clip ExportNames. All 160 evidence rows preserve `globalId: null`; their own source Name/TID/table/row/field provenance remains attached. The preview tool also retains all 27 direct GlobalID evidence rows without overwriting the no-ID rows.

The sets contain one shared export name; the union is therefore 83 unique source-linked exports, not 84.

## Workflow and binary verification

The first workflow attempt [51404656205](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51404656205) successfully parsed and rendered the container, but its validator incorrectly assumed that the selected SC had no direct GlobalID-linked exports. The report showed 27 valid direct-ID exports as well as the 57 no-ID source exports. The validator was corrected to test both namespaces separately.

Corrected workflow [51405068448](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51405068448) — **SUCCESS**. Artifact [17694145997](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51405068448/artifacts/17694145997), retained until 06/01/2027.

| Check | Result |
|---|---:|
| Canonical SC containers selected | 1 |
| Container size / SHA-256 | 256,960 bytes / `0420cc3fe04f99a0fcafcdf68b5fc730bfaf4b81344c0e5bcb5866bdf0d72ef6` |
| SC header / parse | v6 / OK |
| Direct GlobalID export names | 27/27 found |
| Direct GlobalID evidence rows | 27 with 27 distinct IDs |
| No-GlobalID source export names | 57/57 found |
| No-GlobalID evidence rows | 160/160 retained; all `globalId=null` |
| Unique source-linked exports rendered | 83/83 |
| Rendered resources / sampled frames | 83 / 149 |
| Contact sheets | 5 |
| External SCTX dependencies | 4/4 verified |
| Dependency bytes | 10,003,296 |
| Missing / unsupported dependencies | 0 / 0 |
| Parse / render failures | 0 / 0 |
| Source modified / artwork mappings created / runtime approval changed | No / 0 / No |

## Visual review

All five contact sheets were opened and reviewed at overview level. They contain Builder Base buildings and defenses (including Gem Mine, Multi Mortar, Mega Tesla, Guard Post, Crusher, Air Defense, Clock Tower and Lava Launcher), projectile sprites, and Builder Base Hall/builders-hut imagery. No blank sheet or obvious batch-wide render failure was observed.

This is a review of SC-Studio 0.6.2 approximate offline previews, not Titan Engine or Android runtime rendering. It does not approve every image's semantic mapping, level/form identity or in-game behavior.

## Integrity and limits

- Direct GlobalID rows remain distinct and retain their actual IDs.
- All no-GlobalID evidence remains `globalId: null`; no neighboring anchor ID was borrowed.
- All 83 unique matched exports were found/rendered; no exact source export remained missing in this selected container.
- Canonical artwork candidates remain `NEEDS_REVIEW`; no artwork mapping was promoted to VERIFIED.
- Source SC/SCTX bytes, catalog manifests and runtime approvals were not changed.

**Conclusion:** `buildings2.sc` is now covered by a successful read-only preview of both its direct GlobalID references and its exact source-field references without GlobalID. It contributes 57 additional source-linked export names while preserving all 160 no-ID source rows. This closes the targeted preview for this container only; overall catalog coverage remains `partial`.
