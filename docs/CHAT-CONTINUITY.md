# Sổ nối tiếp hội thoại và trạng thái dự án COC ID Archive

**Ngày cập nhật:** 10/12/2026  
**Repository:** https://github.com/HUY-HOA/Clash-of-Clans-ID  
**Tài liệu chuẩn:** [PROJECT-REQUIREMENTS.md](../PROJECT-REQUIREMENTS.md)

## 1. Mục đích tài liệu

## Snapshot hiện hành và ưu tiên tài liệu

Tại lần đối chiếu ngày 10/12/2026, trạng thái catalog hiện hành là APK 19.32.4 / fingerprint 19.32.2: CSV 144/144, SCINDEX 21/21 decoded (45.069 rows), 14.170 asset references gồm 14.167 matched và 3 unresolved sau exact-export crosswalk; overall coverage vẫn partial. 131 reference được giải quyết bằng exact unique export-name + container/path + stored-binary evidence; 3 Town Hall base exports còn ambiguous. Chi tiết nằm tại [docs/CURRENT-STATUS.md](CURRENT-STATUS.md). Canonical artwork registry có 1.826 direct CSV GlobalID identities và 1.904 APK-derived binary asset candidates; mỗi item/asset giữ source provenance. Tất cả asset candidate vẫn NEEDS_REVIEW, Base/role UNKNOWN và mappings còn 0. Odin workflow 48509797912 đã decode metadata cho 422/422 GLB; 945 SCTX cũng đã qua integrity/mipmap audit. Báo cáo logic 3D links 48526887849 ghi nhận 1.472 sc3d refs từ 339 GlobalID với exact path/UUID joins; 215 binary refs stored/hash verified, 1.257 metadata-only. Đây chưa phải Android renderer test. Không coi 1.826 là toàn bộ 14.014 GlobalID của archive.

**Quy tắc đọc tài liệu:** `docs/CURRENT-STATUS.md` và manifest đang hoạt động là nguồn trạng thái kỹ thuật có thẩm quyền. Những đoạn trong sổ này và trong lịch sử yêu cầu nhắc 20/21 SCINDEX, decoder assetdata failed/ENOENT, hoặc nói chưa có CLI truy vấn TID/InfoTID phải được xem là snapshot lịch sử đã superseded. Không dùng các số lịch sử đó để mô tả trạng thái hiện tại; vẫn giữ chúng để truy vết quyết định và quá trình sửa lỗi.

Tài liệu này gom những yêu cầu có thể khôi phục từ các trao đổi liên quan, các đặc tả đã lưu trong Library và trạng thái thực tế của repository. Dùng làm điểm bắt đầu cho mọi chat mới để không lặp lại câu hỏi hoặc làm sai scope.

Nguồn hội thoại chia sẻ do chủ dự án gửi:  
https://chatgpt.com/share/6b19b00d-8e48-83ec-ae28-bd8f87a1a29c

**Trạng thái truy cập:** đường dẫn chia sẻ không đọc được bằng công cụ truy cập hiện tại (trả lỗi không thể truy cập). Nội dung của đường dẫn này **chưa được đọc và chưa được nhập vào tài liệu**. Những phần bên dưới được tổng hợp từ các trao đổi liên quan đang có trong ngữ cảnh và các tài liệu Library đã đọc; không được tuyên bố đã đọc link chia sẻ đó. Khi có bản export hoặc nội dung của cuộc trò chuyện, bổ sung vào lịch sử quyết định và cập nhật tài liệu này.

## 2. Mục tiêu cuối cùng của kho

Tạo một repository độc lập, dạng thư viện dữ liệu cộng đồng, lưu và tra cứu dữ liệu Clash of Clans có thể kiểm chứng; ban đầu có thể public, về sau chuyển private để dùng cá nhân mà không phải thiết kế lại.

Kho phải chứa:
- ID và bảng logic trích xuất từ APK do chủ dự án cung cấp.
- Tài nguyên 2D và 3D trong APK, cùng metadata, dependency, checksum, trạng thái giải mã và ánh xạ.
- Các tài nguyên cần thiết để nhận diện, xem hoặc render đối tượng: ảnh/icon theo vai trò, ảnh theo cấp, SC/SCTX, GLB, texture, material, rig/skeleton, animation, particle/effects và các cấu hình liên quan.
- Các chỉ mục tra cứu, lookup hai chiều, manifest, version pointer, validator, coverage report, CLI/API contract và tài liệu tích hợp Android.
- Tài nguyên media/support hữu ích nhưng được phân namespace rõ; không trộn audio/video vào ảnh hoặc mô hình.

Kho ID là dự án dữ liệu độc lập. COC-LIO và Bot COC-LIO là hai chương trình riêng, có thể dùng chung catalog qua hợp đồng dữ liệu nhưng không gộp mã nguồn, secrets, token, tài khoản hoặc quy trình vận hành. AUTU-LIO cũng là ứng dụng tự động hóa riêng; yêu cầu tính năng kiểu Macrorify thuộc AUTU-LIO, không được nhập nhầm vào kho ID hoặc Bot COC-LIO.

## 3. Những quyết định cuối cùng đã chốt

### 3.1. Nguồn ID và nguồn asset là hai khái niệm khác nhau

**ID/game data:** catalog chính chỉ lấy ID từ APK Clash of Clans do chủ dự án cung cấp và dữ liệu giải mã trực tiếp từ APK. Không nhập, trộn hoặc thay thế bằng ID từ Wiki, Fandom, GitHub cộng đồng, null server/private server hoặc dump bên thứ ba.

**Asset binary:** ưu tiên file gốc trích từ APK và các tài nguyên được nguồn Supercell chính thức tham chiếu/xác minh. Các repository hoặc website bên thứ ba không được dùng làm bằng chứng để đánh dấu ảnh/mapping là VERIFIED. Nếu chỉ dùng làm manh mối tìm kiếm thì phải ghi là candidate, không phải nguồn xác minh và không được ghi đè dữ liệu APK.

Đặc tả artwork đã lưu yêu cầu nguồn ảnh chính thức có thể truy xuất được: Supercell FanKit, Clash of Clans API đối với badge/label do API cung cấp, hoặc trang hỗ trợ/phát hành chính thức. Không tự ghép URL CDN từ title/ID. Giữ source page, URL, asset ID, title nguyên gốc, MIME, kích thước thực, SHA-256 và bằng chứng mapping.

### 3.2. 2D và 3D đều nằm trong phạm vi cuối cùng

Từng có giai đoạn tạm gác SC3D vì file quá lớn và chỉ làm 2D để giảm dung lượng. Đó là quyết định theo giai đoạn, **không phải quyết định cuối cùng**. Yêu cầu mới hơn là đưa mô hình 3D và tất cả dependency cần thiết vào kho để có thể xem/tích hợp trong COC-LIO.

Không được xóa vĩnh viễn hoặc tắt lập chỉ mục 3D. File lớn phải được xử lý bằng phương án phù hợp như Git LFS/object storage/Cloudflare R2 nếu được cấu hình; giữ metadata, nguồn, size, checksum và trạng thái đồng bộ. Không giả vờ mô hình có thể render nếu còn thiếu texture/material/animation/decoder.

### 3.3. Không lấp chỗ trống bằng ảnh sai

Đặc tả artwork yêu cầu độ chính xác cao hơn số lượng:
- Không nhầm Home Village với Builder Base.
- Không dùng ảnh Level 1/ảnh đầu tiên/level gần nhất thay cho cấp được yêu cầu.
- Không dùng portrait chung làm ảnh theo cấp.
- Không dùng skin, transformed form, animation, marketing art hoặc ảnh gần giống làm ảnh đại diện chuẩn.
- Normal level và Supercharge phải tách riêng.
- Khi chưa có ảnh đúng, hiển thị trạng thái thiếu ảnh/placeholder, không tự lấy ảnh khác để lấp.
- Matcher chỉ tạo candidate. Chỉ mapping đã có bằng chứng và được xác minh mới được render.

