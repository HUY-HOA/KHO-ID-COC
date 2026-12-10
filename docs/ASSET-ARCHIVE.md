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
| support-assets/files/ | Fonts, font atlases, shaders and original fingerprint.json | UI/rendering support and exact game-data version verification |
| apk-resource-assets/files/ | Flutter/Android resources, raw logic tables, CSV, localization and selected runtime config | Reusable source resources with APK path/hash provenance |
| asset-map/ | Unified ID and asset lookup | Resolve entity IDs to stored payloads |
| assets-scdb/ | Decoded SQLite asset registry | ShortID, UUID, path and assetType metadata |
| tables/logic/ | Source game logic tables | Entity IDs, names, stats and visual references |
| global-id-index/ | Deduplicated GlobalID lookup | Resolve a game entity and its source rows |
| apk-assets/ | APK path inventory and attachment headers | Audit all APK entries, including not-yet-extracted files |

The published APK catalog contains 317 direct 2D/UI files, 631 direct 3D files (422 GLB, 138 SCTX, 71 PNG), 1,122 extracted visual SC/SCTX attachment payloads (341 SC, 781 SCTX), 1,681 extracted OGG attachment files, two extracted MP4 videos, 24 font files, 92 shader files, the original fingerprint.json and 1,093 extra APK resources (645 Flutter, 283 Android, 104 logic, 32 CSV, 23 localization and six metadata/runtime/support files). The APK resource manifest includes 635 JSON, 278 XML, 142 CSV and 17 SCINDEX files among other formats. All extraction manifests report zero failures. The validator confirmed 4,999/4,999 stored payload files with matching sizes and SHA-256 values. The fingerprint is game-data version 19.32.2, SHA-1 0f8af5ebc59dc7b88f884643c1fb8b57928113d6, with 10,899 fingerprint entries.

## Manifests

The APK resource bundle has its own `apk-resource-assets/manifest.json`. It deliberately excludes the Supercell ID service configuration, telemetry/marketing bridge scripts, platform binaries and one unknown opaque data file. This keeps the archive focused on useful game/UI source data and avoids publishing unnecessary service configuration.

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
- asset-key-index.json: exact asset_key → asset chunk path + record offset, so an app can load one required asset chunk instead of scanning the entire asset catalog.

### Lookup by GlobalID

1. Load asset-map/manifest.json.
2. Read the chunk list under chunks.by_global_id; load those chunk files relative to the asset-map/ directory.
3. Find the exact string value in items[].global_id.
4. Walk the matching entity rows and their asset_references[].
5. Collect the exact asset_keys[] only from references marked matched.
6. Read asset-key-index.json, group the exact asset_key values by chunk_path, and fetch only the required assets chunk(s). Use record_index to confirm each exact key before returning metadata.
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

The published map contains 10,295 asset records, 4,992 records with stored binaries, 357 ShortIDs, 6,515 UUIDs and 14,170 game asset references. After the exact unique export-name crosswalk, 14,167 references are matched and 3 remain unresolved. The 131 added matches retain exact movie-clip row/key/payload evidence and are synchronized across references, game-entities and by-global-id chunks. The validator reports 4,999 physical payload files checked and hashed with zero errors. Overall catalog coverage remains partial because unresolved asset references, missing APK binaries and unreviewed artwork mappings are still open; this is not a current SCINDEX decode failure. Treat asset-map/manifest.json, coverage.json and data/latest.json in the active version as authoritative.

The active APK snapshot has 144/144 CSV tables decoded and 21/21 SCINDEX sources prepared and decoded, with zero current decoder failures. The multi-table `data/assetdata.scindex` source is decoded by `scripts/decode-multitable-scindex.py` into four tables: `swf-texture` (781 rows), `swf` (803), `movie-clip` (26,675) and `sound` (3,420), for 31,679 rows total. The earlier single-table parser's missing `csv/assetdata.json` (ENOENT) is retained in `parser_history` as historical provenance only; it is not a current unresolved SCINDEX source.

Run the archive-wide consistency check from the repository root:

```bash
python3 scripts/audit-catalog-consistency.py
python3 tests/test-audit-catalog-consistency.py -v
```

The audit cross-checks the active fingerprint and manifest/count relationships across coverage, GlobalID, ID-index, SCINDEX, asset-map and artwork registry. `internalConsistency=PASS` means those totals and source-inventory hashes reconcile; it does not mean 100% game coverage. It reports rather than hides known unresolved references, missing APK binaries, UNKNOWN Base items and artwork candidates without approved mappings. The same checks run in GitHub Actions via `.github/workflows/audit-catalog-consistency.yml`.



The additional exact-export rule is recorded in `asset-map/mapping-rules.json` as `exact_unique_export_name_from_assetdata_scindex`. It accepts only a case-sensitive, unique `movie-clip.export_name` record whose value-index path and FlatBuffer SWF path agree, whose SWF path resolves to one assets.scdb/asset-map UUID, and whose binary is stored with SHA-256 evidence. Three Town Hall `OverrideExportNameBase` references remain unresolved because each exact export exists in both `sc/building_bases.sc` and `sc/buildings.sc`; do not choose either container without more source evidence.

