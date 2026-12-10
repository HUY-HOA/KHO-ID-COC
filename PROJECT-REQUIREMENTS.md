# YÊU CẦU GỐC VÀ QUY TẮC TIẾP TỤC — COC ID ARCHIVE

**Đây là tài liệu chuẩn của chủ dự án.** Mỗi lần mở cuộc trò chuyện mới để tiếp tục kho ID, phải đọc tài liệu này và kiểm tra catalog đang hoạt động trước khi đề xuất hoặc sửa code. Không được chỉ dựa vào một đoạn chat gần nhất hoặc một ghi chú cũ.

## 1. Mục tiêu chính

Xây dựng một kho dữ liệu Clash of Clans độc lập, có thể dùng như thư viện tài nguyên cộng đồng và làm nguồn dữ liệu cho COC-LIO hoặc ứng dụng khác. Kho phải có:

- Bộ ID lấy từ APK game do chủ dự án cung cấp, được phân loại theo đúng namespace.
- Các bảng logic và metadata nguồn được giữ nguyên đủ để tra cứu, đối chiếu và mở rộng.
- Tài nguyên 2D **và 3D**, được lưu thành tệp thực khi có thể, có checksum và ánh xạ chính xác tới ID/tham chiếu.
- Chỉ mục và công cụ tra cứu nhanh; manifest, phiên bản, báo cáo coverage, kiểm tra toàn vẹn và hướng dẫn tích hợp.
- Hợp đồng dữ liệu ổn định để app tải đúng phần cần dùng, không phải tải toàn bộ kho.

Phát triển và kiểm chứng kho dữ liệu trước. Sau đó mới tích hợp vào COC-LIO. Không coi việc có script hoặc commit là hoàn thành; phải kiểm tra dữ liệu được tạo, file thực tồn tại, mapping hợp lệ và workflow chạy thành công.

## 2. Quyết định cuối cùng về 2D và 3D

**Phạm vi đích của kho là 2D + 3D. Không được loại 3D vĩnh viễn.**

Trong các trao đổi trước, chủ dự án từng tạm gác 3D vì các file SC3D/mô hình quá lớn, rồi sau đó tiếp tục yêu cầu bổ sung mô hình 3D và những thành phần cần thiết để sử dụng/xem trong COC-LIO. Yêu cầu sau cùng này thay thế quyết định tạm thời chỉ dùng 2D.

Quy tắc thực hiện:

1. Giữ tài nguyên 2D: PNG và ảnh raster khác, SCTX/texture, SI, SC container, export trong SC, icon, sprite, UI/layout JSON và các phụ thuộc cần thiết.
2. Bổ sung tài nguyên 3D: GLB/glTF hoặc định dạng mô hình tìm thấy trong APK, SC3D, texture SCTX, PNG đi kèm, material, animation, rig/skeleton và các dependency được nguồn game tham chiếu.
3. Không xem một file GLB đơn lẻ là đủ nếu mô hình còn cần texture, material, rig hoặc animation bên ngoài. Manifest phải ghi các dependency có bằng chứng từ nguồn.
4. Nếu file quá lớn để tải lên GitHub thông thường, không được âm thầm bỏ nó. Phải đánh giá Git LFS hoặc object storage như Cloudflare R2, chia gói hợp lý, hoặc lưu metadata/checksum và trạng thái chưa đồng bộ rõ ràng.
5. Nếu chưa giải mã/render được định dạng độc quyền, giữ file nguồn hợp lệ khi được phép, ghi rõ `preserved_unparsed`, định dạng, checksum và decoder/renderer còn thiếu. Không giả vờ file đó đã xem được.
6. Tài nguyên 2D/3D phải được ánh xạ tới đúng ID, đường dẫn, ShortID/UUID, container và export name khi có. Không ghép theo tên gần giống hoặc đoán.

Việc từng tạm thời ưu tiên 2D chỉ là quyết định theo giai đoạn vì giới hạn dung lượng; không phải yêu cầu cuối cùng để loại SC3D/GLB khỏi kho.