### 3.4. Thứ tự xây dựng và vận hành

1. Hoàn thiện kho ID và asset archive.
2. Kiểm tra ID namespace, mapping, 2D, 3D, dependencies và renderer.
3. Hoàn thiện CLI/API contract, chunk loading, cache và báo cáo coverage.
4. Sau đó tích hợp kho vào COC-LIO.
5. Không BUILD APK ứng dụng nếu chủ dự án chưa gửi yêu cầu rõ ràng đúng lệnh `BUILD APK`.
6. Không merge PR vào main nếu chưa có yêu cầu cho phép rõ ràng.
7. Tự chủ làm phần kỹ thuật có thể truy cập qua GitHub/Actions; không yêu cầu người dùng tự xử lý file nếu có thể tự động hóa. Chỉ báo hoàn thành khi có log, artifact, validator hoặc bằng chứng thực.

## 4. Phạm vi ID cần có

Không chỉ GlobalID. Phải giữ riêng và có thể tra cứu:
- GlobalID: entity ID trong logic game.
- TID/Text ID và InfoTID: khóa localization.
- ShortID: khóa số trong assets.scdb.
- UUID: UUID asset registry.
- Internal Name/Name và các tên trường định danh khác.
- ExportName: tên export bên trong container SC.
- Path, assetFilename, resource key, assetType, parent, format và bundle metadata.
- Các ID/khóa khác xuất hiện trong CSV, SCINDEX, assets.scdb hoặc JSON phải được lập chỉ mục theo field name và provenance, không gộp vào một namespace.

Tất cả raw table, row, header, type, source file, source row/index và giá trị nguyên gốc phải được giữ. Bảng không có GlobalID vẫn có thể có ID hoặc identifier riêng; không được bỏ qua chỉ vì thiếu cột GlobalID.

## 5. Phạm vi artwork và tài nguyên cần thu thập

### 5.1. Đối tượng

Nhà chính; công trình; phòng thủ; bẫy; tài nguyên; tường; Builder Base; Clan Capital; quân; phép; máy công thành; anh hùng; thú cưng; Hero Equipment; Guardians; Squads; obstacle; decoration; scenery; projectile; effects; các nhóm khác trong catalog APK.

### 5.2. Phân loại artwork

Mỗi item cần có entry ngay cả khi không có ảnh. Các role phải tách:
- `ENTITY_ICON`: portrait/icon chung không gắn cấp.
- `LEVEL_ARTWORK`: ảnh đúng cấp thường.
- `SUPERCHARGE_ARTWORK`: trạng thái Supercharge.
- `TRANSFORMED_FORM`: dạng biến hình/chiến đấu đặc biệt.
- `SKIN`, `ANIMATION`, `MARKETING`, `RESOURCE_ICON`, `CLAN_BADGE`, `LEAGUE_BADGE`, `CLAN_LABEL`, `UNKNOWN`.

Không dùng một role thay cho role khác. Phải tách hai lớp kiểm chứng: (1) binary asset hợp lệ, nguồn, MIME, kích thước và hash; (2) mapping có đúng item, Base, category, role và level hay không.

### 5.3. 3D, animation và hiệu ứng

Đối với mô hình, thu thập cả model và dependency được nguồn tham chiếu: texture SCTX/PNG, material, rig/skeleton, animation, scene, particle/effects. Không giả định một GLB đơn lẻ là đủ.

Đặc tả tài nguyên cũ yêu cầu ưu tiên trích hình công trình theo từng cấp và cấp tối đa; điều tra hiệu ứng lửa/ánh sáng/khói/tia lửa ở cấp tối đa. Phải tìm particle system, animation, effect texture, material phát sáng và scene/logic liên kết. Chỉ kết luận hiệu ứng thuộc công trình và điều kiện xuất hiện khi có bằng chứng; không tự thêm lửa nếu game asset không thể hiện.

### 5.4. Đầu ra và hiển thị

- Giữ file gốc không biến đổi.
- PNG/WebP cho ảnh tĩnh; Animated WebP cho hoạt ảnh nhẹ; GLB cho mô hình 3D; JSON cho mapping và trạng thái.
- Render/contact sheet phải giữ góc camera, tỷ lệ mô hình, khung kích thước, căn giữa, ánh sáng/bóng và màu sắc nhất quán. Ưu tiên nền trong suốt nếu phù hợp; không kéo giãn hoặc cắt chi tiết.
- Có thể tạo ảnh render dẫn xuất để dùng trong danh sách, nhưng phải giữ mô hình/file nguồn và truy xuất được hash/fingerprint.
- Trong Android, tải theo nhu cầu, không tải toàn bộ mô hình lớn khi mở app; có cache theo phiên bản và SHA-256, có placeholder khi offline/cache miss.

## 6. Baseline artwork cũ — không nhầm với asset archive hiện tại

Đặc tả artwork lưu trong Library ngày 08/12/2026 ghi baseline theo APK COC-LIO-v1.0.1:
- 246 ID item trong catalog.
- 231 ID có ít nhất một bản ghi artwork.
- 921 bản ghi ảnh đối tượng/cấp.
- 50 ID đủ ảnh cho mọi cấp thường.
- 33 ID có ảnh theo cấp nhưng còn thiếu một số cấp.
- 148 ID chỉ có portrait.
- 15 ID chưa có ảnh ánh xạ.
- 9 icon tài nguyên riêng.

Đây là baseline của artwork registry cũ trong COC-LIO, **không phải** số asset records trong repository Clash-of-Clans-ID. Không gộp với con số 10.295 asset records trong catalog APK. Khi cập nhật phải tính lại từ catalog/fingerprint đang hoạt động, không hardcode baseline.

Các lỗi artwork cũ đã được ghi nhận cần giữ làm regression test:
- Baby Dragon Home `dataId=4000023` không được dùng asset `Icon_BB_Baby_Dragon`; Builder Baby Dragon `4000041` là Base khác.
- Resolver không được fallback Level 1 hoặc ảnh đầu tiên khi thiếu level yêu cầu.
- Druid `4000123` và Druid Bear là dạng/role cần phân biệt.
- Archer Tower asset Level 22 và Dark Elixir Storage Level 19 không được tự chấp nhận nếu catalog thường có max thấp hơn.
- Builder's Hut title kiểu `Level_2_3_4`, `level_12_3` không được parse thành nhiều cấp nếu chưa có rule và test fixture.

## 7. Kiến trúc registry và trạng thái

Duy trì một canonical registry; runtime manifest phải được sinh từ registry, không có hai bảng mapping thủ công độc lập.

Item cần có tối thiểu: `dataId`, name, Base (`HOME`/`BUILDER`/`GLOBAL`/`UNKNOWN`), category, catalog fingerprint, entity icon, level artwork, Supercharge artwork, special forms, coverage status, review status và notes.

Asset record cần có: assetId, source provider/page/URL, title gốc, declared/verified Base, role, MIME, width/height, content length, SHA-256, verification status/method, reviewedAt và notes.

Mapping cần có: dataId, Base, category, assetId, role, level, progressionType, form, mappingStatus, evidence, notes, reviewedAt, reviewer và aliasGroup nếu có.

Trạng thái:
- `VERIFIED`: binary và mapping đã xác minh, dùng đúng ngữ cảnh.
- `NEEDS_REVIEW`: có candidate nhưng thiếu bằng chứng; không render.
- `UNRESOLVED`: chưa xác định được mapping; không render.
- `NOT_AVAILABLE`: đã rà nguồn trong phạm vi nhưng không có asset phù hợp; render placeholder.
- `REJECTED`: sai item/Base/role/level; không render.

Không nâng candidate fuzzy thành VERIFIED. Asset được tải thành công không đồng nghĩa mapping đúng. Không gộp trạng thái asset verification với mapping verification.

