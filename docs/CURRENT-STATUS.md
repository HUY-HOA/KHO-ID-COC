# Trạng thái kỹ thuật — Clash-of-Clans-ID

**Snapshot:** 10/12/2026  
**Repository:** HUY-HOA/Clash-of-Clans-ID  
**Branch:** main  
**Game APK build:** 19.32.4  
**Embedded game-data fingerprint:** 19.32.2  
**APK SHA-256:** `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`

> Đây là snapshot tại thời điểm ghi. Mỗi lần tiếp tục phải đọc lại data/latest.json, manifests và GitHub Actions; không giả định các số liệu này là vĩnh viễn.

## 1. Workflow và nguồn

- APK được lấy từ release `HUY-HOA/COC-LIO` tag `coc-apk-assets`.
- Workflow APK gần nhất trong lịch sử Actions tại lần kiểm tra đã có run success: run `48385480622`, commit nguồn `664b5300475fc1c240a1c3d1fdb5b178b484e5ec`.
- Một số run push liền kề bị cancelled do concurrency; run success là lần tạo catalog cần tham chiếu.
- `data/latest.json` trỏ tới game-data version `19.32.2`, APK build `19.32.4`, coverage status `partial`.

## 2. ID và bảng logic

| Thành phần | Trạng thái đã xác minh |
|---|---:|
| CSV tables | 144/144 decoded |
| SCINDEX | 20/21 decoded |
| Identifier-like index entries | 365,422 |
| Unique GlobalID | 14,014 |
| GlobalID source references | 17,080 |
| CSV GlobalID references | 3,690 |
| SCINDEX GlobalID entries | 13,390 |
| assets.scdb rows | 6,515 |
| Unique ShortID | 357 |
| UUID | 6,515 |

GlobalID, TID, ShortID, UUID, Name và ExportName vẫn là các namespace/lookup keys riêng. Đừng hiểu con số 365,422 là số GlobalID; đó là tổng identifier-like entries ở id-index.

## 3. Gap SCINDEX cần xử lý

`data/assetdata.scindex` là index duy nhất có outcome failed. Manifest cho thấy parser tìm file `csv/assetdata.json` nhưng file đầu vào không tồn tại (ENOENT). Đây là lỗi chuẩn bị/ghép input cần điều tra; chưa có căn cứ nói rằng nó đã được giải quyết bằng cách thay row-count.

Trong log còn có warning ở một SCINDEX khác về physical row count khác header và trailing bytes, dù outcome hiện được ghi decoded. Phải audit riêng log/raw/schema của index đó; không được đồng nhất “decoded” với “đã xác minh hoàn toàn”.

## 4. Asset map và tài nguyên

| Chỉ số | Số lượng |
|---|---:|
| Asset records | 10,295 |
| Asset records stored in repository | 4,992 |
| Game asset references | 14,170 |
| Matched references | 14,036 |
| Unresolved references | 134 |
| Direct 2D/UI files | 317 |
| Direct 3D files | 631 |
| Visual attachment payloads | 1,122 |
| Audio attachment payloads | 1,681 |
| Direct MP4 videos | 2 |
| Registered extra files | 36 |
| Selected APK support/resource files | 1,093 |

Trong 631 direct 3D files có inventory phân loại 422 GLB, 138 SCTX và 71 PNG companions. 1.122 visual attachment gồm 341 SC và 781 SCTX. SCTX có thể là texture/container và không tự động đồng nghĩa 2D; phải phân loại dựa trên đường dẫn nguồn và metadata.

Validator snapshot trong workflow đã xác minh 4.999/4.999 payload files với size/SHA-256 hợp lệ ở lần xuất bản đó. Đây không chứng minh mọi asset record có binary hoặc mọi model đều render được.

## 5. Lookup tool hiện tại

`scripts/query-assets.py` hiện hỗ trợ:
- `--global-id`
- `--short-id`
- `--uuid`
- `--path`

Chưa có query trực tiếp theo TID/InfoTID, internal Name, localization text hoặc generic field. id-index đã có identifier-like fields nhưng chưa có lookup CLI/API thân thiện theo namespace. Đây là việc ưu tiên cao.

