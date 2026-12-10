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

Snapshot checked on 2026-12-10 for APK build 19.32.4 / embedded game-data fingerprint 19.32.2:

- 144/144 CSV tables decoded.
- 21/21 SCINDEX sources prepared and decoded. `data/assetdata.scindex` uses a multi-table layout and is decoded by `scripts/decode-multitable-scindex.py`; its four tables contain 31,679 rows total. Earlier ENOENT/trailing-byte parser messages are historical and do not describe the current catalog.
- 365,422 identifier-like entries are indexed; the unified GlobalID index has 14,014 distinct GlobalIDs and 17,080 source references.
- assets.scdb has 6,515 rows, 357 distinct ShortIDs and 6,515 UUIDs.
- The current asset map has 10,295 asset records; 4,992 are stored in the repository; 14,170 game asset references, 14,167 matched and 3 unresolved after exact unique export-name resolution.
- 317 direct 2D/UI files, 631 direct 3D files, and 1,122 visual SC/SCTX attachment payloads were inventoried/extracted.

The 131 additional exact matches use `exact_unique_export_name_from_assetdata_scindex`; each retains the exact movie-clip row/key, dual SWF path evidence, assets.scdb UUID and stored-binary SHA-256. Three Town Hall base exports remain ambiguous between two SC container paths and are intentionally unresolved.

These are APK archive statistics, not a promise of complete coverage of all historical, server-delivered or runtime resources. The overall catalog state remains partial. See [CURRENT-STATUS.md](CURRENT-STATUS.md) for the latest snapshot and known gaps.

TID, InfoTID, Name/InternalName, arbitrary fields and localization are searchable through `scripts/query-ids.py`. Asset lookup remains available through `scripts/query-assets.py`; multi-table SCINDEX resource lookup is available through `scripts/query-scindex-assets.py` and `scripts/query-assetdata-links.py`.


## Tra cứu ID theo namespace

`id-index/manifest.json` liệt kê từng bảng nguồn và các chunk. Mỗi entry hiện có dạng:

`[value, field, row_index, internal_name, text_id]`

Không được suy ra namespace chỉ từ giá trị; luôn giữ `field` và `table`. Ví dụ trong `logic/buildings`:
- `GlobalID`: ID entity game.
- `TID`: khóa tên hiển thị.
- `InfoTID`: khóa mô tả/thông tin; không phải TID tên thường.
- `Name`: tên trong cấu hình logic.
- `ExportName`: tên export trong container, không phải GlobalID.
- `Icon`, `Projectile`, `AttackEffect` và các field khác: tham chiếu tài nguyên, không được tự gán là ID entity.

Lệnh tra cứu mới `scripts/query-ids.py` đọc toàn bộ `id-index` và có thể trả lại source row từ `tables/`. Các selector chuyên biệt gồm `--global-id`, `--tid`, `--info-tid`, `--name`; `--field FIELD --value VALUE` cho tra cứu exact theo field bất kỳ; `--identifier VALUE` tìm mọi field đã lập chỉ mục; `--list-fields` thống kê các trường đang index. Dùng `--language vi`, `--language en` hoặc `--all-languages` để lấy bản dịch. `--text` tìm chuỗi trong nội dung localization.

Localization được đọc từ bảng `tables/localization/<language>.json`; bảng `localization/texts` được ánh xạ là English (`en`). Nội dung bản dịch không được nhầm với giá trị ID TID. Tìm tên tiếng Việt trong localization trả về TID và source row, nhưng không tự biến nội dung tiếng Việt thành GlobalID.


## Assetdata SCINDEX — multi-table keys và resource references

`data/assetdata.scindex` dùng layout nhiều bảng: header chứa value array, optional path map, table count, rồi từng table có danh sách row. Nó khác layout đơn bảng mà parser SCINDEX cũ giả định. Decoder riêng `scripts/decode-multitable-scindex.py` giữ nguyên 16-byte value ở namespace `opaque_128_bit_key`, không tự gán thành GlobalID hay UUID.