## 8. Các dự án và điều kiện liên quan

- Kho ID: repository dữ liệu độc lập.
- COC-LIO: app Android đọc catalog, lookup ID và hiển thị artwork/3D theo hợp đồng dữ liệu.
- BOT-COC-LIO: bot riêng; không gộp source/secret/quy trình với app COC-LIO.
- AUTU-LIO: app Android tự động hóa riêng. Các chức năng tương tự Macrorify (overlay, chạy nền, điều khiển start/pause/resume/stop, chỉnh tham số, quản lý quyền) phải được thiết kế độc lập và tuân thủ Android; không đưa tính năng này vào kho ID.
- Build APK ứng dụng chỉ khi người dùng yêu cầu. Ưu tiên kiểm tra và làm phần dữ liệu/scripts/workflows trước.

## 9. Snapshot lịch sử — đã superseded bởi docs/CURRENT-STATUS.md

> Phần này giữ lại để truy vết lịch sử. Các số 20/21 SCINDEX và ghi chú cũ về CLI TID/localization còn thiếu không còn là trạng thái hiện hành. Luôn dùng docs/CURRENT-STATUS.md cùng manifest đang hoạt động.

Nguồn đang hoạt động:
- APK build 19.32.4.
- Game-data fingerprint 19.32.2.
- SHA-256 APK: `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`.
- Branch main HEAD khi cập nhật sổ này: xem commit mới nhất của repository.

Catalog:
- CSV: 144/144 decoded.
- SCINDEX: 20/21 decoded.
- `data/assetdata.scindex` đang failed vì parser hiện tìm `csv/assetdata.json` nhưng file JSON đầu vào này không có; đây là lỗi input/dependency parser theo manifest, không được mô tả nhầm là đã giải quyết hoặc chỉ là row-count warning.
- Có warning riêng trong log của một SCINDEX về số hàng physical/header và trailing bytes; cần đánh giá dù outcome parser đã ghi decoded. Không được bỏ qua chỉ vì manifest báo decoded.
- ID index: 365.422 identifier-like entries.
- GlobalID index: 14.014 GlobalID duy nhất, 17.080 source references; CSV có 3.690 GlobalID references, SCINDEX có 13.390 entries.
- assets.scdb: 6.515 rows, 357 ShortID duy nhất, 6.515 UUID. Manifest ghi 4.962 hàng thuộc nhóm 3D; đây là metadata classification, không phải 4.962 mô hình đã render.
- Asset map: 10.295 records, 4.992 records được lưu thành file; 14.170 asset references, 14.167 matched, 3 unresolved (131 resolved by exact unique movie-clip export evidence).
- Direct APK files: 317 direct 2D/UI; 631 direct 3D (422 GLB, 138 SCTX, 71 PNG companion).
- Visual base attachments: 1.122 payload (341 SC, 781 SCTX).
- Validator snapshot: 4.999/4.999 physical payload file được xác minh size/hash ở lần workflow đã công bố.
- Overall coverage status hiện vẫn `partial`, không phải 100%.

Chức năng tra cứu hiện có:
- `scripts/query-assets.py` hỗ trợ `--global-id`, `--short-id`, `--uuid`, `--path`.
- Chưa có CLI lookup trực tiếp theo TID, internal name, field tùy ý hoặc localization. Dù id-index có các entry TID/name/field, app chưa được cung cấp truy vấn chuyên biệt cho chúng.
- Chưa có bằng chứng kho đã triển khai REST API hoặc Cloudflare R2 delivery.
- Chưa có renderer Android đã kiểm chứng cho proprietary SC/SCTX/SI. GLB có thể dùng renderer glTF tương thích nhưng vẫn phải xác minh dependency.
- Workflow APK gần nhất đã có run success; kiểm tra lại Actions và data/latest.json mỗi lần tiếp tục.

## 10. Các việc tiếp theo — làm theo thứ tự

1. Đọc tài liệu chuẩn và kiểm tra GitHub HEAD, Actions, data/latest.json, manifests, coverage.
2. Mở rộng query/index cho TID, InfoTID, internal Name, localization và field tùy ý; không gộp namespace.
3. Điều tra `data/assetdata.scindex` và cảnh báo parser SCINDEX; giữ nguyên binary nguồn và báo cáo lỗi.
4. Bổ sung công cụ audit/validator trùng ID, missing fields, ID namespace, duplicates và provenance.
5. Rà soát asset-map theo logic row continuation, export/container, ShortID/UUID/path; 131 unresolved đã được xử lý bằng exact source evidence, còn 3 ambiguous phải giữ unresolved cho tới khi có nguồn phân định container.
6. Hoàn thiện mapping 2D: PNG/SI/SC/SCTX, attachment, SC export, entity icon và level artwork.
7. Hoàn thiện 3D: GLB/SC3D, textures, materials, skeleton/rig, animation, particle/effects, dependency graph, storage cho file lớn và preview/render tests.
8. Hoàn thiện canonical artwork registry và resolver strict Base/role/level; đưa 246-ID baseline cũ thành regression input nếu catalog hiện tại còn tương thích, nếu không thì tính baseline mới.
9. Bổ sung cache/chunk delivery và hợp đồng tích hợp Android.
10. Viết coverage report và danh sách chưa thể khôi phục; chỉ tích hợp ứng dụng sau khi data contract ổn định.

## 11. Quy trình bắt buộc ở chat mới

Trước khi sửa:
1. Đọc `PROJECT-REQUIREMENTS.md`, tài liệu này, `docs/ARTWORK-AND-3D-SPEC.md`, `docs/CURRENT-STATUS.md`, README, SOURCE-POLICY, ID-SCHEMA, ASSET-ARCHIVE và INTEGRATION.
2. Kiểm tra repository/branch/commit và các workflow gần nhất; không tin snapshot cũ nếu manifest đã đổi.
3. Không hỏi lại các quyết định đã ghi. Nếu link hội thoại chưa truy cập được hoặc yêu cầu mới chưa có trong tài liệu, nói rõ giới hạn.
4. Trước và sau mỗi đợt thay đổi phải cập nhật CURRENT-STATUS, test/log và commit.
5. Không BUILD APK, không merge PR và không deploy production nếu người dùng chưa yêu cầu/cho phép.


## 12. Nguyên tắc bảo toàn kho — thay đổi mới là bổ sung

**Chỉ thị hiện hành của chủ dự án (10/12/2026): toàn bộ nội dung đang có trong kho được giữ lại; các yêu cầu mới là phần bổ sung, không phải yêu cầu loại bỏ những gì đã tồn tại.**

Áp dụng cho toàn bộ repository và các thành phần liên quan:
- Không xóa file, thư mục, bảng dữ liệu, ID, asset, metadata, manifest, script, workflow, tài liệu hoặc chức năng hiện có chỉ vì một yêu cầu mới được thêm vào.
- Không thay thế catalog/dataset hiện tại bằng một bộ dữ liệu mới; phiên bản mới phải được thêm theo fingerprint/version và giữ lịch sử cũ.
- Không thu hẹp phạm vi hoặc diễn giải yêu cầu mới thành việc bỏ các tính năng/tài nguyên hiện tại. Mặc định là mở rộng tương thích ngược.
- Khi cần chỉnh sửa hoặc tá cấu trúc để bổ sung chức năng, phải bảo toàn dữ liệu, API/CLI contract và hành vi đang có; thêm migration/compatibility layer nếu cần.
- Không xóa hoặc ghi đè asset/ID hiện có chỉ vì có nguồn mới, bản mới, mapping mới hoặc phương pháp lưu trữ mới. Giữ bản gốc, provenance, checksum và lịch sử; bổ sung phiên bản/quan hệ thay thế một cách truy vết được.
- Chỉ được xóa, thay thế không tương thích, đổi tên hoặc loại bỏ một thành phần khi chủ dự án chỉ định rõ chính xác thành phần đó và cho phép hành động đó. Nếu không có chỉ thị rõ, phải chọn phương án bổ sung song song.
- Trước khi thay đổi, kiểm tra diff để bảo đảm không có thao tác xóa ngoài ý muốn; sau thay đổi phải báo rõ số lượng file/thành phần thêm, sửa, xóa. Mặc định số lượng xóa phải là **0**.