## 3. Nguồn dữ liệu và chính sách ID

1. Nguồn chính duy nhất của catalog là APK Clash of Clans do chủ dự án cung cấp và dữ liệu trực tiếp giải nén/giải mã từ APK đó.
2. **Không nhập hoặc trộn ID cộng đồng** từ Wiki, Fandom, kho GitHub của cộng đồng, private server, server giả lập hoặc dump của bên thứ ba vào catalog chính.
3. Không thay ID APK bằng ID cộng đồng. Không dùng ví dụ từ decoder hoặc dữ liệu mẫu bên ngoài làm dữ liệu game.
4. Công cụ/thư viện ngoài chỉ là decoder/parser. Phải ghim phiên bản hoặc commit, ghi license và giữ provenance nguồn APK.
5. Mỗi bản ghi cần giữ tối đa thông tin truy vết có sẵn: APK build, game fingerprint, source path/file, source table, row/index, field, raw value và checksum.

Phải giữ riêng các namespace, không đánh tráo:

- **GlobalID:** định danh entity trong logic game.
- **TID/Text ID:** khóa văn bản/localization.
- **ShortID:** khóa số trong asset registry.
- **UUID:** UUID của asset registry.
- **Internal name / Name:** tên nội bộ entity hoặc bản ghi.
- **ExportName:** tên export bên trong SC/container.
- **Asset path / filename / resource key:** đường dẫn hoặc khóa tài nguyên, không tự gọi là GlobalID.
- Các trường ID khác được phát hiện trong bảng nguồn phải được lập chỉ mục theo tên trường và nguồn gốc, không gộp tất cả thành một loại ID.

## 4. Phạm vi dữ liệu ID cần thu thập

Không chỉ lấy GlobalID. Phải lập inventory và chỉ mục các dữ liệu có trong APK, bao gồm:

- Mọi CSV/bảng logic có thể giải mã; giữ header, kiểu dữ liệu, toàn bộ hàng và trường gốc.
- GlobalID và các trường định danh entity; tên nội bộ, TID, InfoTID, các text key và quan hệ localization.
- Asset registry: path, assetFilename, assetType, ShortID, UUID, parent, format, bundle flag và các trường khác.
- SCINDEX: catalog, schema/column, entries, row metadata, index và trạng thái từng file; không bỏ qua index chỉ vì parser hiện tại chưa xử lý được.
- Tham chiếu hình ảnh, icon, sprite, SC/SCTX, export, texture, animation, effect, projectile, skin, scenery, obstacle, building, troop, spell, hero, equipment, decoration, Clan Capital và các bảng/nhóm khác tồn tại trong APK.
- JSON/XML, Flutter/Android resources, localization, font, shader, fingerprint và những tệp hỗ trợ thực sự cần cho việc hiểu dữ liệu, giải mã, render hoặc tích hợp.
- Audio/video chỉ lưu trong namespace riêng khi cần cho phạm vi tài nguyên và có trong nguồn; không phân loại nhầm chúng thành ảnh hoặc mô hình.
- Các tệp không cần cho kho (bí mật, token, cấu hình xác thực/dịch vụ riêng, telemetry/marketing không liên quan, thư viện nền tảng không cần thiết) phải được loại khỏi dữ liệu công khai và ghi rõ lý do loại.

Không tự kết luận một bảng không có ID chỉ vì nó không có cột tên `GlobalID`. Cần giữ raw rows và index các trường định danh theo schema/kiểu dữ liệu thực tế.

## 5. Ánh xạ ID ↔ tài nguyên

Ánh xạ phải hai chiều và có thể truy vết:

- GlobalID → entity/table/row → TID/name → tham chiếu 2D/3D → asset key → file thực hoặc container/export.
- ShortID → asset record → UUID/path/filename → file thực.
- UUID → asset record và dependency liên quan.
- TID → localization key → văn bản theo ngôn ngữ và entity tham chiếu khi có.
- Path/filename → asset record, loại tài nguyên, ID liên quan và trạng thái lưu trữ.
- SC container → đúng ExportName; giữ cặp container reference + export name. Không coi export bên trong container là file riêng nếu chưa trích xuất hợp lệ.