Bản giải mã hiện có:
- 31.679 opaque key entries, 4.223 path values.
- `swf-texture`: 781 rows.
- `swf`: 803 rows.
- `movie-clip`: 26.675 rows.
- `sound`: 3.420 rows.

Mỗi row giữ table name, row index, key index/key hex, path nếu source map có khai báo, uint64 checksum (dạng chuỗi), payload offset/size/SHA-256 và block offsets. `movie-clip` còn giải trường FlatBuffer đã xác định: source SWF value index, source SWF path khi tra được và ExportName. Không tự suy luận field khác khi chưa có schema.

Dùng `scripts/query-scindex-assets.py` để tra exact key, source path, ExportName hoặc tìm chuỗi trong tên bảng/path/export. Đây là lớp asset registry riêng; không gộp 128-bit key với GlobalID/TID/ShortID/UUID. Binary gốc nằm dưới `binary-indexes/data__assetdata.scindex.bin`; các payload offset tham chiếu đến file này.


## Cross-reference from assetdata SCINDEX to SCDB and stored assets

The derived `assetdata-links/manifest.json` and table chunks preserve exact source row/key/payload references and connect:
- `swf` row path → exact `assets.scdb.meta.assetFilename` → exact UUID key in `asset-map/asset-key-index.json` → asset-map record and binary storage path.
- `movie-clip` FlatBuffer `swf_value_index` → SCINDEX value path → SWF table path → exact SCDB/asset-map record. Keep `ExportName` as a container-internal export key; do not relabel it as GlobalID.
- `sound` path → exact `apk-path:<path>` key in the asset map.
- `swf-texture` retains opaque key, payload offsets and SHA-256 until an exact dependency relation is proven.

The 16-byte SCINDEX keys are not equivalent to SCDB UUIDs: direct canonical UUID and little-endian UUID matching for SWF-texture keys produced no matches. Do not parse them as UUIDs solely from their length or prefix.


## Logic row → exact asset export registry

`logic-asset-links/manifest.json` is a derived registry over all populated `logic/*` tables. It retains the source logic table/file/row, raw entity fields and each asset-bearing source field. For `.sc` fields with an explicit paired export field, it joins exact `(SWF path, ExportName)` to the `assetdata-links` movie-clip table and then to the exact SWF bundle UUID/storage record.

The current fingerprint 19.32.2 snapshot covers 93 logic tables and 22,068 source rows. It records 7,668 direct asset-path references (7,469 exact asset-map joins; 199 unresolved) and 4,903 exact SWF export joins (4,872 bundle binaries stored, 31 metadata-only). There are 143 logic export references that do not have an exact movie-clip tuple in this catalog snapshot.

Rows with a blank GlobalID but a blank Name and a level field may be continuation rows inside a prior entity group. For 788 such rows, a blank SWF path was carried as a **candidate** from that group’s anchor row, then accepted only where the exact movie-clip SWF path + ExportName pair existed. The result records `continuation_row_path_candidate` and the anchor source row; it does not copy the anchor GlobalID into the continuation row's raw fields or mark it as a direct GlobalID. Runtime consumers should opt into these candidates explicitly.

Use `scripts/query-logic-assets.py` to filter by GlobalID, Name, TID, InfoTID, path, ExportName, UUID, storage path, source field, mapping status, source table or level. Querying by GlobalID excludes continuation candidates by default; use `--include-continuation-candidates` to request them.


## Current 3D container audit

Workflow 48505350538 verified all 422 APK-derived GLB files against manifest size/SHA-256 and validated their GLB v2 chunk boundaries. All 422 use Supercell Odin FLA2 + BIN chunks and are marked PRESERVED_UNPARSED; their FlatBuffer payloads and runtime renderability have not yet been verified. See [3D-DEPENDENCY-AUDIT.md](3D-DEPENDENCY-AUDIT.md).