Nguyên tắc này áp dụng xuyên suốt cho kho ID, COC-LIO, BOT-COC-LIO, AUTU-LIO và các tài liệu tiếp nối chat. Các quyết định cũ chỉ được xem là bổ sung/bối cảnh; không suy diễn rằng một yêu cầu mới tự động hủy bỏ nội dung hiện tại.


### Làm rõ về dữ liệu cũ và phân loại nguồn

Quy tắc bảo toàn không làm mất hiệu lực yêu cầu phân biệt nguồn dữ liệu. Mọi record/file đã tồn tại trong kho phải được giữ; nếu record đến từ cộng đồng hoặc nguồn chưa xác minh thì giữ nguyên trong vùng dữ liệu lịch sử/candidate với provenance và trạng thái phù hợp. Chỉ không đưa record đó vào **canonical APK-derived catalog** hoặc runtime mapping đã xác minh. Khi bổ sung dữ liệu trích APK, tạo namespace/catalog/version riêng và liên kết đối chiếu; không xóa record cũ để đạt tính thuần APK.


## 13. Tiến độ bổ sung CLI tra cứu ID

Ngày 10/12/2026 đã thêm `scripts/query-ids.py` dựa trên cấu trúc `id-index/manifest.json` thật của catalog 19.32.2. CLI đọc từng entry theo dạng `[value, field, row_index, internal_name, text_id]`, sau đó có thể truy ngược dòng đầy đủ từ `tables/<table>.json`. Các selector riêng cho GlobalID, TID, InfoTID, Name, generic field và localization đã có trong script. `scripts/query-assets.py` giữ nguyên chức năng cũ.

Test fixture và workflow CI riêng đã được thêm. Kiểm tra run trước khi báo tính năng này đã được xác minh. Những bước tiếp tục: kiểm tra CI; mở rộng chỉ mục field/lookup nếu thống kê chỉ ra field chưa được index; audit parser SCINDEX bị thiếu input; sau đó xử lý mapping asset unresolved và dependency 2D/3D. Không build APK, không merge PR, không xóa dữ liệu.


## 14. Hoàn tất giải mã assetdata multi-table và tra cứu SC export

Cập nhật ngày 10/12/2026:
- Lỗi cũ không phải do thiếu một bảng CSV chuẩn đơn thuần. Binary `data/assetdata.scindex` dùng layout multi-table, trong đó sau path map là 4 bảng liên tiếp; parser đơn-bảng cũ đọc được bảng đầu rồi dừng và báo trailing bytes. Output ENOENT trong merge là hậu quả thiếu JSON do decoder cũ không tạo output.
- Decoder mới `scripts/decode-multitable-scindex.py` parse toàn bộ bytes, kiểm tra EOF, row count và path flag; giữ binary gốc; phát manifest và chunk metadata. 31.679 keys/rows, 4.223 paths, 4 tables: swf-texture 781, swf 803, movie-clip 26.675, sound 3.420.
- Các key 16-byte vẫn là `opaque_128_bit_key`, không tự gắn nhãn GlobalID/UUID. Movie-clip parse các trường được xác nhận: SWF value index, SWF path và ExportName; payload offsets/hashes luôn có để kiểm tra ngược.
- `scripts/query-scindex-assets.py` tra table, opaque key hex, path, export name và substring.
- Main catalog snapshot sau publish: SCINDEX 21/21 decoded, 0 failed; 45.069 rows tổng hợp trong SCINDEX manifests; binary index failures sau fallback 0. Tổng coverage vẫn partial do 134 asset refs unresolved và các gap khác.
- CI parser đã chạy thành công ở workflow 48394532309; lần xuất bản catalog chứa multi-table output từ workflow build 48394498352. Workflow smoke test query mới đang được chạy sau thay đổi CLI.
- Tất cả thay đổi chỉ thêm script, test, docs, workflow và dữ liệu dẫn xuất mới. Không xóa file. Không BUILD APK ứng dụng, không merge PR, không deploy production.


## 15. Crosswalk chính xác từ assetdata sang SWF/asset binary

Đã thêm `scripts/build-assetdata-link-map.py` và `scripts/query-assetdata-links.py`; output `data/generated/19.32.2/assetdata-links/`. CI synthetic và real-catalog crosswalk checks đạt ở workflow 48396974134; query CLI smoke tests đạt ở workflow 48397157560. Các thống kê được kiểm chứng:
- 803/803 SWF rows nối chính xác theo `assetdata path == assets.scdb.meta.assetFilename` và UUID asset-map. Chỉ 341 file binary đang được lưu; 462 record có `present_in_apk=false`.
- 26.675/26.675 movie-clip rows nối qua `swf_value_index → value path → SWF row → SCDB UUID/asset-map`. 17.872 export dựa vào SWF binary có lưu; 8.803 export dựa vào bundle chưa có trong APK.
- 1.681/3.420 sound rows nối chính xác qua `apk-path:<path>`, và cả 1.681 file đã lưu. 1.739 path không có trong asset-map.
- 781 SWF-texture vẫn là opaque 128-bit key/payload references; chưa có quan hệ UUID/path chính xác, không được đoán.
- Ví dụ: `april25_event_building → sc/april25.sc → 4b18244b-d09a-61d0-30ce-2e6cf4f180b2 → attachment-assets/files/sc/april25.sc`.

Đây chỉ là liên kết export/container tới file bundle, chưa phải GlobalID-to-artwork mapping hoặc chứng minh renderer hiển thị được. Việc tiếp theo: đối chiếu 462 SWF không có binary, 781 texture key opaque và 1.739 sound path thiếu map; sử dụng nguồn APK/nguồn chính thức được phép, không fuzzy. Sau đó nối ExportName tới logic tables/GlobalID có bằng chứng chính xác.


## 16. Logic asset crosswalk and continuation-row handling

The latest published catalog includes `logic-asset-links/`, generated by `scripts/build-logic-asset-links.py` across all 93 populated logic tables. Snapshot:
- 22,068 source rows scanned; 5,284 rows with asset references.
- 7,668 direct file path refs; 7,469 exact path→SCDB UUID→asset-map matches, 199 unresolved.
- 4,903 exact SWF path + ExportName links to movie-clip; 4,872 point to stored SWF binaries, 31 to metadata-only records.
- 143 export candidates do not exist as exact movie-clip tuples.
- 788 extra continuation-level references were recovered when a level row has blank SWF but a current entity anchor row has the path. Each recovered path was accepted only after exact movie-clip tuple matching. Status is `continuation_row_path_candidate`; it does not gain a direct GlobalID.

New lookup CLI: `scripts/query-logic-assets.py`. Use `--global-id 1000001` for direct-ID rows; use `--global-id 1000001 --include-continuation-candidates` only when intentionally including rows linked through the contiguous group anchor. Other exact lookups: `--export-name`, `--path`, `--uuid`, `--storage-path`, `--tid`, `--info-tid`, `--field`, `--status`.

CI `48399239151` passed parser, lookup, link-builder and real-catalog smoke checks. Build `48398997163` published output. These counts are a 19.32.2 snapshot, not universal game coverage. Next: validate exact exports and paths across all logic categories, inspect 143 unresolved export refs and 199 direct path refs, then investigate missing SWF/texture binaries and implement/validate SC/SCTX export preview. No asset is removed or replaced.


## 17. GLB Odin container audit — 10/12/2026

