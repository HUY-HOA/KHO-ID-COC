# Clash of Clans — ID & Asset Archive

Kho dữ liệu độc lập dành cho tra cứu ID và lưu trữ/tích hợp tài nguyên Clash of Clans vào CoC ID LIO hoặc ứng dụng khác.

> **Bắt buộc đọc trước khi làm việc:** [PROJECT-REQUIREMENTS.md](PROJECT-REQUIREMENTS.md), [docs/CHAT-CONTINUITY.md](docs/CHAT-CONTINUITY.md), [docs/CURRENT-STATUS.md](docs/CURRENT-STATUS.md) và [docs/ARTWORK-AND-3D-SPEC.md](docs/ARTWORK-AND-3D-SPEC.md). Những tài liệu này ghi các quyết định đã chốt qua nhiều cuộc trò chuyện, bao gồm ID chỉ từ APK do chủ dự án cung cấp, không trộn ID cộng đồng, và phạm vi cuối cùng có cả tài nguyên 2D + 3D với dependencies cần thiết.

**Nguồn ID chính:** APK Clash of Clans do chủ dự án cung cấp. Không nhập ID từ Wiki, Fandom, kho cộng đồng hoặc private server vào catalog APK chính.

**Phân biệt nguồn:** ID/game data lấy từ APK; binary artwork bổ sung dùng file APK hoặc nguồn Supercell chính thức có thể truy xuất. Repository bên thứ ba/Wiki không được dùng làm bằng chứng để gắn mapping VERIFIED.

