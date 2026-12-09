# APK asset archive and lookup

The authoritative generated catalog is under `data/generated/19.32.2/` for APK build `19.32.4`.

## Directories

| Directory | Purpose |
|---|---|
| `2d-assets/files/` | Raw 2D/UI assets extracted from the APK, with original relative paths. |
| `3d-assets/sc3d/` | Raw 3D model and companion files extracted from the APK. |
| `asset-map/` | Unified mapping between asset metadata, ShortID, UUID, game GlobalID and stored files. |
| `assets-scdb/` | Decoded asset registry from the APK's assets.scdb. |
| `tables/logic/` | Game entities and source references, including buildings, troops, heroes, pets, skins and scenery. |
| `global-id-index/` | Deduplicated game GlobalID index. |
| `apk-assets/` | Complete APK path inventory and extraction manifests. |

## Lookup examples

- By GlobalID: read `asset-map/by-global-id/manifest.json`, then its listed chunks.
- By ShortID: read `asset-map/by-short-id/manifest.json`.
- By UUID: read `asset-map/by-uuid/manifest.json`.
- By filename/path: read `asset-map/by-path/manifest.json`.
- To load an actual extracted 2D image or UI source, resolve `storage_path` from `asset-map/assets/` and open the file under the version root.
- To load an actual GLB model, resolve `storage_path` under `3d-assets/sc3d/`.

Every mapping record keeps the source table and row where applicable. Check `present_in_apk` and `stored_in_repository` before trying to load the binary. They are intentionally separate: a registry record can describe an on-demand resource that is not embedded in this APK.

## Format distinctions

The 2D/UI directory includes PNG and SCTX image/texture resources plus SI vector/icon sources, SC containers and JSON UI definitions. Only PNG is directly a conventional raster image format in that set; SCTX and SI require a compatible decoder/renderer.

The 3D directory includes GLB model files and SCTX/PNG companion resources. The current APK does not embed every asset referenced by assets.scdb, so the metadata map can be larger than the stored binary collection.
