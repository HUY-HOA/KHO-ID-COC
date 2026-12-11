# Clash of Clans — ID & Asset Archive

Kho dữ liệu độc lập dành cho tra cứu ID và lưu trữ/tích hợp tài nguyên Clash of Clans vào COC-LIO hoặc ứng dụng khác.

> **Bắt buộc đọc trước khi làm việc:** [PROJECT-REQUIREMENTS.md](PROJECT-REQUIREMENTS.md), [docs/CHAT-CONTINUITY.md](docs/CHAT-CONTINUITY.md), [docs/CURRENT-STATUS.md](docs/CURRENT-STATUS.md) và [docs/ARTWORK-AND-3D-SPEC.md](docs/ARTWORK-AND-3D-SPEC.md). Những tài liệu này ghi các quyết định đã chốt qua nhiều cuộc trò chuyện, bao gồm ID chỉ từ APK do chủ dự án cung cấp, không trộn ID cộng đồng, và phạm vi cuối cùng có cả tài nguyên 2D + 3D với dependencies cần thiết.

**Nguồn ID chính:** APK Clash of Clans do chủ dự án cung cấp. Không nhập ID từ Wiki, Fandom, kho cộng đồng hoặc private server vào catalog APK chính.

**Phân biệt nguồn:** ID/game data lấy từ APK; binary artwork bổ sung dùng file APK hoặc nguồn Supercell chính thức có thể truy xuất. Repository bên thứ ba/Wiki không được dùng làm bằng chứng để gắn mapping VERIFIED.

> Đây là kho độc lập, không phải sản phẩm hoặc kho lưu trữ được Supercell chứng thực. Quyền phân phối/tái sử dụng ảnh, mô hình, texture, audio và dữ liệu game phải được kiểm tra riêng. Không công khai tài nguyên khi quyền chia sẻ chưa rõ.

## Phạm vi

- **ID và dữ liệu logic:** GlobalID, TID/InfoTID, Name, field keys, ShortID, UUID, assetType, path, ExportName và mọi bảng/SCINDEX có trong APK.
- **Tài nguyên 2D:** PNG/raster, SCTX, SI, SC containers/exports, UI/layout JSON, ảnh/icon và visual attachments.
- **Tài nguyên 3D:** GLB/glTF, SC3D, texture SCTX/PNG, material, rig/skeleton, animation, scene và dependency được nguồn tham chiếu.
- **Hiệu ứng:** projectile, particle, ánh sáng, khói, lửa, animation và effect liên kết với entity/level khi có bằng chứng.
- **Media/support:** audio/video, fonts, shaders, fingerprint, Flutter/Android resources và localization trong namespace riêng.
- **Ánh xạ:** entity → ID → asset key → file/container/export, giữ source row và trạng thái mapping.

## Tài liệu quan trọng

1. [Yêu cầu gốc và quy tắc tiếp tục](PROJECT-REQUIREMENTS.md)
2. [Sổ nối tiếp hội thoại](docs/CHAT-CONTINUITY.md)
3. [Trạng thái kỹ thuật hiện tại](docs/CURRENT-STATUS.md)
4. [Đặc tả artwork 2D/3D](docs/ARTWORK-AND-3D-SPEC.md)
5. [Chính sách nguồn và toàn vẹn dữ liệu](docs/SOURCE-POLICY.md)
6. [Schema ID](docs/ID-SCHEMA.md)
7. [Kho tài nguyên và lookup](docs/ASSET-ARCHIVE.md)
8. [Tích hợp Android/COC-LIO](docs/INTEGRATION.md)
9. [Định dạng tài nguyên và preview 2D/3D](docs/ASSET-FORMATS.md)
10. [Artwork registry schema](schemas/artwork-registry.schema.json)
11. [Audit phạm vi và provenance của toàn bộ GlobalID](docs/GLOBAL-ID-REFERENCE-AUDIT.md)
12. [Thông báo giấy phép và dependency bên thứ ba](THIRD-PARTY-NOTICES.md)