> Đây là kho độc lập, không phải sản phẩm hoặc kho lưu trữ được Supercell chứng thực. Quyền phân phối/tái sử dụng ảnh, mô hình, texture, audio và dữ liệu game phải được kiểm tra riêng. Không công khai tài nguyên khi quyền chia sẻ chưa rõ.
>
> **Trạng thái phát hành cộng đồng (26/12/2026): CHƯA ĐƯỢC XÁC NHẬN QUYỀN TÁI PHÂN PHỐI.** Repository đang public không đồng nghĩa mọi dữ liệu, mã nguồn hoặc binary trong đó được cấp giấy phép mở. Xem [COMMUNITY-RELEASE-STATUS.md](COMMUNITY-RELEASE-STATUS.md), [COMMUNITY-DATA-POLICY.md](COMMUNITY-DATA-POLICY.md) và [LICENSE-STATUS.md](LICENSE-STATUS.md) trước khi sao chép hoặc đóng gói dữ liệu.
>
> This material is unofficial and is not endorsed by Supercell. For more information see [Supercell's Fan Content Policy](https://supercell.com/en/fan-content-policy/).

## Phạm vi

- **ID và dữ liệu logic:** GlobalID, TID/InfoTID, Name, field keys, ShortID, UUID, assetType, path, ExportName và mọi bảng/SCINDEX có trong APK.
- **Tài nguyên 2D:** PNG/raster, SCTX, SI, SC containers/exports, UI/layout JSON, ảnh/icon và visual attachments.
- **Tài nguyên 3D:** GLB/glTF, SC3D, texture SCTX/PNG, material, rig/skeleton, animation, scene và dependency được nguồn tham chiếu.
- **Hiệu ứng:** projectile, particle, ánh sáng, khói, lửa, animation và effect liên kết với entity/level khi có bằng chứng.
- **Media/support:** audio/video, fonts, shaders, fingerprint, Flutter/Android resources và localization trong namespace riêng.
- **Ánh xạ:** entity → ID → asset key → file/container/export, giữ source row và trạng thái mapping.

## Đường tích hợp dữ liệu hiện hành

Kho dữ liệu gốc là GitHub repository HUY-HOA/KHO-ID-COC, branch main. Website, ứng dụng Android và bot Discord đọc catalog versioned trực tiếp từ GitHub raw; không dùng Cloudflare Worker/KV/D1/R2 làm lớp trung gian.

- JavaScript client cho website và Discord: integrations/javascript/coc-id-archive.mjs
- Android client: integrations/android/GitHubStaticArchiveClient.kt
- Hướng dẫn tích hợp: docs/INTEGRATION.md

Client đọc data/latest.json để xác định fingerprint đang hoạt động, tra GlobalID/asset-map theo manifest, giữ unresolved riêng và kiểm tra SHA-256 trước khi đưa binary vào cache. Repository phải public để dùng raw anonymous URLs; không nhúng GitHub PAT/token vào frontend hoặc APK.

## Bắt đầu sử dụng kho

**Catalog đang hoạt động (GitHub Raw):**
`https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main/data/latest.json`

Các điểm vào tích hợp:
- **PWA source:** [docs/community/index.html](docs/community/index.html) — mã nguồn giao diện tĩnh; chưa xác nhận một URL GitHub Pages đang hoạt động.
- **Website / Discord bot:** [JavaScript client](integrations/javascript/coc-id-archive.mjs).
- **Android app:** [Kotlin client](integrations/android/GitHubStaticArchiveClient.kt) — thư viện tích hợp, không phải APK đã build.
- **Hướng dẫn tiếng Việt:** [Hướng dẫn sử dụng kho](docs/HUONG-DAN-SU-DUNG-KHO-ID.md).

Có thể đọc catalog và dùng JavaScript/Kotlin client ngay từ repository public qua GitHub Raw, không cần Cloudflare proxy. Website PWA cần bật hosting tĩnh trước khi có URL công khai; APK CoC ID LIO cần source project Android để tích hợp và build riêng. Coverage catalog vẫn `partial`; xem các trạng thái unresolved trước khi dùng binary/artwork.

## Tài liệu quan trọng

- [Danh mục dữ liệu đã trích xuất từ APK — bản tiếng Việt dễ hiểu](docs/DANH-MUC-DU-LIEU-APK.md)
- [Hướng dẫn sử dụng kho ID cho website, Android và Discord](docs/HUONG-DAN-SU-DUNG-KHO-ID.md)
- [Kế hoạch hoàn tất truy xuất APK và các phần còn thiếu](docs/REMAINING-APK-EXTRACTION.md)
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
13. [Audit coverage và các mục APK còn thiếu](docs/APK-COVERAGE-AUDIT.md)
14. [Kiểm toán khoảng trống APK — batch 25/12/2026](docs/reviews/FINAL-APK-EXTRACTION-GAP-AUDIT-2026-12-25.md)
15. [Rà soát readiness toàn kho — 26/12/2026](docs/PROJECT-READINESS-AUDIT-2026-12-26.md)
16. [Kiểm toán tài nguyên Pet Yak / Mighty Yak](docs/reviews/PET-YAK-ASSET-CROSSWALK-2026-12-26.md)
17. [Quy trình nạp APK nguồn có kiểm soát](docs/APK-SOURCE-INTAKE.md)

## Nguồn và phiên bản đang xử lý
| Thuộc tính | Giá trị |
|---|---|
| APK | com.supercell.clashofclans_19.32.4.apk |
| APK build | 19.32.4 |
| Game-data fingerprint | 19.32.2 |
| APK SHA-256 | 99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0 |
| Nguồn APK | Snapshot 19.32.4 là dữ liệu lịch sử; nguồn mới phải qua [quy trình nạp APK có kiểm soát](docs/APK-SOURCE-INTAKE.md), không dùng release cũ làm mặc định. |

Hai số phiên bản trên không đồng nghĩa: 19.32.4 là build APK, còn 19.32.2 là fingerprint dữ liệu game nằm trong APK. Catalog được lưu theo fingerprint để có thể giữ nhiều phiên bản song song.

## Số liệu kiểm kê APK — snapshot 17/12/2026

Nguồn dữ liệu duy nhất của catalog là APK do chủ dự án cung cấp, build **19.32.4**, fingerprint dữ liệu **19.32.2**, SHA-256 `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`. GitHub Actions [run #54](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/49973071399) đã hoàn tất và publish catalog.

| Hạng mục | Kết quả hiện tại |
|---|---:|
| File entries trong APK ZIP | **6.136** |
| File thuộc `assets/` và `res/` | **5.906** |
| File ngoài hai vùng trên, lập inventory metadata | **230** |
| Đường dẫn ZIP chưa được hạch toán | **0** |
| File 2D/UI trực tiếp đã lưu | **574** |
| File 3D trực tiếp đã lưu | **631** |
| Bucket 3D tổng | **636** (631 file raw + 5 nguồn CSV/SCINDEX) |
| Visual attachments | **1.122** (341 SC + 781 SCTX) |
| Audio attachments | **1.681** |
| Video trực tiếp | **2 MP4** |
| Tài nguyên đăng ký thêm từ assets.scdb | **36** |
| Support files | **117** (24 font, 92 shader, 1 fingerprint) |
| APK resource files | **1.728** |
| Raw structured sources được lưu | **167** |
| Payload files đã kiểm tra và tính lại SHA-256 | **5.892/5.892** |

**Kiểm kê APK đạt 100% theo phạm vi file entries:** `apk-assets/accounting-report.json` có `status=all_zip_entries_accounted_for`, 5.906/5.906 mục `assets/` và `res/` được đối soát, 230 mục cấp package được lập danh mục, không còn đường dẫn chưa giải trình. 230 mục package-level (bao gồm DEX, native libraries, chữ ký và metadata thư viện) được giữ dưới dạng path/size/CRC metadata; bytes gốc vẫn nằm trong APK release, không bị chép nhầm vào thư mục game assets.

**Nguồn cấu trúc raw:** `structured-source-assets/` giữ nguyên 167 file với source path, byte count, CRC32 và SHA-256: 144 CSV, 21 SCINDEX, 1 `assets.scdb`, 1 `fingerprint.json`. Các bản đã giải mã nằm riêng ở `tables/`, `scindex-catalog/`, `assets-scdb/` và các chỉ mục tương ứng.

**Các mục được cách ly có chủ đích:** 13 tệp SDK/đăng nhập/telemetry/tối ưu Android có hash và lý do loại trong `excluded-assets/manifest.json`; binary của chúng không được trộn vào catalog game công khai. Một tệp chưa rõ định dạng `assets/khbieklakjmh.dat` (529.137 byte) đã được lưu nguyên byte ở `opaque-assets/files/`, SHA-256 được xác minh, trạng thái `preserved_unparsed`; chưa tuyên bố giải mã được nội dung.

CSV đã giải mã **144/144**, giữ **297.727** dòng. SCINDEX **21/21** đã giải mã, tổng **45.069** rows; riêng multi-table `assetdata.scindex` có **31.679** rows thuộc bốn bảng.

Asset map hiện có **11.187 asset records**, trong đó **5.884** records có file thực được lưu; **14.170** tham chiếu tài nguyên, **14.167 exact matched** và **3 unresolved**. Ba tham chiếu còn lại là các Town Hall base exports cùng khớp hai container; không chọn ngẫu nhiên khi source row không chứng minh được container đúng.

Registry artwork có **1.826 item identities** và **2.161 asset records**. Candidate index ghi nhận 3.529 direct candidate links và 1.631 exact SC-export candidate links; hiện chưa có mapping artwork nào được duyệt VERIFIED. 857 identities chưa có candidate link. Đây là khoảng trống review/mapping, không phải mục ZIP bị bỏ khỏi inventory.

**Không đồng nghĩa với 100% giải mã ý nghĩa game:** coverage tổng vẫn là `partial`. APK không chứa một số SWF bundles/binary được metadata tham chiếu, 781 SWF-texture keys chưa có exact path/UUID join, 1.739 sound rows chưa có asset-map path, 1.257 tham chiếu 3D chỉ có metadata; dữ liệu server-delivered hoặc định dạng opaque không thể tự suy ra từ APK. Xem [audit coverage chi tiết](docs/APK-COVERAGE-AUDIT.md) và [trạng thái kỹ thuật](docs/CURRENT-STATUS.md).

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
| apk-resource-assets/files/ | JSON/XML, Flutter/Android resources, logic, localization và runtime support |
| structured-source-assets/files/ | 167 nguồn CSV/SCINDEX/SCDB/fingerprint raw; có CRC32 và SHA-256 |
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
2. [Hướng dẫn tích hợp Android/CoC ID LIO](docs/INTEGRATION.md)
3. [Giải thích định dạng tệp](docs/ASSET-FORMATS.md)
4. [Schema ID và metadata](docs/ID-SCHEMA.md)
5. [Chính sách nguồn và độ tin cậy](docs/SOURCE-POLICY.md)

**Đường tích hợp ưu tiên cho app, website và bot Discord:** dùng JavaScript client \`integrations/javascript/coc-id-archive.mjs\` hoặc Android client \`integrations/android/GitHubStaticArchiveClient.kt\`. Các client đọc \`data/latest.json\`, index và binary trực tiếp từ \`raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main/\`; không gọi Worker/API proxy, không cần GitHub token khi repository public. PWA ở \`docs/community/\` dùng cùng client tĩnh và cùng nguồn GitHub. Hướng dẫn chi tiết ở [docs/INTEGRATION.md](docs/INTEGRATION.md).

Dữ liệu tải về được pin theo fingerprint. Binary chỉ được nhận khi có record \`stored_in_repository=true\`, có đường dẫn và SHA-256 hợp lệ; Android client xác minh hash trước khi đưa vào cache. Tài nguyên SC/SCTX/SI/GLB vẫn cần renderer tương thích; metadata hoặc mapping unresolved không được trình bày như artwork đã xác minh.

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

Canonical artwork registry hiện có 1.826 item identities, 2.161 asset records, 3.529 direct candidate links và 1.631 exact SC-export candidate links; canonical `mappings` vẫn có 0 quan hệ VERIFIED. 857 identities chưa có candidate link; mọi candidate vẫn cần review về Base/role/level/form. `artwork-registry/mapping-candidates.json` là lớp liên kết exact để ưu tiên review; nó không tự gán Base/role/level và không thay thế mapping đã được phê duyệt. Không có mapping nào được đánh dấu `VERIFIED` chỉ vì schema, parser hoặc preview đã chạy.


Lệnh tự đọc data/latest.json; có thể chỉ định `--version-root data/generated/19.32.2` để truy vấn một phiên bản cũ.

## Chạy quy trình và kiểm tra

Workflow xử lý catalog có thể chạy thủ công từ nhánh `main`; ngoài ra có trigger push chỉ theo dõi `docs/APK-EXTRACTION-REQUEST.json` để thực hiện một lượt rebuild có chủ đích. Commit tài liệu/code thông thường không tự chạy trích xuất APK. Website CoC ID LIO không nhận APK game tải lên và không phân phối APK gốc; GitHub Actions lấy APK nguồn từ GitHub Release, xử lý và công bố catalog đã kiểm tra vào `data/generated/` cùng `data/latest.json`. Website/PWA, Android và Discord bot đọc dữ liệu đã công bố trực tiếp từ GitHub Raw qua SDK tương ứng; không cần lớp API proxy trung gian. Quy trình gồm:
1. Tải đúng APK theo release và xác minh SHA.
2. Lập inventory toàn bộ APK.
3. Giải nén bảng CSV, SCINDEX và assets.scdb.
4. Giữ dữ liệu 2D + 3D với COC_INCLUDE_3D=1.
5. Trích xuất tệp 2D, 3D, SC/SCTX attachments, audio/video, font, shader, fingerprint, resource Flutter/Android, logic, CSV, localization và tài nguyên đăng ký.
6. Tạo asset map, kiểm tra đường dẫn, kích thước và SHA-256.
7. Đối chiếu toàn bộ ZIP entries với payload/structured-source/excluded manifests; tính lại SHA-256.
8. Xuất bản phiên bản trong data/generated/ và cập nhật data/latest.json.

Không coi quy trình là thành công chỉ vì có commit script. Chỉ xác nhận hoàn tất khi run Actions success, `apk-assets/accounting-report.json` là `all_zip_entries_accounted_for`, `validate-catalog.py --hash` không có lỗi và `data/latest.json` trỏ tới fingerprint vừa publish. Xem [GitHub Actions run #54](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/49973071399).

## Nguyên tắc dữ liệu

- Không trộn dữ liệu cộng đồng vào catalog APK chính.
- Không gọi ShortID, UUID hoặc TID là GlobalID.
- Không gộp phiên bản game khác fingerprint.
- Chỉ đánh dấu file đã lưu khi bytes thực được đưa vào repo và kiểm tra được.
- Không suy luận asset map bằng fuzzy matching; giữ unresolved để xử lý.
- Mọi bản ghi giữ nguồn, bảng, dòng hoặc đường dẫn APK khi có thể.
- Không tuyên bố 100% dữ liệu game nếu APK không chứa tài nguyên server-delivered, có bảng chưa giải mã hoặc có tham chiếu unresolved.

## Chế độ Public/Private

Repo có thể để public để làm thư viện cộng đồng, hoặc đổi sang private trong GitHub Settings khi bạn chỉ muốn dùng cá nhân. Không cần thiết kế lại catalog khi đổi visibility. Khi repo private, raw URLs ẩn danh không còn đọc được. Không nhúng GitHub PAT/token vào APK; giữ repository public cho kiến trúc direct-read hiện tại. Chuyển sang private cần một thiết kế quyền truy cập riêng và được cho phép trước.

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

With the current direct-GitHub architecture, there is no active `/v1/lookup/3d-assets` endpoint. Create one `GitHubStaticArchiveClient` instance in the Android or JavaScript app, then call `archive.lookup3dAssets("52000000")`; clients read the version-pinned 3D crosswalk from GitHub Raw and only allow downloads for binaries marked stored and SHA-256 verified. Metadata-only rows remain visible but are not downloadable. See [the integration guide](docs/INTEGRATION.md).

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

## Tích hợp trực tiếp từ GitHub

Repository `HUY-HOA/KHO-ID-COC`, nhánh `main`, là nguồn dữ liệu gốc. Catalog versioned được phục vụ trực tiếp qua GitHub Raw:

```text
https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main/data/latest.json
```

- JavaScript (website và bot Discord): [integrations/javascript/README.md](integrations/javascript/README.md) — dùng `GitHubStaticArchiveClient`.
- Android: [integrations/android/README.md](integrations/android/README.md) — dùng `GitHubStaticArchiveClient.kt`.
- Community PWA: [docs/community](docs/community/) — đọc catalog trực tiếp từ GitHub.
- Kiến trúc và manifest: [docs/INTEGRATION.md](docs/INTEGRATION.md).

Ứng dụng đọc `data/latest.json` để xác định fingerprint đang hoạt động, sau đó tải đúng manifest/chunk cần thiết. Binary chỉ được đưa vào cache khi đúng đường dẫn, kích thước và SHA-256. Repository cần public để dùng raw URLs ẩn danh; không nhúng token vào APK.

Cloudflare Worker/KV/D1/R2 không nằm trong luồng đọc catalog hiện hành. Mã community PWA và SDK đã được cập nhật theo direct-read; trạng thái xuất bản website công khai là một việc riêng, không được suy ra từ việc có mã trong repository.

## Bảo toàn nguồn cấu trúc raw

Workflow giữ nguyên byte của toàn bộ nguồn cấu trúc đã trích từ APK (CSV, SCINDEX, `assets.scdb`, `fingerprint.json`) trong `structured-source-assets/files/`, bên cạnh các bảng và index đã giải mã. Manifest ghi archive path, kích thước, CRC32 và SHA-256 cho từng file; validator kiểm tra hash trước khi publish.

## Độ mới của dữ liệu nguồn

Catalog hiện hành vẫn là APK 19.32.4 / fingerprint 19.32.2; chưa được xác minh là snapshot mới nhất. Xem [kiểm tra độ mới và điều kiện cập nhật APK](docs/SOURCE-SNAPSHOT-FRESHNESS-2026-12-26.md) trước khi dùng catalog như dữ liệu hiện hành.
