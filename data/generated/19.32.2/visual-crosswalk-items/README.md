# ID–2D–3D visual crosswalk

This directory is an item-oriented discovery index for game-data fingerprint **19.32.2** / APK build **19.32.4**.

## Coverage in this crosswalk

- **1,826** canonical item identities sourced from direct logic CSV GlobalIDs.
- **Six** separately sourced entities from `csv/3d`, adding 24 exact geometry/texture/normal/material references.
- **83** additional SCINDEX resource IDs:
  - 33 exact asset-container IDs from `csv/assets` (SC bundles such as `sc/buildings.sc`).
  - Two exact 2D texture-atlas IDs from `csv/assets`.
  - 48 3D environment IDs from `csv/3d_environment`, with 96 diffuse/specular PNG references to 71 unique texture files.
- 42 scenery references and one exact UI texture reference without a direct GlobalID remain separate in `unbound-visual-references.json`.

The current dataset has **1,915 records** and **3,684 source-to-asset links**. It is not a complete semantic artwork resolver.

## Exact source coverage checks

- All 1,472 `logic/skins` 3D references are represented in the candidate crosswalk.
- All 50 direct `logic/skins.Icon` SCTX references are represented.
- All 24 `csv/3d` references for six IDs are retained.
- All 35 visual `csv/assets` IDs map by exact GlobalID + source path to stored binaries with matching SHA-256.
- All 96 `csv/3d_environment` references map by exact source path to 71 stored PNGs; size and SHA-256 metadata match the source manifests.
- All new SCINDEX links preserve table, file, row, field, source value, asset path and SHA-256 provenance.

## Resource classes

- `2D`: a directly referenced image or texture resource.
- `3D`: model geometry, material, normal/diffuse/emission texture or environment texture used by 3D data.
- `ASSET_CONTAINER`: an SC bundle/container. It is not itself a verified screenshot or a single item artwork image.

Asset-container IDs and environment IDs are kept separate from the canonical building/troop/skin identities. Audio rows in `csv/assets` are intentionally not included in this visual crosswalk.

## Verification boundaries

`HASH_MATCHED_BY_CANDIDATE_GENERATOR` means the candidate builder matched a stored binary's size and SHA-256. `EXACT_PATH_AND_STORED_BINARY` means the direct source path resolved to a stored APK-derived binary with matching metadata. Neither status by itself proves visual meaning, item role, Base, level, form, or runtime renderability.

Every mapping remains `NEEDS_VISUAL_REVIEW` / `NOT_VERIFIED`. The canonical artwork registry still has zero verified item-to-artwork mappings and zero runtime approvals. The crosswalk therefore must not be treated as a runtime artwork allowlist.

## Known limitations

- 857/1,826 canonical item identities still have no direct visual candidate in the current logic crosswalk.
- 1,257/1,472 `logic/skins` 3D references are metadata-only; the corresponding binary is absent from this supplied APK snapshot.
- Some SWF/movie-clip, sound, texture and 3D dependencies are still absent or unresolved in the source APK snapshot.
- A source reference without a direct GlobalID is never attached to a nearby item by guesswork.
- Archive coverage remains `partial`; missing source assets cannot be fabricated from metadata.

See `manifest.json` for counts, chunks and source reports. The full GlobalID universe remains in `../global-id-index/`.


## Exact effect dependency layer

The separate `effect-globalid-dependencies.json` indexes exact source-field-to-GlobalID dependencies without pretending those references are image/model binaries:

- **2,374** exact unique GlobalID edges across `logic/characters`, `logic/spells`, `logic/skins` and `csv/3d`.
- **641** unique source GlobalIDs and **1,477** unique target GlobalIDs.
- Includes deploy/attack/hit/die, summons, abilities, skin triggers and 3D particle-effect dependencies.
- **0** unresolved named effect/particle references and **0** ambiguous exact-name matches in those source scopes.
- 1,124 control/configuration values (feature flags, delays, scale controls and numeric offsets) are excluded because they are not visual dependencies.
- Each edge retains source table/file/row/field/value, target table/source file/row/GlobalID and `NOT_APPROVED` render status.
- 300 projectile visual fields are mapped separately through exact projectile table names and exact movie-clip exports; 291 references still lack the corresponding SWF binary.

The match policy is strict case-sensitive Name equality. No fuzzy matching, substring matching, name normalization or guessed IDs. This layer describes dependencies only and does not assert that a target has a stored/renderable binary.


## Projectile visual export layer

The previous 300 unresolved projectile visual names are now matched through two exact source joins:

1. Exact case-sensitive `logic/skins` field value to `csv/skin_projectile_vis.Name`.
2. Exact case-sensitive pair `(SWF path, ExportName)` to `assetdata.scindex/movie-clip`.

Results:
- 300/300 projectile source references have a unique movie-clip export record.
- 134 source GlobalIDs, 225 unique projectile visual names, 217 unique movie-clip exports and 132 SC containers.
- 9 references point to stored SWF binaries in two bundles.
- 291 references point to missing binaries in 130 bundles; these are exact metadata links only, not downloadable/renderable art.
- Zero ambiguous export matches.

See `projectile-visual-export-dependencies/manifest.json` and `part-0001.json`. The absent SWF bundles are not reconstructed from export names or payload metadata.

## Items without direct artwork candidates

The 857 canonical records that have no direct visual candidate are classified in `no-direct-visual-candidate-audit.json` rather than all being described as missing images:

- 500 `experience_levels` rows are numeric progression data, not visual entities.
- 118 `expendable_combat_items` rows have no direct visual asset field.
- 110 `skins` have no direct asset path in their source record.
- 91 records across characters/spells/skins have 152 exact effect GlobalID dependencies but no direct item artwork binary reference.
- 8 collection-rarity records include four UI counter export names without a source container path and four with no visual export reference.
- Remaining direct no-visual statuses are recorded per GlobalID with source references and explanation.

These categories are not interchangeable: effect dependencies and UI export names are not verified artwork mappings.

## Rarity counter exports resolved

Four previously unresolved collection-rarity GlobalIDs now have exact 2D UI export candidates:

- `127000004` CommonEquipment → `card_counter_equipment_common`
- `127000005` EpicEquipment → `card_counter_equipment_epic`
- `127000006` Pets → `card_counter_pets`
- `127000007` Heroes → `card_counter_heroes`

All four export names match exactly one movie-clip record in `sc/event_card_collection.sc`; the SC container is stored in the APK archive and its SHA-256/size are recorded. The individual payload offsets, sizes and SHA-256 hashes are preserved in the candidate links. These four items are no longer included among the 857 no-direct-visual-candidate identities; the remaining count is 853.

Their mapping status remains `NOT_VERIFIED` pending visual review of the actual export payloads.

## Particle-effect emitter dependencies

`particle-emitter-globalid-dependencies.json` records the exact `Emitter` field dependencies from the particle-effect table to the supplied `particle_emitters_logic` SCINDEX records:

- 1,474 source Emitter references across 1,474 particle-effect GlobalIDs.
- 2 exact case-sensitive emitter-name → GlobalID links (one target GlobalID).
- 1,472 emitter references have no exact target Name with a direct GlobalID in the supplied SCINDEX rows.
- Zero ambiguous exact matches.

The unresolved names are preserved as raw values with source row, effect GlobalID and array position. No spelling normalization or fuzzy matches are attempted. This is a metadata dependency report, not a 3D binary inventory.
