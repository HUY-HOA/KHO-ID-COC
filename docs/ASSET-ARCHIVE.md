# APK asset archive and lookup

The current catalog is under \`data/generated/19.32.2/\`, extracted from APK build \`19.32.4\`.

## Directories

| Directory | Contents and use |
|---|---|
| \`2d-assets/files/\` | Direct 2D/UI files from the APK: PNG, SCTX, SI, SC, and JSON. |
| \`attachment-assets/files/\` | 1,122 extracted payloads from hash-named base attachments, stored under their original source paths: 781 SCTX and 341 SC. |
| \`3d-assets/sc3d/\` | 631 direct 3D assets: 422 GLB models, 138 SCTX resources, and 71 PNG companions. |
| \`registry-assets/files/\` | 36 additional standalone registry assets: audio and runtime/effect/data resources. |
| \`asset-map/\` | Unified lookup across GlobalID, ShortID, UUID, source path, and stored files. |
| \`assets-scdb/\` | Decoded asset registry from \`assets.scdb\`. |
| \`tables/logic/\` | Source game entities and their visual/export references. |
| \`global-id-index/\` | Deduplicated game GlobalID values. |
| \`apk-assets/\` | APK inventory, including base-attachment hash names and their embedded source paths. |

## Lookup examples

- By game entity: \`asset-map/by-global-id/\`.
- By asset ShortID: \`asset-map/by-short-id/\`.
- By asset UUID: \`asset-map/by-uuid/\`.
- By original asset path or filename: \`asset-map/by-path/\`.
- By row and reference audit: \`asset-map/references/\`.

The relevant manifests list their chunk files. Each asset record retains source provenance, identifier type, path, file availability, and repository storage path.

## How COC-LIO should load an asset

1. Start with the building/troop/hero/etc. GlobalID.
2. Resolve it in \`asset-map/by-global-id/\` and inspect the row's asset references.
3. Resolve the returned asset key to the asset registry record. Do not use GlobalID as a ShortID.
4. Check \`stored_in_repository\`. If true, open the corresponding \`storage_path\` under the version directory.
5. For GLB, load the stored model file. For PNG, load as a raster image. SCTX and SI need their compatible resource decoder. For an SC reference, load the SC container and request the exact \`export_name\` recorded by the mapping; do not try to open the export symbol as a standalone image.

The original source path is preserved for attachment payloads. The hashed \`.scattachment\` filename is retained in the manifest for provenance, but applications should normally use the extracted path such as \`sc/buildings_0.sctx\`.

## Identifier and availability rules

GlobalID = game entity. ShortID = asset-registry integer ID. UUID = asset-registry UUID. They are not interchangeable.

\`present_in_apk\` means the file or attachment source path exists in the APK. \`stored_in_repository\` means its bytes have been extracted and committed. A metadata entry may exist without an embedded binary; those are not assigned a fake storage path.

## Current mapping status

The current map records 7,408 asset records, of which 2,105 have stored binaries. It contains 357 ShortIDs and 6,515 UUIDs. Across 14,123 source-game visual references, 13,989 are matched using exact file/container/export mappings (99.05%); 134 remain unresolved and are kept for audit rather than guessed.

CSV coverage is 144/144. SCINDEX coverage is 20/21; \`data/assetdata.scindex\` remains unresolved because its header and physical row payload disagree. See \`coverage.json\` and \`scindex-catalog/manifest.json\`.

## Format distinctions

PNG is a conventional raster image. GLB is a 3D model format. SCTX is a Supercell texture resource. SI is an icon/vector-style source. SC is a container that can include many named exports. A mapping to an SC export identifies the correct container and export symbol; it does not make that export a separate PNG.