## File sizes and delivery

GitHub is suitable for source metadata, manifests, scripts and moderately sized assets. The complete visual attachment payloads exceed 500 MB, so large-scale app delivery may be more efficient through Cloudflare R2. R2 is not yet deployed by this repository. Moving delivery to R2 must retain the same storage_path, SHA-256, version and asset-map contract; do not replace the archive with external links to community sites.


For the up-to-date coverage snapshot and lookup limitations, see [CURRENT-STATUS.md](CURRENT-STATUS.md) and [CHAT-CONTINUITY.md](CHAT-CONTINUITY.md).


## CLI tra cứu ID bổ sung

Asset-map lookup và logic-ID lookup là hai lớp khác nhau. Giữ `scripts/query-assets.py` cho GlobalID → asset references và reverse lookup ShortID/UUID/path. Dùng `scripts/query-ids.py` cho mọi identifier-like fields trong các bảng logic/CSV và localization:

```bash
python3 scripts/query-ids.py --global-id 1000001
python3 scripts/query-ids.py --tid TID_BUILDING_CANNON --language vi
python3 scripts/query-ids.py --info-tid TID_TOWN_HALL_INFO --all-languages
python3 scripts/query-ids.py --name "Town Hall"
python3 scripts/query-ids.py --field ExportName --value town_hall_lvl1
python3 scripts/query-ids.py --identifier icon_unit_barbarian
python3 scripts/query-ids.py --text "Đại bác" --language vi
python3 scripts/query-ids.py --list-fields
```

Kết quả giữ source table, field, row index, raw source row và localization rows nếu có. Dùng `--table logic/buildings` để giới hạn một bảng; `--no-rows` để chỉ lấy index metadata; `--limit 100` để giới hạn kết quả hiển thị. Exact match là mặc định; `--text` là tìm chuỗi con riêng cho localization. Lệnh này không thay đổi catalog và không dùng dữ liệu cộng đồng.


## Multi-table assetdata và ánh xạ SC export

`data/assetdata.scindex` đã được parse thành bốn bảng. Đây là nguồn quan trọng để nối resource UUID/key với SWF bundle, movie clip export và sound/texture metadata, nhưng 16-byte keys vẫn được giữ opaque cho tới khi đối chiếu được với nguồn khác bằng bằng chứng chính xác.

Bản ghi hiện có: 781 `swf-texture`, 803 `swf`, 26.675 `movie-clip`, 3.420 `sound`; tổng 31.679. Path table chứa 4.223 giá trị đường dẫn. Movie-clip record lưu `swf_value_index`, `swf_path` và `export_name` nếu FlatBuffer fields đã được xác định. Payload gốc được giữ nguyên trong binary, từng row/block có offset/size/hash.

Tra cứu bằng `scripts/query-scindex-assets.py`:
```bash
python3 scripts/query-scindex-assets.py --table-list
python3 scripts/query-scindex-assets.py --table swf
python3 scripts/query-scindex-assets.py --path sc/buildings.sc
python3 scripts/query-scindex-assets.py --export-name cannon_level_1
python3 scripts/query-scindex-assets.py --search cannon
```

Chỉ dùng kết quả này để xác định đúng asset path, bundle và ExportName. Việc có ExportName không đồng nghĩa asset đã được export/giải mã thành ảnh hoặc mô hình render-ready; vẫn cần kiểm tra file nguồn, dependency và mapping entity/level/Base.


## Published assetdata crosswalk and binary availability

The exact crosswalk is built by `scripts/build-assetdata-link-map.py` and published under `data/generated/<fingerprint>/assetdata-links/`. Query it with `scripts/query-assetdata-links.py`. It never uses fuzzy/substring joins:
- SWF path must equal `assets.scdb.meta.assetFilename`; the resulting UUID must point to an asset-map row with the same UUID, file name and source row.
- Movie-clip export uses the exact SWF path resolved from its FlatBuffer `swf_value_index`.
- Sound uses the exact asset-map key `apk-path:<source path>`.

For fingerprint 19.32.2:
- 803 SWF bundles match exactly; 341 have binary files stored; 462 are only referenced by metadata and `present_in_apk=false`.
- 26,675 movie-clip exports match to SWF bundle paths; 17,872 reference stored bundle files and 8,803 depend on missing bundle binaries.
- 1,681 of 3,420 sound paths match stored APK asset-map files; 1,739 are not in this APK's asset map.
- 781 SWF-texture records remain opaque payload references with no exact asset UUID/path mapping.

A successful container/export link does not by itself mean a rendered image/model is available, nor does it prove an entity GlobalID, Base, role or level. The artwork resolver must continue to enforce its independent verification rules.