Mỗi tham chiếu phải có trạng thái rõ: `matched`, `unresolved`, `not_in_apk`, `metadata_only`, `stored_in_repository`, `decoded`, `preserved_unparsed` hoặc `failed` tùy ngữ cảnh. Không dùng một cờ boolean để đánh đồng các trạng thái này.

Chỉ đánh dấu file đã lưu khi bytes thực tồn tại tại storage path và vượt qua kiểm tra kích thước/SHA-256. Không dùng fuzzy matching, substring matching hoặc phỏng đoán để lấp unresolved.

## 6. Tổ chức repository và tích hợp

- Dữ liệu phải phân vùng theo game-data fingerprint; giữ lịch sử phiên bản, không ghi đè bản cũ.
- `data/latest.json` là con trỏ phiên bản đang hoạt động; app không hard-code fingerprint.
- Tách raw source, decoded tables, ID indexes, asset registry, 2D assets, 3D assets, attachments, media, support resources, asset map và coverage report.
- Có thể để repository public ban đầu theo mô hình thư viện cộng đồng, sau đó chuyển private để sử dụng cá nhân mà không phải thiết kế lại catalog.
- Nếu chuyển private, không nhúng GitHub PAT/token bí mật vào APK. Dùng backend có xác thực, Cloudflare R2 + Worker với quyền truy cập phù hợp, hoặc cơ chế sync/import an toàn.
- GitHub hiện là kho mã/metadata/file tĩnh; không được mô tả REST API hoặc R2 là đã triển khai nếu chưa có endpoint/bucket hoạt động.
- COC-LIO và Bot COC-LIO là hai chương trình độc lập. Kho ID là nguồn dữ liệu dùng chung tùy tích hợp; không nhập chung source code, secret, token hoặc quy trình chạy của hai ứng dụng.

## 7. Kiểm tra chất lượng bắt buộc

Trước khi báo hoàn thành một đợt cập nhật:

1. So sánh số file nguồn với số file trích xuất và giải thích mọi chênh lệch.
2. Kiểm tra JSON/schema/chunk manifest, số lượng ID duy nhất và trùng lặp theo namespace.
3. Xác minh các ID có nguồn bảng/dòng/trường; bảo đảm không gán nhầm TID/ShortID/UUID thành GlobalID.
4. Xác minh mọi asset map trỏ đúng file hoặc đúng container/export; giữ unresolved để xử lý.
5. Kiểm tra storage path, kích thước, SHA-256 và các dependency 2D/3D.
6. Kiểm tra file lớn, cache, tải từng phần và khả năng dùng trên Android.
7. Chạy validator và GitHub Actions; ghi trạng thái thành công/thất bại, không suy diễn từ việc code đã commit.

Không tuyên bố “đủ 100% toàn bộ game” khi còn index chưa giải mã, tham chiếu unresolved, dữ liệu server-delivered hoặc resource không nằm trong APK.

## 8. Tình trạng nền đã xác minh trong repository

**Snapshot dữ liệu hiện hành:** APK build **19.32.4**, game-data fingerprint **19.32.2**, APK SHA-256 `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`. Các số bên dưới được đọc từ `data/latest.json` và manifest của fingerprint 19.32.2; đây là snapshot có phiên bản, không phải cam kết coverage toàn bộ game. Xem [docs/CURRENT-STATUS.md](docs/CURRENT-STATUS.md) để biết trạng thái, phân loại thiếu và lịch sử CI mới nhất.

