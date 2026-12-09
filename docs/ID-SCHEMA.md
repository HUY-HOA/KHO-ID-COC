# ID catalog schema

Generated data is versioned under \`data/generated/<game-data-version>/\`. The current source is APK build \`19.32.4\`; the embedded game-data fingerprint is \`19.32.2\`. These versions are recorded separately.

## Source game data and IDs

- \`tables/\`: decoded CSV tables, retaining source headers, row values, and row indexes.
- \`all-id-records/\` and \`id-index/\`: records and identifier-like values grouped by source table and row.
- \`global-id-index/\`: deduplicated game GlobalID values and their source references.
- \`assets-scdb/\`: decoded SQLite asset registry. Its \`meta\` table retains \`path\`, \`assetFilename\`, \`assetType\`, \`shortid\`, \`uuid\`, parent, format, and source row.
- \`scindex-catalog/\`: independently decoded SCINDEX tables and per-file status.

GlobalID, asset ShortID, and asset UUID are three different identifier namespaces. Never substitute one for another. ShortID and UUID are keys for asset-registry entries; GlobalID identifies a game entity.

## Physical assets

### \`2d-assets/files/\`

Stores the 317 files in the APK's direct 2D/UI asset bucket, preserving relative paths and SHA-256. It includes PNG, SCTX, SI, SC, and JSON files. These formats have different roles:

- PNG: raster images.
- SCTX: Supercell texture resource.
- SI: icon/vector-style source.
- SC: container of exported game graphics or UI elements.
- JSON: UI layout, timeline, or schema data; not necessarily an image.

### \`attachment-assets/files/\`

Stores the payloads from the APK's 2,803 hash-named \`.scattachment\` packages. Their headers contain the original source path. The extraction keeps the payload and strips only the wrapper header, then writes the file under that original path.

The current APK yielded 1,122 visual/container payloads: 781 SCTX and 341 SC, about 535.8 MB. Each entry records the hashed attachment path, original source path, payload size, payload SHA-256, full attachment SHA-256, and CRC32. This folder is essential: many game graphics are delivered as attachments rather than as ordinary files directly under \`assets/\`.

A \`.sc\` file may contain many named exports. The map records the container path and the export name separately. It does not pretend that each export is an independent PNG.

### \`3d-assets/sc3d/\`

Stores 631 raw files found directly under APK \`assets/sc3d/\`: 422 GLB models, 138 SCTX resources, and 71 PNG companions. Every file has a source path, size, and SHA-256.

### \`registry-assets/files/\`

Stores 36 additional standalone files named by \`assets.scdb\` that were embedded in the APK outside the direct 2D/3D directories: 31 audio files and 5 runtime/effect/data files. They are kept separate from image and model folders.

### \`apk-assets/\`

The full APK path inventory. It records direct entries and the base-attachment header index, including each attachment's hashed archive member and original embedded source path. Audio attachments are indexed here even though they are not extracted into the visual-asset directories.

## Unified \`asset-map/\`

This is the lookup layer applications should use:

- \`assets/\`: asset-registry records, including ShortID, UUID, type, source path, source row, and physical availability.
- \`by-short-id/\`, \`by-uuid/\`, and \`by-path/\`: reverse indexes for asset lookup.
- \`game-entities/\`: logic-table entity rows and their asset references.
- \`by-global-id/\`: GlobalID-to-entity lookup.
- \`references/\`: individual reference fields, original row, value, container, export name, match method, matched asset keys, and status.
- \`mapping-rules.json\`: identifier namespace and exact matching rules.

### Lookup procedure

1. Resolve a game entity by GlobalID in \`asset-map/by-global-id/\`.
2. Read its references and asset keys.
3. Resolve a ShortID, UUID, or path using the corresponding reverse index.
4. Read the asset record's \`storage_path\`. Open it under \`data/generated/19.32.2/\` only when \`stored_in_repository=true\`.
5. For a container export, use its \`container_reference\` and \`export_name\` together. Open the SC container with an SC-compatible renderer; the export is not a separate file unless it has been independently extracted.

Matching uses exact normalized paths, exact container/export pairs, and exact basenames only. Continuation level rows may inherit the preceding row's explicit container path within the same named entity. No fuzzy, substring, community, or guessed ID matches are used. Unresolved references remain visible in the map for audit.

Availability fields are distinct:
- \`present_in_apk\`: an exact file or base-attachment source path exists in the supplied APK.
- \`stored_in_repository\`: the corresponding payload was extracted and committed into one of the asset directories.
- \`storage_path\`: repository-relative path to that extracted payload; null when no extracted file exists.

## Current coverage and known gap

For the supplied APK, 144/144 CSV tables decode, the assets.scdb table decodes, and 20/21 SCINDEX files decode. The remaining \`data/assetdata.scindex\` is retained but unresolved because its header row count and physical payload disagree. It is not used to invent IDs.

The current asset map has 7,408 asset records, 2,105 stored binary asset records, 357 distinct ShortIDs, and 6,515 UUIDs. It indexes 14,123 game asset references: 13,989 exact matches (99.05%) and 134 unresolved references. Unresolved references remain marked rather than being guessed.

Some asset-registry entries describe on-demand or externally delivered resources that are not embedded as standalone files in this APK. Those remain metadata-only. The catalog covers this APK build and its embedded game-data version; it does not claim to contain every historical version or every server-delivered resource.
