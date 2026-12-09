# APK asset archive and lookup

The current game-data catalog is versioned under data/generated/<game-data-version>/. The currently indexed APK is build 19.32.4, with embedded game-data fingerprint 19.32.2. Use data/latest.json as the stable pointer after the latest APK workflow completes.

## Physical asset directories

| Directory | Contents | Use |
|---|---|---|
| 2d-assets/files/ | Direct 2D/UI APK files: PNG, SCTX, SI, SC and JSON | Images, textures, icons and UI data |
| attachment-assets/files/ | Extracted SC/SCTX payloads from hash-named base attachments | Main game graphics/texture containers |
| 3d-assets/sc3d/ | Direct 3D assets: GLB, SCTX and PNG companions | Models, animation clips/geometry and model textures |
| registry-assets/files/ | Additional standalone assets registered in assets.scdb | Audio and runtime/effect/data resources |
| media-assets/files/ | Extracted audio/video files | OGG/MP3 audio and MP4/video files |
| asset-map/ | Unified ID and asset lookup | Resolve entity IDs to stored payloads |
| assets-scdb/ | Decoded SQLite asset registry | ShortID, UUID, path and assetType metadata |
| tables/logic/ | Source game logic tables | Entity IDs, names, stats and visual references |
| global-id-index/ | Deduplicated GlobalID lookup | Resolve a game entity and its source rows |
| apk-assets/ | APK path inventory and attachment headers | Audit all APK entries, including not-yet-extracted files |

The APK inventory identified 317 direct 2D/UI files, 631 files under its 3D bucket (422 GLB, 138 SCTX, 71 PNG), and 1,122 visual SC/SCTX attachment payloads (341 SC, 781 SCTX). There are 1,681 OGG attachment entries and two direct MP4 videos. The current extractor commits their media bytes under media-assets/files/; confirm the generated manifest and validation report before treating the media files as published.

## Manifests

Each asset directory has a manifest.json. Use these fields where available:

- asset_path / asset_filename: original in-game or APK-relative path.
- archive_path: path in the APK/attachment archive.
- stored_path: repository-relative path to the extracted file.
- size_bytes, sha256, crc32: integrity metadata.
- category, extension, media_kind: resource classification.
- source_row_index, short_id, uuid, asset_type: registry provenance when applicable.

Do not use archive_path as a download path. Use stored_path only when stored_in_repository=true and the file passes validation.

## ID lookup flow

The app-facing lookup layer is asset-map/:

- by-global-id/: GlobalID → one or more source entity rows and their asset references.
- assets/: asset key → metadata and physical storage fields.
- by-short-id/: ShortID → asset keys.
- by-uuid/: UUID → asset keys.
- by-path/: normalized source path → asset keys.
- references/: one row per visual reference with source table, field, row, export name, match method and status.
- mapping-rules.json: the matching and identifier rules.
- manifest.json: chunk paths and record counts.

### Lookup by GlobalID

1. Load asset-map/manifest.json.
2. Read the chunk list under chunks.by_global_id; load those chunk files relative to the asset-map/ directory.
3. Find the exact string value in items[].global_id.
4. Walk the matching entity rows and their asset_references[].
5. Collect the exact asset_keys[] only from references marked matched.
6. Load the chunks.assets records and find those exact asset_key values.
7. Use storage_path only for records with stored_in_repository=true. Keep container_reference and export_name together for SC container exports.

A GlobalID is not a ShortID. A ShortID is not a UUID. Do not cast them into the same identifier field.

## Loading by format

- PNG: standard raster decoder.
- GLB: glTF 2.0 binary model; use a compatible 3D renderer such as Filament.
- SCTX: Supercell texture data; it is not automatically a PNG. Use a compatible decoder or runtime resource pipeline.
- SC: container that can contain many named exports; use an SC-aware loader and the exact export name from the mapping.
- SI: icon/vector-style source; render with a compatible parser.
- JSON/CSV: structured metadata or UI/layout data, not necessarily a visual.
- OGG/MP3/MP4: audio/video; use platform media playback APIs.

See ASSET-FORMATS.md for format details.

## Availability semantics

- present_in_apk=true: exact file or embedded attachment path was found in the supplied APK.
- stored_in_repository=true: the actual bytes were extracted and are committed at the storage path.
- storage_path=null: metadata may exist, but there is no extracted binary in this catalog.
- status=unresolved: a source reference could not be joined by exact rules.

These states must not be collapsed into one “available” boolean. A game asset can exist in a registry or on a server without being a standalone APK file.

## Current mapping baseline

The existing map before the new media-inclusive regeneration recorded 7,408 asset records (2,105 stored binary records), 357 ShortIDs, 6,515 UUIDs and 14,123 visual references. 13,989 matched using exact source/container/export rules (99.05%); 134 remained unresolved. Rebuilt metrics may change after preserving 3D SQLite payload fields and indexing extracted media. Treat asset-map/manifest.json and coverage.json in the active version as authoritative.

The original APK currently has 144/144 CSV tables decoded, and 20/21 SCINDEX files decoded. data/assetdata.scindex remains unresolved because its header row count conflicts with the physical payload. It is preserved as a known gap rather than used to invent IDs.

## File sizes and delivery

GitHub is suitable for source metadata, manifests, scripts and moderately sized assets. The complete visual attachment payloads exceed 500 MB, so large-scale app delivery may be more efficient through Cloudflare R2. R2 is not yet deployed by this repository. Moving delivery to R2 must retain the same storage_path, SHA-256, version and asset-map contract; do not replace the archive with external links to community sites.