- CSV: **144/144** đã decode; tổng **297.727** dòng được giữ.
- Identifier-like entries: **365.422**; GlobalID duy nhất hợp nhất CSV + SCINDEX: **14.014**; GlobalID source references: **17.080**.
- SCINDEX: **21/21** source indexes prepared và decoded; **0 failed** ở catalog hiện tại; **45.069 parsed rows** tổng hợp. Trong đó multi-table `data/assetdata.scindex` có **31.679 rows** thuộc `swf-texture` (781), `swf` (803), `movie-clip` (26.675), `sound` (3.420). Binary gốc được giữ nguyên và lịch sử lỗi decoder cũ được lưu trong manifest.
- assets.scdb: **6.515** metadata rows; **357 ShortID** duy nhất; **6.515 UUID** duy nhất.
- Asset map: **10.295** records; **4.992** records có file thật lưu trong repository; **14.170** asset references, hiện **14.167 matched**, **3 unresolved** sau exact unique export-name crosswalk.
- File trực tiếp: **317** file 2D/UI; **631** file 3D (422 GLB, 138 SCTX, 71 PNG companions).
- Visual attachments: **1.122** payload (341 SC, 781 SCTX); cần phân tích dependency/format, không mặc định tất cả là ảnh 2D.
- Validator snapshot của catalog build đã xác minh **4.999/4.999 payload files** về size/SHA-256. Đây là số payload files được kiểm tra, không phải số asset records có binary.
- Audio attachments: **1.681**; direct video: **2 MP4**; support assets: **117**; APK resource assets: **1.093**.
- Overall coverage vẫn là **partial**. Sau exact unique export-name crosswalk, **14.167/14.170 asset references matched; còn 3 unresolved** vì cùng ExportName tồn tại trong hai container và source row không chỉ rõ container đúng. Giữ ba tham chiếu này unresolved cho tới khi có bằng chứng APK/schema phân biệt; không đoán container hoặc đánh dấu `not_in_apk` khi chưa chứng minh được.

**Lưu ý lịch sử:** Các tài liệu hoặc ghi chú cũ có thể còn chứa trạng thái 20/21 SCINDEX và lỗi ENOENT của decoder đơn bảng. Những thông tin này mô tả parser cũ, không phải trạng thái catalog hiện hành. Decoder multi-table mới đã giải quyết việc giải mã assetdata; manifest hiện tại là nguồn thẩm quyền cho trạng thái thực tế.

## 9. Thứ tự công việc tiếp theo

Ưu tiên theo thứ tự, không nhảy sang build APK ứng dụng khi kho chưa đạt yêu cầu:

1. Đọc tài liệu chuẩn và kiểm tra HEAD, `data/latest.json`, manifest, coverage và Actions mới nhất trước mỗi đợt thay đổi.
2. Dùng `scripts/audit-unresolved-asset-refs.py`, `scripts/audit-unresolved-export-candidates.py` và `scripts/apply-unique-export-name-resolutions.py` để theo dõi các unresolved còn lại; chỉ áp dụng khi export-name, container, SCINDEX path evidence và stored binary đều exact/unique.
3. Inventory direct GlobalID từ CSV logic đã được seed: 1.826 ID duy nhất thuộc 12 bảng; mỗi ID đã đối chiếu với source row GlobalID/Name/TID/InfoTID. Đây chỉ là item-identity subset, không phải toàn bộ 14.014 GlobalID trong index. Audit toàn bộ 3.690 CSV GlobalID source references đã xác minh exact với raw table rows (1.826 logic + 1.864 non-logic); giữ 1.864 non-logic riêng, không tự đưa vào artwork items. Tiếp tục phân loại 13.390 SCINDEX references theo namespace/ngữ nghĩa bằng source evidence trước khi đưa vào registry phù hợp.
4. Canonical artwork registry có 1.826 item identities kèm source provenance và 1.904 binary visual candidates có source path, storage path, size và SHA-256 đã được kiểm tra. Cả 1.904 vẫn `NEEDS_REVIEW`, Base/role `UNKNOWN` và hiện có 0 mappings. Bước tiếp theo là giải mã enum/Base bằng nguồn APK chính xác, review binary, xác định role/level/form rồi mới tạo exact mappings theo `schemas/artwork-registry.schema.json`; chạy `scripts/validate-artwork-registry.py --check-files`. Không tạo mapping VERIFIED nếu thiếu bằng chứng item/Base/role/level và review. Giữ HOME/BUILDER/GLOBAL, role, level, progression và form tách biệt.
5. Xử lý các gap assetdata: 462 SWF binary không có trong APK snapshot, 8.803 movie-clip bundle chưa stored, 1.739 sound paths chưa có asset-map record, 781 swf-texture keys opaque. Ưu tiên tìm dữ liệu APK-derived hoặc nguồn Supercell chính thức có thể truy xuất; nếu không có thì giữ trạng thái rõ ràng.
6. Tạo dependency graph 2D/3D: GLB/glTF/SC3D ↔ SCTX/PNG texture ↔ material/rig/skeleton/animation/scene/particle/effect; xác minh từng dependency và checksum. Không suy luận mô hình render-ready chỉ từ đuôi file.
7. Xây/kiểm chứng decoder cho SC/SCTX/SI và renderer Android cho GLB + proprietary containers trên thiết bị; chuẩn hóa preview/contact-sheet và regression cases.
8. Hoàn thiện API/CLI contract, chunk loading, cache, version resolution và storage/delivery dung lượng lớn; chưa deploy production khi chưa được phép.
9. Chỉ tích hợp COC-LIO sau khi data contract, registry, asset delivery và kiểm tra runtime ổn định.