## Logic table integration: entity fields, SWF exports and direct 2D/3D paths

The additional `logic-asset-links/` layer scans all 93 populated logic tables. It preserves direct references such as `SWF`, `IconSWF`, `BigPictureSWF`, `Geometry`, `Texture`, icon paths and other file-valued fields. Direct path references are joined using exact `assets.scdb.meta.assetFilename` + UUID + asset-map key validation. SWF export references are joined only by the exact tuple `(SWF path, ExportName)` against `assetdata.scindex/movie-clip`.

Fingerprint 19.32.2 result:
- 22,068 source rows, 7,668 direct explicit path references.
- 7,469 direct path mappings exact; 199 direct paths unresolved.
- 4,903 exact SWF ExportName matches; 4,872 link to stored SWF bundle binaries, 31 link to metadata-only records.
- 143 export references are unresolved against exact movie-clip tuples.
- 788 additional level-row references use a path from the active contiguous entity group as a candidate; each was confirmed by an exact movie-clip tuple. These are not direct row GlobalIDs.

The registry intentionally separates binary availability from mapping evidence. An exact ExportName-to-SWF match does not prove the export has already been rendered, that its role is correct, or that it is an entity's canonical level artwork. Base/role/level artwork verification and SC/SCTX rendering remain separate tasks.


## GLB / Supercell Odin structural audit

Run \`python3 scripts/audit-gltf-dependencies.py --catalog-root data/generated/19.32.2 --strict\` to verify every GLB against its manifest size/SHA-256 and check the GLB v2 chunk envelope. Standard JSON glTF files also receive structure and exact relative URI dependency checks.

The APK's Odin models use a custom \`FLA2\` FlatBuffer first chunk followed by \`BIN\`, rather than a standard JSON glTF chunk. All 422 GLB files passed structural/size/SHA-256 audit, and a separate pinned transient decoder workflow decoded metadata for 422/422 files (1,129 meshes/primitives, 69,220 nodes and 115 skins). This is metadata/layout decoding only: it does not prove that SCTX companions are correctly associated, that proprietary shaders are supported, or that the models have been rendered on Android. See [3D dependency audit](3D-DEPENDENCY-AUDIT.md).


## SCTX audit result — fingerprint 19.32.2

The audited SCTX inventory covers all current manifests: 781 visual attachment SCTX files, 26 direct 2D/UI SCTX files and 138 direct 3D companion SCTX files (945 total). Workflow [48524610681](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48524610681) passed all audit stages and published separate JSON reports for each namespace.

The parser reads SCTX FlatBuffers using vtable field offsets, mipmap descriptors and FNV-1a 64-bit mipmap hashes. All 945 files passed file size/SHA-256, container structure and payload length/hash checks, with no parse, integrity or payload size failures.

This is source-data integrity validation only. No PNG previews or visual approvals are implied. Exact model/material/texture-to-item/Base/level associations and renderer behavior still require separate verification.


## Exact 3D references from source logic rows

The versioned report \`data/generated/19.32.2/3d-assets/logic-3d-asset-links.json\` records all exact logic source-field references beginning with \`sc3d/\`. The builder reads source table/row identity, exact field value, assets.scdb UUID and asset-map storage record; stored files are rechecked against the 3D manifest size/SHA-256.

Current fingerprint 19.32.2 result:
- 5,284 logic rows with asset references scanned.
- 1,472 sc3d references across 339 direct GlobalIDs, all in \`logic/skins\`.
- 1,415 unique source paths; 162 unique stored binary paths.
- 215 references point to a stored binary with verified size/SHA-256; 1,257 exact metadata links have no binary in this APK snapshot.
- Geometry 339; Texture 336; NormalMap 310; MaterialMap 322; EmissionMap 165.

The report keeps metadata-only assets separate from stored binaries and does not infer Base or approve shared Geometry paths used by multiple GlobalIDs. Use it as an exact source-link layer; it is not a runtime artwork map.
## Exact GlobalID → visual-resource candidate index

`artwork-registry/mapping-candidates.json` is a review index generated from `logic-asset-links/` and the canonical artwork registry. It keeps only direct item rows whose GlobalID, Name, table and row match the canonical item inventory. Direct paths are joined to exact `assets.scdb`/asset-map records; SC exports additionally require an exact `(SWF path, ExportName)` tuple from the decoded `assetdata.scindex/movie-clip` records.

The index records the item identity, source table/row/field, original source path, any exact container/export tuple, stored asset path and SHA-256 when available. It separates direct item rows from continuation-row context candidates. A continuation candidate retains the anchor GlobalID only as context and is never promoted into a direct item identity.

This is deliberately **not** `registry.json`'s canonical `mappings` array. It does not infer or approve Base, artwork role, normal/Supercharge progression, level or form. Every link remains a review candidate, even when the path/container join and binary checksum are exact. Use it to prioritize visual review and mapping work; do not render a candidate solely because it appears in this index.