- Đã thêm scripts/audit-gltf-dependencies.py, tests/test-audit-gltf-dependencies.py, workflow audit-gltf-dependencies.yml và docs/3D-DEPENDENCY-AUDIT.md.
- Workflow 48505350538 thành công: 8/8 regression tests đạt; 422/422 GLB đúng kích thước và SHA-256; cả 422 container GLB v2 có ranh giới chunk hợp lệ.
- Cả 422 model có chunk đầu FLA2 và chunk sau BIN; không có JSON glTF chuẩn. Tất cả được ghi PRESERVED_UNPARSED, không phải FAILED và cũng không phải render-ready.
- Báo cáo đã commit tại data/generated/19.32.2/3d-assets/gltf-dependency-audit.json. Mỗi chunk giữ offset, length và SHA-256. Không sửa binary model gốc.
- Còn phải giải mã Odin FLA2 FlatBuffer, xác định mesh/texture/material/rig/animation, giải mã SCTX companion, xây dependency graph và kiểm thử renderer tương thích. Không nhúng công cụ GPL vào kho nếu chưa có review license/kiến trúc riêng.


## 18. Item-level Base evidence review — 10/12/2026

- Added the exact raw-source review builder, regression tests and CI workflow.
- Workflow 48506241597 passed. 1,826/1,826 item identities were matched back to their exact raw GlobalID, Name, table and row index.
- Review report counts: 104 numeric VillageType items requiring enum definition; 91 items with name/table hints only; 1,631 without Base evidence in their item source row; zero literal Base candidates in this inventory snapshot.
- No numeric enum or name hint was auto-decoded to HOME/BUILDER/GLOBAL. Canonical registry remains unchanged and item Base remains UNKNOWN pending APK enum/schema evidence.
- Report path: data/generated/19.32.2/artwork-registry/base-evidence-review.json. See docs/ARTWORK-BASE-EVIDENCE-REVIEW.md.

## 19. Odin FLA2 metadata decode — 10/12/2026

- Workflow 48509797912 passed on all 422 APK-derived GLB files using a pinned transient CI checkout of Daniil-SV/gltf-Supercell-IO at b72900106865d0dd3b9f55f1cdd3d7cd9e0106c4. No GPL source is vendored in this repo.
- Report: data/generated/19.32.2/3d-assets/odin-model-decode-report.json. 422/422 metadata decoded; 0 integrity/decode/buffer/Odin validation failures.
- 1,129 meshes/primitives, 69,220 nodes, 115 skins; 136 meshDataInfos, 272 vertex descriptors, 789 vertex attributes; all 1,129 primitive references resolve to valid meshDataInfo indexes.
- 139 Odin materials (136 character, 3 uber). 290 models contain custom Odin animation metadata: 20,222 keyframes and 25,958 packed track nodes.
- Metadata decode does not mean the model has been rendered in Android. Model-to-GlobalID/Base/level and SCTX companion mapping remain unresolved.

## 20. SCTX attachment payload audit — 10/12/2026

- Workflow 48509926522 passed. 781/781 attachment SCTX files verified against manifest size/SHA-256, container structure and expected decompressed payload length/hash.
- 596 payloads are ZSTD, 185 raw/unknown; pixel formats: 768 ASTC_RGBA8_6x6, 12 ASTC_RGBA8_4x4, 1 ASTC_RGBA8_8x8; 677 unique dimensions.
- Report: data/generated/19.32.2/attachment-assets/sctx-audit-report.json. No PNG conversion, visual review or runtime-render claim.
- A later workflow expands this audit to direct 2D and 3D manifest namespaces separately.

## 21. Cập nhật audit Odin GLB và SCTX — 10/12/2026

Snapshot mới nhất đã được đối chiếu với report JSON đã commit và GitHub Actions:
- Structural audit GLB 422/422 size/SHA-256 và chunk boundaries: run 48505350538.
- Odin FLA2 metadata decode 422/422; 1.129 mesh/primitive, 69.220 nodes, 115 skins, 136 meshDataInfo, 272 vertex descriptors, 789 vertex attributes, 139 Odin materials và metadata animation ở 290 models: run 48509797912.
- SCTX FlatBuffers audit: 781 attachment + 26 direct 2D + 138 direct 3D = **945/945** file passed integrity, structure, decompressed payload length/hash and mipmap FNV-1a hash validation. Run 48524610681; reports đã commit trong từng namespace.

Các phần này xác minh cấu trúc và bytes nguồn. Chúng không tạo mapping artwork đã VERIFIED, không chứng minh texture đúng với từng model, không phải visual approval hoặc Android renderer test.

**Các mục vẫn còn chặn nghiệm thu kho hoàn chỉnh:**
1. 1.826 canonical artwork items vẫn Base=UNKNOWN; cần enum/schema definition chính xác trước khi phân loại HOME/BUILDER/GLOBAL.
2. Canonical artwork registry có 1.904 binary candidates nhưng 0 item-to-asset mappings; toàn bộ candidate vẫn NEEDS_REVIEW và Base/role UNKNOWN. Chưa có mapping artwork được review/VERIFIED.
3. 134 asset refs unresolved; 462 SWF binaries, 8.803 movie-clip bundle, 1.739 sound path và 781 opaque SWF-texture keys còn gap ở snapshot APK.
4. 2D/3D binary integrity đã được audit nhiều nhóm, nhưng chưa có PNG/contact-sheet visual review đầy đủ, texture-to-model dependency mapping đầy đủ hoặc render test trên Android.
5. REST API/Cloudflare R2 delivery và tích hợp COC-LIO chưa triển khai.

Các ghi chú cũ ở Section 9/17/20 là lịch sử của lần snapshot trước, không phải trạng thái hiện hành sau các workflow trên. Không dùng chúng để kết luận decoder hoặc direct SCTX audits chưa chạy.


### 22. Inventory binary artwork candidates — 10/12/2026

