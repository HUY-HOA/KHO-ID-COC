# Review scenery event source links with missing SC binaries — current APK 19.32.4

**Date:** 24/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**Game-data fingerprint:** `19.32.2`  
**Source APK:** `clash-of-clans-19.32.4.apk`  
**APK SHA-256:** `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`

## Exact source references

These three SC paths occur in `assets.scdb` metadata and direct logic source fields, but their exact binary records say `present_in_apk=false`, `stored_in_repository=false`, with no storage path and no binary SHA-256. The corresponding file is absent from the APK-derived asset inventory and repository storage. Therefore these containers cannot be parsed or rendered from this APK snapshot.

| Missing SC path | assets.scdb source row | UUID | Logic source rows | Exact movie-clip ExportNames |
|---|---:|---|---|---|
| `sc/scenery_barbarian_odyssey_dl_opt.sc` | 1156 | `4b18244b-f8dd-e6a2-f80e-7d5cf78f4262` | `logic/scenery_clickables` 16–22 (7); `logic/village_backgrounds` 381 (1) | `bo_clickable_a` through `bo_clickable_g` (7); background row has no exact export evidence |
| `sc/scenery_clickable_lny2025_dl_opt.sc` | 1222 | `4b18244b-2890-6a6c-88b4-d6d413e3b01a` | `logic/scenery_clickables` 7–11 (5) | `lny2025_clickable_a` through `lny2025_clickable_e` (5) |
| `sc/scenery_clickable_ttrpg_dl_opt.sc` | 1223 | `4b18244b-2c2a-736e-cca4-1cf825f6cab8` | `logic/scenery_clickables` 3–6 (4) | `ttrpg_clickable_a` through `ttrpg_clickable_d` (4) |

All 17 logic source rows above have `identity_context.status=no_direct_global_id`, `globalId=null` and `reference_origin=direct_source_field`. The 16 clickable rows have exact movie-clip name evidence in `assetdata.scindex/movie-clip`, but the container binary that would prove/render those exports is absent. The Barbarian Odyssey village-background row has no movie-clip export tuple and is metadata-only at both levels.

## Availability verification

For each UUID, the asset-key index resolves to its exact `assets/part-0002.json` record. The records state:
- `present_in_apk=false`;
- `stored_in_repository=false`;
- `storage_path=null`;
- `sha256=null`;
- `asset_type=SWF` and `is_bundle=false`.

The exact paths also do not occur in the APK inventory's by-path records. There are no corresponding standalone files in the current APK package. No SC v6 workflow was launched for these paths because no source bytes exist to validate.

## Recovery and integrity policy

These are genuine source-referenced but unavailable assets for the supplied build. Re-extracting the same APK cannot recover bytes that are absent from that APK. A future valid APK/build or authorized source archive containing the exact paths can close the gap.

Do not:
- create empty placeholder SC files;
- substitute a same-named or visually similar bundle;
- promote export-name metadata to a rendered image;
- invent GlobalIDs for the source logic rows.

The 17 logic rows, source paths, TIDs/Names, exact assetdata export names and three assets.scdb UUIDs remain queryable as metadata with `globalId=null`. No source bytes, canonical mapping or runtime approval changed.

**Conclusion:** the logic-to-export metadata exists for 16 clickables (plus one village-background SC reference without an export tuple), but all three SC bundle binaries are absent from the current APK and not stored. These are blocked by missing source bytes, not an extraction failure. Overall catalog coverage remains `partial`.