## 10. Quy trình bắt buộc khi mở chat mới

- Trước khi sửa: đọc `PROJECT-REQUIREMENTS.md`, `docs/CHAT-CONTINUITY.md`, `docs/CURRENT-STATUS.md`, `docs/ARTWORK-AND-3D-SPEC.md`, README, `docs/SOURCE-POLICY.md`, `docs/ID-SCHEMA.md`, `docs/ASSET-ARCHIVE.md`, `docs/INTEGRATION.md` và các manifest hiện hành có liên quan.
- Dùng repository và lịch sử chat liên quan để tiếp tục từ trạng thái thật; không hỏi lại các quyết định đã được ghi ở đây.
- Nêu chính xác việc đang làm, file đã sửa, kiểm tra đã chạy, commit/workflow status và phần còn thiếu.
- Không nói đã ghi GitHub, đã build hoặc đã kiểm thử nếu thao tác tương ứng chưa thành công.
- Khi có thay đổi scope mới của chủ dự án, cập nhật tài liệu này và các tài liệu liên quan trước khi triển khai để tránh mâu thuẫn giữa các chat.


## 12. Hợp nhất yêu cầu từ các đặc tả và cuộc trò chuyện liên quan

Các tài liệu Library đã được rà soát:
- `LIO_MASTER_REQUIREMENTS.md` và `COC-LIO_REQUIREMENTS.md`.
- `COC-LIO-ARTWORK-SPEC.md` (đặc tả ngày 08/12/2026).
- Đặc tả trích xuất hình ảnh, mô hình 3D và hoạt ảnh Clash of Clans.
- Báo cáo audit dữ liệu Supercell ngày 06/12/2026.

Các yêu cầu chi tiết đã được chuyển vào `docs/CHAT-CONTINUITY.md` và `docs/ARTWORK-AND-3D-SPEC.md`. Điểm phải giữ:
- Tách APK ID archive (10.295 asset records trong snapshot hiện tại) khỏi artwork catalog cũ của COC-LIO (246 ID item/921 artwork records trong baseline APK COC-LIO-v1.0.1). Không cộng hoặc so sánh hai bộ số liệu.
- Với artwork COC-LIO, dùng canonical registry; tách asset binary validation và mapping validation; khóa Base/role/level; chỉ VERIFIED mới render.
- Ưu tiên 2D + 3D; model phải có dependency graph cho texture/material/rig/animation/effect.
- Giữ các regression case Baby Dragon Home/Builder, Druid/Bear, Level 22 Archer Tower, Level 19 Dark Elixir Storage và title level nhiều suffix.
- Các ảnh thiếu phải để NOT_AVAILABLE/placeholder; không dùng ảnh gần giống.
- COC-LIO, Bot COC-LIO và AUTU-LIO là các dự án riêng.