## 6. Các thành phần chưa triển khai/kiểm chứng

- Chưa xác nhận deployed REST API.
- Cloudflare R2/Worker chưa được triển khai trong repo; không hardcode endpoint giả.
- Chưa có Android renderer đã kiểm chứng cho SC/SCTX/SI.
- GLB có thể được render bởi glTF renderer, nhưng cần xác minh model dependencies và test thật.
- Chưa hoàn tất canonical artwork registry strict Base/role/level.
- 134 asset references vẫn unresolved.
- 1 SCINDEX source vẫn failed.

## 7. Phân biệt các catalog không được gộp

Có ít nhất hai baseline riêng:
1. APK archive 19.32.2/10,295 asset records — kho tổng hợp ID/asset từ APK.
2. COC-LIO artwork catalog cũ theo APK COC-LIO-v1.0.1 — 246 entity IDs và 921 image records theo đặc tả artwork Library.

Không cộng hoặc so trực tiếp các số trên. Khi bắt đầu artwork registry mới, phải xác định rõ nó sinh từ game-data fingerprint nào.

## 8. Ưu tiên phiên làm việc tiếp theo

1. Query theo TID/InfoTID, internal name và localization.
2. Audit SCINDEX failed + warning.
3. Audit identifier namespaces, duplicates và provenance.
4. Audit 134 unresolved references.
5. Xây canonical artwork registry và strict resolver.
6. Hoàn thiện 2D mapping/container exports.
7. Hoàn thiện GLB/SC3D + texture/material/rig/animation/effect dependency graph và storage lớn.
8. Chỉ sau đó tích hợp runtime vào COC-LIO theo lazy load/cache.

Không BUILD APK, không merge PR, không deploy production nếu chưa có lệnh/cho phép rõ ràng.


## 9. Bổ sung CLI tra cứu namespace ID — cập nhật 10/12/2026

Đã thêm `scripts/query-ids.py` để khai thác trực tiếp index 365.422 identifier-like entries trong 144 bảng. Công cụ hỗ trợ:
- exact `GlobalID`, `TID/TextID`, `InfoTID/InfoTextID`, `Name/InternalName/ExportName`;
- `--field FIELD --value VALUE` cho bất kỳ field nào đang có trong id-index;
- `--identifier VALUE` để tra cứu giá trị trên mọi field đã index;
- `--list-fields` để xem tên field, số entry và bảng xuất hiện;
- localization theo `vi`, `en` hoặc tất cả ngôn ngữ; tìm chuỗi con bằng `--text`;
- trả source file, table, row index, field chính xác và raw source row.

Không sửa hoặc thay thế `scripts/query-assets.py`; hai CLI phục vụ hai nhu cầu riêng. Đã bổ sung bộ kiểm thử fixture và workflow CI riêng `.github/workflows/test-query-tools.yml`, không kích hoạt quá trình tải APK/ghi lại catalog.

**CI mới nhất:** xem workflow run tên “Test ID lookup tools”; chỉ ghi PASS sau khi GitHub Actions hoàn tất thành công. Catalog APK hiện tại không bị tái sinh bởi thay đổi CLI này; fingerprint và file dữ liệu hiện hành vẫn được giữ nguyên.


## 10. Cập nhật multi-table assetdata SCINDEX — 10/12/2026

Đã giải mã thành công cấu trúc multi-table của `data/assetdata.scindex`. Parser SCINDEX đơn-bảng cũ vẫn lưu lịch sử lỗi ở field `legacy_parser_error`; decoder mới `scripts/decode-multitable-scindex.py` xử lý đầy đủ file và ghi output mới, không thay binary gốc.

Kết quả catalog đã xuất bản:
- 31.679 value entries (16-byte opaque keys).
- 4.223 value entries có source path.
- 31.679 rows trên 4 bảng:
  - `swf-texture`: 781.
  - `swf`: 803.
  - `movie-clip`: 26.675.
  - `sound`: 3.420.
