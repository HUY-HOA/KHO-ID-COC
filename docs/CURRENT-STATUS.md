# Trạng thái kỹ thuật — Clash-of-Clans-ID

## Snapshot điều hành mới nhất — 26/12/2026

> Đây là trạng thái vận hành mới nhất trên nhánh `main`; các phần sau là lịch sử và không được dùng thay cho snapshot này.

- **Repository chuẩn:** `HUY-HOA/KHO-ID-COC`; nhánh dữ liệu chuẩn `main`.
- **Commit triển khai code mới nhất:** `1affd7aaae15681252f71780a5dc23bf477444a8`; các commit sau đó chỉ cập nhật tài liệu trạng thái/README.
- **Kiến trúc dữ liệu:** GitHub là kho gốc; website/Android/Discord đọc catalog versioned trực tiếp từ GitHub Raw. Cloudflare không nằm trong đường đọc/lưu trữ ID.
- **Catalog active:** APK Android build 19.32.4, fingerprint 19.32.2, SHA-256 `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`.
- **Độ mới nguồn:** catalog hiện tại chưa được xác minh là bản Android mới nhất. Không đổi `data/latest.json` sang phiên bản mới chỉ dựa trên metadata của bên thứ ba; cần gói Android đúng nguồn và kiểm tra chữ ký/hash/fingerprint.
- **Coverage tổng thể:** `partial`; không được mô tả là toàn bộ dữ liệu Clash of Clans đã giải mã hoặc đủ 100%.

### PR và kiểm thử đã xác minh

| Hạng mục | Trạng thái |
|---|---|
| PR #14 — audit các khoảng trống APK | Đã merge vào `main` tại commit `c2d4bdbb692bb025253220be8f139e429ff2164c`. |
| PR #16 — ID ↔ 2D ↔ 3D crosswalk và Pet Yak | Đã merge; dữ liệu Pet Yak, source provenance và audit crosswalk đã ở `main`. |
| PR #17 — readiness audit và đồng bộ bằng chứng Pet Yak | Đã merge vào `main`; các kiểm thử hậu-merge Pet Yak và ID Lookup đã PASS. |
| PR #18 — APK source intake hardening | Đã merge tại `1affd7aaae15681252f71780a5dc23bf477444a8`; actionlint, Python/Node syntax, inventory/3D contract và ID lookup CI đã PASS trên PR head. Không ingest APK mới và không đổi catalog pointer. |
| PR #15 — GitHub Pages PWA | Vẫn mở, chưa merge và chưa deploy. Head hiện tại `4b48fb85d2a1192b2536d6aa0fc4d0a81491919f`; workflow validate [51915909346](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51915909346) PASS; deploy job SKIPPED đúng chủ ý. |
| PR #10 / #11 | Vẫn mở và chưa được rebase/kiểm thử lại trên main hiện hành; không tự merge. |

PR #15 đã bổ sung cổng default-deny: deploy chỉ được chạy khi chủ repository bật Pages, quyền phát hành đã được duyệt và đặt repository variable `COC_ID_LIO_PWA_RELEASE_APPROVED=true`. Cổng này hiện nằm trong nhánh PR, chưa nằm trên `main`.

PR #18 đã đưa quy trình nạp APK có kiểm soát vào `main`: nhận nguồn Release tùy chọn (khuyến nghị private repo), kiểm tra SHA-256/ZIP/package/version/signature/fingerprint; publish mặc định tắt. Muốn cập nhật catalog phải đồng thời bật input `publish_to_main=true`, repository variable `COC_ID_LIO_CATALOG_PUBLISH_APPROVED=true` và cung cấp certificate SHA-256 đã xác minh độc lập. Cần xem `docs/APK-SOURCE-INTAKE.md`. Việc merge workflow không tự chạy extraction, không tự thêm APK và không thay `data/latest.json`.

### Coverage dữ liệu còn thiếu

- APK ZIP accounting: 6.136/6.136 entries được hạch toán; 144/144 CSV và 21/21 SCINDEX đã decode.
- ID index: 14.014 GlobalID duy nhất; asset map có 14.170 refs, 14.167 matched và 3 unresolved.
- Binary archive: 11.187 asset records, 5.884 có binary lưu.
- 3D manifest: 631 files; 1.257/1.472 refs metadata-only.
- SWF: 462/803 bundle binaries không có trong APK snapshot; 8.803 movie-clip rows phụ thuộc các bundle thiếu.
- Audio: 1.681 exact stored files đã kiểm tra; 1.739 refs không có binary exact trong APK/audio inventories.
- SWF texture: 781 keys vẫn opaque/unmapped.
- Artwork registry: 0 mapping ở trạng thái VERIFIED; candidate không tự động được nâng cấp thành mapping chính thức.
- Ba Town Hall `OverrideExportNameBase` refs còn ambiguous; một payload DAT vẫn preserved/unparsed.

Các số liệu này là khoảng trống đã xác nhận trong snapshot APK hiện tại, không phải lỗi có thể sửa bằng cách tự đặt tên hoặc ghép fuzzy. Nếu binary không có trong APK snapshot thì phải lấy một nguồn hợp lệ khác, ghi provenance và chạy lại validator.

### Sẵn sàng sản phẩm và phát hành

- **JavaScript client / catalog lookup:** có source và CI kiểm thử.
- **PWA:** có source; PR #15 chưa merge/deploy và chưa có URL Pages được xác minh.
- **Android:** có Kotlin static client; chưa có Android Studio product project hoàn chỉnh hoặc APK CoC ID LIO đã build.
- **Discord:** có JavaScript SDK/integration guidance; chưa có bot application, slash commands và deployment runtime.
- **Quyền phát hành cộng đồng:** BLOCKED cho tới khi hoàn thành rights review, phân loại data/binary, allowlist và rà soát lịch sử/release/artifact.
- **Branch protection:** `main` hiện báo `protected=false`. GitHub connection không có quyền đọc/ghi endpoint quản trị branch protection; chủ repository cần thiết lập ruleset/branch protection trong Settings.

### Việc cần đầu vào hoặc thao tác của chủ repository

1. Cung cấp gói APK/XAPK Android mới lấy từ nguồn được phép (bản hiện tại cần đối chiếu là 19.32.21 theo thông tin version history); kiểm tra package, versionCode, signing certificate, SHA-256 và fingerprint trước khi tạo catalog mới.
2. Xác nhận bằng văn bản phạm vi nội dung Supercell nào được phép hiển thị/phân phối; không suy ra quyền từ việc repository đang public hoặc từ disclaimer.
3. Trong repository Settings, bật Pages Source = GitHub Actions; chỉ sau rights review mới đặt `COC_ID_LIO_PWA_RELEASE_APPROVED=true`.
4. Bật branch protection/ruleset cho `main`.
5. Muốn có APK Android và bot Discord thực tế thì cần project Android/bot source và cấu hình runtime tương ứng; các việc này không được xem là đã hoàn tất chỉ vì có SDK.

**Kết luận vận hành:** kho ID có thể dùng làm snapshot tra cứu có provenance trên fingerprint 19.32.2; kho dữ liệu toàn diện, PWA public, Android app, Discord bot và community redistribution vẫn chưa hoàn tất.

---

# Trạng thái kỹ thuật — Clash-of-Clans-ID