## Nguồn và phiên bản đang xử lý
| Thuộc tính | Giá trị |
|---|---|
| APK | com.supercell.clashofclans_19.32.4.apk |
| APK build | 19.32.4 |
| Game-data fingerprint | 19.32.2 |
| APK SHA-256 | 99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0 |
| Nguồn APK | [COC-LIO release — coc-apk-assets](https://github.com/HUY-HOA/COC-LIO/releases/tag/coc-apk-assets) |

Hai số phiên bản trên không đồng nghĩa: 19.32.4 là build APK, còn 19.32.2 là fingerprint dữ liệu game nằm trong APK. Catalog được lưu theo fingerprint để có thể giữ nhiều phiên bản song song.

## Số liệu kiểm kê APK

Kết quả đã kiểm tra từ manifest của APK nguồn:

| Nhóm | Số lượng đã kiểm kê |
|---|---:|
| File trực tiếp trong bucket 2D/UI | 317 |
| File trực tiếp trong bucket 3D | 631 |
| Payload SC/SCTX tách từ base-attachments | 1.122 |
| File trực tiếp trong nhóm 3D | 422 GLB, 138 SCTX, 71 PNG |
| Payload visual attachments | 341 SC, 781 SCTX |
| Base-attachments tổng cộng | 2.803 |
| Audio OGG trong base-attachments | 1.681 |
| Video trực tiếp trong APK | 2 MP4 |
| File đăng ký bổ sung từ assets.scdb | 36 |
| Font và font atlas | 24 |
| Shader | 92 |
| Fingerprint gốc | 1 |
| JSON/XML/CSV, Flutter, Android resources, logic và localization | 1.093 |

Đây là số liệu kiểm kê nguồn APK. Tài nguyên được coi là **đã lưu trong kho** chỉ khi manifest có storage_path, file thực tồn tại và validator xác nhận kích thước/hash. Workflow đã trích xuất tệp thật cho cả 1.681 audio attachment, 2 video, 24 font, 92 shader, fingerprint.json và 1.093 resource bổ sung (645 Flutter, 283 Android, 104 logic, 32 CSV, 23 localization và 6 metadata/runtime/support khác). Nhóm này gồm 635 JSON, 278 XML, 142 CSV và 17 SCINDEX cùng các định dạng hỗ trợ khác. Tất cả được ghi trong manifest có SHA-256.

Bản catalog đã xuất bản hiện ghi nhận **10.295 bản ghi asset**, trong đó **4.992 bản ghi có file thực được nối vào asset map**; có 357 ShortID và 6.515 UUID. Bản đồ hiện ghi nhận **14.170 tham chiếu tài nguyên**, trong đó **14.167 khớp chính xác** và **3 unresolved**. 131 export references được giải quyết bằng exact `assetdata.scindex/movie-clip` evidence; 3 Town Hall base exports còn mơ hồ giữa hai container. Validator snapshot đã xác minh **4.999/4.999 payload files** về kích thước/SHA-256; số payload files được kiểm tra không đồng nghĩa với số asset records có binary. CSV đã giải mã 144/144; SCINDEX hiện đã giải mã 21/21, tổng 45.069 parsed rows (bao gồm multi-table assetdata 31.679 rows), không còn SCINDEX failed ở catalog hiện tại. Coverage tổng thể vẫn là `partial` vì còn 3 references ambiguous, 1.826 item chưa có artwork mapping, 1.904 binary candidates chưa review và các gap binary/dependency khác. Báo cáo exact-export audit giữ evidence container và SCINDEX row/key; không đoán mapping cho các tên xuất hiện ở nhiều container. Xem [trạng thái kỹ thuật và phân tích unresolved đầy đủ](docs/CURRENT-STATUS.md). Các tệp cấu hình dịch vụ/đăng nhập và telemetry không cần thiết, thư viện nền tảng và dữ liệu opaque chưa xác định không được tự động đánh dấu là public resource.

## Cấu trúc dữ liệu

Tất cả dữ liệu được phân vùng theo phiên bản trong data/generated/<game-data-version>/.

| Thư mục | Mục đích |
|---|---|
| tables/ | Bảng CSV đã giải mã, giữ header và chỉ số dòng |
| all-id-records/, id-index/ | Bản ghi ID và chỉ mục các trường định danh |
| scindex-catalog/, binary-indexes/ | Dữ liệu SCINDEX và trạng thái giải mã |
| assets-scdb/ | SQLite asset registry, ShortID, UUID và metadata |
| global-id-index/ | GlobalID đã hợp nhất, có tham chiếu nguồn |
| 2d-assets/files/ | Tệp 2D trực tiếp đã trích |
| 3d-assets/sc3d/ | Mô hình GLB và tệp 3D trực tiếp |
| attachment-assets/files/ | Tệp SC/SCTX lấy từ base-attachments |
| media-assets/files/ | Audio/video đã trích từ APK và attachment |
| registry-assets/files/ | Tài nguyên bổ sung được đăng ký trong assets.scdb |
| support-assets/files/ | Font, shader và fingerprint.json gốc để xác định phiên bản dữ liệu |
| apk-resource-assets/files/ | JSON/XML/CSV, Flutter/Android resources, logic, localization và cấu hình hỗ trợ |
| asset-map/ | Ánh xạ GlobalID, ShortID, UUID, path và asset thực |
| artwork-registry/mapping-candidates.json | Candidate liên kết GlobalID → source field → binary/container/export theo exact APK evidence; không phải mapping đã duyệt |
| apk-assets/ | Kiểm kê đường dẫn APK, bao gồm tệp chưa giải nén |

Ở cấp gốc repo:
- data/latest.json: con trỏ tới catalog mới nhất sau khi workflow xuất bản thành công.
- scripts/: công cụ giải nén, lập chỉ mục, xây asset map, kiểm tra catalog.
- .github/workflows/build-apk-asset-catalog.yml: quy trình APK chính.
- docs/: hướng dẫn cấu trúc, định dạng, tích hợp và quy tắc nguồn.

## Bắt đầu tích hợp

Đọc theo thứ tự:
1. [Hướng dẫn lưu trữ và tra cứu asset](docs/ASSET-ARCHIVE.md)
2. [Hướng dẫn tích hợp Android/COC-LIO](docs/INTEGRATION.md)
3. [Giải thích định dạng tệp](docs/ASSET-FORMATS.md)
4. [Schema ID và metadata](docs/ID-SCHEMA.md)
5. [Chính sách nguồn và độ tin cậy](docs/SOURCE-POLICY.md)

**Đường tích hợp ưu tiên cho app:** gọi API `GET /v1/search/global-ids?q=...` để tìm, sau đó `GET /v1/lookup/global-id?value=...` để lấy chi tiết ID và asset liên quan trong một request. Tải binary qua `/data/generated/<version>/<storage_path>` và xác minh SHA-256. App không cần tự đọc manifest, dò chunk hoặc giữ GitHub token. Chỉ khi cần chạy offline/custom parser mới nên đọc trực tiếp `data/latest.json` và `asset-map/`.

Hiện GitHub là nguồn dữ liệu gốc; kho đã có **API Worker chỉ đọc + KV cache + D1 lịch sử phiên bản** cùng trang cộng đồng/PWA trên Cloudflare Workers. R2 chưa bật; binary vẫn lấy từ các file đã lưu trong GitHub. Xem URL hoạt động trong INTEGRATION.md.

Tra cứu trực tiếp trên bản catalog đã tải về:

- `python3 scripts/query-assets.py --global-id 123456`
- `python3 scripts/query-assets.py --short-id 123`
- `python3 scripts/query-assets.py --uuid <asset-uuid>`
- `python3 scripts/query-assets.py --path sc/example.sctx`

Audit references chưa khớp và kiểm tra strict artwork registry:
```bash
python3 scripts/audit-unresolved-asset-refs.py --version-root data/generated/19.32.2 --summary-only
python3 scripts/audit-unresolved-asset-refs.py --version-root data/generated/19.32.2 --format markdown
python3 scripts/validate-artwork-registry.py --registry data/generated/19.32.2/artwork-registry/registry.json --catalog-root data/generated/19.32.2 --check-files
```

Canonical artwork registry hiện đã được populate với 1.826 item identities và 1.904 binary candidates; toàn bộ binary vẫn `NEEDS_REVIEW` và canonical `mappings` hiện có 0 quan hệ. `artwork-registry/mapping-candidates.json` là lớp liên kết exact để ưu tiên review; nó không tự gán Base/role/level và không thay thế mapping đã được phê duyệt. Không có mapping nào được đánh dấu `VERIFIED` chỉ vì schema, parser hoặc preview đã chạy.


Lệnh tự đọc data/latest.json; có thể chỉ định `--version-root data/generated/19.32.2` để truy vấn một phiên bản cũ.

## Chạy quy trình và kiểm tra

Workflow APK chính tự động chạy khi các script liên quan thay đổi hoặc khi được kích hoạt thủ công trong GitHub Actions. Quy trình gồm:
1. Tải đúng APK theo release và xác minh SHA.
2. Lập inventory toàn bộ APK.
3. Giải nén bảng CSV, SCINDEX và assets.scdb.
4. Giữ dữ liệu 2D + 3D với COC_INCLUDE_3D=1.
5. Trích xuất tệp 2D, 3D, SC/SCTX attachments, audio/video, font, shader, fingerprint, resource Flutter/Android, logic, CSV, localization và tài nguyên đăng ký.
6. Tạo asset map, kiểm tra đường dẫn, kích thước và SHA-256.
7. Xuất bản phiên bản trong data/generated/ và cập nhật data/latest.json.

Không coi quy trình là thành công chỉ vì có commit script. Xem trạng thái [GitHub Actions](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions) và coverage.json, asset-map/manifest.json, data/latest.json của phiên bản mới.

## Nguyên tắc dữ liệu

- Không trộn dữ liệu cộng đồng vào catalog APK chính.
- Không gọi ShortID, UUID hoặc TID là GlobalID.
- Không gộp phiên bản game khác fingerprint.
- Chỉ đánh dấu file đã lưu khi bytes thực được đưa vào repo và kiểm tra được.
- Không suy luận asset map bằng fuzzy matching; giữ unresolved để xử lý.
- Mọi bản ghi giữ nguồn, bảng, dòng hoặc đường dẫn APK khi có thể.
- Không tuyên bố 100% dữ liệu game nếu APK không chứa tài nguyên server-delivered, có bảng chưa giải mã hoặc có tham chiếu unresolved.

## Chế độ Public/Private

Repo có thể để public để làm thư viện cộng đồng, hoặc đổi sang private trong GitHub Settings khi bạn chỉ muốn dùng cá nhân. Không cần thiết kế lại catalog khi đổi visibility. Khi repo private, không nhúng GitHub token vào APK; dùng backend có xác thực hoặc Cloudflare R2/Worker với quyền truy cập được kiểm soát.

## Cập nhật phiên bản mới

Đưa APK mới vào release nguồn COC-LIO theo quy ước hiện tại, cập nhật checksum/build trong workflow, chạy workflow và kiểm tra báo cáo coverage. Phiên bản cũ được giữ trong thư mục versioned; không ghi đè dữ liệu của bản game trước.


## Tra cứu mọi namespace ID và localization

Ngoài asset lookup, kho có CLI riêng đọc trực tiếp `id-index/` và trả lại bảng nguồn cùng dòng gốc. Công cụ này không đổi hoặc gộp namespace:

- `python3 scripts/query-ids.py --global-id 1000001`
- `python3 scripts/query-ids.py --tid TID_BUILDING_CANNON`
- `python3 scripts/query-ids.py --info-tid TID_TOWN_HALL_INFO`
- `python3 scripts/query-ids.py --name "Town Hall"`
- `python3 scripts/query-ids.py --field ExportName --value town_hall_lvl1`
- `python3 scripts/query-ids.py --identifier icon_unit_barbarian`
- `python3 scripts/query-ids.py --tid TID_BUILDING_CANNON --language en`
- `python3 scripts/query-ids.py --tid TID_BUILDING_CANNON --all-languages`
- `python3 scripts/query-ids.py --text "Đại bác" --language vi`
- `python3 scripts/query-ids.py --list-fields`

Mặc định tool dùng catalog trong `data/latest.json`, ngôn ngữ bản dịch mặc định là `vi`; `--version-root` cho phép chọn fingerprint cũ. Kết quả có source table, source file, row index, field chính xác, raw source row và bản dịch tương ứng khi tìm được. Với giá trị trùng nhau ở nhiều bảng, xem table/field/row để phân biệt; không coi mọi kết quả cùng chuỗi là một ID duy nhất.

`scripts/query-assets.py` vẫn giữ nguyên cho truy vấn asset-map theo GlobalID/ShortID/UUID/path; CLI mới bổ sung tra cứu bảng ID và localization, không thay thế công cụ cũ.


## Multi-table SCINDEX assetdata và truy vấn resource/export

Kho hiện hỗ trợ riêng cấu trúc nhiều bảng của `data/assetdata.scindex` (file này không phải định dạng đơn-bảng mà decoder SCINDEX cũ xử lý). Quy trình đã giải mã 31.679 giá trị khóa 128-bit, 4.223 đường dẫn và 31.679 bản ghi thuộc bốn bảng: `swf-texture` (781), `swf` (803), `movie-clip` (26.675), `sound` (3.420). Binary gốc vẫn được giữ tại `binary-indexes/data__assetdata.scindex.bin`; JSON chia chunk lưu dưới `scindex-catalog/data__assetdata.multitable/`.

Tra cứu:
```bash
python3 scripts/query-scindex-assets.py --table-list
python3 scripts/query-scindex-assets.py --table movie-clip --limit 20
python3 scripts/query-scindex-assets.py --path sc/buildings.sc --limit 100
python3 scripts/query-scindex-assets.py --path sfx/10_anni_cake_01.ogg
python3 scripts/query-scindex-assets.py --export-name cannon_level_1
python3 scripts/query-scindex-assets.py --key-hex 0123456789abcdef0123456789abcdef
python3 scripts/query-scindex-assets.py --search cannon --limit 100
```

Khóa 16-byte vẫn được gọi là `opaque_128_bit_key`; không tự đổi tên thành GlobalID/UUID. `payload_offset`, block offsets và SHA-256 trỏ ngược về binary gốc để kiểm tra/tái trích xuất. Tổng SCINDEX hiện 21/21 decoded, nhưng coverage toàn catalog vẫn `partial` do asset references unresolved và các gap khác.


## Exact assetdata → SWF → assets.scdb → stored binary crosswalk

The published `data/generated/19.32.2/assetdata-links/` adds an exact-key crosswalk for all 31,679 records from the multi-table `assetdata.scindex`. It connects movie-clip ExportName → `swf_value_index` → SWF path → `assets.scdb` UUID → the existing asset-map storage record.

Verified against APK build 19.32.4 / game-data fingerprint 19.32.2:
- SWF bundles: 803/803 exact path-to-`assets.scdb` UUID joins; 341 source binaries stored in this repository, 462 referenced in metadata but not present in the supplied APK.
- Movie clips: 26,675/26,675 exact export-to-SWF-bundle joins. 17,872 exports point to a stored SWF binary; 8,803 exports depend on a bundle binary absent from this APK snapshot.
- Sound: 1,681/3,420 entries match exact `apk-path:<path>` asset-map keys and have stored files; 1,739 paths have no asset-map record in this APK snapshot.
- SWF texture: 781 records remain opaque-key/payload references; no exact UUID/path join has been established yet.

Lookup examples:
```bash
python3 scripts/query-assetdata-links.py --summary
python3 scripts/query-assetdata-links.py --export-name april25_event_building
python3 scripts/query-assetdata-links.py --swf-path sc/april25.sc
python3 scripts/query-assetdata-links.py --uuid 4b18244b-d09a-61d0-30ce-2e6cf4f180b2
python3 scripts/query-assetdata-links.py --storage-path attachment-assets/files/sc/april25.sc
python3 scripts/query-assetdata-links.py --path sfx/10_anni_cake_01.ogg
```

This is a container/export/resource crosswalk, not yet a GlobalID-to-artwork or level/Base validation map. Missing bundle/audio binaries remain explicitly unavailable; no replacement file or fuzzy mapping is generated.


## Exact logic-table → asset export registry and query tool

The published `data/generated/19.32.2/logic-asset-links/` adds source-row-level references from 93 decoded logic tables to SWF exports and direct APK assets. It is additive to the existing ID index and assetdata crosswalk.

Latest verified snapshot:
- 93/93 populated logic tables have source row files.
- 22,068 source logic rows scanned.
- 7,668 direct asset-path references from explicit logic fields; 7,469 resolve exactly to SCDB/asset-map files, 199 remain unresolved.
- 4,903 exact logic SWF-path + ExportName matches to `assetdata.scindex/movie-clip`; 4,872 point to stored SWF bundles, 31 to metadata-only bundles.
- 143 ExportName references were not found as exact movie-clip tuples.
- 788 level-row references gained an SWF path from the contiguous GlobalID group anchor; all 788 were confirmed by exact SWF-path + ExportName matches. They are labelled `continuation_row_path_candidate`, not assigned a verified GlobalID of their own.

Query examples:
```bash
python3 scripts/query-logic-assets.py --summary
python3 scripts/query-logic-assets.py --table-list
python3 scripts/query-logic-assets.py --global-id 1000001
python3 scripts/query-logic-assets.py --global-id 1000001 --include-continuation-candidates
python3 scripts/query-logic-assets.py --export-name town_hall_lvl1
python3 scripts/query-logic-assets.py --path sc/buildings.sc
python3 scripts/query-logic-assets.py --uuid 4b18244b-4080-fcdd-00cb-8a4990dfdfd8
python3 scripts/query-logic-assets.py --storage-path attachment-assets/files/sc/buildings.sc
```

By default, `--global-id` returns rows whose own source record contains that GlobalID. Add `--include-continuation-candidates` to include contiguous level rows whose GlobalID field is blank; those rows retain an explicit candidate status and are not silently relabelled as direct GlobalID rows.


## Exact APK 3D dependency lookup

The 3D dependency index records exact source-row links from logic/skins to model geometry and companion textures. It is separate from the artwork approval registry: an exact dependency is traceable, but is not automatically a verified item/Base/role/level artwork mapping.

Query the active catalog:
```bash
python3 scripts/query-3d-assets.py --summary
python3 scripts/query-3d-assets.py --global-id 52000000
python3 scripts/query-3d-assets.py --global-id 52000000 --field Geometry --stored-only
python3 scripts/query-3d-assets.py --search barbarian --limit 100
```

Only the stored-only result set contains binaries that passed repository size/SHA-256 verification. Metadata-only references remain visible by default. The current source report covers 1,472 exact sc3d references for 339 direct GlobalIDs from logic/skins; it is not a complete 3D index for every game category.

The API endpoint is GET /v1/lookup/3d-assets?global_id=52000000. Android/Kotlin and Dart clients expose lookup3dAssets() and guarded download3dAsset(); the community browser shows the same source references and only offers a binary link when the API marks it downloadable.

## Canonical artwork item registry — APK identity seed

The current APK-derived item-identity registry is versioned at:

- `data/generated/19.32.2/artwork-registry/registry.json`
- `data/generated/19.32.2/artwork-registry/item-inventory.candidates.json`

The item inventory contains **1,826 unique direct GlobalIDs** sourced from 12 `logic/*` CSV tables. Each item is checked against its exact raw source row (GlobalID, Name, TID/InfoTID) and retains source file, table and row index. It excludes SCINDEX resource references and does not promote inherited continuation-row IDs to item identities. This is an item-identity subset of the catalog's 14,014 GlobalIDs, not the full ID index.

Source APK: build `19.32.4`, game-data fingerprint `19.32.2`, SHA-256 `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`.

The current canonical registry has **1,826 item identities, 1,904 binary asset candidates and 0 item-to-asset mappings**. The candidate inventory covers 151 direct 2D/UI assets, 631 direct 3D assets and 1,122 visual attachment payloads. Each candidate has an exact APK source path, storage path, byte length and SHA-256 verified by CI. All candidates remain `NEEDS_REVIEW` with `Base=UNKNOWN` and `assetRole=UNKNOWN`; item identities also remain `Base=UNKNOWN` until the APK enum/schema is proven. No mapping is auto-assigned. See [current status](docs/CURRENT-STATUS.md).

Build and validate locally:
```bash
python3 scripts/build-artwork-item-inventory.py --version-root data/generated/19.32.2
python3 scripts/build-artwork-registry.py --catalog-root data/generated/19.32.2
python3 scripts/validate-artwork-registry.py --registry data/generated/19.32.2/artwork-registry/registry.json --catalog-root data/generated/19.32.2
```

CI generates the candidate inventory and canonical item registry, validates every source row and commits versioned JSON to the matching catalog. Latest successful integration run: [48452354447](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48452354447).


## GLB integrity and dependency audit

The archive includes a structural audit and a separate optional metadata decode for all 422 APK-derived Supercell Odin GLB files. The structural audit verifies manifest size/SHA-256 and GLB v2 chunk boundaries; the pinned CI decoder then validates FLA2 metadata, buffer layout, primitive-to-meshDataInfo references, Odin materials and packed animation metadata. This is not an Android renderer test and does not infer item/Base/level mappings.

Run:
\`\`\`bash
python3 tests/test-audit-gltf-dependencies.py -v
python3 scripts/audit-gltf-dependencies.py --catalog-root data/generated/19.32.2 --strict
\`\`\`

The generated report is \`data/generated/19.32.2/3d-assets/gltf-dependency-audit.json\`. See [GLB dependency audit](docs/3D-DEPENDENCY-AUDIT.md) for status definitions and limitations.


## Artwork Base evidence review

The item-level APK Base evidence report is generated from exact raw rows and keeps numeric VillageType enums unresolved until their APK definition is known. See [Base evidence review guide](docs/ARTWORK-BASE-EVIDENCE-REVIEW.md) and data/generated/19.32.2/artwork-registry/base-evidence-review.json.

## SCTX container and mipmap audit

GitHub Actions run [48524610681](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48524610681) audited all three SCTX namespaces:
- 781/781 attachment SCTX files.
- 26/26 direct 2D/UI SCTX files.
- 138/138 direct 3D companion SCTX files.
- Total: 945/945 integrity, FlatBuffers container, decompressed payload length and mipmap FNV-1a hash checks passed.

Reports are stored under \`data/generated/19.32.2/{attachment-assets,2d-assets,3d-assets}/sctx-audit-report.json\`. This validates the source payloads; it does not convert them to PNG, visually review them, prove the correct model/item association or demonstrate Android rendering.


## APK visual binary inventory

Workflow [48526141775](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48526141775) added 1,904 APK-derived binary candidates to the canonical artwork registry and validated every storage path with \`--check-files\`. Counts: 83 PNG, 945 SCTX, 342 SC, 112 SI and 422 GLB. All records stay \`NEEDS_REVIEW\` / Base \`UNKNOWN\` / role \`UNKNOWN\`; mappings remain empty until reviewed evidence ties the binary to an exact item, Base, role and level.


## Exact APK logic → 3D model and texture links

The published \`data/generated/19.32.2/3d-assets/logic-3d-asset-links.json\` links explicit \`sc3d/\` fields in APK logic rows to exact \`assets.scdb\` and asset-map records. Workflow [48526887849](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48526887849) scanned 5,284 source rows containing asset references and found 1,472 exact 3D references across 339 direct GlobalIDs in \`logic/skins\`.

Of the 1,472 references:
- 215 point to stored binary files whose manifest size/SHA-256 were verified.
- 1,257 are exact asset-registry metadata links but have no binary stored in the supplied APK snapshot.
- Fields: Geometry 339, Texture 336, NormalMap 310, MaterialMap 322, EmissionMap 165.
- 162 unique 3D binary paths are stored. Some Geometry paths are shared by multiple GlobalIDs and are not promoted to approved shared-art mappings.

Inspect an item with \`python3 scripts/query-logic-assets.py --global-id 52000000\`. The report records source table/row/field, exact path, UUID, storage path and binary status. This is direct APK resource provenance, not a reviewed artwork mapping or proof of Android rendering. Base remains UNKNOWN and canonical mappings remain empty.


## Latest canonical artwork registry status — 2026-12-10

The APK-backed numeric VillageType selector is now decoded from the same-build \`deeplinks.csv\` resource and accepted only after exact source/hash validation. Latest item Base counts: 103 BUILDER, 1 HOME, 1,722 UNKNOWN (1,826 direct APK CSV item identities total). The canonical registry preserves 1,904 binary candidates and currently has 0 item-to-artwork mappings. All candidates remain NEEDS_REVIEW; overall coverage is still partial. See [current technical status](docs/CURRENT-STATUS.md), [chat continuity](docs/CHAT-CONTINUITY.md) and [Base evidence review](docs/ARTWORK-BASE-EVIDENCE-REVIEW.md).

## Community browser and app integration clients

- Static community browser/PWA: [docs/community](docs/community/) — explicit modes for GlobalID, ShortID, UUID, asset path, TID localization (`vi`/`en`) and full game entity profiles across 26 category views with per-level source fields.
- Android starter client: [integrations/android/README.md](integrations/android/README.md) — one Kotlin file with GlobalID search/detail, ShortID/UUID/path lookup and version-pinned SHA-256-verified downloads.
- Flutter/Dart SDK: [integrations/dart/coc_id_archive/README.md](integrations/dart/coc_id_archive/README.md) — typed async client for GlobalID, asset namespaces, full game-entity profiles, localization, exact 3D dependency lookup and SHA-256-verified downloads.
- Integration overview: [docs/COMMUNITY-ARCHIVE-AND-ANDROID-INTEGRATION.md](docs/COMMUNITY-ARCHIVE-AND-ANDROID-INTEGRATION.md).
- Current exact asset references on the working catalog branch: **14,167 matched / 3 unresolved** out of 14,170. The three Town Hall base exports remain unresolved until their exact container is proven.

The community browser/PWA is already served by Cloudflare Workers. The read-only API Worker exposes centralized search and lookup; KV caches results and D1 stores catalog version history. R2 is not enabled and is not required for this public delivery path. Do not embed a personal token in an APK.


## Live community browser and API

- Community browser/PWA: https://coc-id-lio-community.coc-id-lio.workers.dev/community/
- Read-only API health: https://coc-id-lio-api.coc-id-lio.workers.dev/v1/health
- Latest catalog: https://coc-id-lio-api.coc-id-lio.workers.dev/v1/catalog/latest
- GlobalID search: `GET https://coc-id-lio-api.coc-id-lio.workers.dev/v1/search/global-ids?q=Town%20Hall&limit=30`
- One-call GlobalID detail: `GET https://coc-id-lio-api.coc-id-lio.workers.dev/v1/lookup/global-id?value=1000001`
- ShortID/UUID/path lookup: `GET https://coc-id-lio-api.coc-id-lio.workers.dev/v1/lookup/asset-identifier?namespace=short_id&value=3788967`
- TID localization: `GET https://coc-id-lio-api.coc-id-lio.workers.dev/v1/lookup/localization?tid=TID_BUILDING_CANNON&language=vi` (returns exact source text, e.g. Đại bác, with row provenance)
- Game entity search: `GET https://coc-id-lio-api.coc-id-lio.workers.dev/v1/search/game-entities?q=Barbarian&category=troops`
- Game entity profile: `GET https://coc-id-lio-api.coc-id-lio.workers.dev/v1/lookup/game-entity?value=4000000&category=troops` (all levels with source row provenance)
- Game entity groups: 26 APK-backed category views are present in the GitHub-generated index and API source. The deployed Cloudflare Worker remains on the previous category set until the separate Cloudflare rollout is completed.
- OpenAPI contract: [integrations/openapi.yaml](integrations/openapi.yaml)
- Integration: [Android client](integrations/android/README.md) · [API details](docs/INTEGRATION.md)

## Latest APK-derived Odin 3D preview set — 11/12/2026

PR [#11](https://github.com/HUY-HOA/Clash-of-Clans-ID/pull/11) contains
37 textured static PNG previews linked to 49 exact GlobalID source rows.
The pinned Blender pipeline decoded 125 local SCTX textures with zero
decode failures. The app lookup file is
`data/generated/19.32.2/3d-assets/odin-previews/index.json`; preview
images are under the adjacent `models/` directory and contact sheets under
`contact-sheets/`.

The index uses relative image paths and includes SHA-256, source-row context
and dependency status. These records are still
`UNREVIEWED_PREVIEW_CANDIDATE`, not approved canonical artwork. The output
is a static Blender preview, not an Android runtime render or animated 3D
playback. Original GLB/SCTX source files remain unchanged.