Workflow 48526141775 passed và commit \`a88247878caf4a1bceb33aa60f7e9e8774821154\` đã cập nhật canonical registry:
- Giữ nguyên 1.826 item identities.
- Thêm 1.904 binary candidates: 151 direct 2D/UI, 631 direct 3D, 1.122 visual attachments.
- Extension count: 83 PNG, 945 SCTX, 342 SC, 112 SI, 422 GLB.
- Mỗi candidate được kiểm tra file thật, size và SHA-256 so với manifest trước khi thêm.
- Tất cả asset candidate giữ NEEDS_REVIEW, Base/role UNKNOWN; mappings vẫn 0. Đây là asset inventory chứ không phải mapping artwork đã xác minh.


### 23. Exact logic-to-3D link report — 10/12/2026

Workflow 48526887849 đã xuất bản \`data/generated/19.32.2/3d-assets/logic-3d-asset-links.json\`. Report quét 5.284 hàng logic có asset references và ghi 1.472 tham chiếu \`sc3d/\` từ 339 direct GlobalID trong \`logic/skins\`. Có 215 links tới binary đã lưu và kiểm tra size/SHA-256, 1.257 links exact tới asset metadata nhưng binary không có trong APK snapshot. Các field được giữ riêng: Geometry, Texture, NormalMap, MaterialMap và EmissionMap. Không chuyển các link này thành artwork mapping VERIFIED; Base/role review và shared model exceptions vẫn cần làm.


## 19. Base enum result and current registry state — 10/12/2026

The current APK-derived item inventory has verified numeric VillageType evidence from \`sig-csv-decoded/csv/deeplinks.csv\`: \`OpenShop\` and \`OpenLayoutEditor\` independently state \`0==Home\` and \`1==BuilderBase\`. The inventory builder verifies the decoded file SHA-256 against the APK decode report before interpreting those values.

Current registry snapshot:
- 1,826 direct CSV logic item identities.
- Base: 103 BUILDER, 1 HOME, 0 GLOBAL, 1,722 UNKNOWN.
- 1,904 APK-derived visual binary candidates, all \`NEEDS_REVIEW\`.
- 0 item-to-artwork mappings.
- 422 Odin GLB metadata decoded; 945 SCTX structurally/payload audited; 1,472 exact 3D references from 339 GlobalIDs, with 215 stored binary links and 1,257 metadata-only links.
- 134 main asset references remain unresolved; overall coverage is partial.

The old Section 18 Base-evidence report counts predate the deeplink enum proof and are historical. The latest authoritative state is the refreshed candidate inventory and canonical registry. CI: [candidate registry run 48532688266](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48532688266), [validator tests 48532688571](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48532688571).

No asset or mapping was deleted or cleared. The seeder now preserves all existing binary candidates and mappings when refreshing item identities. Do not begin COC-LIO integration yet: artwork mapping and runtime renderer verification remain incomplete.


## 24. Exact asset reference resolution — latest state 10/12/2026

Kho đã có rule và công cụ để giải quyết export references chỉ khi bằng chứng APK đủ duy nhất. Workflow [48599268387](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48599268387) tự chạy resolver trên nhánh PR, cập nhật đồng bộ ba mirror của asset-map và commit dữ liệu vào branch. 131/134 unresolved được matched chính xác; 3 `OverrideExportNameBase` của Archer/Barbarian/Wizard Town Hall vẫn ambiguous giữa `sc/building_bases.sc` và `sc/buildings.sc`. ID lookup workflow [48599268659](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48599268659) cũng passed.

State hiện tại: 14.167/14.170 asset references matched, 3 unresolved; 1.826 canonical artwork items vẫn chưa có artwork mappings, 1.904 binary candidates vẫn NEEDS_REVIEW, Base UNKNOWN ở 1.722 item. Đây là tiến triển trong asset-container crosswalk, chưa phải artwork approval, renderer validation hoặc 100% game coverage. PR #2 vẫn Draft, chưa merge vào main.

## 25. Full GlobalID source-namespace audit — 11/12/2026

The repository now includes a full audit of the 14,014 distinct values in `global-id-index/` and all 17,080 source references. The audit verifies all 3,690 CSV references against exact raw rows and explicitly separates:
- 1,826 direct `logic/` CSV references (entity candidates, not automatically artwork-approved items);
- 1,864 non-logic CSV references (source-specific identifiers, not presumed game items);
- 13,390 SCINDEX references (resource/index namespace, not promoted to entity identities).

The audit script, tests, workflow and report guide are:
- `scripts/audit-global-id-reference-coverage.py`
- `tests/test-audit-global-id-reference-coverage.py`
- `.github/workflows/audit-global-id-reference-coverage.yml`
- `docs/GLOBAL-ID-REFERENCE-AUDIT.md`

The workflow watches both `tables/logic/**` and `tables/csv/**`, validates the exact source rows, and uploads a complete report. CI had passed on the source branch before this audit was brought into the archive-consistency work branch; the integrated branch must run its own checks before acceptance.

This audit does not change artwork item identity or mapping status. Keep the current asset-map result at 14,167 matched / 3 unresolved. The remaining three Town Hall base exports are genuinely ambiguous between containers and must not be guessed. The overall catalog remains partial because artwork mapping/review, unavailable APK binaries, dependency mapping and runtime renderer validation remain incomplete.
## 26. SC container audit and texture preview tooling — 11/12/2026

The GitHub archive now contains:
- A size/SHA-verified SC container header classifier that distinguishes exact header versions and only flags v5 candidates when the `SC` magic, version field and descriptor range are structurally valid.
- A compatibility probe that calls upstream `sc5-parser --info` only for SC v5 candidates. The upstream parser is installed transiently at fixed commit `9108080256a0df6cd772d81afdbc26047d79d78d`; it is not vendored.
- An offline SCTX ASTC mipmap-0 preview builder. It validates source size/SHA, SCTX container layout, decoded payload size and mipmap hash before creating contact sheets.

These are archive/preview tools, not runtime renderers and not artwork approval. Original SCTX/SC binaries remain unchanged, and no GlobalID/Base/level mapping is inferred. The CI report must be inspected before calling the parser or preview pipeline successful. Licenses and dependency pins are documented in `THIRD-PARTY-NOTICES.md`.
## 27. SC2 v6 reader and approximate export preview — 11/12/2026

The APK's 342 `.sc` candidates are version 6, so the v5-only parser is not used on them. The SC header audit was corrected to account for v6 flag bytes and the descriptor-size field at the v6 offset; a regression test asserts this layout.

Added `scripts/build-sc6-export-contact-sheets.py` and its tests. It opens only exact SC v6 candidates with the pinned `rawnullbyte/SC-Studio` reader at commit `be656dcd12ac88d1ca7986c8985dacb812bf9506`. The reader builds a read-only document model, verifies exact external texture path/size/SHA against the registry, uses the archive's SCTX ASTC mip-zero preview decoder for SCTX sidecars and builds contact sheets from named resources.

The preview renderer is approximate, not Titan Engine. Animated resources are sampled (up to first/middle/last frames) by default; any missing/unverified sidecar blocks preview, and per-resource render errors remain visible in the report. No SC/SCTX source files, canonical IDs, approval statuses or artwork mappings are modified. SC-Studio is GPL-3.0-or-later and transient CI-only; its provenance is recorded in `THIRD-PARTY-NOTICES.md`.
## 28. Exact GlobalID-to-artwork candidate index — 11/12/2026

The repository now has `scripts/build-artwork-mapping-candidates.py` and `tests/test-build-artwork-mapping-candidates.py`. The catalog-consistency workflow builds `data/generated/<fingerprint>/artwork-registry/mapping-candidates.json` from direct logic-asset links and the canonical artwork inventory.

The generator rechecks each direct GlobalID source reference against the canonical item's table/row/GlobalID/Name evidence, then records exact direct path and SC ExportName relations with matching asset-map/storage SHA-256 when stored. Level continuation rows are included only as separate context-only candidates and do not inherit a direct item identity.

The generated file is only a review index. It does not create or update canonical `registry.json` mappings, infer Base/role/level/form, or approve any candidate. `mappings` remains the sole canonical runtime mapping layer and must continue to require explicit evidence and review.
## 29. SC v6 preview allowlist refinement — 11/12/2026

The SC v6 preview builder now derives an exact allowlist from `logic-asset-links`: only direct GlobalID source rows with a matched `(SWF path, ExportName)` tuple and the same stored SC asset are rendered. Continuation-level rows stay context-only and are excluded from direct-item rendering. This prevents redundant rendering of unrelated exports and avoids visually promoting an inherited level row to its own item.


## 30. Exact 3D dependency lookup integration — 11/12/2026

Continue from main after commit `89d63d7db916d2957031179fe28f440a45110370` (Dart SDK CI success) and the immediately following status-document commit. Read `docs/CURRENT-STATUS.md` Section 38 for the validated metrics and CI links before further edits.

### Files added/updated in this development pass
- Added `scripts/query-3d-assets.py`: summary and exact APK source-row lookup for GlobalID/name/TID/path/field, search and stored-only filtering.
- Added `tests/test-query-3d-assets.py` (seven regression tests) and `.github/workflows/test-query-3d-assets.yml` (compile, tests and active catalog smoke test).
- Updated `docs/community/app.js` to show exact 3D field references in the GlobalID detail panel. Only API-marked downloadable assets with a same-origin archive URL receive a link. Metadata-only references remain visible.
- Bumped `docs/community/service-worker.js` shell to `coc-id-community-shell-v6`.
- Updated `integrations/android/ClashArchiveClient.kt` and Android README: `lookup3dAssets`, guarded `download3dAsset`, and `lookup3dAssetsAsync`.
- Updated `integrations/dart/coc_id_archive/lib/coc_id_archive.dart`, Dart tests and Dart README: typed 3D lookup response, async lookup and guarded checksum-verified download.
- Updated `tests/test-community-integration.py`, root README and `docs/INTEGRATION.md`.
- Updated this file and `docs/CURRENT-STATUS.md` to preserve the exact progress and validation.

### Passing CI
- CLI 3D: run 48724172293 — success.
- Community/API integration: run 48723872714 — success.
- Dart SDK: run 48724261997 — success, including format, static analysis and tests.

### Source limits and next safe work
- The existing logic 3D builder already scans 5,284 rows across 93 populated logic tables; the current exact `sc3d/` links all come from `logic/skins` (1,472 refs, 339 direct GlobalIDs). Do not claim wider direct-ID coverage unless a fresh APK/source index provides new exact references.
- 215 links have stored binaries verified by exact size/SHA-256; 1,257 are exact metadata-only links. Do not expose metadata-only downloads.
- GLB structural audit: all 422 containers/integrity checks pass, but standard glTF JSON parsing count is 0; all are preserved Supercell Odin FLA2 payloads. A compatible decoder/renderer and runtime render test remain outstanding.
- Canonical artwork mappings remain 0; 1,904 binary visual candidates remain `NEEDS_REVIEW`. Do not infer Base, role, level, form, or identity from filenames.
- The API endpoint source is in GitHub. Cloudflare production deployment has not been performed in this pass; inspect the deployed Worker version and smoke-test only in a separately authorized rollout. Do not claim the new route is live until verified.
- No APK build was produced. Do not build an APK unless the user explicitly says `BUILD APK`.
- Preserve the owner-supplied APK as the only canonical ID source. Keep community/third-party IDs out of the canonical catalog; official artwork is a separate rights/provenance review.

## Công việc đang tiếp tục — hoàn tất truy xuất APK (23/12/2026)

Người dùng yêu cầu ghi nhận và làm hoàn tất tối đa các hạng mục còn thiếu trong catalog APK 19.32.4 / fingerprint 19.32.2. Phạm vi và thứ tự theo dõi tại [docs/REMAINING-APK-EXTRACTION.md](REMAINING-APK-EXTRACTION.md).

- Chỉ dùng APK do người dùng cung cấp và dữ liệu dẫn xuất có provenance của APK. Không đưa ID/tài nguyên từ Wiki, Fandom, repository cộng đồng, private server hoặc dump bên thứ ba vào catalog APK chuẩn.
- Làm từng nhóm nhỏ, mỗi nhóm có audit/test riêng; không chạy build hàng loạt.
- Trước mắt audit âm thanh: 3.420 sound references, 1.681 exact stored audio files, 1.739 paths chưa có file exact trong audio inventory của APK. Không xóa SCINDEX records hoặc đổi status nguồn chỉ dựa trên audit.
- Tiếp tục điều tra 781 SWF-texture opaque keys; 462 SWF binaries không có trong APK; 8.803 movie-clip rows thuộc bundle binary chưa stored; 1.257 tham chiếu 3D metadata-only; artwork chưa có mapping VERIFIED; 3 Town Hall references ambiguous; và 1 DAT payload chưa giải mã.
- Thử nối exact 781 texture keys với 6.515 UUID hiện có cho kết quả 0 matches; chưa được kết luận namespace khác nếu thiếu bằng chứng schema. Giữ opaque_unmapped.
- Nếu binary không có trong APK snapshot, ghi rõ giới hạn và giữ metadata/provenance; không thay thế bằng nguồn ngoài hoặc tạo mapping phỏng đoán.
- Không BUILD APK nếu chưa có đúng lệnh BUILD APK; không deploy production khi chưa được cho phép.

## 2D SCTX source-linked preview — 23/12/2026

- Added a narrow branch-only workflow `.github/workflows/preview-source-linked-2d-sctx.yml` to preview only the 26 direct 2D SCTX namespace assets.
- The successful corrected workflow is [run 51263516990](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51263516990). It ran focused SCTX parser/contact-sheet tests, rechecked source size/SHA-256 and decoded 26/26 mipmap-0 ASTC previews with 0 decode failures; created 2 contact sheets and a JSON report.
- Inspected both sheets. The 14 background/scenery textures, 11 skin/character/guardian portraits and one water texture render as preview images. The blue water texture `image/water.sctx` still has no exact source-field link.
- Source-link baseline stays 50 skin icon references / 50 direct GlobalIDs; 42 scenery icon/thumbnail references / 23 source rows; 25 exact linked unique SCTX assets; one unresolved SCTX.
- This is visual preview evidence only. All 26 canonical SCTX candidates remain `NEEDS_REVIEW`; no item-to-artwork mapping, Base/role/level/form or runtime approval was created. No APK payload or registry binary was modified.
- Artifact `source-linked-2d-sctx-review-9981e0dc3b0fb713ce2dfba1a80c96583f09f3c4` contains two contact sheets and the preview JSON report (14-day retention).
### Shared skin icon review — 23/12/2026


### Shared skin icon review — 23/12/2026

- The 50 direct `logic/skins.Icon` source references resolve to 11 unique SCTX paths, not 50 distinct icons.
- `bk_original.sctx` is referenced by 35 exact source rows/GlobalIDs, including Barbarian King, multiple pets, apprentices and other characters; visually it is a Barbarian King portrait. Preserve this as an explicit shared-path/source-field fact, not proof that the portrait is the correct artwork for every referenced item.
- `guardian_longshot.sctx` is referenced by four guardian rows (Longshot, Sniffer, Logger, Returner); Battle Copter and Builder icons are each shared by two rows; seven remaining icon paths have one row each.
- No canonical artwork mapping or approval was created. This finding specifically reinforces the shared-asset review requirement; no filename-based remapping.


### 3D companion SCTX preview — 23/12/2026

- Added branch-only workflow `.github/workflows/preview-3d-companion-sctx.yml` to preview only the `3d-assets` SCTX namespace.
- Workflow [51264313549](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51264313549) PASS: 138/138 stored SCTX files size/SHA-256 verified and ASTC mipmap-0 decoded, 0 decode failures, 7 contact sheets.
- The logic/skins crosswalk has 166 stored SCTX reference rows over 125 unique paths: MaterialMap 49, NormalMap 49, Texture 49, EmissionMap 19. 967 additional SCTX refs are metadata-only with no binary in this APK.
- 13 SCTX files in the 3D namespace are not included in the current 125 linked paths; do not infer a GlobalID link from filenames.
- All 7 contact sheets were inspected. The mip-0 images are texture atlases/data maps, not assembled model materials. No UV/shader dependency is proven by the preview alone; no Android render test occurred.
- All 138 binary candidates remain NEEDS_REVIEW. No artwork mapping, Base/role/level/form or runtime approval changed. Source binaries remain untouched.
- Artifact `3d-companion-sctx-review-feabe9125fe2267bf2f052f124dd8dcb2971a886` contains 7 PNG contact sheets + JSON report; 14-day retention.
### 3D SCTX cross-table link reconciliation — 23/12/2026


### 3D SCTX cross-table link reconciliation — 23/12/2026

- Refined the earlier “13 SCTX files outside logic/skins” finding by checking `3d-assets/3d-table-asset-links.json`.
- Ten of the 13 paths have exact direct source-field links in `csv/3d`, covered by 24 refs, 6 GlobalIDs and 19 unique stored/verified assets (6 GLB +13 SCTX). IDs: 69000000 Mortar Rocket, 69000001 Mortar Rocket 2, 69000002 Mortar Rocket 5, 69000003 April25_RRAltProjectile, 69000004 April25_RRProjectile, 69000005 Firecracker Tower Projectile lvl1.
- Three paths remain without exact source-field links across the two inspected tables: `grandwarden_default_01.sctx`, `grandwarden_default_01_emission.sctx`, `grandwarden_default_01_material.sctx`. They have asset-map path/UUID metadata only. Do not infer GlobalID/role from filename.
### PNG inventory visual review — 23/12/2026


### PNG inventory visual review — 23/12/2026

- Added branch-only workflow `.github/workflows/preview-all-apk-png-assets.yml`.
- Workflow [51265385446](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51265385446) PASS: 340/340 PNGs size/SHA-256 verified and Pillow-decoded; 12 contact sheets; 0 errors.
- 269 direct 2D/UI PNGs (9 sheets): 2 debug-font images, 10 game sprite/effect/range/atlas images, and 257 Android/app resource images (Android widget states, Google sign-in, Braze, Helpshift, notification/connectivity/error/reload and launcher density variants).
- 71 direct 3D PNGs (3 sheets): environment and irradiance maps used for game/menu/wardrobe themed lighting/reflections. These are not per-item portraits or model geometry.
- All 12 contact sheets visually inspected. No broken/blank decode was observed; small one-pixel and density variants remain valid inventory entries.
- All 340 canonical records remain `NEEDS_REVIEW`; no item-to-artwork mapping or runtime approval was created. A launcher image depicting a Barbarian is only an app icon, not proof of a GlobalID-to-artwork relationship.
- Artifact `all-apk-png-review-f036605143aff16fdb8b1820ab1dd32248df2169` contains 12 PNG contact sheets + integrity report (14-day retention).
### SC v6 header audit — 23/12/2026


### SC v6 header audit — 23/12/2026

- Added focused workflow `.github/workflows/audit-all-apk-sc-headers.yml`.
- Workflow [51266755816](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51266755816) PASS; regression tests PASS.
- 342/342 canonical SC binaries passed size/SHA-256; all 342 have `SC` magic, version 6 and valid descriptor range; zero v5/invalid/unknown headers.
- Split is 341 SC attachments + one direct 2D/UI `supercell_id.sc` (`2d-assets/files/sc/supercell_id.sc`).
- 137 `info_*.sc` files already have prior preview batches (115 +22). 205 non-info SC files remain for selected export/dependency preview; this step only audited their headers.
- Artifact `apk-sc-container-header-audit-b1cdc3fb620d7ea2ab2527691f284188b09578ee` (14-day retention). No source bytes or canonical mapping/approval changed.


### `sc/buildings.sc` exact GlobalID export review — 23/12/2026

- Artifact from workflow [51267967091](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51267967091) contains 12 contact sheets + report. The one-container SC v6 parse and render step succeeded, all dependencies were exact and verified; 180/180 export names rendered, 333 sampled frames, 0 parse/dependency/render failures.
- Evidence: 233 source refs, 228 distinct GlobalIDs, 180 unique ExportNames. Breakdown: buildings SWF 84 refs/70 names; obstacles SWF 111/95; traps SWF 18/13 + 5 BigPictureSWF refs; skins ShadowSWF 15 refs/2 names.
- All 12 sheets were opened. Contents include actual building/defense assets, Builder Base, traps, obstacles, seasonal/event decorations, and skin shadow exports. Bundle is shared; not all 180 exports are building art. ShadowSWF is not full skin artwork.
- The previous strict check expected 70 but the correct all-table total is 180. Workflow assertion now corrected; await the corrected run PASS. No mappings or approvals were promoted.


## Cập nhật tiếp tục công việc — 25/12/2026

**PR:** [#14](https://github.com/HUY-HOA/KHO-ID-COC/pull/14), branch `audit/complete-apk-extraction-gaps-2026-12-23`, còn mở/chưa merge. Latest head tại thời điểm ghi chú: `113f28059d1c63c000752b9dcc6b6ca3236fe093`. Code commit cuối đã được CI xác minh: `f09f155d5ee9a81527f81442123a13daf985615d`; ba commit sau đó chỉ thêm/chỉnh tài liệu review/status.

### Grand Warden three SCTX files without direct source links
- Added `docs/reviews/GRAND-WARDEN-UNLINKED-3D-TEXTURE-AUDIT-2026-12-25.md`, script/test/workflow.
- Workflow [51661735046](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51661735046) PASS; artifact [17799007985](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51661735046/artifacts/17799007985).
- Three files `grandwarden_default_01.sctx`, `grandwarden_default_01_emission.sctx`, `grandwarden_default_01_material.sctx` exist with size/SHA-256/UUID but are not in direct source-field crosswalks `logic/skins` or `csv/3d`. Keep as stored/no-direct-source-link; do not map to GlobalID 52000003.

### Grand Warden Default exact-source static 3D preview
- GlobalID `52000003`, exact `logic/skins.csv` row 7: one geometry GLB plus Texture, NormalMap, MaterialMap and EmissionMap SCTX.
- Workflow [51661734933](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51661734933) PASS 13/13; validation 12/12; artifact [17799186422](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51661734933/artifacts/17799186422).
- All five source files passed exact size/SHA-256; four SCTX files decoded; Blender/Odin imported 18 meshes, 9,937 vertices, 15,216 polygons, one armature/157 bones; one static PNG rendered.
- Limits: offline Principled PBR approximation, not Android/Titan runtime. Character sampler binding is not explicit; EmissionMap remains decoded/unconnected; no animation GLB path is explicitly supplied by the source row. Do not approve artwork/runtime mapping from this preview.

### Water texture UI config source link
- `image/water.sctx` (10,952 bytes, exact SHA-256 and UUID) is referenced by `data/generated/19.32.2/2d-assets/files/ui/character_renderer.json` in the Image component under child `placeholder`.
- This is a direct UI config path+UUID link, no GlobalID. Supplemental report: `docs/reviews/WATER-SCTX-UI-CONFIG-SOURCE-LINK-REVIEW-2026-12-25.md`. Keep the existing logic-only `sctx-source-links.json` unresolved count unchanged; do not turn this UI config ref into a skin/item mapping.

### CI and remaining limits
- The latest code commit `f09f155d...` had 10/10 PR workflows SUCCESS: ID lookup, sound, SWF-texture payload, BaseGfx, all-game ExportNameBase SCINDEX, Builder Base secondary exports, Builder Base/global Shape+texture audits, Grand Warden unlinked-texture audit, and Grand Warden 3D render.
- The PR is still unmerged; no application APK build, production deploy or runtime approval occurred.
- The APK 19.32.4/fingerprint 19.32.2 snapshot still has genuine missing/opaque limits: 1,739 sound refs without exact audio binary; 462 SWF bundles absent and 8,803 movie-clip rows relying on unavailable bundles; 1,257 3D refs metadata-only; 781 opaque SWF-texture keys; three Town Hall base exports ambiguous between two exact container candidates; 1 DAT payload preserved_unparsed; artwork mappings not runtime VERIFIED and Android/Titan renderer not tested.
- Do not manufacture missing binary, infer GlobalID/Base/artwork roles from names, or treat an offline preview as runtime approval. Continue only when new exact APK/source/schema evidence is available.


## Tiến độ mới nhất — 25/12/2026 (SC/SCTX texture dependency audit)

- Branch: audit/complete-apk-extraction-gaps-2026-12-23; PR #14 open, chưa merge.
- SC attachment audit workflow 51676260351 PASS. 341/341 .sc files size/SHA verified và headers SC v6; 340 full parse, 1 read-only Textures-table fallback cho event_wwe_chest.sc, 0 parse failures.
- 949 SC texture rows checked; all 781/781 attachment SCTX paths are referenced by SC Texture tables and exact-match sidecar storage path + size + SHA-256. 0 unresolved, 0 unreferenced.
- Workflow artifact 17803694062: https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51676260351/artifacts/17803694062
- Exact CSV/UI text crosswalk: 945 SCTX paths; 161 exact text refs (26/26 2D, 135/138 3D, 0/781 attachment), leaving 3 Grand Warden SC3D SCTX with no direct CSV/UI reference. Keep those 3 unresolved.
- This closes container-to-sidecar dependency accounting, not item artwork mapping. Artwork registry remains 0 VERIFIED, overall coverage remains partial.
- Read-only; no source SC/SCTX bytes changed; no artwork mapping/runtime approval changed.