**Snapshot kiểm tra:** 17/12/2026  
**Repository:** HUY-HOA/KHO-ID-COC  
**Branch:** main  
**Nguồn catalog:** GitHub Actions [run #54](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/49973071399); publication commit `de3d63f3ba2077557f3561e7abf78ef91b983dc2`.  
**APK build:** 19.32.4  
**Embedded game-data fingerprint:** 19.32.2  
**APK SHA-256:** `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`  
**Coverage tổng thể:** `partial`

> Snapshot có thẩm quyền là lần publish ngày 17/12/2026, đọc trực tiếp từ `data/latest.json`, manifests và log run #54. Các số liệu ghi ở snapshot ngày 10/12/2026 phía sau nếu mâu thuẫn thì được xem là lịch sử và phải ưu tiên số liệu trong phần này.

## Snapshot publish mới nhất — 17/12/2026

| Hạng mục | Đã xác minh |
|---|---:|
| APK ZIP entries | 6.136/6.136 |
| `assets/` + `res/` entries đã hạch toán | 5.906/5.906 |
| Package-level entries metadata-only | 230 |
| Unaccounted ZIP entries | 0 |
| Raw structured sources đã lưu | 167/167 (19.659.541 bytes) |
| CSV | 144/144 decoded; 297.727 rows |
| SCINDEX | 21/21 decoded; 45.069 rows |
| Payload files được kiểm tra lại SHA-256 | 5.892/5.892; 0 errors |
| 2D/UI trực tiếp | 574 files |
| 3D trực tiếp | 631 files |
| Visual attachments | 1.122 |
| Audio attachments | 1.681 |
| APK resources | 1.728 |
| Opaque payload được bảo toàn | 1 file; 529.137 bytes; chưa giải mã |
| Excluded SDK/auth/telemetry/optimization | 13 entries; metadata + SHA-256 |
| Asset records | 11.187 |
| Asset records có file lưu | 5.884 |
| Asset references | 14.170 |
| Exact matched / unresolved | 14.167 / 3 |
| Artwork registry | 1.826 item identities, 2.161 asset records, 0 VERIFIED mappings |

Báo cáo `apk-assets/accounting-report.json` có `status=all_zip_entries_accounted_for`. Đây là 100% hạch toán file entries thuộc APK ZIP đã xác định; không phải 100% giải mã ngữ nghĩa của mọi binary hoặc thu thập dữ liệu server-side. Overall coverage vẫn `partial`.

230 package-level files ngoài `assets/` và `res/` được lưu path/size/compressed-size/CRC32 trong `apk-assets/package-files/`; bytes gốc vẫn trong APK release. 13 tệp SDK/dịch vụ/telemetry/tối ưu được giải trình riêng bằng hash và lý do loại. Tệp `assets/khbieklakjmh.dat` được bảo toàn nguyên byte, `preserved_unparsed`, không đưa vào ID index.



## 1. Trạng thái nguồn và dữ liệu ID

| Hạng mục | Đã xác minh |
|---|---:|
| CSV nguồn | 144 |
| CSV đã giải mã | 144/144 |
| Số dòng CSV/logic/localization được giữ | 297.727 |
| Identifier-like entries trong ID index | 365.422 |
| GlobalID duy nhất trong hợp nhất CSV + SCINDEX | 14.014 |
| GlobalID source references | 17.080 |
| assets.scdb metadata rows | 6.515 |
| UUID duy nhất | 6.515 |
| ShortID duy nhất | 357 |

Các namespace vẫn phải tách biệt: GlobalID, TID/InfoTID, ShortID, UUID, Name/InternalName, ExportName, path, assetFilename và resource key. 365.422 là tổng identifier-like entries, không phải số GlobalID.

## 2. SCINDEX — trạng thái đã sửa lỗi assetdata

| Hạng mục | Kết quả |
|---|---:|
| SCINDEX source indexes | 21 |
| Prepared inputs | 21/21 |
| Decoded indexes | 21/21 |
| Failed indexes hiện tại | 0 |
| Parsed rows tổng hợp | 45.069 |
| Multi-table assetdata rows | 31.679 |
| Multi-table tables | 4 |

`data/assetdata.scindex` từng thất bại với decoder đơn bảng do cấu trúc thực tế là multi-table và thiếu input CSV giả định. Decoder mới `scripts/decode-multitable-scindex.py` đã giải mã thành công và giữ nguyên binary gốc. Lịch sử lỗi cũ được lưu trong `parser_history`; không được diễn giải lỗi parser cũ thành lỗi hiện tại.

Bốn bảng assetdata:
- `swf-texture`: 781 rows.
- `swf`: 803 rows.
- `movie-clip`: 26.675 rows.
- `sound`: 3.420 rows.

Binary gốc: `binary-indexes/data__assetdata.scindex.bin`  
SHA-256: `bd5e29bd26e5d1d356f686c7aaf958012660f49f695e14abc8e214f1d280ff9d`

Có warning lịch sử về physical row count/trailing bytes trong một SCINDEX đơn bảng. Kết quả parser được ghi là decoded; việc decoded không đồng nghĩa mọi trường opaque đã được hiểu ngữ nghĩa. Tiếp tục giữ raw binary, log và metadata.

## 3. Asset map — độ phủ hiện tại

| Hạng mục | Số lượng |
|---|---:|
| Asset records | 11.187 |
| Asset records có file thực được lưu | 5.884 |
| Tham chiếu tài nguyên từ logic | 14.170 |
| Tham chiếu matched exact | 14.167 |
| Tham chiếu unresolved | 3 |

Validator trong run #54 đã xác minh và tính lại SHA-256 cho 5.892/5.892 payload files, không có lỗi. Con số này là số payload files được kiểm tra, không đồng nghĩa với 5.892 asset records; số asset records có file lưu là 5.884.

### 3 unresolved references còn lại sau exact-export crosswalk

Bản đồ ban đầu có 134 unresolved references. Audit exact-export mới đã tìm thấy **131 tham chiếu có đúng một movie-clip row, một container và một asset binary được lưu** bằng phép so khớp `export_name` chính xác, phân biệt hoa thường. Các tham chiếu này đã được chuyển sang `matched` và đồng bộ trong ba lớp `references/`, `game-entities/` và `by-global-id/`; mỗi hàng giữ SCINDEX key, payload hash/offset, path evidence và asset UUID/SHA-256. CI xác nhận 131 top-level refs, 131 game-entity refs và 4 GlobalID refs đã cập nhật.

| Bảng nguồn | Field | Đã resolve | Còn unresolved |
|---|---|---:|---:|
| `logic/alliance_levels` | `BannerSWF` | 8 | 0 |
| `logic/collection_rarities` | `CounterExportName` | 4 | 0 |
| `logic/gem_bundles` | `ShopItemExportName` | 6 | 0 |
| `logic/gem_bundles` | `ShopInfoItemExportName` | 6 | 0 |
| `logic/special_abilities` | `IconExportName` | 12 | 0 |
| `logic/special_abilities` | `OverrideExportName` | 54 | 0 |
| `logic/special_abilities` | `OverrideExportNameBase` | 32 | 3 |
| `logic/special_abilities` | `OverrideConstructionExportName` | 4 | 0 |
| `logic/special_abilities` | `OverrideUpgradeExportName` | 1 | 0 |
| `logic/special_abilities` | `OverrideLockedExportName` | 1 | 0 |
| `logic/special_abilities` | `OverrideDamagedExportName` | 3 | 0 |
| **Tổng** | | **131** | **3** |

Ba tham chiếu còn lại đều thuộc `logic/special_abilities.OverrideExportNameBase`:
- Row 1964, `ArcherTownHallVariantAbility`: `townhall_base`.
- Row 1966, `BarbarianTownHallVariantAbility`: `townhall_lvl10_base`.
- Row 1968, `WizardTownHallVariantAbility`: `townhall_base`.

Mỗi tên có hai exact movie-clip candidates: `sc/building_bases.sc` và `sc/buildings.sc`; cả hai container đều có file đã lưu và hash hợp lệ. Vì source row không chỉ rõ container nên không chọn một trong hai. Cả ba giữ nguyên `unresolved`.

#### Breakdown của 134 unresolved trước khi áp dụng exact-export crosswalk (lịch sử)

Đây là snapshot điều tra ban đầu, trước khi 131 tham chiếu trên được xử lý; không dùng nó làm trạng thái hiện hành.

| Bảng nguồn | Field | References | Unique values | Nhận định hiện tại |
|---|---|---:|---:|---|
| `logic/alliance_levels` | `BannerSWF` | 8 | 7 | Có tên như `badge_lvl1`; không có container path kèm theo để join exact. |
| `logic/collection_rarities` | `CounterExportName` | 4 | 4 | Export name độc lập, chưa có container path exact. |
| `logic/gem_bundles` | `ShopItemExportName` | 6 | 1 | 6 row dùng `offer_item_battlepass`. |
| `logic/gem_bundles` | `ShopInfoItemExportName` | 6 | 1 | 6 row dùng `offer_item_battlepass_info`. |
| `logic/special_abilities` | `IconExportName` | 12 | 9 | Export names chưa được ghép với container bằng tuple exact. |
| `logic/special_abilities` | `OverrideExportName` | 54 | 38 | Export names chưa có container context exact trong reference. |
| `logic/special_abilities` | `OverrideExportNameBase` | 35 | 3 | Base export names; không tự xem là một asset độc lập. |
| `logic/special_abilities` | `OverrideConstructionExportName` | 4 | 2 | Thiếu container path exact. |
| `logic/special_abilities` | `OverrideUpgradeExportName` | 1 | 1 | Thiếu container path exact. |
| `logic/special_abilities` | `OverrideLockedExportName` | 1 | 1 | Thiếu container path exact. |
| `logic/special_abilities` | `OverrideDamagedExportName` | 3 | 3 | Thiếu container path exact. |
| **Tổng** | | **134** | | |


## 4. Assetdata exact crosswalk

`data/generated/19.32.2/assetdata-links/` giữ 31.679 rows:

| Table | Rows | Exact link | Stored / remaining |
|---|---:|---:|---|
| `swf` | 803 | 803 exact tới SCDB UUID + asset map | 341 stored; 462 binary không có trong APK được cung cấp |
| `movie-clip` | 26.675 | 26.675 exact tới SWF path/bundle | 17.872 thuộc bundle có binary stored; 8.803 bundle binary chưa stored |
| `sound` | 3.420 | 1.681 exact APK path keys | 1.681 stored; 1.739 chưa có trong asset map |
| `swf-texture` | 781 | Chưa có exact path/UUID mapping | Opaque keys và payload refs vẫn được giữ |

Các phép nối SWF sử dụng exact `assetdata path == assets.scdb.assetFilename`, sau đó UUID phải trỏ đúng asset-map row. Sound sử dụng exact `apk-path:<path>`. Không dùng fuzzy matching.

Ví dụ low-level join đã xác minh: `april25_event_building` → `sc/april25.sc` → UUID `4b18244b-d09a-61d0-30ce-2e6cf4f180b2` → `attachment-assets/files/sc/april25.sc`. Đây là liên kết container/export; chưa tự chứng minh GlobalID, Base, artwork role hoặc level.

## 5. Logic-table asset crosswalk

`data/generated/19.32.2/logic-asset-links/manifest.json`:

| Metric | Count |
|---|---:|
| Populated logic tables | 93 |
| Tables có source-row files | 93 |
| Source rows scanned | 22.068 |
| Rows có asset references | 5.284 |
| Explicit + continuation-candidate path refs | 8.456 |
| Direct path refs từ source fields | 7.668 |
| Direct exact path → SCDB/asset-map matches | 7.469 |
| Direct path unresolved | 199 |
| Exact SWF path + ExportName → movie-clip matches | 4.903 |
| Matched exports có stored SWF bundle | 4.872 |
| Matched exports bundle metadata-only | 31 |
| ExportName không tìm thấy exact movie-clip tuple | 143 |
| Continuation-row candidate paths được xác nhận exact | 788 |

788 continuation candidates chỉ dùng path từ group anchor làm candidate rồi xác minh exact tuple; không copy GlobalID của anchor vào source row. Query GlobalID mặc định loại nhóm candidate này trừ khi caller yêu cầu rõ.

## 6. Tài nguyên 2D, 3D và media đã kiểm kê

| Nhóm | Files | Bytes / ghi chú |
|---|---:|---|
| Direct 2D/UI bucket | 574 | bao gồm các file UI/Android resource được phân loại 2D |
| Direct 3D bucket | 631 | 422 GLB, 138 SCTX, 71 PNG |
| Visual attachments | 1.122 | 535.784.681 bytes; 341 SC + 781 SCTX |
| Audio attachments | 1.681 | Được lưu trong media namespace riêng |
| Direct video | 2 | MP4 |
| Registered extra files | 36 | Tách namespace |
| Support files | 117 | 24 font, 92 shader, 1 fingerprint |
| APK resource files | 1.728 | JSON/XML, Flutter/Android, logic, localization và runtime support |

Direct 3D inventory: 422 GLB, 138 SCTX, 71 PNG companions. Số lượng file không chứng minh model đã đủ dependency hoặc render được.

Direct 2D/UI gồm 166 JSON, 112 SI, 26 SCTX, 12 PNG và 1 SC. Không được xem mọi SCTX là ảnh raster; phải phân loại theo nội dung và metadata.

Visual attachments có 341 SC và 781 SCTX. Đây là container/texture payloads đã trích; còn phải tạo dependency graph và kiểm chứng cách đọc/render.

## 7. Công cụ và CI đã xác minh

Công cụ đã có:
- `scripts/query-assets.py`: GlobalID/ShortID/UUID/path trên asset map.
- `scripts/query-ids.py`: GlobalID, TID, InfoTID, Name/InternalName/ExportName, arbitrary field, localization và source-row provenance.
- `scripts/query-scindex-assets.py`: lookup multi-table assetdata theo table/key/path/ExportName.
- `scripts/query-assetdata-links.py`: lookup exact assetdata crosswalk.
- `scripts/query-logic-assets.py`: lookup logic-table asset references và continuation candidates.
- `scripts/audit-unresolved-asset-refs.py`: đọc reference chunks, kiểm tra count với asset-map manifest, nhóm unresolved theo table/field/relation/status và xuất JSON/Markdown; không tự đoán path/container hoặc đổi status.
- `schemas/artwork-registry.schema.json` + `scripts/validate-artwork-registry.py`: schema và validator strict cho canonical artwork registry; tách binary verification khỏi mapping verification, kiểm Base/role/level/form, aliasGroup, sharedAssetException, source rows và hash file.
- `scripts/decode-multitable-scindex.py`: decode multi-table SCINDEX assetdata.
- `scripts/audit-catalog-consistency.py`: đối chiếu fingerprint, CSV, GlobalID, ID-index, SCINDEX, asset-map và canonical artwork registry; kiểm source-inventory SHA-256, số lượng chunk và trạng thái current-vs-historical. Báo cáo tách internal consistency khỏi các gap coverage đã biết.

Các lần chạy thành công đã xác minh:
- Build APK-derived catalog: [run 48398997163](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48398997163).
- Test ID lookup tools (current PR head): [run 48595132488](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48595132488).
- Multi-table SCINDEX decoder test: [run 48399239151](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48399239151).
- Archive-wide manifest/artwork consistency audit: [run 48595132448](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48595132448), success; canonical artwork validator `--check-files` and unresolved-reference audit also passed in that run.

GitHub Actions [run #54](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/49973071399) đã publish thành công: accounting report `all_zip_entries_accounted_for`, artwork registry validator `valid=true`, `errors=[]`, và catalog validator `checked_payload_files=5892`, `hashed_payload_files=5892`, `errors=[]`. Exact export resolution khôi phục 131 refs và giữ đúng 3 Town Hall refs ambiguous. Điều này **không** có nghĩa 100% ngữ nghĩa game-data hoặc artwork coverage: 1.826 item identities, 2.161 asset records, 0 VERIFIED artwork mappings; 857 identities chưa có candidate link; overall coverage vẫn `partial`.

## 8. Các phần chưa hoàn thành

1. Điều tra thêm ngữ cảnh APK/source cho 3 unresolved `OverrideExportNameBase` references (rows 1964, 1966, 1968); giữ ambiguous nếu chưa có bằng chứng chọn giữa hai container.
2. Điều tra 462 SWF binaries không có trong APK snapshot và 8.803 movie-clip rows có bundle binary chưa stored.
3. Tìm exact source relation cho 1.739 sound paths chưa vào asset map và 781 opaque SWF-texture keys.
4. Canonical registry có 1.826 item identities và 2.161 asset records; candidate links có 3.529 direct links và 1.631 exact SC-export links. Có 0 VERIFIED artwork mappings; 857 identities chưa có candidate link. Còn thiếu review trực quan và phân loại Base/role/level/form.
5. Báo cáo exact 3D logic links đã nối 1.472 tham chiếu sc3d từ 339 GlobalID trong logic/skins; còn phải mở rộng dependency graph model/material/animation và kiểm tra các nguồn asset còn thiếu.
6. Xác minh decoder/renderers cho SC/SCTX/SI và mô hình 3D trên Android thật; chưa có bằng chứng test render thực tế.
7. R2 dung lượng lớn chưa bật; public catalog hiện được phục vụ qua hai Cloudflare Workers, API chỉ đọc, KV cache và D1 version history. R2 chỉ cần khi chuyển các binary lớn khỏi GitHub hoặc cần delivery private.
8. Tích hợp catalog vào COC-LIO chưa hoàn tất; chưa xây APK ứng dụng.

## 9. Thứ tự công việc tiếp theo

1. Tiếp tục điều tra 3 unresolved Town Hall base exports bằng source/schema evidence; không tự chọn giữa `sc/building_bases.sc` và `sc/buildings.sc`.
2. Mở rộng exact 3D links từ logic/skins sang các bảng/nhóm còn lại nếu có; điều tra 1.257 3D refs chỉ có metadata, đồng thời giữ nguyên trạng thái unresolved/metadata-only.
3. Mở rộng canonical registry: xác minh Base enum, phân role/level/form, review 1.904 binary candidates và chỉ tạo exact mappings có provenance. Hiện đã có asset inventory; chưa có mapping.
4. Kiểm tra đầy đủ model dependencies và renderer.
5. Hoàn thiện CLI/API contract, chunk loading, cache và storage.
6. Sau khi kho đạt điều kiện mới tích hợp vào COC-LIO.

## 10. Quy tắc bảo toàn và quyền thao tác

- Chỉ dùng dữ liệu APK của chủ dự án làm nguồn ID canonical. Nguồn cộng đồng/third-party không được dùng làm bằng chứng VERIFIED.
- Giữ toàn bộ file, ID, dữ liệu, script, workflow và tài liệu hiện có. Phát triển theo hướng bổ sung; mặc định số file xóa là 0.
- Không ghi đè fingerprint/catalog cũ khi có APK mới; tạo version mới.
- Không đánh dấu asset stored nếu bytes không tồn tại và không qua size/SHA-256 validation.
- Không BUILD APK nếu người dùng chưa gửi đúng lệnh `BUILD APK`.
- Không merge PR, không deploy production/live infrastructure nếu chưa được cho phép rõ ràng.
- Mọi lần cập nhật phải ghi rõ file thêm/sửa/xóa, commit, CI/test và phần còn thiếu.


## 11. Đợt phát triển bổ sung ngày 10/12/2026

### Unresolved reference audit
- Added `scripts/audit-unresolved-asset-refs.py`, `tests/test-audit-unresolved-asset-refs.py` and `.github/workflows/test-unresolved-asset-reference-audit.yml`.
- Công cụ đọc 14.170 reference rows, kiểm tra số lượng với manifest, báo 14.036 matched / 134 unresolved và nhóm unresolved theo table/field/relation/status.
- Review buckets chỉ là nhóm điều tra. Chúng không tạo container path, không chứng minh asset vắng trong APK và không đổi mapping status.
- CI synthetic tests + real APK catalog audit passed: [run 48449994218](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48449994218).

### Canonical artwork registry — item identity đã được khởi tạo
- Schema: `schemas/artwork-registry.schema.json`; validator: `scripts/validate-artwork-registry.py`; item inventory builder: `scripts/build-artwork-item-inventory.py`; registry seeder: `scripts/build-artwork-registry.py`.
- Inventory đọc GlobalID index 14.014 ID và chọn **1.826 GlobalID** có reference `source_type=csv` trong 12 bảng `logic/*`. Mỗi reference được đối chiếu chính xác với raw table row: GlobalID, Name, row index, TID và InfoTID. 1.864 CSV GlobalID references thuộc namespace/bảng khác và 13.390 SCINDEX references không bị coi là item identities trong artwork registry.
- 1.826 item records được tạo trong `data/generated/19.32.2/artwork-registry/registry.json`; candidate inventory có tại `data/generated/19.32.2/artwork-registry/item-inventory.candidates.json`.
- Provenance: APK build `19.32.4`, fingerprint `19.32.2`, SHA-256 `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`. Registry lưu SHA-256 của candidate inventory nguồn.
- Hiện cả **1.826 item đều Base=UNKNOWN và coverageStatus=UNKNOWN**; đây là chủ ý vì chưa có enum/literal source evidence đủ để phân loại HOME/BUILDER/GLOBAL. Không suy diễn Base từ số hoặc tên.
- Canonical registry hiện có **1.826 items, 1.904 binary candidates, 0 mappings**. 1.904 asset record đều NEEDS_REVIEW, Base/role UNKNOWN; binary integrity được kiểm tra riêng, không có artwork mapping nào tự gán hoặc được duyệt VERIFIED. Đây là inventory binary, chưa phải artwork catalog hoàn chỉnh.
- Validator kiểm tra item source references trên raw table gốc; từ chối ID kế thừa từ continuation rows, source row không tồn tại, GlobalID/Name/TID/InfoTID mismatch, candidate inventory hash mismatch, cross-Base, sai role/level/form, asset chưa VERIFIED được mapping VERIFIED, alias/shared-asset thiếu duyệt.
- CI hoàn chỉnh cho inventory + registry generation + raw-source validation + commit dữ liệu đã passed: [run 48452354447](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48452354447). Inventory/provenance test trước đó: [run 48451892776](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48451892776). Strict registry validator regression suite: [run 48452220639](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48452220639).

### Documentation reconciliation
- Updated `docs/CURRENT-STATUS.md`, `README.md`, `PROJECT-REQUIREMENTS.md`, `docs/CHAT-CONTINUITY.md` and `docs/ARTWORK-AND-3D-SPEC.md` to make 21/21 SCINDEX the current state and mark 20/21 / ENOENT notes as historical.
- No existing data tables, IDs, assets or binaries were removed in this batch.

### Remaining work from the pre-resolution snapshot (superseded)
- Exact path/container resolution for the original 134 unresolved refs; 131 were subsequently resolved by exact SCINDEX export evidence, leaving 3 ambiguous.
- Resolve or document the 462 SWF, 8.803 movie-clip bundle, 1.739 sound and 781 texture mapping/storage gaps.
- Phân loại Base cho 1.826 direct CSV logic IDs từ enum/schema evidence; populate artwork assets/mappings bằng APK/official-source evidence.
- Build/verify 2D+3D dependencies và actual SC/SCTX/SI/GLB renderer behavior.
- Storage/API and COC-LIO integration remain incomplete.


## 12. GLB Odin: kiểm tra container và giải mã metadata — 10/12/2026

Đợt audit structural ban đầu dùng \`scripts/audit-gltf-dependencies.py\` và workflow \`audit-gltf-dependencies.yml\`. Run 48505350538 đạt 8/8 kiểm thử; 422/422 GLB có đúng kích thước, SHA-256 và ranh giới chunk GLB v2. Cả 422 file đều dùng chunk \`FLA2\` + \`BIN\`, không dùng JSON glTF tiêu chuẩn.

**Trạng thái hiện hành đã tiến thêm:** workflow 48509797912 chạy \`scripts/decode-supercell-odin-glb-metadata.py\` trên đủ 422 file bằng decoder bên ngoài được ghim commit trong checkout tạm. Báo cáo \`data/generated/19.32.2/3d-assets/odin-model-decode-report.json\` xác nhận:
- 422/422 metadata decode thành công; 0 lỗi integrity, decode, buffer layout hoặc Odin validation.
- 1.129 mesh/primitive, 69.220 node, 115 skin.
- 136 meshDataInfo, 272 vertex descriptor, 789 vertex attribute; 1.129/1.129 primitive reference hợp lệ.
- 139 Odin material record: 136 character và 3 uber.
- 290 model có animation metadata riêng; 20.222 keyframe và 25.958 packed track-node.
- Không có external URI được ghi trong report.

Decoder GPL chỉ được checkout tạm trong CI; không vendor source vào kho và không đưa decoder Blender vào APK/runtime. Kết quả là **metadata/layout decoded**, không phải kiểm tra render Android. Chưa chứng minh texture/material/shader đã được ghép đúng hoặc model đã render được.

Báo cáo structural đầu tiên vẫn được giữ tại \`data/generated/19.32.2/3d-assets/gltf-dependency-audit.json\` để kiểm tra outer container, chunk offset/length và hash. Xem \`docs/3D-DEPENDENCY-AUDIT.md\`.

Coverage tổng thể vẫn \`partial\`: artwork registry còn 0 assets/0 mappings, Base chưa xác minh đầy đủ và chưa có Android renderer test.


## 13. Item-level Base evidence review — cập nhật 10/12/2026

Đã thêm scripts/build-artwork-base-evidence-review.py, tests/test-build-artwork-base-evidence-review.py và workflow build-artwork-base-evidence-review.yml. Workflow 48506241597 thành công; test và tạo báo cáo đều đạt.

Báo cáo tại data/generated/19.32.2/artwork-registry/base-evidence-review.json:
- 1.826/1.826 item identities được kiểm tra lại với đúng raw GlobalID, Name, table và row index.
- 104 item có trường VillageType dạng số, cần enum definition để giải nghĩa; không chuyển 0/1 thành Base theo phỏng đoán.
- 91 item chỉ có name/table hints; 1.631 item chưa có bằng chứng Base ở source row.
- 0 item được tự gán literal Base trong inventory hiện tại.

Báo cáo không thay đổi canonical registry. Toàn bộ 1.826 item vẫn giữ Base=UNKNOWN cho tới khi có enum/schema APK chính xác và được review. Xem docs/ARTWORK-BASE-EVIDENCE-REVIEW.md.

## 14. Giải mã metadata model Odin FLA2 — cập nhật 10/12/2026

Workflow 48509797912 thành công. Công cụ scripts/decode-supercell-odin-glb-metadata.py dùng decoder tùy chọn ghim commit b72900106865d0dd3b9f55f1cdd3d7cd9e0106c4 trong checkout tạm của CI; mã nguồn GPL không được copy vào repository và không được đưa vào APK/runtime.

Báo cáo data/generated/19.32.2/3d-assets/odin-model-decode-report.json xác nhận:
- 422/422 GLB đúng size/SHA-256 và decode được FLA2 metadata; 0 decode failure, 0 buffer layout failure, 0 Odin validation failure.
- 1.129 mesh/primitive, 69.220 node, 115 skin.
- 136 meshDataInfo, 272 vertex descriptors, 789 vertex attributes; cả 1.129 primitive đều trỏ tới meshDataInfo hợp lệ.
- 139 Odin material records; shader: character 136, uber 3.
- 290 model có metadata animation riêng; 20.222 keyframe và 25.958 packed track-node.
- 0 external URI trong glTF JSON; geometry dùng bufferView/BIN và custom Odin descriptors.

Đây là giải mã metadata/cấu trúc, không phải renderer test. Registry vẫn có 0 asset mapping; chưa nối model/texture companion vào đúng GlobalID/Base/level. Không kết luận 422 model đều xem được trong COC-LIO.

## 15. Kiểm toán SCTX — attachment, 2D trực tiếp và 3D companion

Workflow 48524610681 chạy \`scripts/audit-sctx-assets.py\` trên cả ba manifest; toàn bộ ba job audit, upload artifact và commit report đều thành công. Kết quả report hiện hành:
- Attachment SCTX: **781/781** integrity, cấu trúc, decompressed payload length và hash đạt.
- Direct 2D/UI SCTX: **26/26** đạt.
- Direct 3D companion SCTX: **138/138** đạt.
- Tổng: **945/945** SCTX đã kiểm tra; 0 parse failure, 0 integrity failure, 0 payload size mismatch.

Chi tiết theo namespace:
- Attachment: 596 ZSTD, 72 RAW và 113 RAW_OR_UNKNOWN; 768 ASTC_RGBA8_6x6, 12 ASTC_RGBA8_4x4, 1 ASTC_RGBA8_8x8; 677 kích thước khác nhau.
- Direct 2D: 26 ZSTD, đều ASTC_RGBA8_6x6.
- Direct 3D: 138 ZSTD; 40 ASTC_RGBA8_6x6, 41 ASTC_RGBA8_8x8, 57 ASTC_SRGBA8_8x8.

Parser đọc FlatBuffers bằng vtable field offsets, mipmap descriptor và FNV-1a 64-bit hash; kiểm tra size/hash của từng mipmap. Đây là xác minh container và payload bytes, **không phải** PNG conversion, visual review, texture-to-model mapping hoặc runtime render test.

Báo cáo:
- \`data/generated/19.32.2/attachment-assets/sctx-audit-report.json\`
- \`data/generated/19.32.2/2d-assets/sctx-audit-report.json\`
- \`data/generated/19.32.2/3d-assets/sctx-audit-report.json\`

Những bước còn lại: xuất/preview ảnh ASTC nếu cần, kiểm tra trực quan, nối đúng 138 SCTX companion với model/material/texture reference có bằng chứng, rồi thử renderer thực tế. Không gán texture theo tên gần giống.


## 16. APK visual binary candidate inventory — cập nhật 10/12/2026

Workflow [48526141775](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48526141775) thành công. Công cụ \`scripts/populate-artwork-asset-inventory.py\` đã thêm các binary visual assets vào canonical registry theo storage path và source APK path chính xác; không thay đổi item identities và không tạo mappings.

Kết quả trong \`data/generated/19.32.2/artwork-registry/registry.json\`:
- 1.826 item identities giữ nguyên.
- **1.904 binary asset records** được thêm: 151 direct 2D/UI, 631 direct 3D và 1.122 visual attachment payloads.
- Theo extension: 83 PNG, 945 SCTX, 342 SC, 112 SI và 422 GLB.
- Mỗi record có source APK path, source APK SHA-256, storage path, byte length và SHA-256 của binary lưu trữ. Workflow kiểm tra file tồn tại và size/hash trước khi commit.
- Tất cả 1.904 asset record giữ \`assetVerificationStatus=NEEDS_REVIEW\`, \`declaredBase=UNKNOWN\`, \`verifiedBase=UNKNOWN\`, \`assetRole=UNKNOWN\`. Đây là candidate records đã kiểm tra toàn vẹn bytes, chưa được review nội dung/role/Base/level; không đưa vào runtime resolver.
- Mappings vẫn **0**; không có item nào bị gán tài nguyên theo tên hoặc phỏng đoán.

Workflow chạy 6 regression tests, build inventory, chạy canonical registry validator với \`--check-files\`, kiểm số lượng namespace và upload artifact registry. Artifact: \`apk-artwork-binary-candidate-registry\`. Không có file hay asset cũ nào bị xóa.


## 17. Exact logic row → 3D model/texture links — cập nhật 10/12/2026

Workflow [48526887849](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48526887849) đã chạy thành công. Công cụ \`scripts/build-logic-3d-asset-links.py\` quét các bảng logic có asset references, giữ source row và chỉ nối bằng source value/path exact tới \`assets.scdb\` + \`asset-map\`. File report: \`data/generated/19.32.2/3d-assets/logic-3d-asset-links.json\`.

Kết quả:
- 5.284 hàng logic có asset references được quét.
- **1.472 tham chiếu sc3d** thuộc \`logic/skins\`, từ **339 GlobalID trực tiếp**; mỗi hàng giữ GlobalID/Name/TID/source row.
- 1.415 đường dẫn nguồn duy nhất; 162 binary path duy nhất đã lưu.
- 1.472/1.472 tham chiếu nối chính xác tới metadata trong asset registry; không dùng fuzzy/substring.
- **215 tham chiếu** trỏ tới file thật đã lưu và được xác minh size/SHA-256; **1.257** có metadata exact nhưng binary không có trong APK snapshot.
- Theo field: Geometry 339; Texture 336; NormalMap 310; MaterialMap 322; EmissionMap 165.
- Geometry: 339 refs từ 339 GlobalID; 49 có GLB thật đã lưu/hash verified, 290 chỉ có metadata exact.
- Có đường dẫn Geometry dùng chung giữa nhiều GlobalID; ví dụ các path được chia sẻ bởi 2–4 ID. Vì vậy không tự tạo mapping VERIFIED/shared-asset exception.

Report là liên kết nguồn logic → model/texture, không phải mapping artwork đã được review. Base vẫn UNKNOWN; các texture/model chưa được kiểm tra trực quan hoặc render trên Android. Mappings trong canonical artwork registry vẫn 0.


## 19. APK-proven Base enum and registry reseed — 10/12/2026

The previous item-level Base review in Section 13 is superseded for items carrying numeric \`VillageType\` values. The owner-provided APK contains the decoded \`assets/csv/deeplinks.csv\` resource. Both independent actions, \`OpenShop\` and \`OpenLayoutEditor\`, declare an integer parameter named \`village\` and explicitly describe \`0==Home\` and \`1==BuilderBase\`. The decoder report and decoded resource SHA-256 are checked before the numeric values are interpreted.

Current candidate inventory and canonical registry were regenerated from the same APK source:
- Direct APK CSV logic item identities: **1,826**, each still checked against its exact raw GlobalID/Name/source row.
- Base classifications: **103 BUILDER, 1 HOME, 0 GLOBAL, 1,722 UNKNOWN**.
- The 104 classifications are backed by exact numeric \`VillageType\` values and the APK deeplink evidence; other numeric values and items without sufficient source evidence remain UNKNOWN.
- No Base was assigned from a name prefix, table hint, ID range or guess.
- The canonical registry still contains **1,826 items, 1,904 binary asset candidates and 0 item-to-artwork mappings**.
- All 1,904 binary candidates remain \`NEEDS_REVIEW\`; declared/verified Base and artwork role remain UNKNOWN. Binary hash verification is not visual or mapping approval.
- Existing assets and mappings are preserved by the registry seeder; this update adds no mapping and removes no data.

The previous \`base-evidence-review.json\` and its 104 \`numericEnumRequiresDefinition\` count are a historical report from before the Deeplinks evidence was added. Use the refreshed \`item-inventory.candidates.json\`, \`registry.json\` and the validator result as the current state until that auxiliary report is regenerated.

CI evidence:
- Candidate inventory generation + full canonical registry validation passed: [run 48532688266](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48532688266).
- Schema/validator regression suite passed: [run 48532688571](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48532688571).

This resolves Base only for 104 of 1,826 items. It does not complete artwork roles, level/progression classification, binary visual review, item-to-asset mapping, 3D/texture rendering or COC-LIO integration. Overall coverage remains \`partial\`.


## 20. Archive-wide consistency gate — 10/12/2026

Đã bổ sung `scripts/audit-catalog-consistency.py`, `tests/test-audit-catalog-consistency.py` và workflow `.github/workflows/audit-catalog-consistency.yml`. Audit kiểm tra sự nhất quán giữa `data/latest.json`, coverage, GlobalID index, ID index, SCINDEX manifest, asset-map manifest, canonical artwork registry và SHA-256 của candidate inventory.

Workflow này là baseline pre-resolution: nó audit 134 unresolved references trước khi exact-export resolver được bổ sung. CI thành công: [run 48595132448](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48595132448). Trạng thái sau xử lý được ghi tại Section 21 và run [48599268387](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48599268387).

Kết quả hiện hành:
- Internal consistency: **PASS**.
- 144/144 CSV và 21/21 SCINDEX decoded; 45.069 SCINDEX rows.
- 365.422 ID-index entries; 14.014 unique GlobalIDs; 17.080 source references.
- 10.295 asset records; 4.992 stored; 14.167/14.170 references matched; 3 unresolved.
- 1.826 artwork item identities, 1.904 binary candidates, **1.826 items without mappings**. Base: 1 HOME, 103 BUILDER, 1.722 UNKNOWN. All 1.904 binary candidates remain `NEEDS_REVIEW`.

Audit `PASS` chỉ xác nhận các manifest/index totals và source hashes nhất quán. Exact-export resolver đã xử lý 131 tham chiếu bằng bằng chứng duy nhất; 3 ambiguous còn lại không bị tự gán. Audit không tự gắn artwork, không chứng minh binary absent trong APK là không tồn tại ở nguồn server-side, và không nâng catalog coverage khỏi `partial`. Historical parser ENOENT của single-table decoder được giữ trong `parser_history`; current multi-table decoder status vẫn 21/21.

Code và tài liệu đang nằm trên draft PR [#2](https://github.com/HUY-HOA/Clash-of-Clans-ID/pull/2), chưa merge vào `main`.


## 21. Exact unique export-name resolution — 10/12/2026

Đã thêm `scripts/apply-unique-export-name-resolutions.py` và `tests/test-apply-unique-export-name-resolutions.py`. Rule mới chỉ nhận `export_name` exact, phân biệt hoa thường, khi đúng một movie-clip row, một SWF path, path từ value-index và FlatBuffer khớp nhau, `assetFilename`/UUID khớp đúng assets.scdb/asset-map và binary đã lưu có SHA-256. Mọi kết quả giữ nguyên SCINDEX source row/key/payload evidence.

Kết quả CI trên catalog thật:
- **131/134** unresolved references được đổi sang `matched`; **3** Town Hall base exports có hai container candidates được giữ unresolved.
- Đồng bộ 131/131 records trong `asset-map/references/`, 131/131 trong `game-entities/`, và 4/4 references có GlobalID trong `by-global-id/`.
- Asset references: **14.167 matched / 3 unresolved** trên tổng 14.170.
- Strict artwork registry validation `--check-files`, manifest consistency audit, unresolved-reference audit, candidate audit và regression tests đều passed.
- Audit workflow: [run 48599268387](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48599268387). ID lookup workflow: [run 48599268659](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48599268659).
- Workflow commit dữ liệu đã xác minh vào nhánh PR; branch HEAD: `83d02b3bcd5113b9fd9d43827c9c4b6bca78d690`.

Internal consistency vẫn **PASS**, nhưng catalog coverage vẫn `partial`: artwork registry chưa có item-to-asset mappings, 1.722 item Base UNKNOWN và 1.904 binary artwork candidates NEEDS_REVIEW. Exact container/export crosswalk không đồng nghĩa với artwork approval hoặc Android render readiness. PR [#2](https://github.com/HUY-HOA/Clash-of-Clans-ID/pull/2) vẫn là Draft và chưa merge vào `main`.

## 22. Full GlobalID namespace and raw-source coverage audit

Added `scripts/audit-global-id-reference-coverage.py`, its regression tests, the `audit-global-id-reference-coverage.yml` workflow and `docs/GLOBAL-ID-REFERENCE-AUDIT.md`. This audit covers the complete `global-id-index/` and does not expand the artwork identity set or modify asset mappings.

Expected APK build 19.32.4 / fingerprint 19.32.2 snapshot:
- **14,014** distinct indexed GlobalID values and **17,080** source references.
- **3,690/3,690** CSV references are validated against the exact raw source table, row index, GlobalID and Name when populated.
- **1,826** direct `logic/` CSV references remain classified as entity candidates for subsequent category/Base/artwork review.
- **1,864** non-logic CSV references remain a separate source-specific identifier namespace; they are not automatically treated as artwork items.
- **13,390** SCINDEX references remain a separate resource/index namespace and are not promoted into entity identities.
- Mixed-source identifiers retain every source reference and classification; the same numeric string appearing in two tables/namespaces is not silently collapsed into an assumed game item.

This audit checks provenance and index coverage. It does not prove that every indexed value is a visible game entity, and it does not change the canonical artwork registry. The existing exact-export resolution remains **14,167/14,170 matched with 3 unresolved**. The three unresolved Town Hall base exports remain ambiguous between multiple containers; they must stay unresolved until APK evidence distinguishes the correct container.

The CI workflow now watches both `tables/logic/**` and `tables/csv/**`, because the audit validates both source namespaces. Regression tests and the real-catalog report are run independently from the catalog-consistency and artwork-registry validators.
## 23. SC container version audit and pinned v5 parser probe

The archive adds two read-only SC inspection utilities:
- `scripts/audit-sc-container-versions.py` checks every canonical `.sc` binary against its registry size/SHA-256 and records the exact header version/descriptor range.
- `scripts/audit-sc5-parser-compatibility.py` invokes the pinned upstream `sc5-parser` `--info` command only for exact SC v5 header candidates. Other versions and malformed headers are not passed to the v5 parser.

CI installs the parser from fixed commit `9108080256a0df6cd772d81afdbc26047d79d78d`. The completed archive-wide audit run [48622243764](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48622243764) passed this v5 probe. The active catalog header inventory contains 342 canonical SC candidates, all version 6, so the v5 parser is correctly skipped for this snapshot; this does not extract or approve artwork.

The SCTX preview pipeline separately decodes mipmap 0 to contact sheets after size/hash/mipmap validation. It does not change source files or canonical artwork approval. Third-party versions, licenses and usage are listed in `THIRD-PARTY-NOTICES.md`.
## 24. SC2 v6 header correction and read-only export preview path

The active SC candidates were identified as version 6 from the version field. The SC header auditor was corrected to parse the v6-specific two-byte flags before reading the descriptor length; regression tests cover both v5 and v6 header layouts.

The earlier header inventory counted 342 canonical SC files, all with version field 6. The v5-only parser is therefore skipped for this catalog. A separate transient SC2 v5/v6 reader/renderer, pinned at `rawnullbyte/SC-Studio` commit `be656dcd12ac88d1ca7986c8985dacb812bf9506`, has been added for a read-only v6 preview probe.

`scripts/build-sc6-export-contact-sheets.py` now:
- verifies each `.sc` byte length and SHA-256 against the canonical registry;
- opens only valid SC v6 candidates;
- checks external SCTX/KTX references against exact canonical paths, size and SHA-256;
- uses the archive's SCTX ASTC mip-zero decoder for SCTX texture sidecars;
- renders named movieclip/shape/textfield resources to preview images and contact sheets, sampling up to three frames for animated resources;
- records parser failures, dependency gaps and resource-level render failures without changing source bytes or artwork approval.

The upstream renderer documents its output as approximate, not Titan Engine rendering. The completed audit [48622243764](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48622243764) passed the SC2 v6 parse/dependency-checked preview stage and uploaded its reports/contact sheets. This remains a preview/inspection stage, not a production Android renderer or artwork mapping approval.
## 25. Exact GlobalID-to-artwork candidate index

Added `scripts/build-artwork-mapping-candidates.py` and its regression tests. The catalog-consistency workflow generates `artwork-registry/mapping-candidates.json` from the exact logic source row links and the canonical artwork registry.

The index separates:
- direct source GlobalID rows verified against the canonical item's exact table/row/GlobalID/Name provenance;
- exact direct visual asset path → SCDB/asset-map records and stored binary hashes;
- exact SC export links requiring the decoded `(SWF path, ExportName)` tuple;
- continuation-row resource candidates retained in a separate context-only array, never assigned a direct item ID.

The candidate index is a separate review artifact. It does not modify canonical `registry.json` mappings, infer Base/role/level/form, change asset approval statuses, or create VERIFIED mappings. Its report counts are generated by CI and must be read from the versioned `mapping-candidates.json` after the integrated run finishes.
### SC v6 preview scope refinement

The SC v6 renderer now reads its allowlist from exact movie-clip links on direct GlobalID logic rows. A bundle is previewed only for a verified `(SWF path, ExportName)` pair associated with the same SC storage asset. Continuation-row context is not promoted to item identity and is excluded from direct-item preview generation. This reduces unnecessary rendering while preserving the full raw SC binary and complete source link index.

## 26. Community browser and Android copy-in integration — 2026-12-11

Added a dependency-free static browser under `docs/community/`. It loads `data/latest.json`, all three active GlobalID chunks and the two direct GlobalID asset-map chunks. Search supports GlobalID, source name, TID, source table and source file. Selected records show source provenance and resolve matched asset keys through `asset-key-index.json` to only the required asset chunks. Only binaries marked `stored_in_repository=true` are linked; asset references are explicitly not presented as canonical artwork approval.

Added `integrations/android/ClashArchiveClient.kt` and its copy-in README. The client resolves the active version pointer, searches the full GlobalID index, returns source and unresolved references, resolves exact asset-key locations, downloads stored binaries into app cache and verifies SHA-256 before returning them. Network calls are blocking and must run off the Android main thread. The client does not render SC/SCTX/SI or GLB formats.

Added `tests/test-community-integration.py` and `.github/workflows/test-community-integration.yml` for browser syntax, service-worker syntax, PWA manifest/icon dimensions, install prompt hooks and Android client contract. The latest main-branch run [48626623883](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48626623883) and ID lookup run [48626623870](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48626623870) completed successfully.

Also synchronized `data/latest.json` to the current exact asset-map counts: 14,170 total references, 14,167 matched and 3 unresolved. The three remaining Town Hall `OverrideExportNameBase` records remain deliberately unresolved because both `sc/building_bases.sc` and `sc/buildings.sc` are exact candidates; no container is guessed.

Ghi chú lịch sử: mục 28 ghi nhận kiến trúc Cloudflare Worker tại thời điểm 11/12/2026. Quyết định triển khai sau đó đã chuyển sang GitHub Raw trực tiếp, không dùng Cloudflare làm ID store/proxy/cache/trung gian. Không xem URL Worker cũ trong mục 28 là endpoint hiện hành; trạng thái PWA GitHub Pages cần được xem theo PR #15 và cấu hình Pages hiện tại.

## 28. Historical only — Community PWA and Cloudflare delivery — 2026-12-11 (SUPERSEDED)

> **Historical snapshot only.** The Cloudflare Worker deployment described below documents the 11/12/2026 state and is superseded by the direct GitHub Raw architecture selected later. Do not use it as the active data path or re-enable Cloudflare as a proxy/cache/intermediate store without a new explicit project decision.

The public community browser/PWA is deployed at `https://coc-id-lio-community.coc-id-lio.workers.dev/community/`. Its web app manifest, SVG icon, verified 192×192 and 512×512 PNG icons, service worker and browser-native install prompt make the app shell installable/cacheable on supported mobile browsers. The raster icons are reproducibly generated by `scripts/build-community-pwa-icons.py` and `.github/workflows/build-community-pwa-icons.yml`. The latest icon build run [48626434916](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48626434916) completed successfully. Catalog data remains online and versioned.

The Android client now defaults to `https://coc-id-lio-api.coc-id-lio.workers.dev/`. The API Worker is read-only and uses the existing KV cache and D1 catalog-version history. The community Worker serves the frontend and proxies the catalog API and `/data/*` paths. GitHub `main` remains the canonical source; R2 is not enabled. Worker deployments and the active workers.dev subdomain were confirmed through the Cloudflare account API. A direct external HTTP smoke request from this execution environment was blocked, so browser access is not claimed as independently end-to-end tested here.

The Android Kotlin client remains a copy-in integration source, not a compiled APK. SC/SCTX/SI/GLB rendering still requires application-specific format handlers.


## 29. Completed build and remaining explicit coverage limits — 2026-12-11

The main-branch build/validation state is:
- Archive-wide catalog consistency and SC/SCTX/SC v6 preview audit: [GitHub Actions run 48622243764](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48622243764), success. Its 35.8 MB artifact `active-catalog-consistency-audit` includes consistency reports, unresolved-reference reports, mapping candidates and generated preview/contact-sheet outputs.
- PWA integration checks: [run 48626623883](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48626623883), success.
- ID lookup tool tests: [run 48626623870](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48626623870), success.
- Reproducible raster PWA icon build: [run 48626434916](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48626434916), success.

The active catalog remains **partial**, not 100% complete:
- 14,167/14,170 exact asset references matched; 3 Town Hall base exports remain ambiguous and unresolved.
- 1,826 canonical item identities and 1,904 binary artwork candidates are retained; 0 item-to-artwork mappings are approved. Unknown Base/role/level states are not guessed.
- Supplied APK inventory gaps remain: 462 SWF binaries, 8,803 movie-clip bundles and 1,739 sound references without stored asset binaries/mappings, plus 781 SWF-texture references without exact mapping.
- The Android deliverable is a copy-in Kotlin client source, not a compiled APK. Production Android rendering for SC/SCTX/SI/GLB remains outside this build.
- Cloudflare R2 is disabled; GitHub remains the canonical public data store and Workers provide the API/frontend delivery layer.


## 30. App-ready API and Android integration — 2026-12-11

PR [#5](https://github.com/HUY-HOA/Clash-of-Clans-ID/pull/5) is merged to `main` at commit `c3530f20a30a1c9a44a5746477add4aa18910261`. The archive now has a preferred app-facing contract; new mobile clients do not need to load and scan the raw index/chunk structure.

### App-facing API

The existing API Worker `coc-id-lio-api` was updated through the Cloudflare account API. Deployment succeeded with deployment ID `7afb6cb57e8f4341a80553a37119930d`, worker tag `25b2edb503a8409aa788017a3b5d68a0`. The existing KV and D1 bindings, worker.dev service and read-only mode were retained. Cloudflare confirmed the D1 database name is `coc_id_lio_catalog`; `wrangler.toml` uses that exact name and the existing database ID. Both Worker `workers.dev` subdomains remain enabled. Observability logs and traces are enabled with 10% sampling and query-string redaction.

New endpoints:
- `GET /v1/search/global-ids?q=...`: exact GlobalID first, then source name, TID, table and source file; result limit 1–80.
- `GET /v1/lookup/global-id?value=...`: one-call GlobalID source record, exact asset-map references, unresolved references, asset metadata and counts.
- Stored binary download remains `GET /data/generated/<version>/<storage_path>`; app must verify SHA-256 and only offer records with `stored_in_repository=true`.

Search/lookup responses are cached in KV under the active game-data version. GitHub `main` remains canonical and D1 retains version history. The API remains GET/HEAD/OPTIONS only; no write endpoints or client secrets were added.

### App integration deliverables

- `integrations/android/ClashArchiveClient.kt`: copy-in Kotlin client now exposes `searchGlobalIds()`, `lookupGlobalId()`, version-pinned `downloadAsset()`, SHA-256 validation, catalog refresh and optional Executor callback wrappers.
- `integrations/android/README.md`: quick-start with INTERNET permission, client initialization, search/detail/download examples and app flow.
- `integrations/openapi.yaml`: OpenAPI 3.1 contract for the public endpoints.
- `cloudflare/workers/coc-id-lio-api/src/index.js` and `wrangler.toml`: reproducible Worker source/config; deployment instructions are in that directory's README.
- `cloudflare/workers/coc-id-lio-community/src/index.js` and `wrangler.toml`: tracked source/config for the public PWA frontend and `/v1/*` + `/data/*` forwarding; deployment instructions are in that directory's README.
- `docs/community/app.js`: community browser uses the same API instead of loading all index and asset-map chunks on startup.
- Integration tests check Worker/API contracts, JavaScript syntax, PWA shell, and Android SDK integration.

Validation:
- PR integration run [48630023340](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48630023340): success; Worker JS syntax, browser JS syntax, service worker syntax and Python contract tests all passed.
- Main-branch API runtime integration test [48631177764](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48631177764): success; executes the real Worker handler against the checked-in versioned catalog, tests Town Hall search, GlobalID lookup, KV result caching, D1 version persistence, health, CORS, OPTIONS, GET-only policy and path traversal rejection. The same suite checks that Wrangler config points to the existing Cloudflare KV namespace and D1 database.
- Final Cloudflare/frontend/OpenAPI regression run [48632131485](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48632131485): success; checks both Worker sources, the Community Worker cache policy, API runtime against the checked-in catalog, OpenAPI endpoint contract and Cloudflare deploy bindings. The concurrent ID lookup suite [48632131481](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48632131481) also passed.
- PR merged; main-branch validation runs [48630229178](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48630229178) (community/API integration) and [48630228985](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48630228985) (ID tools) both completed successfully. After the PWA cache-version bump, the follow-up community integration run [48630548136](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48630548136) also completed successfully.
- Cloudflare API confirmed the Worker upload succeeded and retained its KV/D1 binding definitions.
- Community Worker was redeployed as version 4, deployment ID `28f1f647cd084162a9d07fcd819728b5`; mutable app shell files now use `Cache-Control: no-cache` and immutable style/icon files receive a longer cache. The service worker cache key was bumped to `coc-id-community-shell-v2`, so installed PWA clients drop the previous shell cache when the worker updates.
 Direct external HTTP smoke requests to the workers.dev URLs were not accessible from this execution environment, so endpoint behaviour is not claimed as independently verified through a real public HTTP client in this session.

The Android client remains an SDK source file, not a full application or compiled APK. The host app project and package/application architecture are not present here; this repo can prepare the backend, API contract and copy-in client, but cannot merge the SDK into an app repository it does not contain. Production renderers for SC/SCTX/SI/GLB remain application-specific. Current catalog coverage remains `partial`; 3 asset references remain unresolved and artwork mappings are not automatically approved.


## 31. App-first asset identifier lookup — 2026-12-11

PR [#7](https://github.com/HUY-HOA/Clash-of-Clans-ID/pull/7) merged to `main` at `39e93e9bffd6b179c1523034b8fe06026be4fd84`.

The read-only API now supports:
- `GET /v1/search/global-ids?q=...` — exact GlobalID first, then source name/TID/table/file.
- `GET /v1/lookup/global-id?value=...` — source provenance, exact asset-map relations, unresolved references and asset records.
- `GET /v1/lookup/asset-identifier?namespace=short_id|uuid|path&value=...` — exact lookup in the requested reverse-index namespace, followed by exact asset-key resolution.

ShortID, UUID, GlobalID and resource path remain separate namespaces. The new lookup requires an explicit namespace, validates its syntax and does exact matching only. It does not infer a GlobalID from a ShortID/UUID or guess paths.

Both mobile SDKs expose the new calls:
- Kotlin: `lookupShortId()`, `lookupUuid()`, `lookupAssetPath()`.
- Dart/Flutter: `lookupShortId()`, `lookupUuid()`, `lookupAssetPath()`.

The API Worker was redeployed successfully on 2026-12-11 with final deployment ID `158630ca-e1b7-4d2c-b791-b1b282793dd9`, version ID `11546c31-50a8-412c-aeb6-bb218b69a048`, 100% traffic. This version includes case-normalized UUID lookup and exact ShortID/UUID/path resolution. Existing KV `COC_ID_CACHE`, D1 `DB`, read-only routes and workers.dev subdomain were retained.

Validation:
- Final main integration workflow [48708476000](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48708476000): success; tests API syntax/runtime against the checked-in catalog, exact ShortID/UUID/path lookups, uppercase UUID normalization, unsafe path/namespace rejection, cache, read-only policy, community Worker and OpenAPI contract.
- Main ID lookup workflow [48708476109](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48708476109): success.
- Final main Dart SDK workflow [48708500208](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48708500208): success; `dart format`, `dart analyze` and all unit tests, including ShortID, UUID and positive asset-path lookup.

The new API deployment was confirmed through Cloudflare's account control plane and deployment traffic allocation. A direct external HTTP smoke test from this execution environment remains unavailable; public endpoint behaviour is runtime-tested against the checked-in APK catalog in GitHub Actions.


## 32. Multi-namespace community browser — 2026-12-11

The community PWA search form now has an explicit namespace selector:
- GlobalID / source name / TID / source table / source file.
- ShortID.
- UUID.
- Asset path.

For ShortID, UUID and path, the browser calls `/v1/lookup/asset-identifier` and displays the exact reverse-index record plus related asset metadata. The GlobalID flow remains on `/v1/search/global-ids` and `/v1/lookup/global-id`. Namespace selection is explicit; the browser does not guess identifier types.

The PWA shell cache was bumped to `coc-id-community-shell-v3`. Community Worker mutable frontend routes, including CSS, now use `Cache-Control: no-cache` to avoid retaining the old search form. Cloudflare community Worker deployment is active at 100% traffic:
- Deployment ID: `b7d50262-3048-471f-9587-0a26ac6ce175`.
- Version ID: `b0a7df1b-438c-48fc-a775-b12a67f53dfc`.
- Public app: `https://coc-id-lio-community.coc-id-lio.workers.dev/community/`.

Validation:
- Community/API integration run [48708984554](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48708984554): success; PWA namespace selector, API route usage, Worker cache policy, JS syntax and runtime contract.
- ID lookup run [48708984655](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48708984655): success.
- API Worker remains deployed at 100% traffic with the asset-identifier route; see section 31 for deployment/version IDs.

The browser continues to distinguish metadata-only records from stored binaries and only displays a binary link when `stored_in_repository=true` with an exact storage path.


## 33. Source-backed TID/InfoTID localization for apps — 2026-12-11

PR [#8](https://github.com/HUY-HOA/Clash-of-Clans-ID/pull/8) merged to `main` at commit `6665c9a52f009723d0b9f3b1491a1f921dabed35`.

The public read-only API now exposes:
- `GET /v1/lookup/localization?tid=TID_BUILDING_CANNON&language=vi`
- `GET /v1/lookup/localization?tid=TID_BUILDING_CANNON&language=en`

The endpoint uses the exact versioned APK-derived localization table for the requested language. Default language is `vi`; `en` maps to `localization/texts.csv`. It does not machine-translate, silently substitute another locale, or invent missing text. Invalid TID values and locale codes not present in the active catalog are rejected. Results preserve TID, language, table, source CSV, source row index, text column and exact text. KV caching is keyed by game-data version, language and TID.

Verified against the checked-in catalog:
- `TID_BUILDING_CANNON`, `vi` → `Đại bác`, source `localization/vi.csv`, row 18.
- `TID_BUILDING_CANNON`, `en` → `Cannon`, source `localization/texts.csv`, row 18.

Both app SDKs expose `lookupLocalization()`:
- Kotlin: `integrations/android/ClashArchiveClient.kt`, default language `vi`.
- Dart/Flutter: `integrations/dart/coc_id_archive/lib/coc_id_archive.dart`, with typed `LocalizationLookupResult` / `LocalizationEntry`.

The API Worker was redeployed on 2026-12-11:
- Worker deployment ID: `256f2a5f-c8dd-452a-886b-f461f3ef44c6`.
- Worker version ID: `bba632f8-83b5-405c-9c6f-0a6832ce6108`.
- Latest deployment also advertises `asset-identifier-lookup` and `tid-localization-lookup` in `/v1/health` for capability discovery.
- Traffic allocation: 100%.
- Existing KV `COC_ID_CACHE`, D1 `DB`, observability and workers.dev subdomain were retained.

Validation:
- PR integration/runtime workflow [48710172341](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48710172341): success; real catalog returns both localized strings and source row provenance; validates unsupported-language behavior and the overall API/PWA contracts.
- PR ID lookup workflow [48710172357](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48710172357): success.
- PR Dart SDK workflow [48710172351](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48710172351): success after changing the Vietnamese HTTP mock to UTF-8 bytes; `dart format`, `dart analyze` and all 10 unit tests passed.
- Main integration workflow [48710322352](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48710322352): success.
- Main ID lookup workflow [48710322395](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48710322395): success.
- Main Dart SDK workflow [48710322424](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48710322424): success; formatting, analysis and tests all passed.
- Final health capability regression / main integration workflow [48710904564](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48710904564): success; also confirms the Worker advertises both new lookup capabilities.
- Final ID lookup workflow [48710904806](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48710904806): success.

The localization client is ready for app integration. It returns source-backed strings; it does not add an automatic translation engine or replace localization tables embedded in the official game client.


## 34. PWA localization search mode — 2026-12-11

The community PWA now also includes a dedicated `Dịch TID / InfoTID` mode with a language picker for Vietnamese (`vi`) and English (`en`). It calls `/v1/lookup/localization` and displays:
- exact localized text from the active APK-derived catalog;
- selected language and catalog version;
- source localization table and CSV file;
- original source row index and text column.

This mode is separate from GlobalID search and ShortID/UUID/path reverse-index lookup. It does not translate text or substitute another language when a key is missing. The app shell cache was bumped to `coc-id-community-shell-v4` so installed PWA clients evict the prior shell and receive the language picker.

Community Worker remains at 100% traffic on deployment `b7d50262-3048-471f-9587-0a26ac6ce175`, version `b0a7df1b-438c-48fc-a775-b12a67f53dfc`. The active Worker source was checked to confirm `index.html`, `app.js`, `styles.css`, manifest and service-worker script use `Cache-Control: no-cache`; therefore the newly fetched PWA files are not held behind a stale Worker browser cache.

Validation:
- Main Community/API integration [48710653463](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48710653463): success; PWA namespace options, localization endpoint usage, language control, app JS syntax, service-worker syntax, API Worker runtime fixtures and contract tests.
- Main ID lookup suite [48710653342](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48710653342): success.

The PWA remains a browser-based reference client; Kotlin and Dart/Flutter SDKs remain the preferred in-app integration interfaces.


## 35. Source-backed game entity profiles — 2026-12-11

PR [#9](https://github.com/HUY-HOA/Clash-of-Clans-ID/pull/9) merged to `main` at commit `0a8b2c07d32bb72cc86f92128768d529c09a3329`.

### Versioned entity index

Catalog `19.32.2` now includes a generated `app-entity-index` with 26 category views and 1,662 grouped view records (the Defense view is a subset of Buildings):

| Category | Grouped entities |
|---|---:|
| Buildings | 109 |
| Defenses (subset of buildings) | 41 |
| Troops / units | 213 |
| Heroes | 8 |
| Spells | 155 |
| Traps | 21 |
| Pets | 18 |
| Hero equipment | 64 |
| Guardians | 10 |
| Squads | 12 |
| Capital buildings | 62 |
| Capital troops | 41 |
| Capital spells | 16 |
| Capital traps | 5 |
| Capital districts | 9 |
| Capital squads | 9 |
| Obstacles | 142 |
| Capital obstacles | 82 |
| Scenery | 106 |
| Skins | 449 |
| Village objects | 44 |
| Capital village objects | 1 |
| Apprentices | 4 |
| Seasonal defenses | 5 |
| Seasonal defense archetypes | 17 |
| Mini levels | 19 |

Each object stores its base identity, category, GlobalID where present, TID, InfoTID, source table/file/row and ordered `levels[]`. Each source row preserves the original row index and all non-empty fields as strings. `level_field` records the exact APK column used (`BuildingLevel`, `TroopLevel`, `VisualLevel` or `Level`); `row_kind` distinguishes a level row from a non-level source row. `level_count` counts only rows with a real level value, while `source_row_count` counts all retained rows. This avoids inventing levels for skins, obstacles and scenery. No DPS/AttackSpeed unit conversion, derived-stat calculation, missing-value filling or inferred mapping is performed. Some source rows intentionally have no GlobalID. The PWA labels the raw `AttackSpeed` and `AltAttackSpeed` fields without appending a unit; their unit semantics remain unverified and no ms/seconds/tick conversion is applied. Reused TIDs (for example the Cannon and Lightning source entries) are returned as ambiguous; callers can use GlobalID to select the exact object.

### App-facing API

- `GET /v1/search/game-entities?q=Barbarian&category=troops` — search by name, GlobalID, TID or InfoTID; returns source-backed summaries.
- `GET /v1/lookup/game-entity?value=4000000&category=troops` — full object profile with all source level rows.
- Supported category filters: all 26 categories listed in the versioned index table above, including Hero Equipment, Guardians, Squads, Clan Capital entities, obstacles, scenery, skins, village objects, apprentices and seasonal defense data.
- If a query matches multiple records, the API returns `ambiguous=true`, the exact match list, and `entity=null`; it never silently picks one.

### SDKs and PWA

- Dart/Flutter: `searchGameEntities()`, `lookupGameEntity()`, all 26 category filters, typed summary/profile/level models with `levelField`, `rowKind` and `sourceRowCount`.
- Android/Kotlin: same generic methods and all 26 category filters, plus `lookupBuilding()`, `lookupDefense()`, `lookupTroop()`, `lookupHero()` and `lookupSpell()`; level models preserve `levelField`, `rowKind` and `sourceRowCount`.
- Community PWA: a dedicated `Hồ sơ đối tượng trong game` mode, group selector, searchable result cards, per-level statistics table and expandable raw source JSON.

### Reproducible generation

`scripts/build-app-entity-index.py` builds the index from the active catalog in `data/latest.json`. Workflow `Build app entity profile index` refreshes it when the active pointer or logic source tables change. The integration pipeline also runs `python scripts/build-app-entity-index.py --check` to ensure the committed files exactly match generated source data.

### Cloudflare deployment

API Worker `coc-id-lio-api` was redeployed on 2026-12-11:
- Deployment ID: `c9625fc8-7f27-4348-b806-7aa67fcb0d8b`.
- Worker version ID: `c422f41a-ac3f-46f5-91f9-41bdc594c02d`.
- Traffic allocation: 100%.
- Existing KV `COC_ID_CACHE`, D1 `DB`, observability and workers.dev domain retained.
- Health capabilities now include `game-entity-search` and `game-entity-lookup`.

### Final validation

- PR Community/API integration [48720124685](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48720124685): success; 22 API runtime tests, generated index `--check`, OpenAPI and integration contract tests.
- PR Dart SDK [48720124664](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48720124664): success; format, analyze and unit tests.
- PR ID tools [48720124710](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48720124710): success.
- Main Community/API integration [48720270290](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48720270290): success.
- Main Dart SDK [48720270311](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48720270311): success.
- Main ID tools [48720270342](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48720270342): success.
- Main index refresh [48720270393](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48720270393): success.
- PWA game-entity UI integration [48720536303](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48720536303): success.
- PWA ID/API lookup [48720536358](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48720536358): success.

## 36. PWA game entity profile mode — 2026-12-11

The public community browser now offers `Hồ sơ đối tượng trong game` as a separate search mode:
- Search all categories or filter to buildings, defenses, troops, heroes, spells, traps or pets.
- Result cards show name, available GlobalID/TID, category, level count and source file.
- Selecting a result loads the exact API profile; GlobalID is preferred, otherwise the selected category's TID/name is used.
- Profiles display a per-level table (HP, DPS, AttackSpeed, range, speed, housing space, cost, resource and other available fields) and expandable raw JSON.
- Ambiguous TIDs display their match list instead of selecting one.

The PWA shell cache was bumped to `coc-id-community-shell-v5`. Community Worker already serves mutable app-shell files with `Cache-Control: no-cache` and dynamically proxies the GitHub main source, so the UI change uses the existing 100%-traffic Community Worker deployment without replacing its routing or API proxy.

Validation:
- Main Community/API integration [48720536303](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48720536303): success, including browser JS, service worker, API runtime, entity-index reproducibility and static PWA contracts.
- Main ID lookup [48720536358](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48720536358): success.
## 37. Expanded APK entity profiles and GitHub validation — 2026-12-11

The app-facing entity catalogue and API source now expose all 26 APK-backed category views in the table in section 35. The generated manifest for fingerprint `19.32.2` contains 1,662 grouped view records across those categories; the Defense view is a subset of Buildings, so this is not 1,662 unique game objects.

The grouping logic now retains the original level-column name and source row kind. Verified examples from the APK source tables include:
- `logic/characters.csv`: Barbarian uses `VisualLevel`.
- `logic/character_items.csv`: Hero Equipment uses `Level`.
- `logic/capital_characters.csv`: Clan Capital units use `TroopLevel`.
- Skins and obstacles remain source rows with no invented level value.

TIDs that resolve to multiple source entities remain ambiguous; exact-name lookup or another unique identifier is required. The source data is not rewritten or augmented with third-party IDs.

Validation on `main`:
- [Community/API integration 48721404806](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48721404806): success; generator, API runtime tests, Worker/browser/service-worker syntax, deterministic index check and community integration contracts passed.
- [ID lookup tools 48721404829](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48721404829): success.
- [Dart archive SDK 48721312208](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48721312208): success; formatting, analysis and package tests passed.
- [App entity index build 48721037170](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48721037170): success; the generated versioned index was published to the repository.

**Cloudflare rollout remains a separate phase.** The existing deployed `coc-id-lio-api` is still on version `c422f41a-ac3f-46f5-91f9-41bdc594c02d` with 100% traffic and its D1/KV bindings intact. The 26-category API changes and the new health capability discovery are validated in GitHub source but have not yet been uploaded to that live Worker. The GitHub API source's `/v1/health` response now advertises the full `entity_categories` array so clients can discover supported filters. Do not describe these additional categories as live until the Cloudflare deployment is updated and smoke-tested.


## 38. Exact 3D dependency lookup across CLI, API, community PWA and SDKs — 11/12/2026

The APK-derived 3D dependency report is now accessible through a version-aware query tool and app-facing clients. The implementation is additive; it does not change the APK ID index, 3D binary inventory, canonical artwork mappings or asset approval states.

### Implemented
- Added `scripts/query-3d-assets.py` with active-catalog discovery, summary output, exact GlobalID/name/TID/path/field filters, free-text search, bounded result limits and a `--stored-only` mode. Metadata-only links remain visible by default. The CLI never treats a source path or filename similarity as proof of a different mapping.
- Added `tests/test-query-3d-assets.py` and `.github/workflows/test-query-3d-assets.yml`. The workflow compiles the CLI, runs seven regression tests and smoke-tests the active APK report for a hash-verified Geometry reference.
- The API contract and source expose `GET /v1/lookup/3d-assets?global_id=<GlobalID>`. The response retains source table/file/row/field, path, UUID/type, binary status, size and SHA-256. A `download_url` is returned only when the exact APK link is backed by an archive file whose manifest size and SHA-256 were verified.
- `docs/community/app.js` renders the 3D dependency section inside a GlobalID detail view. The UI shows metadata-only entries but creates a download link only for a same-origin archive URL explicitly marked `downloadable=true`. The PWA shell cache is now `coc-id-community-shell-v6`.
- Android/Kotlin `ClashArchiveClient` now provides `lookup3dAssets()`, `download3dAsset()` and `lookup3dAssetsAsync()`. Dart/Flutter provides typed `ThreeDAssetLookupResult`, asynchronous `lookup3dAssets()` and `download3dAsset()`. Both clients refuse metadata-only downloads, retain the lookup catalog version and reuse the existing SHA-256-checked binary downloader.
- Updated root README, `docs/INTEGRATION.md`, Android and Dart integration guides, and static integration tests.

### Current source coverage (unchanged APK snapshot)
The existing builder scans 5,284 source rows in the 93 populated logic tables. It finds 1,472 exact `sc3d/` references in `logic/skins`, linked to 339 direct GlobalIDs; no additional direct `sc3d/` logic references were found in the other scanned tables. This is an exact source-field crosswalk, not proof that every game entity has a 3D model.

| Metric | Current report |
|---|---:|
| Exact `sc3d` references | 1,472 |
| Direct GlobalIDs | 339 |
| Unique source paths | 1,415 |
| Unique stored binary paths | 162 |
| Exact links with stored binary + size/SHA-256 verified | 215 |
| Exact metadata-only links | 1,257 |
| Fields | Geometry 339; Texture 336; NormalMap 310; MaterialMap 322; EmissionMap 165 |

The separate GLB structural audit still reports 422/422 container/integrity checks passed and zero missing local dependency paths. However, 0 standard glTF JSON documents were parsed; all 422 are preserved Supercell Odin FLA2 containers. They are not yet validated as render-ready standard glTF files. No renderer-ready or artwork-verified status has been assigned. Canonical artwork mappings remain 0 and the existing 1,904 visual candidates remain `NEEDS_REVIEW`.

### Validation on main
- [3D dependency CLI workflow 48724172293](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48724172293): success; Python compile, seven regression tests and active-catalog smoke test passed.
- [Community archive integration 48723872714](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48723872714): success; community UI, API route/static integration contracts and PWA checks passed.
- [Dart archive SDK 48724261997](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48724261997): success; format, analyze and package tests passed.

### Explicitly not done
- No APK was built.
- No Cloudflare production Worker was deployed or traffic shifted. The endpoint/client source is committed and validated in GitHub; the live API must be checked and deployed as a separate, explicitly authorized phase.
- No new APK fingerprint or new game-data version was introduced.
- No ID was imported from a community source, and no artwork mapping was approved from filename similarity.


## 12. Bảo toàn toàn bộ APK ZIP — run #54 ngày 17/12/2026

- APK ZIP: 6.136 file entries. Trong đó 5.906 nằm trong `assets/` và `res/`; 230 nằm ngoài hai vùng này và được lập inventory metadata tại `apk-assets/package-files/`.
- Accounting validator: `all_zip_entries_accounted_for`; 5.906/5.906 mục `assets/` + `res/` đã được giải trình qua payload manifest, structured-source manifest, dedicated SCDB/SCINDEX pipeline, opaque quarantine hoặc excluded metadata; không còn mục chưa hạch toán.
- Structured raw sources: 167/167 lưu ở `structured-source-assets/files/`, 19.659.541 bytes; gồm 144 CSV, 21 SCINDEX, 1 SCDB, 1 fingerprint. Từng file giữ ZIP archive path, size, CRC32 và SHA-256; accounting validator tính lại SHA-256.
- Opaque payload: `assets/khbieklakjmh.dat`, 529.137 bytes, được giữ nguyên ở `opaque-assets/files/`, SHA-256 `5077bd8f07c11e7a6b63bd67c7a6babba2ee4a9ed72cc09bd38b3a5081d4c2c3`, trạng thái `preserved_unparsed`. Phân tích bounded signature/entropy không tìm thấy common magic hoặc zlib/gzip/raw-deflate stream; không thể kết luận semantic format.
- Excluded metadata: 13 tệp SDK/authentication/telemetry/optimization được liệt kê trong `excluded-assets/manifest.json` cùng size/CRC32/SHA-256 và reason. Binary không được chép vào catalog public vì không phải nội dung game cần cho ID/artwork lookup.
- Package-level metadata-only: 230 file entries gồm DEX/native libraries, signatures, package/library metadata. Bytes gốc vẫn nằm trong APK release nguồn; catalog không chép executable/platform payload vào thư mục game assets.
- Catalog validator: 5.892/5.892 payload files được tính lại SHA-256, không lỗi. Artwork validator: `valid=true`, không errors. Overall coverage vẫn `partial` do binary không có trong APK, opaque references, 3 refs ambiguous và artwork mapping chưa được duyệt.

## Bổ sung đánh giá phần còn thiếu — 23/12/2026

Đợt rà soát tiếp theo được theo dõi tại [docs/REMAINING-APK-EXTRACTION.md](REMAINING-APK-EXTRACTION.md). Catalog nền vẫn là APK 19.32.4 / fingerprint 19.32.2; không thay đổi các binary nguồn hoặc trạng thái canonical chỉ để làm đẹp số liệu.

- Âm thanh: 3.420 SCINDEX sound rows; 1.681 đã nối chính xác tới audio file lưu trong kho; 1.739 không tìm thấy exact path trong 1.681 audio attachments và 31 audio registry files hiện có. Công cụ audit mới kiểm tra cả exact path và size/SHA-256.
- Texture SWF: phép nối exact 128-bit key hex với 6.515 UUID chuẩn hóa cho 0 match; 781 keys tiếp tục giữ opaque_unmapped để chờ schema/source relation.
- Các gap đã xác nhận khác vẫn giữ nguyên: 462 SWF binary không có trong APK snapshot; 8.803 movie-clip rows phụ thuộc bundle chưa stored; 1.257 3D references metadata-only; 3 Town Hall base refs unresolved; artwork registry 0 VERIFIED mappings; 1 DAT payload preserved_unparsed.
- Các con số “không có trong APK snapshot” chỉ áp dụng đúng APK/hash nêu trên. Không lấy dữ liệu cộng đồng hoặc server-side làm thay thế và không suy luận file bị thiếu từ tên.

## Trạng thái hoàn tất truy xuất APK — kiểm chứng 23/12/2026

Chi tiết theo từng nhóm được lưu tại [docs/REMAINING-APK-EXTRACTION.md](REMAINING-APK-EXTRACTION.md). Kết quả mới nhất dưới đây được ưu tiên hơn các ghi chú điều tra cũ trong tài liệu này.

- **Âm thanh:** workflow audit [51261172709](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51261172709) PASS. 3.420 sound rows; 1.681 asset-map key/storage pointers khớp chính xác tới audio binary; 1.739 refs chưa có asset-map và không có file exact trong audio inventory; 1.712 tệp audio đã được kiểm tra kích thước/SHA-256, 0 lỗi; 0 storage mismatch.
- **SWF-texture:** 781 key rows đã được thử nối exact với SCINDEX value path, 6.515 UUID, 781 attachment IDs và 772 giá trị FNV mipmap khác nhau; 0 exact match ở các phép thử đó. Giữ `opaque_unmapped`; không gán SCTX theo số lượng trùng.
- **SWF/movie-clip:** 803 SWF rows exact-linked; 341 binary lưu trong APK, 462 metadata-only/not present in APK. Movie-clip 26.675 rows; 17.872 thuộc bundle đã lưu, 8.803 thuộc bundle chưa lưu.
- **3D:** 1.472 direct references trên 339 GlobalID; 215 binary đã lưu/hash-verified (49 GLB + 166 SCTX); 1.257 exact metadata-only (290 GLB + 967 SCTX), có UUID/path nhưng không có binary trong APK.
- **Artwork:** 1.826 identities, 2.161 asset records, 0 VERIFIED mappings; 857 identities không có candidate link. Có 50 skin-icon direct refs và 42 scenery icon/thumbnail refs trong SCTX source-link report; đây là bằng chứng để review, chưa phải mappings được duyệt.
- **Town Hall base exports:** 3 rows 1964/1966/1968 thiếu `OverrideSWF`; hai container candidates cùng exact match. Giữ unresolved vì source row không chọn container.
- **Opaque DAT:** `assets/khbieklakjmh.dat`, 529.137 bytes, entropy cao, không có magic signature/standard-deflate candidate được xác minh. Đã bảo toàn nguyên bytes, chưa giải mã.
- **Renderer:** 945/945 SCTX structure/payload checked, 422/422 GLB metadata decoded, 137 SC v6 info containers previewed (115 + 22); không đồng nghĩa mọi asset đã render trong Android hoặc được map artwork.

**Kết luận phạm vi:** phần ID/bảng nguồn và phần payload có thật trong APK đã được kiểm kê/giải mã theo baseline. Các nhóm binary vắng trong APK hiện tại (1.739 sound files, 462 SWF, 8.803 movie-clip rows phụ thuộc bundle, 1.257 3D binaries) không thể được tạo bằng cách chạy lại cùng APK. Chỉ tiếp tục tìm quan hệ schema/decoder có bằng chứng, review artwork, và kiểm thử renderer; không lấy binary từ nguồn ngoài hoặc suy đoán mapping.

## 2D SCTX preview — source-linked candidates (23/12/2026)

Workflow [51263516990](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51263516990) PASS sau khi sửa assertion theo đúng schema của report. Kết quả namespace 2D:
- 26/26 SCTX binaries được kiểm tra lại size/SHA-256.
- 26/26 giải mã được ASTC mipmap level 0; 0 lỗi; 2 contact sheets.
- Nguồn logic ghi 50 skin icon references thuộc 50 direct GlobalIDs và 42 scenery icon/thumbnail references thuộc 23 source rows.
- 25 asset paths có exact source link; 1 `image/water.sctx` không có source-field match.
- Contact sheets được mở và kiểm tra: nhóm background/scenery, skin/character icons và water texture đều tạo preview ảnh. Không thấy lỗi decode ở 26 ảnh.
- Không tạo mapping, không gán Base/role/level/form, không đổi trạng thái `NEEDS_REVIEW` hoặc runtime approval. Đây là preview mip0, không phải Android/Titan Engine renderer test.

Artifact: `source-linked-2d-sctx-review-9981e0dc3b0fb713ce2dfba1a80c96583f09f3c4` (2 PNG contact sheets + JSON report, retention 14 ngày). Workflow chỉ đọc source APK assets; không sửa dữ liệu nhị phân hoặc canonical artwork registry.
## Shared skin-icon source links — review finding (23/12/2026)


## Shared skin-icon source links — review finding (23/12/2026)

Rà 50 dòng direct `logic/skins.Icon` trong `2d-assets/sctx-source-links.json` đối chiếu với bảng `tables/logic/skins.json` cho thấy 11 SCTX path duy nhất được dùng chung:
- `bk_original.sctx`: 35 source rows; ngoài Barbarian King còn có nhiều pet, apprentice và nhân vật khác.
- `guardian_longshot.sctx`: 4 source rows (Longshot, Sniffer, Logger, Returner).
- `bc_original.sctx`: 2; `builder_original.sctx`: 2.
- `aq_original.sctx`, `bm_original.sctx`, `dd_original.sctx`, `guardian_smasher.sctx`, `gw_original.sctx`, `mp_original.sctx`, `rc_original.sctx`: mỗi file 1 source row.

Đây là exact field/path reuse trong APK, không phải bằng chứng rằng mỗi đối tượng có artwork riêng hoặc mọi hình xem trước đều mang đúng ngữ nghĩa nhân vật. Đặc biệt `bk_original.sctx` hiển thị chân dung Barbarian King nhưng được tham chiếu từ 35 GlobalID; giữ toàn bộ source rows, không tự phân phối ảnh theo tên gần giống và không tạo mapping VERIFIED. Các candidate vẫn `NEEDS_REVIEW`.


## 3D companion SCTX preview — 23/12/2026

Workflow [51264313549](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51264313549) PASS. Namespace `3d-assets`:
- 138/138 SCTX binaries được xác minh lại size/SHA-256.
- 138/138 giải mã được ASTC mipmap level 0; 0 lỗi; tạo 7 contact sheets.
- Trong logic 3D crosswalk có 166 stored SCTX references trỏ đến 125 unique SCTX paths; field counts: MaterialMap 49, NormalMap 49, Texture 49, EmissionMap 19.
- Còn 967 SCTX logic refs metadata-only, thuộc tập 1.257 3D refs metadata-only (290 GLB + 967 SCTX); không có binary trong APK snapshot.
- 13 SCTX files của namespace 3D không nằm trong 125 unique paths của logic/skins crosswalk hiện tại; giữ là inventory file đã trích, không tự gán cho GlobalID.

Đã mở 7 contact sheets. Các file giải mã thành texture atlases và các map dữ liệu; preview không phải material/UV/shader validation hay Android runtime render. Toàn bộ 138 candidate vẫn `NEEDS_REVIEW`; không có mapping hoặc runtime approval nào thay đổi.

Artifact: `3d-companion-sctx-review-feabe9125fe2267bf2f052f124dd8dcb2971a886` (7 PNG contact sheets + JSON report; retention 14 ngày).
## Cross-table 3D texture link reconciliation — 23/12/2026


## Cross-table 3D texture link reconciliation — 23/12/2026

Of 13 SCTX paths outside the 125 unique `logic/skins` stored paths, 10 are linked by the independent exact `csv/3d` crosswalk. That report has 24 exact refs, 6 direct GlobalIDs, 19 unique asset paths (6 GLB + 13 SCTX), and all 19 binaries stored/verified. Direct IDs: `69000000` Mortar Rocket, `69000001` Mortar Rocket 2, `69000002` Mortar Rocket 5, `69000003` April25_RRAltProjectile, `69000004` April25_RRProjectile, `69000005` Firecracker Tower Projectile lvl1.

The ten non-overlapping SCTX paths are the Mortar Rocket 01/02/05 Texture/NormalMap/MaterialMap paths and Firecracker Tower Projectile lvl1 Texture/NormalMap/MaterialMap. Shared mortar 02 NormalMap/MaterialMap point exactly to mortar 01 textures. The April25 projectile SCTX paths are exact shared source links in `csv/3d` and already overlap the 3D inventory.

Three SCTX files remain without exact source-field references in the current `logic/skins` and `csv/3d` crosswalks: `grandwarden_default_01.sctx`, `grandwarden_default_01_emission.sctx`, `grandwarden_default_01_material.sctx`. They have exact asset-map path/UUID metadata but no proven GlobalID/source field; do not map them to Grand Warden by filename alone.
## APK PNG visual inventory — reviewed (23/12/2026)


## APK PNG visual inventory — reviewed (23/12/2026)

Workflow [51265385446](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51265385446) PASS: 340/340 canonical PNG candidates rechecked for size/SHA-256 and decoded by Pillow; 12 contact sheets; 0 decode errors. Namespace split: 269 under `2d-assets` (9 sheets) and 71 under `3d-assets` (3 sheets). All 340 remain `NEEDS_REVIEW`; 0 mappings created; no runtime approval changed.

Visual review of all sheets classifies the direct 2D PNG inventory as 2 debug-font images + 10 game sprite/effect/atlas/range images + 257 Android/app resource images. The `res/drawable-*` assets include Android widget states, Google sign-in, Braze and Helpshift icons, error/connectivity/reload indicators, notifications and launcher-icon density variants; these are not generic game entity portraits. The 71 3D PNG files are environment/irradiance maps for game/menu/wardrobe/themed environment lighting. They are not model geometry or independent entity artwork.

No visual corruption or decode failure observed. Small/density-specific files stay accounted for; do not promote an icon to an item artwork mapping from visual appearance or filename alone.

Artifact `all-apk-png-review-f036605143aff16fdb8b1820ab1dd32248df2169` contains 12 sheets + report, retained 14 days.
## SC container header audit — all candidates are v6 (23/12/2026)


## SC container header audit — all candidates are v6 (23/12/2026)

Workflow [51266755816](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51266755816) PASS with focused header-parser regression tests:
- 342/342 canonical SC files size/SHA-256 verified.
- 342/342 have `SC` magic, version=6 and structurally valid descriptor range.
- 0 SC v5 candidates; 0 invalid/unknown headers.
- Inventory split: 341 SC attachments + 1 direct 2D/UI SC file `2d-assets/files/sc/supercell_id.sc`.
- 137 `info_*.sc` containers already have SC v6 visual-preview batches (115 + 22); 205 non-info SC containers remain for targeted content/export preview (204 attachment files + direct 2D `supercell_id.sc`).

This is header/integrity evidence only, not a full Document parser/dependency/render audit for all 342 files. No SC bytes, registry mappings or runtime approval were changed. Artifact `apk-sc-container-header-audit-b1cdc3fb620d7ea2ab2527691f284188b09578ee`, 14-day retention.


## `sc/buildings.sc` — exact direct GlobalID export preview (23/12/2026)

The report artifact from workflow [51267967091](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51267967091) records successful SC v6 parsing, exact dependency verification and rendering:
- One SC v6 container; size 2,400,268 bytes; SHA-256 `a811e5c247bcbed4e48c56d9e2eb2fc9432be4a846e50192b071dff34172592a`.
- 20,885 indexed resources; 3,076 declared export names.
- 180/180 direct unique ExportNames found/rendered; 333 frame samples; 12 contact sheets; 0 parse/dependency/render failures.
- Exact evidence totals: 233 source-reference rows, 228 distinct GlobalIDs and 180 unique exports. Split: `logic/buildings.SWF` 84 rows/84 IDs/70 exports; `logic/obstacles.SWF` 111/111/95; `logic/traps.SWF` 18/18/13; `logic/traps.BigPictureSWF` 5 additional reference rows; `logic/skins.ShadowSWF` 15/15/2.
- All external SCTX textures were present and size/SHA-256 verified.
- All 12 contact sheets opened. They contain not only buildings but obstacles, traps, seasonal/event props and shadow exports. The `ShadowSWF` output is not the skin's full portrait/model.

The initial run's strict validation expected only the 70 exports from `logic/buildings.SWF`, while the actual direct-GlobalID crosswalk across all tables correctly selected 180 exports. The rendering step succeeded; a corrected strict workflow run is required to mark the CI gate PASS. No artwork mapping or runtime approval changed; the source bytes remain unchanged.

## Bổ sung preview SC v6 có GlobalID — 23/12/2026

Các workflow preview bổ sung dùng đúng một container SC mỗi lượt, exact source path + GlobalID + ExportName; tất cả đều kiểm tra size/SHA-256, parse SC v6, dependency, render, và xác nhận không sửa source hoặc tạo artwork mapping.

| Container | Source rows có GlobalID | Export duy nhất | Render thành công | Frame mẫu | Contact sheet | Workflow |
|---|---:|---:|---:|---:|---:|---|
| `sc/buildings.sc` | 233 evidence rows / 228 GlobalID | 180 | 180/180 | 333 | 12 | [51268801773](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51268801773) |
| `sc/decos_cc.sc` | 82 | 82 | 82/82 | 86 | 3 | [51292425521](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51292425521) |
| `sc/decos2.sc` | 28 | 28 | 28/28 | 68 | 3 | [51338118523](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51338118523) |
| `sc/emotes.sc` | 40 | 35 | 35/35 | 95 | 4 | [51338714986](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51338714986) |
| `sc/buildings2.sc` | 28 | 27 | 27/27 | 45 | 2 | [51339085241](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51339085241) |
| `sc/ui_cc.sc` | 9 | 1 | 1/1 | 1 | 1 | [51339384394](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51339384394) |

**Diễn giải số lượng:** source rows/GlobalID references không đồng nghĩa số ExportName duy nhất. Ví dụ emotes có 40 dòng nguồn cùng quy về 35 exports; ui_cc có 9 dòng nguồn dùng chung 1 export. Không tạo export hoặc artwork giả để làm số liệu bằng nhau.

**Trạng thái kiểm tra:** sáu workflow trên hoàn tất PASS; không có export thiếu, dependency bị chặn hoặc lỗi parse/render. Preview dùng SC-Studio offline, không phải Titan Engine hoặc Android runtime renderer. Các contact sheets được xuất artifact trên Actions (hạn lưu 14 ngày); không tự động đồng nghĩa đã duyệt trực quan mapping. Artwork mapping vẫn 0 VERIFIED, candidate vẫn NEEDS_REVIEW, Base/role/level/form không được suy đoán.

Tài liệu chi tiết từng container:
- [Clan Capital obstacles](reviews/SC-DECO-CC-EXPORT-REVIEW.md)
- [Village obstacles](reviews/SC-DECOS2-EXPORT-REVIEW.md)
- [Emotes](reviews/SC-EMOTES-EXPORT-REVIEW.md)
- [Second building bundle](reviews/SC-BUILDINGS2-EXPORT-REVIEW.md)
- [Clan Capital UI](reviews/SC-UI-CC-EXPORT-REVIEW.md)

**Còn lại trong nhóm SC:** 342 SC files có header hợp lệ. 137 `info_*.sc` đã preview theo các batch trước; 205 non-info SC cần được chia theo nhóm/container có nguồn tham chiếu. Trong đó các container nêu trên đã preview; `sc/ui.sc` là nhóm lớn riêng với 215 source references và cần được chia phạm vi hẹp. Các container không có direct GlobalID reference vẫn có thể chứa giao diện/nền/hiệu ứng nhưng không được tự gán thành item artwork.

Không BUILD APK, không deploy website, không thay đổi kho Cloudflare, không merge PR trong đợt này.


## Kiểm toán bổ sung trên nhánh PR #14 — 23/12/2026

**Phạm vi:** audit bổ sung trên nhánh `audit/complete-apk-extraction-gaps-2026-12-23`; các kết quả này chưa được merge vào `main` và không thay đổi snapshot publish `data/latest.json` ngày 17/12/2026.

### Âm thanh — audit toàn bộ inventory đã PASS

- Workflow [51348047030](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51348047030) PASS; regression tests, so khớp source và kiểm tra integrity đều đạt.
- 3.420 sound rows được đối chiếu; 1.681 audio files đã lưu khớp bằng asset-map key/path chính xác và size/SHA-256 hợp lệ.
- 1.739 sound refs còn lại không có file exact trong APK/audio inventories được cung cấp. Giữ metadata/provenance; không tự phục hồi bằng tên gần giống.
- Kiểm tra lookup ID trên catalog thật cũng PASS tại [workflow 51348047018](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51348047018).

### SC v6 — nhóm đã có hồ sơ preview riêng

| Container | Direct source rows | Unique exports | Render | Kết quả |
|---|---:|---:|---:|---|
| `buildings.sc` | 233 | 180 | 180/180 | 12 sheets; đã xem trực quan |
| `buildings2.sc` | 28 | 27 | 27/27 | 2 sheets |
| `decos_cc.sc` | 82 | 82 | 82/82 | 3 sheets |
| `decos2.sc` | 28 | 28 | 28/28 | 3 sheets |
| `emotes.sc` | 40 | 35 | 35/35 | 4 sheets |
| `ui.sc` | 215 | 152 | 152/152 | 6 sheets; đã xem trực quan |
| `ui_cc.sc` | 9 | 1 | 1/1 | 1 sheet; đã xem trực quan |

Tất cả các lượt nêu trên dùng exact source GlobalID + ExportName evidence, kiểm tra container/dependency trong preview offline và không thay đổi canonical artwork mappings. Các container nhỏ có hồ sơ riêng tại `docs/reviews/SC-*-EXPORT-REVIEW.md`; `ui.sc` có hồ sơ tại `docs/reviews/SC-UI-EXPORT-REVIEW.md`.

### Giới hạn vẫn còn

- Artwork registry: 1.826 item identities, 1.904 binary candidates; chưa có mapping item-to-artwork nào được VERIFIED. Base chỉ xác định được 104 item (1 HOME, 103 BUILDER); 1.722 vẫn UNKNOWN.
- 1.739 sound refs, 462 SWF bundles, 8.803 movie-clip rows và 1.257 3D refs metadata-only không thể được biến thành binary bằng cách giải nén lại cùng APK.
- 781 SWF-texture keys vẫn opaque/unmapped; 3 Town Hall base export refs vẫn unresolved do hai container candidates exact mà source row không phân biệt.
- Preview SC-Studio là kiểm tra ngoại tuyến, không phải Titan Engine hoặc renderer Android. Chưa có Android app source project đầy đủ trong repository.

**Kết luận trạng thái:** core ID lookup dùng được; kiểm kê/preview đã tiến thêm cho các nhóm có binary; kho vẫn `partial`, chưa phải kho cộng đồng đầy đủ. Chỉ đóng gap khi có binary và source evidence hợp lệ; những phần thật sự không nằm trong APK được đánh dấu missing-from-this-APK và chờ nguồn phiên bản khác.


## Visual attachment SCTX preview and contact-sheet review — 23/12/2026

Workflow [51369806731](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51369806731) PASS; [artifact 17678341726](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51369806731/artifacts/17678341726), retention to 06/01/2027.

- Namespace attachment-assets: 781/781 SCTX binaries have size/SHA-256, mipmap hash and mipmap size verified; all 781 mip-0 ASTC previews decoded; 0 decode failures; 40 contact sheets.
- Payload total: 474,802,317 bytes (~452.8 MiB), 772 unique SHA-256 payloads; 8 duplicate groups / 9 repeated path references. All paths are retained.
- Format: 768 ASTC_RGBA8_6x6, 12 ASTC_RGBA8_4x4, 1 ASTC_RGBA8_8x8. Path distribution: 562 under `attachment-assets/files/sc/`, 219 under `attachment-assets/files/ui/`.
- All 40 contact sheets were opened and reviewed at overview level. They show decodable texture atlases, sprite fragments, effects, backgrounds and UI elements; no obvious batch-wide decode failure. This is not per-tile mapping verification, UV/material/shader validation or Android runtime rendering.
- All 781 entries remain `NEEDS_REVIEW`; 0 artwork mappings created; runtime approval unchanged. Exact-byte duplicates do not establish semantic interchangeability.

Detailed evidence and duplicate groups: [SCTX-ATTACHMENT-PREVIEW-REVIEW.md](reviews/SCTX-ATTACHMENT-PREVIEW-REVIEW.md).

This closes only the binary integrity and mip-0 preview gate for the 781 SCTX files present in the current APK snapshot. It does not resolve opaque SWF-texture keys, missing external bundles, item-to-artwork mapping, or overall coverage; overall catalog status remains `partial`.


## `building_bases.sc` — exact GlobalID export preview PASS — 23/12/2026

Workflow [51377925959](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51377925959) PASS; [artifact 17680913104](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51377925959/artifacts/17680913104).

- Exact source row: `logic/obstacles` row 121, GlobalID `8000118` (`DeployAreaMarker`) → `SWF=sc/building_bases.sc` → movie-clip ExportName `ground_endTop` (assetdata row 308; key `5f5a704f4f884f40a8d60b2ac3d7432a`).
- One selected SC v6 container; 45,100 bytes; SHA-256 `6c80a63cec32993169e1f5c3d9380fe11e38e3d6f21b4b9c0253a65c69965c8c`; parse OK.
- Exact requested export 1/1 found and rendered; 1 frame and 1 contact sheet; 0 missing export, dependency block, parse failure or render failure.
- Both external SCTX dependencies passed exact path + size/SHA-256 checks: `building_bases_0.sctx` (641,627 bytes) and `building_bases_1.sctx` (26,827 bytes).
- The contact sheet was opened. `ground_endTop` displays a small brown ground/terrain fragment; the preview is too small to validate final in-game semantics. SC-Studio is an approximate offline preview, not Titan Engine/Android runtime rendering.
- Candidate remains `NEEDS_REVIEW`; source unchanged; 0 mappings created; runtime approval unchanged.

Detailed review: [SC-BUILDING-BASES-EXPORT-REVIEW.md](reviews/SC-BUILDING-BASES-EXPORT-REVIEW.md). The next exact GlobalID-linked non-info SC bundle identified for a separate preview is `sc/april25.sc` (two exports).


## `april25.sc` — exact GlobalID exports preview PASS — 23/12/2026

Workflow [51378710645](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51378710645) PASS; [artifact 17683240529](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51378710645/artifacts/17683240529).

- Exact source links: `logic/obstacles` row 132, GlobalID `8000129` (`obstacle_april25`) → ExportName `obstacle_april25`, movie-clip row 11; and row 133, GlobalID `8000130` (`April25TombStone`) → ExportName `tombstone_april25`, movie-clip row 13. Both resolve to exact bundle path `sc/april25.sc` and UUID `4b18244b-d09a-61d0-30ce-2e6cf4f180b2`.
- One SC v6 container selected; 52,716 bytes; SHA-256 `4559a222f77b966bf9fb1b07e02934f9a8a0add0166a26851fe8a173af1f7c01`; parse OK.
- Both exact exports found and rendered (2/2), with four frame samples and one contact sheet; no missing export, dependency block, parse or render failure.
- External dependency `april25_0.sctx` (467,078 bytes) passed exact path, size and SHA-256 verification.
- Contact sheet and all four preview samples opened; both assets showed visible image content. This does not approve semantic artwork mapping or Android/Titan runtime rendering.
- Both candidates remain `NEEDS_REVIEW`; source unchanged; 0 mappings created; runtime approval unchanged.

Detailed review: [SC-APRIL25-EXPORT-REVIEW.md](reviews/SC-APRIL25-EXPORT-REVIEW.md). Artifact expires 06/01/2027.


## Direct GlobalID-linked SC container coverage reconciliation — 23/12/2026

A full pass over all nine `logic-asset-links/inventory/part-*.json` chunks scanned 8,456 inventory rows and found 850 direct-GlobalID SC references across 127 unique SC paths: 115 `info_*.sc` paths and 12 other paths.

- The 115 referenced info paths are covered by the previously previewed 137 info containers (two batches).
- All nine non-info SC paths with binary present in the current APK catalog have targeted previews: `buildings.sc`, `ui.sc`, `decos_cc.sc`, `emotes.sc`, `buildings2.sc`, `decos2.sc`, `ui_cc.sc`, `building_bases.sc` and `april25.sc`.
- Three other non-info paths have exact direct GlobalID + assetdata metadata but no binary in this APK snapshot: `hero_bk_lunar_dl_opt.sc` (4 GlobalIDs), `hero_aq_firetexture_dl_opt.sc` (1) and `hero_mp_soundofclash_dl_opt.sc` (1). Asset-map flags `present_in_apk=false` / `stored_in_repository=false`; no stored path or SHA-256 exists.
- No placeholders or substitute assets were created. The exact ID/path/movie-clip references remain queryable as metadata, but cannot be rendered until a valid source APK/build supplies the exact binaries.

Detailed source paths, GlobalIDs, UUIDs and preview run links: [SC-DIRECT-GLOBALID-COVERAGE-REVIEW.md](reviews/SC-DIRECT-GLOBALID-COVERAGE-REVIEW.md).

This completes the targeted preview pass for stored SC containers reached by direct GlobalID references in the current APK inventory. It does not cover all non-info SC files without direct GlobalID evidence, all missing SWF/movie-clip binaries, or semantic artwork verification. Overall catalog coverage remains `partial`.


## Clan Capital source-linked SC exports without direct GlobalID — 23/12/2026

Workflow [51381165512](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51381165512) PASS; [artifact 17683545768](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51381165512/artifacts/17683545768), retained until 06/01/2027.

- Added a controlled preview mode for exactly one SC container. It accepts only `identity_context.status=no_direct_global_id` and `reference_origin=direct_source_field`, retains Name/TID/InfoTID/source provenance, and leaves `globalId=null`. Continuation candidates are excluded.
- `buildings_cc.sc`: 264 source references across five logic tables; 102 exact movie-clip evidence rows; 85 unique ExportNames; 85/85 found and rendered; 213 sampled frames; 8 contact sheets.
- Container: 492,092 bytes; SHA-256 `38818e6ea411e286945235e94a4b622b6d32e616dd7c3da4fb7fc9a3cb6c35e8`; SC v6 parse passed.
- 11/11 external SCTX dependencies passed exact path, size and SHA-256 checks (15,877,968 bytes total); no missing/unsupported textures or render failures.
- All eight contact sheets opened and reviewed at overview level. The previews show Clan Capital buildings, barracks, spell factories, defenses, traps and projectiles. This is not semantic per-tile artwork approval or Android/Titan runtime validation.
- Twelve source export references (eight distinct ExportNames) have no exact movie-clip export match and remain unresolved.
- All 102 source evidence rows keep `globalId=null`; no GlobalID is inferred, no artwork mapping is created, source bytes remain unchanged and runtime approval remains unchanged. Canonical artwork candidates remain `NEEDS_REVIEW`.

Detailed review: [SC-BUILDINGS-CC-SOURCE-LINKED-REVIEW.md](reviews/SC-BUILDINGS-CC-SOURCE-LINKED-REVIEW.md).

This extends the queryable Clan Capital source graph while preserving identity semantics. It does not mean all 264 source refs have a matched visual export or that the full community archive is complete.


## Shop/resource/shield source-linked icons without direct GlobalID — 23/12/2026

Workflow [51382464556](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51382464556) PASS; [artifact 17682453442](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51382464556/artifacts/17682453442), retained until 06/01/2027.

- Added a one-container preview for exact source-field references without direct GlobalID, preserving the source row and TID/Name; `globalId` remains null.
- `shop.sc`: 39 source rows from `logic/random_rewards` (24), `logic/resources` (6) and `logic/shields` (9); 24 unique exact ExportNames; 24/24 rendered; 24 frames; one contact sheet.
- Container: 204,408 bytes; SHA-256 `e181fd9feaa9bb0b68531638b452d2315f5e989266437cbe12ec3cdad2a07852`; SC v6 parse passed.
- 4/4 external SCTX dependencies verified by exact path/size/SHA-256 (5,666,480 bytes total); zero dependency or render failures.
- Contact sheet opened; gold/elixir/dark-elixir/ore/resource and shield icons displayed. Preview is not a full in-game UI test.
- All 39 evidence rows retain `globalId=null` and direct-source provenance; no mapping was set VERIFIED, source data unchanged and runtime approval unchanged.

Detailed review: [SC-SHOP-SOURCE-LINKED-REVIEW.md](reviews/SC-SHOP-SOURCE-LINKED-REVIEW.md).


## Projectile/character source-linked exports without direct GlobalID — 23/12/2026

Workflow [51383334136](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51383334136) PASS; [artifact 17683487380](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51383334136/artifacts/17683487380), retained until 06/01/2027.

- `characters.sc` has 50 direct source-field rows without direct GlobalID across `logic/capital_projectiles` (2), `logic/projectiles` (46) and `logic/village_objects` (2).
- 48 rows have exact movie-clip export evidence; they map to 20 unique ExportNames, 20/20 rendered, 46 animation/frame samples and 2 contact sheets.
- Two source names remain unresolved: `RollingLog` row 208 → `log_lvl1_run1`; `LoggerProjectile` row 486 → `logger_log_projectile_lvl1`. No substitute or fuzzy match was made.
- Container: 59,056 bytes; SHA-256 `609d4b692b7d3c2023530b1fe7e498dce3990d020a2517e79ec105f80c4213ec`; SC v6 parse passed.
- 12/12 external SCTX dependencies passed exact path, size and SHA-256 verification (823,708 bytes total); no dependency or render failures.
- Both contact sheets opened. They show projectile sprite previews and Trader/Strongman idle animation frames. Offline preview is not Titan/Android runtime validation.
- All 48 evidence rows keep `globalId=null`; no anchor GlobalID is borrowed; no artwork mapping is marked VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-CHARACTERS-SOURCE-LINKED-REVIEW.md](reviews/SC-CHARACTERS-SOURCE-LINKED-REVIEW.md).


## Builder Base `buildings2.sc` — mixed GlobalID + source-only preview PASS — 24/12/2026

Corrected workflow [51405068448](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51405068448) PASS; [artifact 17694145997](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51405068448/artifacts/17694145997), retained until 06/01/2027.

- `buildings2.sc`: one SC v6 container, 256,960 bytes; SHA-256 `0420cc3fe04f99a0fcafcdf68b5fc730bfaf4b81344c0e5bcb5866bdf0d72ef6`; parser succeeded.
- Direct GlobalID set: 27 exact exports, 27 evidence rows and 27 distinct IDs; all found.
- No-GlobalID set: 160 direct-source-field evidence rows from logic tables; 57 unique exact ExportNames; all 160 preserve `globalId=null`; all 57 found.
- The two sets overlap by one ExportName; 83 unique source-linked exports were rendered, producing 149 sampled frames and 5 contact sheets.
- 4/4 external SCTX dependencies passed exact path/size/SHA-256 checks (10,003,296 bytes total); zero missing/unsupported dependencies and zero parse/render failures.
- All five contact sheets opened and reviewed at overview level; Builder Base buildings/defenses/projectiles and hall/builders-hut art are visible. This is not Titan/Android runtime validation or semantic artwork approval.
- No source bytes or canonical mappings changed; artwork verification remains `NEEDS_REVIEW`; runtime approval unchanged.

The first run's validation was corrected because this bundle legitimately contains both 27 direct GlobalID exports and 57 no-GlobalID source exports. The successful rerun verifies the two evidence groups independently: [51405068448](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51405068448).

Detailed review: [SC-BUILDINGS2-SOURCE-LINKED-REVIEW.md](reviews/SC-BUILDINGS2-SOURCE-LINKED-REVIEW.md).


## Village buildings `buildings.sc` — mixed GlobalID + source-only preview PASS — 24/12/2026

Workflow [51406396282](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51406396282) PASS; [artifact 17694360733](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51406396282/artifacts/17694360733), retained until 06/01/2027.

- One SC v6 container: 2,400,268 bytes; SHA-256 `a811e5c247bcbed4e48c56d9e2eb2fc9432be4a846e50192b071dff34172592a`; parse OK.
- Direct GlobalID set: 233 source evidence rows; 228 distinct GlobalIDs; 180 unique exact export names; 180/180 found.
- No-GlobalID set: 1,020 exact source-field evidence rows across 14 logic tables; 325 unique exact export names; all 1,020 preserve `globalId=null`; 325/325 found.
- The sets share 18 export names; union = 487 unique exports, all 487 rendered; 731 sampled frames and 25 contact sheets.
- 79/79 external SCTX textures passed exact path/size/SHA-256 verification (77,709,984 bytes, ~74.1 MiB); no missing/unsupported dependencies or render failures.
- All 25 contact sheets opened in five overview montages. They include village buildings/defenses, barracks, spell factories, resource buildings, traps, projectiles and event/environment decorations. Preview is offline SC-Studio, not Android/Titan runtime approval.
- Of the 1,106 no-GlobalID direct source references, 56 have no movie-clip evidence and 30 have movie-clip evidence without an exact ExportName match (18 distinct unresolved names). These 86 remain unresolved; no substitute/fuzzy match was created.
- No source bytes changed; no artwork mappings created or promoted to VERIFIED; runtime approval unchanged.

Detailed review: [SC-BUILDINGS-SOURCE-LINKED-REVIEW.md](reviews/SC-BUILDINGS-SOURCE-LINKED-REVIEW.md).


## Village objects `content.sc` — source-linked preview PASS — 24/12/2026

Corrected workflow [51408031478](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51408031478) PASS; [artifact 17692769281](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51408031478/artifacts/17692769281), retained until 06/01/2027.

- One SC v6 container: 29,856 bytes; SHA-256 `5df0c0660357793e3cbf9556f3ffff8e33f85b5314c43e3c1287d6910de701d6`; parse OK.
- 15 exact direct source-field rows across `logic/capital_village_objects` and `logic/village_objects`; all retain `globalId=null`.
- 12 unique exact ExportNames; 12/12 found and rendered; 22 sampled frames; one contact sheet.
- One external SCTX dependency verified by exact path/size/SHA-256 (228,528 bytes); no missing/unsupported texture or render failures.
- Contact sheet opened; boat/shipyard objects, rowboats, stage gates, harbor and balloon bus previews are visible. Offline preview is not Titan/Android runtime validation or semantic artwork approval.
- No source bytes changed; no artwork mapping created/promoted; runtime approval unchanged.

The first run's validation referenced a character name not in this container. The check was corrected to the actual shipyard TID and the rerun passed. Detailed review: [SC-CONTENT-SOURCE-LINKED-REVIEW.md](reviews/SC-CONTENT-SOURCE-LINKED-REVIEW.md).


## Character VFX `vfx_character.sc` — source-linked preview PASS — 24/12/2026

Workflow [51408943031](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51408943031) PASS; [artifact 17695580431](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51408943031/artifacts/17695580431), retained until 06/01/2027.

- One SC v6 container: 165,604 bytes; SHA-256 `e06424bead2a45789e8de245f088f3a6d496d461fc7b979aff141eaf2c9f70f9`; parse OK.
- 15 direct-source-field rows from `logic/projectiles`, all `no_direct_global_id`; 11 unique exact ExportNames; 11/11 found and rendered; all 15 preserve `globalId=null`.
- 11 rendered resources, 33 sampled frames, 2 contact sheets.
- 14/14 external SCTX dependencies verified by exact path/size/SHA-256 (5,620,643 bytes); zero missing/unsupported dependencies or render failures.
- Both contact sheets opened. Visible content includes Guardian/Dragon Duke/Grand Warden/Minion Prince/Wizard projectile VFX and a subtle transparent Sneezy shockwave. The renderer completed all samples; the faint effect is not a render failure.
- Canonical SC asset remains `NEEDS_REVIEW`; Base/role UNKNOWN; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-VFX-CHARACTER-SOURCE-LINKED-REVIEW.md](reviews/SC-VFX-CHARACTER-SOURCE-LINKED-REVIEW.md).


## Environmental VFX `vfx_env.sc` — source-linked preview PASS — 24/12/2026

Workflow [51410043771](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51410043771) PASS; [artifact 17696620010](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51410043771/artifacts/17696620010), retained until 06/01/2027.

- One SC v6 container: 85,892 bytes; SHA-256 `ef98ba3854453aa4ae5e714acd3605e56e0c3c29ef2321775ec2d868844bcc90`; parse OK.
- Five direct-source-field rows from `logic/projectiles`, all without direct GlobalID; 5/5 unique exact ExportNames found and rendered; 15 sampled frames; all 5 evidence rows retain `globalId=null`.
- 9/9 external SCTX dependencies verified by exact path/size/SHA-256 (2,366,417 bytes); no missing/unsupported textures, parse errors or render failures.
- Contact sheet opened; it shows hot-candle fire, three Revenge Tower projectile variants and Log Spinner projectile. Several sprites are very small/faint in the offline renderer, but output samples exist and renderer reported success.
- Canonical asset remains `NEEDS_REVIEW`; Base/role UNKNOWN; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-VFX-ENV-SOURCE-LINKED-REVIEW.md](reviews/SC-VFX-ENV-SOURCE-LINKED-REVIEW.md).


## Lavaloon projectile `chr_lavaloon.sc` — source-linked preview PASS with one visual gap — 24/12/2026

Workflow [51410874027](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51410874027) PASS; [artifact 17696130887](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51410874027/artifacts/17696130887), retained until 06/01/2027.

- One SC v6 container: 16,704 bytes; SHA-256 `0494211ea468f98c7704806f1dbb571cddcd42888dd19b82e62e703b8a72b1c1`; parse OK.
- 26 direct-source evidence rows from `logic/projectiles`, all keep `globalId=null`; 2 exact ExportNames found and rendered; 4 sampled frames; one contact sheet.
- 1/1 external `chr_lavaloon_0.sctx` verified by exact path/size/SHA-256 (681,109 bytes); no dependency or renderer-reported failures.
- `lavaloon_sour_ground_crack` shows three non-empty animation samples.
- `lavaloon_pup_projectile` produced a 5×5 RGBA PNG with empty alpha bounding box: technically emitted but visually blank. Mark it `VISUAL_REVIEW_REQUIRED` and do not promote it to usable artwork or substitute a guessed asset.
- Canonical asset remains `NEEDS_REVIEW`; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-CHR-LAVALOON-SOURCE-LINKED-REVIEW.md](reviews/SC-CHR-LAVALOON-SOURCE-LINKED-REVIEW.md).



## Elephant Rider projectile `chr_elephant_rider.sc` — source-linked preview PASS — 24/12/2026

Workflow [51417034434](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51417034434) PASS; [artifact 17697763097](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51417034434/artifacts/17697763097), retained until 06/01/2027.

- One SC v6 container: 33,820 bytes; SHA-256 `9e1fab2f2268bd65ee5f5476ab6c763262fdde559ca74f4f67343813f819515e`; parse OK.
- 18 direct-source-field rows from `logic/projectiles` (ElephantJumpingRiderProjectile1–18), all preserve `globalId=null`; one exact ExportName `rider_dismount_projectile1` found and rendered.
- One rendered resource, three animation samples, one contact sheet.
- 1/1 external SCTX dependency `chr_elephant_rider_0.sctx` verified by exact path/size/SHA-256 (6,633,408 bytes); no missing/unsupported dependency or render failure.
- Contact sheet opened; all three projectile frames are visible and non-empty.
- Canonical asset remains `NEEDS_REVIEW`; Base/role UNKNOWN; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-CHR-ELEPHANT-RIDER-SOURCE-LINKED-REVIEW.md](reviews/SC-CHR-ELEPHANT-RIDER-SOURCE-LINKED-REVIEW.md).


## Super Hog Rider projectile `chr_super_hog_rider.sc` — source-linked preview PASS — 24/12/2026

Workflow [51417649248](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51417649248) PASS; [artifact 17696764328](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51417649248/artifacts/17696764328), retained until 06/01/2027.

- One SC v6 container: 21,056 bytes; SHA-256 `6973ad28bb54a56487d50fcba9c746cc2a198b88e7ab7128e974d2912d4bb191`; parse OK.
- 13 direct-source-field rows from `logic/projectiles` (JumpingRiderProjectile1–13), all retain `globalId=null`; one exact ExportName `super_h_rider_fly_projectile1` found and rendered.
- One rendered resource, three animation samples, one contact sheet.
- 1/1 external SCTX dependency `chr_super_hog_rider_0.sctx` verified by exact path/size/SHA-256 (1,358,242 bytes); no missing/unsupported dependency or render failure.
- Contact sheet and PNGs opened; sprite samples are small (22×19–21 px) but non-empty, with visible alpha.
- Canonical asset remains `NEEDS_REVIEW`; Base/role UNKNOWN; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-CHR-SUPER-HOG-RIDER-SOURCE-LINKED-REVIEW.md](reviews/SC-CHR-SUPER-HOG-RIDER-SOURCE-LINKED-REVIEW.md).


## Firecracker projectile `chr_firecracker.sc` — source-linked preview PASS — 24/12/2026

Workflow [51418189463](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51418189463) PASS; [artifact 17698613594](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51418189463/artifacts/17698613594), retained until 06/01/2027.

- One SC v6 container: 20,456 bytes; SHA-256 `7071b5598ecf9e671a85953802565406b5fc7068b6250dfe8323ef9658b88822`; parse OK.
- 13 direct-source-field rows from `logic/projectiles` (Firecracker Projectile 1–13), all retain `globalId=null`; one exact ExportName `firecracker_projectile` found and rendered.
- One rendered resource, three animation samples, one contact sheet.
- 1/1 external SCTX dependency `chr_firecracker_0.sctx` verified by exact path/size/SHA-256 (271,954 bytes); no missing/unsupported dependency or render failure.
- Contact sheet opened; all three PNG samples show a non-empty projectile sprite (10×16 px).
- Canonical asset remains `NEEDS_REVIEW`; Base/role UNKNOWN; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-CHR-FIRECRACKER-SOURCE-LINKED-REVIEW.md](reviews/SC-CHR-FIRECRACKER-SOURCE-LINKED-REVIEW.md).


## Headhunter card `chr_headhunter.sc` — source-linked preview PASS — 24/12/2026

Workflow [51418806173](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51418806173) PASS; [artifact 17699910911](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51418806173/artifacts/17699910911), retained until 06/01/2027.

- One SC v6 container: 23,760 bytes; SHA-256 `2c0834b7573e8c5fb2c622e0dbfb3fd0ca97d19461c5cd527f95caeff83df109`; parse OK.
- Five direct-source-field rows from `logic/projectiles` (Headhunter_Card_lvl1–4 and tower backup), all preserve `globalId=null`; one exact ExportName `card_lvl1` found and rendered.
- One rendered resource, three samples, one contact sheet.
- 6/6 external SCTX dependencies verified by exact path/size/SHA-256 (370,285 bytes); no missing/unsupported dependency or render failure.
- Contact sheet opened; PNG samples are 14×14 px with non-empty alpha. The sprite is very small and still needs semantic review before approved card-image use.
- Canonical asset remains `NEEDS_REVIEW`; Base/role UNKNOWN; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-CHR-HEADHUNTER-SOURCE-LINKED-REVIEW.md](reviews/SC-CHR-HEADHUNTER-SOURCE-LINKED-REVIEW.md).


## Event card collection/chests `event_card_collection.sc` — source-linked preview PASS with 9 metadata-only fields — 24/12/2026

Workflow [51419596085](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51419596085) PASS; [artifact 17700006553](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51419596085/artifacts/17700006553), retained until 06/01/2027.

- One SC v6 container: 200,780 bytes; SHA-256 `7573abe2adeb2229f2fd22e4e4f779d570eb343eb390699bc47b714ec6d6604a`; parse OK.
- 20 exact direct-source-field/no-GlobalID source references across `logic/collection_item_seasons` (2) and `logic/random_reward_boxes` (18).
- 11 references have exact movie-clip evidence, mapping to 3 unique exports: `card_collection_event_popup_info_screen`, `card_collection_s2_event_popup_info_screen` and `card_chest_main`; 3/3 rendered, 9 sampled frames, one contact sheet.
- 9 other chest `ChestSwf` fields have no movie-clip evidence and remain metadata-only; they were not substituted with the distinct `ChestSceneSWF` field.
- 5/5 external SCTX dependencies verified by exact path/size/SHA-256 (8,974,656 bytes); no missing/unsupported dependencies or renderer failures.
- Contact sheet opened; chest artwork is visible; the two popup exports show partial UI components in early/middle frames and transparent final samples. This is approximate offline preview, not a complete in-game UI composition.
- All source IDs remain null; no GlobalID inferred, no mapping promoted to VERIFIED, source bytes and runtime approval unchanged.

Detailed review: [SC-EVENT-CARD-COLLECTION-SOURCE-LINKED-REVIEW.md](reviews/SC-EVENT-CARD-COLLECTION-SOURCE-LINKED-REVIEW.md).


## Random reward chests `random_reward.sc` — source-linked preview PASS with Ore Chest visual gap — 24/12/2026

Workflow [51420453402](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51420453402) PASS; [artifact 17699877014](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51420453402/artifacts/17699877014), retained until 06/01/2027.

- One SC v6 container: 1,288,736 bytes; SHA-256 `8ec1d41ef7a5c17d750c8a8af6bfdc274b258820c7b8884d4b8fea8fac2bd498`; parse OK.
- Five direct-source-field rows from `logic/random_reward_boxes`, all preserve `globalId=null`; two exact ExportNames (`ore_chest_main`, `starbonus_reward_main`) found and rendered.
- Two rendered resources, six sampled frames, one contact sheet.
- 3/3 external SCTX dependencies verified by exact path/size/SHA-256 (15,608,656 bytes); no missing/unsupported dependencies or renderer-reported failures.
- `starbonus_reward_main` is visible in all three samples. `ore_chest_main` shows a visible first sample, but middle/final frames are 1,202×626 transparent PNGs; mark `VISUAL_REVIEW_REQUIRED` until the empty samples are explained.
- Canonical asset remains `NEEDS_REVIEW`; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-RANDOM-REWARD-SOURCE-LINKED-REVIEW.md](reviews/SC-RANDOM-REWARD-SOURCE-LINKED-REVIEW.md).


## Random reward chests `random_reward.sc` — source-linked preview PASS with Ore Chest visual gap — 24/12/2026

Workflow [51420453402](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51420453402) PASS; [artifact 17699877014](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51420453402/artifacts/17699877014), retained until 06/01/2027.

- One SC v6 container: 1,288,736 bytes; SHA-256 `8ec1d41ef7a5c17d750c8a8af6bfdc274b258820c7b8884d4b8fea8fac2bd498`; parse OK.
- Five direct-source-field rows from `logic/random_reward_boxes`, all preserve `globalId=null`; two exact ExportNames (`ore_chest_main`, `starbonus_reward_main`) found and rendered.
- Two rendered resources, six sampled frames, one contact sheet.
- 3/3 external SCTX dependencies verified by exact path/size/SHA-256 (15,608,656 bytes); no missing/unsupported dependencies or renderer-reported failures.
- `starbonus_reward_main` is visible in all three samples. `ore_chest_main` shows a visible first sample, but middle/final frames are 1,202×626 transparent PNGs; mark `VISUAL_REVIEW_REQUIRED` until the empty samples are explained.
- Canonical asset remains `NEEDS_REVIEW`; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-RANDOM-REWARD-SOURCE-LINKED-REVIEW.md](reviews/SC-RANDOM-REWARD-SOURCE-LINKED-REVIEW.md).


## Scenery bundles referenced by logic but absent from APK — metadata-only gaps — 24/12/2026

Three exact SC paths are linked by direct source-field rows but have no binary in APK 19.32.4 and no stored repository path/hash. Their assets.scdb records are indexed by exact UUID and report `present_in_apk=false`, `stored_in_repository=false`.

- `sc/scenery_barbarian_odyssey_dl_opt.sc`: assets.scdb row 1156, UUID `4b18244b-f8dd-e6a2-f80e-7d5cf78f4262`; 7 clickable logic rows with exact export-name metadata (`bo_clickable_a`–`g`), plus one `logic/village_backgrounds` source row without movie-clip evidence.
- `sc/scenery_clickable_lny2025_dl_opt.sc`: assets.scdb row 1222, UUID `4b18244b-2890-6a6c-88b4-d6d413e3b01a`; 5 logic rows and 5 exact clickable export-name references.
- `sc/scenery_clickable_ttrpg_dl_opt.sc`: assets.scdb row 1223, UUID `4b18244b-2c2a-736e-cca4-1cf825f6cab8`; 4 logic rows and 4 exact clickable export-name references.

All 17 logic rows retain `globalId=null` and direct-source provenance. The 16 clickables have exact assetdata movie-clip metadata, but their SC binary is missing; none can be parsed or previewed. No empty placeholders or substitute assets were created. Re-extracting the same APK will not recover absent files.

Detailed evidence: [SC-SCENERY-MISSING-BUNDLES-REVIEW.md](reviews/SC-SCENERY-MISSING-BUNDLES-REVIEW.md). Overall coverage remains `partial`.


## WWE event chest `event_wwe_chest.sc` — exact source link, render blocked — 24/12/2026

Workflow [51425271646](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51425271646) PASS at the audit/validation level; [artifact 17701607289](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51425271646/artifacts/17701607289), retained until 06/01/2027.

- One SC v6 container: 4,701,208 bytes; SHA-256 `0491eaeeca4573268d4b500e98ec1aa0ae909b2a8dd5df80e9f17a7ca6ed0504`; parse OK; 184 resources and 14 export names.
- Three direct-source-field rows from `logic/random_reward_boxes` (EventChestRandom/Ticket/Consumable), all preserve `globalId=null`; exact movie-clip row 12016 resolves to `event_wwe_chest_main`.
- Dependency status ready; no external SCTX textures are required for this container.
- SC-Studio 0.6.2 cannot load movie-clip resource 219: `compressed_frame` needs 16 bytes but the compressed-frame buffer is 0 bytes. Parse and source matching pass, but 0 images/frames/contact sheets are produced.
- Read-only compatibility shim skipped unknown vtable slots only for `DataStorage` and `CompressedMovieClip`; all other table checks remained strict. The shim ran in the ephemeral workflow environment only.
- No placeholder frame or GlobalID was created; canonical asset stays `NEEDS_REVIEW`; source bytes/runtime approval unchanged.

Detailed review: [SC-EVENT-WWE-CHEST-SOURCE-LINKED-REVIEW.md](reviews/SC-EVENT-WWE-CHEST-SOURCE-LINKED-REVIEW.md). Overall coverage remains `partial`.


## Super Minion projectile and shadow `chr_super_minion.sc` — source-linked preview PASS — 24/12/2026

Workflow [51426195412](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51426195412) PASS; [artifact 17702696757](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51426195412/artifacts/17702696757), retained until 06/01/2027.

- One SC v6 container: 5,600 bytes; SHA-256 `508247a91200fa581af5cf4acbb7ae9f73c5647e4aa8df8f3587d27682257132`; parse OK.
- Two no-GlobalID source rows from `logic/projectiles`, four direct source-field evidence records; exact names `minion_rocket`, `minion_rocket_big`, `gargoyle_arrow_shadow`; all 3/3 rendered, all source rows retain `globalId=null`.
- 3 rendered resources, 3 frames, one contact sheet.
- 1/1 external SCTX `chr_super_minion_0.sctx` verified by exact path/size/SHA-256 (98,592 bytes); no missing/unsupported dependency or render failure.
- All three PNGs opened: rocket 10×19 and big rocket 10×27 have visible non-empty alpha; shadow 17×16 has non-empty alpha but is faint (maximum alpha 91/255). Keep semantic shadow mapping under review.
- Canonical asset remains `NEEDS_REVIEW`; Base/role UNKNOWN; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-CHR-SUPER-MINION-SOURCE-LINKED-REVIEW.md](reviews/SC-CHR-SUPER-MINION-SOURCE-LINKED-REVIEW.md).


## Air Troop Launcher projectile `chr_air_troop_launcher.sc` — source-linked preview PASS — 24/12/2026

Workflow [51427105408](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51427105408) PASS; [artifact 17703326063](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51427105408/artifacts/17703326063), retained until 06/01/2027.

- One SC v6 container: 47,160 bytes; SHA-256 `1d9b824c083616844a570fde55901e579e18e7fadaaded60d387dae231b54da9`; parse OK.
- Four direct-source-field rows from `logic/projectiles` (Air Troop Launcher Barrel1–4), all preserve `globalId=null`; one exact ExportName `sm_air_troop_launcher_projectile_lvl1` found and rendered.
- One rendered resource, three animation samples, one contact sheet.
- 4/4 external SCTX dependencies verified by exact path/size/SHA-256 (2,665,586 bytes total); no missing/unsupported dependency or render failure.
- Contact sheet/PNGs opened; all three 40×79–80 frames visibly show the balloon-carried crate projectile and have non-empty alpha.
- Canonical asset remains `NEEDS_REVIEW`; Base/role UNKNOWN; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-CHR-AIR-TROOP-LAUNCHER-SOURCE-LINKED-REVIEW.md](reviews/SC-CHR-AIR-TROOP-LAUNCHER-SOURCE-LINKED-REVIEW.md).


## Beta Minion special projectile `chr_beta_minion.sc` — source-linked preview PASS — 24/12/2026

Workflow [51428125533](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51428125533) PASS; [artifact 17701613398](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51428125533/artifacts/17701613398), retained until 06/01/2027.

- One SC v6 container: 18,124 bytes; SHA-256 `ab79debf35cae5f4508f7353cc10fcb656031e073f14a974a89f21f6f3e82a91`; parse OK.
- Two direct-source-field rows from `logic/projectiles` (gargoyle2_special_projectile and gargoyleGiant_projectile), both retain `globalId=null`; exact ExportName `slimeball_special` found and rendered.
- One rendered resource, three animation samples, one contact sheet.
- 4/4 external SCTX dependencies verified by exact path/size/SHA-256 (100,808 bytes); no missing/unsupported dependency or render failure.
- All three PNGs opened; projectile is a small dark spiky sphere (26–30 px) with non-empty alpha. It is technically visible but requires semantic review before approved image use.
- Canonical asset remains `NEEDS_REVIEW`; Base/role UNKNOWN; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-CHR-BETA-MINION-SOURCE-LINKED-REVIEW.md](reviews/SC-CHR-BETA-MINION-SOURCE-LINKED-REVIEW.md).


## Apprentice Warden projectiles `chr_apprentice_warden.sc` — technical preview PASS; visual review required — 24/12/2026

Workflow [51429000093](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51429000093) PASS; [artifact 17704070634](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51429000093/artifacts/17704070634), retained until 06/01/2027.

- One SC v6 container: 19,264 bytes; SHA-256 `d97db50e5fae0a0d045f1ec8d6c48d4ad419d7d276cda2bc435016391a2121a7`; parse OK.
- Two direct-source-field rows from `logic/projectiles` (ApprenticeWarden_small and ApprenticeWarden_small2), both preserve `globalId=null`; exact exports `apprentice_warden_projectile` and `apprentice_warden_projectile_lvl3` found and rendered.
- Two resources, six sampled frames, one contact sheet.
- 2/2 external SCTX dependencies verified by exact path/size/SHA-256 (165,128 bytes total); no missing/unsupported dependency or render failure.
- All PNGs/contact sheet opened. Both sprites appear as tiny 6–9 pixel colored points. Technical render passed, but image semantics/usable scale are not established; mark both `VISUAL_REVIEW_REQUIRED`.
- Canonical asset remains `NEEDS_REVIEW`; Base/role UNKNOWN; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-CHR-APPRENTICE-WARDEN-SOURCE-LINKED-REVIEW.md](reviews/SC-CHR-APPRENTICE-WARDEN-SOURCE-LINKED-REVIEW.md).


## Majo witch-spirit and courier projectiles `chr_majo.sc` — source-linked preview PASS — 24/12/2026

Workflow [51429855003](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51429855003) PASS; [artifact 17703816583](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51429855003/artifacts/17703816583), retained until 06/01/2027.

- One SC v6 container: 18,580 bytes; SHA-256 `32ed977ccb85c356ba019d120ea9805692eda4c9284e7a7075e067d8a13f807f`; parse OK.
- Two direct-source-field rows from `logic/projectiles`: `Witch_spirit_Jump1` and `Courier Projectile`; both preserve `globalId=null`; exact exports `witchsprite_idle1_1` and `courier_projectile` found and rendered.
- Two resources, four sampled frames, one contact sheet.
- 1/1 external SCTX dependency `chr_majo_0.sctx` verified by exact path/size/SHA-256 (418,677 bytes); no missing/unsupported dependency or render failure.
- All PNGs/contact sheet opened: witch spirit is magenta/purple (44×45 px, 3 frames); courier projectile is blue/cyan (54×57 px, one frame); all samples have non-empty alpha.
- Canonical asset remains `NEEDS_REVIEW`; Base/role UNKNOWN; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-CHR-MAJO-SOURCE-LINKED-REVIEW.md](reviews/SC-CHR-MAJO-SOURCE-LINKED-REVIEW.md).


## Super Archer projectile `chr_super_archer.sc` — technical preview PASS; visual review required — 24/12/2026

Workflow [51430594096](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51430594096) PASS; [artifact 17704311477](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51430594096/artifacts/17704311477), retained until 06/01/2027.

- One SC v6 container: 6,744 bytes; SHA-256 `fbeb4fab7cef231857250c6afb1418bf34baa10e6522b6fdda4b372a332f5ac9`; parse OK.
- One direct-source-field row from `logic/projectiles` (`magic_archer_projectile`), preserving `globalId=null`; exact ExportName `superArcher_projectile` found and rendered.
- One rendered resource, one frame, one contact sheet.
- 1/1 external SCTX dependency `chr_super_archer_0.sctx` verified by exact path/size/SHA-256 (57,842 bytes); no missing/unsupported dependency or render failure.
- PNG/contact sheet opened; output is non-empty but only a thin cyan streak (6×24 px). Mark `VISUAL_REVIEW_REQUIRED`; do not approve as Super Archer artwork from this preview alone.
- Canonical asset remains `NEEDS_REVIEW`; Base/role UNKNOWN; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-CHR-SUPER-ARCHER-SOURCE-LINKED-REVIEW.md](reviews/SC-CHR-SUPER-ARCHER-SOURCE-LINKED-REVIEW.md).


## Ram Rider projectile `chr_ram_rider.sc` — source-linked preview PASS — 24/12/2026

Workflow [51431418065](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51431418065) PASS; [artifact 17705170046](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51431418065/artifacts/17705170046), retained until 06/01/2027.

- One SC v6 container: 9,772 bytes; SHA-256 `000cb826227146c7601ab49652083ac66a96ff5882bdf8cc5fac7200418aa09c`; parse OK.
- One direct-source-field row from `logic/projectiles` (`RamRiderProjectile`), preserving `globalId=null`; exact ExportName `ram_rider_projectile` found and rendered.
- One rendered resource, one frame, one contact sheet.
- 1/1 external SCTX dependency `chr_ram_rider_0.sctx` verified by exact path/size/SHA-256 (192,128 bytes); no missing/unsupported dependency or render failure.
- Contact sheet/PNG opened; visible small circular/oval projectile (26×34 px), non-empty alpha.
- Canonical asset remains `NEEDS_REVIEW`; Base/role UNKNOWN; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-CHR-RAM-RIDER-SOURCE-LINKED-REVIEW.md](reviews/SC-CHR-RAM-RIDER-SOURCE-LINKED-REVIEW.md).


## Zappy Wagon electric projectile `chr_zappy_wagon.sc` — source-linked preview PASS — 24/12/2026

Workflow [51432350781](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51432350781) PASS; [artifact 17702754674](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51432350781/artifacts/17702754674), retained until 06/01/2027.

- One SC v6 container: 60,864 bytes; SHA-256 `0b383aff4abefe82d9ad6a306ed8b4d8ebfd53d4cd7dc4d7450ea987fed7e793`; parse OK.
- One direct-source-field row from `logic/capital_projectiles` (`sparky_lightning_projectile`), preserving `globalId=null`; exact ExportName `sparky_attack_projectile` found and rendered.
- One rendered resource, one frame, one contact sheet.
- 1/1 external SCTX dependency `chr_zappy_wagon_0.sctx` verified by exact path/size/SHA-256 (3,004,476 bytes); no missing/unsupported dependency or render failure.
- Contact sheet/PNG opened; output is a non-empty dark-blue electric streak (113×40 px), but low contrast; semantic artwork mapping remains under review.
- Canonical asset remains `NEEDS_REVIEW`; Base/role UNKNOWN; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-CHR-ZAPPY-WAGON-SOURCE-LINKED-REVIEW.md](reviews/SC-CHR-ZAPPY-WAGON-SOURCE-LINKED-REVIEW.md).


## Builder Archer projectile chr_barcher.sc — technical preview PASS; visual review required — 24/12/2026

Workflow [51433497236](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51433497236) PASS; [artifact 17705331164](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51433497236/artifacts/17705331164), retained until 06/01/2027.

- One SC v6 container: 6,320 bytes; SHA-256 1ef3afe359284562b9b3699a88c98fb45fb02eee5de6bccb57021597f46d5b57; parse OK.
- One direct-source-field row from logic/projectiles (Arrow_small_Barcher), preserving globalId=null; exact ExportName barcher_arrow_small found and rendered.
- One rendered resource, one frame, one contact sheet.
- 1/1 external SCTX dependency chr_barcher_0.sctx verified by exact path/size/SHA-256 (91,571 bytes); no missing/unsupported dependency or render failure.
- PNG/contact sheet opened; output is non-empty but only a tiny arrow-like mark (9×20 px). Mark VISUAL_REVIEW_REQUIRED; do not approve as canonical artwork from this preview alone.
- Canonical asset remains NEEDS_REVIEW; Base/role UNKNOWN; no artwork mapping promoted to VERIFIED; source bytes and runtime approval unchanged.

Detailed review: [SC-CHR-BARCHER-SOURCE-LINKED-REVIEW.md](reviews/SC-CHR-BARCHER-SOURCE-LINKED-REVIEW.md).


## Ba texture SCTX có trong APK nhưng chưa có liên kết nguồn trực tiếp — 25/12/2026

Đã kiểm tra ba đường dẫn `sc3d/grandwarden_default_01*.sctx` trong manifest 3D và asset-map. Cả ba có binary, kích thước, SHA-256 và UUID; tuy nhiên không xuất hiện trong direct-source crosswalk `logic/skins` (1.472 references) hoặc crosswalk `csv/3d` (24 references). Bảng `logic/skins.csv` row 7 / GlobalID `52000003` — `GrandWardenDefault` — khai báo bộ Geometry/Texture/NormalMap/MaterialMap/EmissionMap theo tên `rig_gw_default_26_ig` và `tex_gw_default_26_ig_*`, không phải ba file `grandwarden_default_01*.sctx`. Không gán nhầm ba file này vào GlobalID 52000003.

Kết luận: **stored, UUID-indexed, but no direct source link in the current crosswalks**. Giữ binary trong kho; không tạo GlobalID/artwork/dependency mapping hoặc runtime approval. Chi tiết size/SHA-256/UUID và phạm vi đối chiếu: [GRAND-WARDEN-UNLINKED-3D-TEXTURE-AUDIT-2026-12-25.md](reviews/GRAND-WARDEN-UNLINKED-3D-TEXTURE-AUDIT-2026-12-25.md). Không thay đổi binary hay chỉ mục nguồn.


## UI config exact reference cho `image/water.sctx` — 25/12/2026

Đã tìm thấy exact path + UUID reference trong `data/generated/19.32.2/2d-assets/files/ui/character_renderer.json`: child `placeholder`, UI UUID `67c2f72d-e277-4ae6-6dc2-7b4bd5c7a346`, component `Image`, texture `image/water | 7e654e71-3ef5-79b4-3ec5-61ff4d2af77d`. Asset-map by-path xác nhận cùng UUID. Binary 10.952 bytes, SHA-256 `b611d7bc78ad660b74755b199f0b8d5a0972cabd76511c02cc8544d0e25a9296`, SCTX 256×256 ASTC RGBA 6×6, cấu trúc/payload/mipmap đều PASS.

Điều này bổ sung exact UI-config-to-asset relation; không tạo GlobalID hoặc gán texture cho skin/hero. `sctx-source-links.json` vẫn giữ unresolved trong phạm vi narrow `logic/skins.Icon` + `logic/village_backgrounds.Icon/Thumbnail`, vì config UI là loại nguồn khác. Báo cáo: [WATER-SCTX-UI-CONFIG-SOURCE-LINK-REVIEW-2026-12-25.md](reviews/WATER-SCTX-UI-CONFIG-SOURCE-LINK-REVIEW-2026-12-25.md).


## Grand Warden Default exact-source 3D static preview PASS — 25/12/2026

Workflow [51661734933](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51661734933) PASS toàn bộ 13 bước. GlobalID `52000003` (`GrandWardenDefault`) được nối exact từ `logic/skins.csv` row 7 tới một GLB Geometry và bốn SCTX source fields. Cả 5 binary size/SHA-256 đều khớp; bốn SCTX mip-0 đều decode PASS; Blender 5.2.5 + pinned Odin importer import được 18 mesh objects, 9.937 vertices, 15.216 polygons, 1 armature/157 bones và render 1 static frame. Strict validation 12/12 PASS; source binaries unchanged.

Artifact: [17799186422](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51661734933/artifacts/17799186422). Review: [GRAND-WARDEN-DEFAULT-3D-PREVIEW-REVIEW-2026-12-25.md](reviews/GRAND-WARDEN-DEFAULT-3D-PREVIEW-REVIEW-2026-12-25.md).

Giới hạn: đây là offline Principled PBR preview, không phải Titan/Android runtime; chưa có exact proof nối `character.specularTex2D` vào shader sampler; EmissionMap được decode nhưng để unconnected; không import animation vì source row chưa cung cấp exact GLB path relation. Không tạo artwork mapping VERIFIED hoặc runtime approval.


## SC/SCTX dependency audit completed — 25/12/2026

Workflow [51676260351](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51676260351) completed successfully after regression tests and strict validation. The earlier run [51675757049](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51675757049) identified one SC v6 DataStorage-schema compatibility gap; the new read-only Textures-only fallback now handles that file without decoding or rewriting unknown fields.

| Check | Result |
|---|---:|
| Canonical .sc attachments | 341/341 size + SHA-256 verified |
| SC headers | 341/341 classified as SC v6 |
| Full SC-Studio document loads | 340 |
| Texture-table-only fallback | 1 (event_wwe_chest.sc) |
| SC parse failures after fallback | 0 |
| Texture records inspected | 949 |
| Attachment .sctx sidecars | 781/781 prior integrity audit verified |
| Exact external SCTX references | 781/781 path + size + SHA-256 verified |
| Unresolved external SCTX references | 0 |
| Unreferenced SCTX sidecars | 0 |
| SC containers with external SCTX references | 176 |
| SC containers with no external SCTX references | 165 |
| Non-SCTX external reference rows | 0 |

event_wwe_chest.sc has a valid SC v6 header and verified source bytes. Its pinned SC-Studio full-document parser refuses a newer unknown DataStorage field. The fallback skipped only the length-delimited DataStorage chunk, decoded the Textures chunk read-only, found one texture record and no external SCTX reference. All 341 containers are therefore accounted for as full parse or safe texture-only fallback; zero parse failures remain.

Artifact [17803694062](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51676260351/artifacts/17803694062), SHA-256 5b64948742abb785bdd12c6adfc2bd5da14361bfbf4a007620608fba3f449d09, retained until 07/01/2027. Detailed review: [SC-SCTX-CONTAINER-DEPENDENCY-AUDIT-2026-12-25.md](reviews/SC-SCTX-CONTAINER-DEPENDENCY-AUDIT-2026-12-25.md).

Scope boundary: these are verified container-to-texture dependencies, not verified item artwork mappings. The separate decoded CSV/UI JSON scan found 161 exact text references among 945 SCTX paths (26/26 2D, 135/138 3D, 0/781 attachments). Three 3D Grand Warden paths still have no exact CSV/UI source link and remain unassigned. Canonical artwork registry remains at 0 VERIFIED mappings; overall catalog coverage remains partial. No source binaries, asset mappings or runtime approvals were modified.


## Final APK audit batch — 25/12/2026 (evidence commit e8710d6f4fbeb3f42bf330330c26badab55f391a)

The focused workflow batch on evidence commit `e8710d6f4fbeb3f42bf330330c26badab55f391a` completed **12/12 PASS**. The detailed counts, artifacts and limits are recorded in [FINAL-APK-EXTRACTION-GAP-AUDIT-2026-12-25.md](reviews/FINAL-APK-EXTRACTION-GAP-AUDIT-2026-12-25.md).

New evidence:
- Global `ExportNameBase`: 619 source reference rows, 195 unique source-container/export pairs; 102 exact SCINDEX pairs and 93 missing exact pairs. All 93 have same-name candidates in `sc/building_bases.sc`, but the container relation is not exact, so they remain candidates only.
- Builder Base secondary export crosswalk: 335 references, 202 exact, 133 without exact SCINDEX pair. Fifty-one name-only candidates were traced through two SC containers; all exist, all have shape commands, nine texture indices, zero traversal errors. No runtime mapping was created.
- All-game candidate graph: 93 source pairs, 89 unique symbols, 89 found, 87 with shape commands, zero traversal errors; one candidate texture index. Candidate-only.
- BaseGfx audit: 13 Builder Base buildings, 125 primary level rows; one non-empty BaseGfx is a sentinel (GlobalID `1000043`), the other 12 are blank.
- Grand Warden Default exact-source preview: five source files size/SHA verified, four SCTX maps decoded, 18 meshes, 9,937 vertices, 15,216 polygons, one armature/157 bones and one offline static render. Not Titan/Android runtime and not artwork approval.

No new canonical mapping can safely be promoted from this evidence. Three Town Hall refs remain ambiguous; three Grand Warden SCTX paths remain unlinked; 462 SWF, 8,803 movie-clip bundle, 1,739 sound and 1,257 3D binary gaps remain limited by the supplied APK snapshot. Overall coverage remains `partial`.


## Pet Yak archive integration — PR #16 merged — 26/12/2026

Pull request [#16](https://github.com/HUY-HOA/KHO-ID-COC/pull/16) was squash-merged into `main`.
- Merge commit: `f9e59bffb17277901c336eee68de2217f1e4dbd8`.
- 30 files added; 0 files deleted; no new Supercell game binary payload was added by this PR.
- Main now contains the Mighty Yak source audit, ID–2D–3D visual crosswalk, SCDB geometry LOD-family evidence, sound-row provenance, validator/tests, and focused GitHub Actions workflows.
- The active catalog pointer `data/latest.json` was not changed. The Pet Yak audit is available as a versioned audit record, but this merge does not claim that every client screen consumes the audit record automatically.

### Verified checks before merge
- Pet Yak validator: PASS [run 51847996285](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51847996285).
- ID–2D–3D crosswalk validator: PASS [run 51847996271](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51847996271).
- ID lookup and catalog smoke test: PASS [run 51847996308](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51847996308).
- SC-Studio `hero_art_pet_yak` parse/render: PASS [run 51847996283](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51847996283).
- Blender 5.2.5 / pinned Supercell Odin: 7/7 animation clips retargeted; all seven had F-curves, measurable bone/mesh motion, and rendered midpoint previews. The latest main-branch run [51854516080](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854516080) uploaded artifact [17874808026](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854516080/artifacts/17874808026), 6,370,907 bytes.

### Post-merge verification — completed
- Pet Yak validator: **PASS** [run 51854515976](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854515976).
- ID lookup and catalog smoke test: **PASS** [run 51854515927](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854515927).
- ID–2D–3D crosswalk validator: **PASS** [run 51854516127](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854516127).
- SC-Studio hero_art_pet_yak: **PASS** [run 51854516146](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854516146), artifact [17875765082](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854516146/artifacts/17875765082).
- Blender 5.2.5 / Odin animation retarget: **PASS 7/7** [run 51854516080](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854516080), job 160314889275, artifact [17874808026](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854516080/artifacts/17874808026), 6,370,907 bytes.
- These results verify source audit/preview behavior in CI; no Android/Titan runtime render or playback approval was created.

### Release boundary
This is a **main-branch archive/audit integration**, not a public community release or production website deployment. `data/latest.json` still points to fingerprint `19.32.2`. GitHub Pages is not confirmed active; no Android Studio app project or release APK is present in this repository. The repository's `COMMUNITY-RELEASE-STATUS.md` remains **BLOCKED — not cleared for open redistribution** pending rights review. No Supercell binaries were added in this PR; do not claim a blanket license, approved artwork mapping, or Android/Titan runtime certification.


## Final repository readiness audit — 26/12/2026

The technical review covered the canonical data snapshot, workflow history, web/PWA, Android/Discord clients, branch/release policy, and the complete Actions artifact listing.

### Active catalog
- data/latest.json still selects APK build 19.32.4 / fingerprint 19.32.2; pointer and source APK digest are unchanged.
- APK ZIP accounting: 6,136/6,136 entries accounted for; 144/144 CSV and 21/21 SCINDEX decoded; 45,069 SCINDEX rows; 14,170 asset refs, 14,167 exact matches, 3 unresolved.
- Asset map has 11,187 records, 5,884 stored binaries; 3D namespace has 631 stored files (422 GLB, 138 SCTX, 71 PNG companions; 90,878,068 bytes).
- Overall coverage remains partial. Outstanding gaps include 462 SWF binaries, 8,803 movie-clip bundles, 1,739 sound paths, 1,257 metadata-only 3D references, 781 opaque SWF-texture keys and three ambiguous refs.

### PWA / release safety
- Main contains PWA source, not a confirmed GitHub Pages deployment. PR [#15](https://github.com/HUY-HOA/KHO-ID-COC/pull/15) remains open; after the 26/12 changes, community integration tests passed [run 51855223361](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51855223361), PWA input validation passed [run 51855223307](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51855223307), and deploy was skipped because the event was a pull request.
- PR #15 adds a visible Fan Content Policy notice, fixes the false GITHUB-PUBLISHED UI label, disables direct binary download links in the PWA, bumps service-worker cache to v10 and tests those policies. These changes remain on the PR branch, not main; Pages deployment is not authorized by this audit.
- Direct-link suppression is a UI safeguard, not access control: repository and GitHub Raw remain public. It does not resolve redistribution rights.
- COMMUNITY-RELEASE-STATUS.md remains BLOCKED pending rights review, a public-release allowlist, history/artifact review and separate license decisions. No public release is approved by this audit.

### Actions artifacts and history
- GitHub API inventory listed 917 Actions artifacts across 10 pages, totaling 844,910,154 bytes (~844.9 MB decimal). All 917 were unexpired at inventory time.
- Filename-based grouping: 137 preview/render artifacts, 3 animation artifacts, 632 audit/report-like artifacts and 145 other artifacts. This was metadata inventory only; the contents of all ZIP payloads have not been reviewed individually for rights.
- Do not delete or rewrite artifact history automatically. Artifact content/rights review is a release blocker.

### Client and deployment boundaries
- JavaScript static catalog client and Kotlin Android copy-in SDK exist; the repository does not contain a complete Android Studio/Gradle product project or buildable CoC ID LIO APK.
- JavaScript SDK and integration instructions exist for Discord, but no complete Discord bot application, command registration or hosting configuration is present.
- Main is currently not protected (GitHub branch metadata reports protected=false). The available GitHub connection could not read or change branch-protection rules; owner configuration in repository Settings is required.
- Active architecture is GitHub Raw direct read. Section 28 is historical Cloudflare documentation and has been marked superseded; it must not be treated as the active data path.

### Current status
Pet Yak audit data is integrated into main. Source validation and all post-merge Pet Yak, ID lookup, crosswalk, SC-Studio and Blender checks passed. Full review: [PROJECT-READINESS-AUDIT-2026-12-26.md](PROJECT-READINESS-AUDIT-2026-12-26.md). PWA hardening is validated on PR #15 but is not merged/deployed. Public community redistribution, full semantic asset coverage, canonical artwork approval, Android/Titan runtime rendering, a standalone Android product build and a Discord bot remain uncompleted for the documented reasons.