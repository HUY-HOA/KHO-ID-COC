# Đặc tả chính thức — Ứng dụng CoC ID LIO

- Phiên bản: 1.0
- Tên sản phẩm: **CoC ID LIO**
- Kho dữ liệu chuẩn duy nhất: [HUY-HOA/KHO-ID-COC](https://github.com/HUY-HOA/KHO-ID-COC)
- Trạng thái: đặc tả triển khai; không đồng nghĩa với việc toàn bộ nền tảng đã hoàn tất hoặc đã phát hành.

## 1. Mục tiêu

CoC ID LIO là ứng dụng tra cứu dữ liệu Clash of Clans dựa trên kho dữ liệu do dự án tự thu thập, trích xuất, phân tích và kiểm chứng. Ứng dụng không được lấy ID, ảnh, mô hình, âm thanh, bản dịch hay thông tin game từ kho dữ liệu hoặc API của bên thứ ba.

**Một ứng dụng — một kho dữ liệu chuẩn — không có nguồn dự phòng bên ngoài.**

Khi dữ liệu tồn tại trong KHO-ID-COC, ứng dụng được phép đọc và trình bày dữ liệu đó. Khi kho chưa có dữ liệu, ứng dụng phải thông báo thiếu; không được tìm nguồn khác để lấp chỗ trống, không tự dựng nội dung và không giả vờ rằng dữ liệu đã xác minh.

## 2. Ranh giới nguồn dữ liệu

### 2.1. Nguồn duy nhất được phép

Chỉ repository:

`https://github.com/HUY-HOA/KHO-ID-COC`

Đối với catalog công khai, client đọc nội dung trực tiếp từ GitHub Raw:

`https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main/...`

Đường dẫn cụ thể phải được lấy từ `data/latest.json` và manifest của phiên bản đang hoạt động; không đoán tên file hoặc tự tạo đường dẫn tài nguyên.

GitHub Raw là lớp phân phối tệp của chính KHO-ID-COC, không phải một kho dữ liệu khác.

### 2.2. Nguồn dữ liệu bị cấm

Ứng dụng không được sử dụng để tra cứu hoặc bổ sung dữ liệu game từ:
- Repository của người khác hoặc bản sao dữ liệu bên ngoài.
- Wiki, Fandom, Clash Ninja hoặc website tra cứu game khác.
- API dữ liệu Clash of Clans của bên thứ ba.
- CDN ảnh, máy chủ asset hoặc URL ảnh không nằm trong KHO-ID-COC.
- Công cụ tìm kiếm ảnh hoặc dịch vụ nhận diện ảnh trực tuyến bên ngoài.
- Cloudflare Worker, KV, D1, R2 hoặc proxy Cloudflare làm nguồn lưu trữ hay trung gian cho catalog.
- Bất kỳ endpoint dữ liệu game nào không thuộc repository chuẩn.

Các liên kết điều hướng tới tài liệu bên ngoài (ví dụ chính sách bản quyền) không phải nguồn dữ liệu game; không được dùng chúng để nạp dữ liệu vào ứng dụng.

### 2.3. Tiếp nhận dữ liệu mới

Dữ liệu mới chỉ được đưa vào app sau quy trình của kho:
1. Tiếp nhận nguồn APK/tài nguyên hợp lệ.
2. Xác minh nguồn, phiên bản, fingerprint, package, chữ ký và SHA-256 khi áp dụng.
3. Trích xuất và giải mã định dạng có thể xử lý.
4. Ghi provenance, đường dẫn, kích thước và checksum.
5. Lập chỉ mục, đối chiếu ID và tài nguyên.
6. Chạy validator/CI.
7. Công bố manifest và cập nhật `data/latest.json` khi phiên bản đạt điều kiện.

Ứng dụng chỉ tiêu thụ dữ liệu đã công bố; không tự lấy dữ liệu trực tiếp từ nguồn APK hoặc nguồn Internet khác.

## 3. Kiến trúc sản phẩm

### 3.1. Ứng dụng

Website/PWA là giao diện phát hành đầu tiên. Ứng dụng đảm nhiệm:
- Hiển thị trạng thái kho và phiên bản catalog.
- Tra cứu, lọc, đối chiếu và hiển thị hồ sơ đối tượng.
- Trình bày ảnh/tài nguyên đã được kho lưu và cho phép dùng.
- Hiển thị nguồn gốc, trạng thái xác minh và dữ liệu còn thiếu.
- Cache cục bộ những nội dung đã đọc từ repository để cải thiện trải nghiệm.

### 3.2. Kho dữ liệu

KHO-ID-COC là nguồn chuẩn và là nơi quản lý:
- `data/latest.json`, catalog phiên bản và manifest.
- GlobalID index và các bảng nguồn có cấu trúc.
- App entity index.
- Asset map, ShortID/UUID/path indexes.
- Localization/TID.
- Danh mục ảnh 2D, texture, 3D, animation, âm thanh và video.
- Provenance, checksum, báo cáo coverage và trạng thái kiểm toán.

Ứng dụng không tạo một catalog game độc lập khác.

### 3.3. Các nền tảng

- Web/PWA: nền tảng người dùng đầu tiên.
- Android/Flutter: chỉ được xem là hỗ trợ chính thức sau khi SDK chuyển hoàn toàn sang GitHub Raw trực tiếp và vượt qua kiểm thử nguồn.
- Discord bot: chỉ được xem là hỗ trợ chính thức khi bot đọc trực tiếp cùng catalog KHO-ID-COC, không dùng API/kho khác.
- Mọi nền tảng dùng cùng cấu trúc và phiên bản dữ liệu; không duy trì các bản sao nguồn khác nhau.

**Lưu ý triển khai:** SDK Dart hiện có trong repository vẫn còn endpoint Worker cũ. SDK đó chưa đạt đặc tả này, không được dùng làm transport production cho tới khi được migrate và kiểm thử. PWA hiện tại không dùng SDK Dart này.

## 4. Cơ chế khởi tạo và đọc catalog

1. Đọc `data/latest.json` từ GitHub Raw của repository chuẩn.
2. Lấy `active_catalog.game_data_version`, `source_apk_build_version`, `source_apk_sha256`, `coverage_status`, `counts` và thời điểm cập nhật.
3. Đọc manifest tương ứng dưới `data/generated/{game_data_version}/`.
4. Tải đúng các chunk theo đường dẫn được manifest công bố.
5. Ghim một phiên tra cứu vào cùng một catalog version; không trộn metadata của phiên bản này với binary của phiên bản khác.
6. Nếu `latest.json`, manifest hoặc chunk không hợp lệ, hiển thị lỗi nguồn; không tự chuyển qua repository khác.

Không được hard-code số lượng ID, ảnh hoặc phiên bản trong UI khi số liệu có thể đọc từ manifest.

## 5. Các nhóm chức năng

### 5.1. Trang chủ và trạng thái kho

Hiển thị:
- Tên CoC ID LIO và trạng thái kết nối.
- Phiên bản game-data fingerprint.
- Phiên bản APK nguồn và SHA-256 nếu có.
- Thời điểm cập nhật catalog.
- Coverage status và các số lượng được công bố trong manifest.
- Trạng thái cache/offline.
- Danh mục tra cứu.

Số liệu phải được đọc từ kho; không tự đặt số liệu hoặc gắn nhãn “đầy đủ” khi coverage là `partial`.

### 5.2. Tra cứu định danh

Hỗ trợ các loại có trong catalog:
- GlobalID.
- ShortID.
- UUID.
- TID và InfoTID.
- InternalName/tên đối tượng.
- Đường dẫn asset.
- Bảng nguồn, tệp nguồn và dòng nguồn khi có.

GlobalID, ShortID, UUID, TID, tên nội bộ và đường dẫn là các namespace riêng. Không chuyển đổi hoặc suy diễn một loại ID sang loại khác.

### 5.3. Hồ sơ đối tượng

Phân loại theo các danh mục có trong app-entity index, gồm công trình, phòng thủ, quân, tướng, phép, bẫy, thú cưng, trang bị tướng, Clan Capital, skin, cảnh quan và các danh mục khác được manifest công bố.

Hồ sơ hiển thị những dữ liệu có nguồn:
- Tên/danh mục.
- ID và TID.
- Các cấp độ và thuộc tính thô theo bảng nguồn.
- Tệp, bảng, dòng nguồn.
- Tham chiếu liên quan.
- Ảnh/tài nguyên liên kết cùng trạng thái xác minh.

Không tự tính hoặc diễn giải đơn vị cho trường dữ liệu nếu schema nguồn chưa xác nhận.

### 5.4. Ảnh 2D và tài nguyên đồ họa

Ảnh 2D, icon, ảnh giao diện, texture, SC/SCTX, SWF và movie-clip chỉ được đọc từ binary/manifest có trong KHO-ID-COC.

Mỗi tài nguyên cần hiển thị loại, đường dẫn, phiên bản, kích thước, SHA-256 và trạng thái. Không dùng ảnh từ Internet làm ảnh placeholder hoặc fallback.

### 5.5. Mô hình 3D và animation

Chỉ hiển thị tài nguyên 3D, LOD, texture, animation hoặc bản preview có thật trong kho. Phân biệt:
- binary đã lưu và kiểm tra hash;
- metadata-only;
- candidate reference;
- preview ngoại tuyến;
- nội dung chưa hỗ trợ renderer.

Không chuyển ảnh 2D thành mô hình rồi giới thiệu là model gốc. Không tuyên bố tương thích runtime Android/game nếu mới kiểm tra ngoại tuyến.

### 5.6. Âm thanh và video

Chỉ phát/xem tài nguyên được lưu trong kho. Quan hệ asset ↔ đối tượng phải có bằng chứng. Không gán âm thanh/animation chỉ dựa trên tên tương tự.

### 5.7. Tìm kiếm đối tượng bằng ảnh

Nếu triển khai, tập ảnh tham chiếu và dữ liệu nhận diện phải đến từ KHO-ID-COC. Không gọi dịch vụ tìm kiếm ảnh hoặc nhận diện hình ảnh bên ngoài. Khi thiếu ảnh tham chiếu, báo chưa hỗ trợ.

### 5.8. JSON người dùng nhập

JSON do người dùng nhập là dữ liệu riêng, không phải dữ liệu chính thức của catalog. Không được dùng JSON này ghi đè kho, trộn vào kết quả đã xác minh hoặc tự xuất bản thành dữ liệu chuẩn.

## 6. Trạng thái liên kết và xác minh

Mọi quan hệ ID ↔ ảnh 2D ↔ 3D ↔ animation ↔ âm thanh phải giữ nguyên trạng thái nguồn:

| Trạng thái | Ý nghĩa | Cách hiển thị |
|---|---|---|
| `VERIFIED` | Quan hệ được xác minh bằng bằng chứng nguồn | Có thể trình bày là liên kết đã xác minh |
| `CANDIDATE` | Có khả năng liên quan nhưng chưa chứng minh | Gắn nhãn ứng viên |
| `METADATA_ONLY` | Có tham chiếu metadata nhưng chưa có binary xác thực | Không bật tải binary |
| `MISSING` | Chưa có tài nguyên | Báo thiếu |
| `UNRESOLVED` | Có tham chiếu nhưng chưa xác định được | Báo chưa đối chiếu |
| `NOT_APPLICABLE` | Không áp dụng cho loại đối tượng đó | Hiển thị không áp dụng |

Chỉ trạng thái VERIFIED được xem là quan hệ chính thức đã xác minh. Candidate hoặc hash match đơn lẻ không tự động trở thành xác nhận artwork đúng đối tượng, Base, level hoặc runtime role.

## 7. Xử lý thiếu dữ liệu và lỗi

- Thiếu ảnh: “Kho CoC ID LIO chưa có ảnh này”.
- Thiếu mô hình: “Chưa có tài nguyên 3D trong kho”.
- Thiếu âm thanh/animation: thông báo chưa được lưu hoặc chưa xác minh.
- ID không có: “Không tìm thấy trong phiên bản catalog hiện tại”.
- Metadata-only: cho xem metadata, khóa chức năng tải binary.
- SHA-256 sai: từ chối dùng file và báo lỗi integrity.
- Kho không kết nối: báo lỗi, có thể dùng cache hợp lệ; không thử nguồn ngoài.

Không có cơ chế fallback sang repository, API, CDN hoặc website khác.

## 8. Cache, hiệu năng và offline

- Có thể cache shell PWA và dữ liệu đã tải từ KHO-ID-COC.
- Cache phải giữ thông tin phiên bản, thời điểm tải và checksum khi áp dụng.
- Không cache nội dung từ nguồn ngoài rồi trình bày như dữ liệu kho.
- Khi offline, phân biệt rõ dữ liệu cache với dữ liệu mới nhất trên repository.
- Khi cache cũ, cho người dùng biết catalog đang xem có thể đã lỗi thời.
- Không đưa GitHub token cá nhân hoặc quyền quản trị vào frontend.

## 9. Phát hành và quyền sử dụng

Mã nguồn giao diện và dữ liệu/binary trích xuất là hai nhóm quyền khác nhau. Không xem việc repository public, việc tải được binary hay disclaimer là giấy phép phân phối.

- Giữ cổng deploy mặc định đóng cho tới khi rights review và allowlist nội dung public được duyệt.
- Không bật tải binary game nếu chưa có căn cứ quyền phân phối.
- Chỉ xác nhận app đã phát hành sau khi Pages deployment thực sự thành công.
- Không đóng gói APK game gốc vào artifact phát hành ứng dụng.

## 10. Tiêu chí nghiệm thu

### Nguồn dữ liệu
- [ ] PWA chỉ đọc catalog/tài nguyên từ HUY-HOA/KHO-ID-COC.
- [ ] Không gọi API dữ liệu game bên thứ ba.
- [ ] Không tải ảnh từ nguồn khác.
- [ ] Không có Cloudflare làm kho hoặc proxy dữ liệu.
- [ ] Thiếu dữ liệu thì báo thiếu, không fallback.

### Định danh và nội dung
- [ ] Tra cứu GlobalID, ShortID, UUID, TID và path đúng namespace.
- [ ] Có provenance cho kết quả.
- [ ] Hồ sơ đối tượng đọc từ app-entity index.
- [ ] Không tự tạo thuộc tính hoặc cấp độ không có trong nguồn.

### Tài nguyên
- [ ] Ảnh, 3D, audio, video chỉ lấy từ repository chuẩn.
- [ ] Quan hệ chưa xác minh được gắn nhãn đúng.
- [ ] Tệp có checksum được xác minh trước khi sử dụng.
- [ ] Metadata-only không được cung cấp như binary đã có.

### Vận hành
- [ ] PWA dùng được trên điện thoại và máy tính.
- [ ] Có trạng thái phiên bản/coverage và cache.
- [ ] Có thông báo lỗi kết nối và nguồn thiếu.
- [ ] Có kiểm thử tự động chặn URL nguồn dữ liệu không được phép.
- [ ] Android và Discord chỉ được mở trạng thái supported sau khi cùng vượt kiểm thử nguồn.

## 11. Lộ trình triển khai

1. **Web/PWA:** hoàn thiện giao diện và tra cứu trực tiếp KHO-ID-COC; thực hiện source-policy tests.
2. **Dart/Android:** migrate transport khỏi API Worker, đọc cùng manifest và chunk từ GitHub Raw, giữ nguyên namespace/provenance/checksum; chạy Dart CI.
3. **Tài nguyên:** bổ sung trình xem theo định dạng thực tế và chỉ bật tải khi quyền sử dụng cho phép.
4. **Discord:** xây bot đọc cùng catalog trực tiếp; không tạo data store riêng.
5. **Phát hành:** chỉ triển khai công khai sau rights review, GitHub Pages setup và approval gate.

## 12. Nguyên tắc không được tự ý thay đổi

Không thêm nguồn dữ liệu phụ, không tự động tìm ảnh từ Internet, không chuyển kho sang Cloudflare, không gộp các namespace ID, không nâng candidate thành VERIFIED, không tự nhận đã đủ dữ liệu và không mở phát hành khi chưa đáp ứng điều kiện quyền sử dụng.

**Kết quả mong muốn:** CoC ID LIO chỉ đọc, tra cứu, đối chiếu và trình bày dữ liệu được quản lý trong KHO-ID-COC. Kho thiếu thì app báo thiếu; kho cập nhật thì app đọc phiên bản mới.