### Link hội thoại chia sẻ còn chờ đọc

Chủ dự án đã gửi link:
`https://chatgpt.com/share/6b19b00d-8e48-83ec-ae28-bd8f87a1a29c`

Tại thời điểm cập nhật, link không truy cập được bằng công cụ web. Không được nói đã đọc nội dung đó. Khi có export/nội dung, bổ sung các quyết định còn thiếu ở đây và cập nhật tài liệu liên quan.

### Quyền build/merge/deploy

- Không chạy BUILD APK ứng dụng trừ khi chủ dự án gửi đúng yêu cầu `BUILD APK`.
- Không tự merge PR vào `main`, không deploy production và không thay đổi hạ tầng live nếu chưa được cho phép rõ ràng.
- Có thể tiếp tục sửa scripts, tài liệu, dữ liệu kho và chạy test/workflow phù hợp; phải báo commit, log, kết quả kiểm tra và phần còn thiếu.


## 13. Nguyên tắc bắt buộc: chỉ bổ sung, bảo toàn toàn bộ nội dung hiện có

Chủ dự án xác nhận ngày 10/12/2026: **không có thành phần nào đang tồn tại trong kho được yêu cầu loại bỏ; những yêu cầu mới là phần cần bổ sung.**

Do đó:
1. Mặc định bảo toàn toàn bộ file, thư mục, dữ liệu, ID, asset 2D/3D, metadata, manifest, script, workflow, tài liệu, tính năng và hành vi hiện có.
2. Không xóa, ghi đè, thay thế, đổi tên, di chuyển làm mất đường dẫn cũ hoặc thu hẹp phạm vi nếu chưa có chỉ thị cho phép rõ ràng từ chủ dự án.
3. Dataset/APK fingerprint mới phải được bổ sung như phiên bản mới; không ghi đè lịch sử hoặc xóa catalog cũ.
4. Khi bổ sung/chỉnh sửa code, giữ tương thích ngược. Nếu buộc phải thay đổi cấu trúc, cần giữ adapter/migration và đường truy cập cũ cho tới khi chủ dự án chấp thuận loại bỏ.
5. Tài nguyên mới hoặc nguồn mới được thêm cùng provenance/checksum/trạng thái; không làm mất bản gốc hoặc mapping cũ. Mapping xung đột phải được lưu để review, không tự xóa.
6. Trước commit, kiểm tra diff để phát hiện deletion ngoài ý muốn. Mọi đợt làm việc phải công bố rõ số file thêm/sửa/xóa; số xóa mặc định là **0**.
7. Chỉ xóa/loại bỏ một thành phần khi có yêu cầu trực tiếp, cụ thể của chủ dự án về chính thành phần đó. Không suy ra quyền xóa từ yêu cầu tính năng mới, thay đổi kiến trúc hay từ tài liệu cũ.

Quy tắc này có mức ưu tiên cao trong việc diễn giải mọi yêu cầu tiếp theo và áp dụng cho kho dữ liệu lẫn các ứng dụng liên quan. Ưu tiên mở rộng theo hướng additive, có versioning và có thể rollback.


## 14. Bảo toàn dữ liệu cũ khi chuẩn hóa nguồn APK

Yêu cầu catalog chuẩn chỉ dùng dữ liệu có provenance từ APK **không phải** chỉ thị xóa những record/file nguồn khác đã có sẵn trong repository. Giữ toàn bộ dữ liệu cũ; nếu là ID cộng đồng, dữ liệu bên thứ ba hoặc chưa xác minh, lưu trong namespace lịch sử/candidate riêng, gắn nguồn và trạng thái rõ ràng. Không đưa chúng vào canonical APK-derived catalog, verified mapping hoặc runtime lookup mặc định. Khi có dữ liệu APK mới, thêm catalog/version APK riêng và cung cấp công cụ đối chiếu; không xóa record cũ để làm sạch catalog. Chỉ xóa khi chủ dự án yêu cầu cụ thể.