- 26.675 movie-clip rows có record metadata được xử lý; mỗi row giữ FlatBuffer block offsets, payload offset/size và SHA-256.
- `scindex-catalog/manifest.json`: 21 decoded, 0 failed, 45.069 parsed rows tổng hợp từ SCINDEX đơn-bảng + multi-table.
- `coverage.json`: SCINDEX 21/21 decoded; binary index failed count sau fallback là 0. Overall status vẫn `partial`.
- Binary gốc còn tại `binary-indexes/data__assetdata.scindex.bin`, SHA-256 `bd5e29bd26e5d1d356f686c7aaf958012660f49f695e14abc8e214f1d280ff9d`.

Đã thêm `scripts/query-scindex-assets.py` để tra table/key/path/ExportName. `scripts/query-ids.py` và `scripts/query-assets.py` vẫn giữ độc lập. Các bài CI parser đã đạt; workflow query smoke test đang được bổ sung.


## 11. Exact assetdata crosswalk — published snapshot

Published at `data/generated/19.32.2/assetdata-links/` and built by `scripts/build-assetdata-link-map.py`; lookup via `scripts/query-assetdata-links.py`. The manifest covers 31,679 records:
| Table | Source rows | Exact link | Stored binary / remaining |
|---|---:|---:|---:|
| `swf` | 803 | 803 to SCDB UUID + asset-map | 341 stored; 462 not present in supplied APK |
| `movie-clip` | 26,675 | 26,675 to exact SWF path/bundle | 17,872 point to stored SWF; 8,803 depend on missing bundle binary |
| `sound` | 3,420 | 1,681 exact APK path keys | 1,681 stored; 1,739 not in asset-map |
| `swf-texture` | 781 | no exact path/UUID mapping | opaque key + raw binary payload references retained |

All SWF path matches use exact `assetdata path == assets.scdb.assetFilename`, and the UUID must resolve to an asset-map row with the same source row/file. Sound uses exact `apk-path:<path>`. No fuzzy matching was used.

Example verified join: `april25_event_building` → `sc/april25.sc` → UUID `4b18244b-d09a-61d0-30ce-2e6cf4f180b2` → `attachment-assets/files/sc/april25.sc`. This is a low-level container/export link, not yet entity GlobalID or artwork level/Base verification.

Follow-up gaps: inspect the 462 SWF bundles absent from APK via allowed official sources; investigate the 781 SWF-texture opaque keys and their payload structure; inspect the 1,739 sound paths absent from asset-map. Keep them referenced and unresolved until exact source/binary evidence is found. Overall coverage remains `partial`.


## 12. Logic-table asset crosswalk — latest verified publication

The successful catalog build `48398997163` published logic crosswalk output for fingerprint 19.32.2. The later test workflow `48399239151` passed all tests and real-catalog smoke checks.

`logic-asset-links/manifest.json`:
| Metric | Count |
|---|---:|
| Populated logic tables | 93 |
| Tables with source-row files | 93 |
| Source rows scanned | 22,068 |
| Rows with one or more asset references | 5,284 |
| Total explicit + continuation-candidate path refs | 8,456 |
| Direct path refs from explicit source fields | 7,668 |
| Direct exact path → SCDB/asset-map matches | 7,469 |
| Direct paths unresolved | 199 |
| Exact SWF path + ExportName → movie-clip matches | 4,903 |
| Matched exports with stored SWF bundle binary | 4,872 |
| Matched exports whose bundle is metadata-only | 31 |
| ExportName refs not found as exact movie-clip tuple | 143 |
| Continuation-row candidate paths confirmed by exact movie-clip tuple | 788 |

The 788 continuation records cover logic rows where GlobalID/Name/SWF are blank but level fields and ExportName exist. Their SWF path is carried from the contiguous group anchor and checked against the movie-clip index. They remain labelled `continuation_row_path_candidate`; no anchor GlobalID is copied into the continuation row's source data. Default GlobalID query excludes these rows; the caller must explicitly request `--include-continuation-candidates`.

Added `scripts/query-logic-assets.py` and `tests/test-query-logic-assets.py`. CI passed on run `48399239151`, including real catalog lookups for GlobalID `1000001` and ExportName `town_hall_lvl1`. The catalog build run `48398997163` succeeded and published the new output. Existing ID, asset-map, assetdata crosswalk and binary source files remain in place.
