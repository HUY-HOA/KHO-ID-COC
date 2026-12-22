# Phạm vi dữ liệu phục vụ ứng dụng CoC ID LIO

**Mục tiêu:** chỉ đưa dữ liệu có ích, có nguồn rõ ràng và có cách sử dụng thực tế vào luồng app. Không bắt ứng dụng tải toàn bộ kho APK hoặc mọi giá trị định danh chỉ để tăng số lượng.

**Catalog đang xét:** APK build 19.32.4, game-data fingerprint 19.32.2. Đây là snapshot có phiên bản; app phải đọc `data/latest.json`, không hard-code fingerprint.

## 1. Dữ liệu giữ trong app runtime

### A. Danh mục đối tượng và tra cứu
- `global-id-index/`: GlobalID và các tham chiếu nguồn, dùng làm khóa nhận diện đối tượng.
- `app-entity-index/`: hồ sơ đã nhóm theo danh mục, gồm tên, GlobalID, TID, InfoTID, cấp độ và các trường logic có sẵn.
- `tables/localization/`: văn bản theo TID/InfoTID. App mặc định tải tiếng Việt; tiếng Anh và ngôn ngữ khác chỉ tải khi người dùng chọn.
- Các danh mục hiện có: 26 nhóm, 1.662 hồ sơ nhóm. Một số view là tập con (ví dụ defenses là một phần của buildings), không cộng số view để tuyên bố số entity duy nhất.

### B. Liên kết tài nguyên
- `asset-map/manifest.json`, `asset-map/asset-key-index.json` và các reverse index theo GlobalID, ShortID, UUID, path.
- Chỉ dùng mapping exact có nguồn và trạng thái rõ ràng. Giữ container + ExportName thành một cặp khi tài nguyên là export bên trong SC.
- Dùng `asset-reference-index` hoặc các bảng asset-map để tìm ảnh/tài nguyên đúng đối tượng; không fuzzy-match.
- Tải binary theo nhu cầu, không tải cả thư mục tài nguyên khi mở app.

### C. Hình ảnh 2D
- PNG và ảnh raster đã xác minh: được phép hiển thị trực tiếp.
- SCTX: chỉ hiển thị sau khi có bộ giải mã/preview tương thích; không đổi đuôi thành PNG.
- SC: chỉ hiển thị export khi đã xác định đúng container và ExportName, cùng parser/render tương thích.
- SI và UI/layout JSON: không coi là ảnh PNG; chỉ dùng khi có handler phù hợp.

### D. Mô hình 3D
- Giữ GLB/SC3D, texture và metadata dependency để phát triển trình xem 3D.
- Chỉ đưa mô hình vào danh sách xem khi model, texture/material cần thiết và mapping tới GlobalID đều được xác minh.
- Trạng thái hiện nay: 422/422 GLB đã qua kiểm tra integrity và giải mã metadata Odin; điều này **chưa chứng minh** mô hình đã render đúng trên web/Android.
- Trong khi chưa qua kiểm thử renderer, giao diện dùng ảnh 2D làm fallback; không hiện nút 3D như một tính năng đã hoàn tất.
- Tài nguyên chỉ có metadata, chưa có binary thực hoặc dependency chưa xác minh thì không tải/không hiển thị như mô hình sẵn dùng.

## 2. Dữ liệu chỉ lưu trong kho, không tải mặc định vào app

| Dữ liệu | Xử lý |
|---|---|
| `all-id-records/` và toàn bộ raw table rows | Lưu để truy vết, kiểm tra và cập nhật; API chỉ đọc khi chức năng cụ thể cần |
| Chỉ mục 365.422 giá trị dạng định danh | Giữ trong kho; không tải toàn bộ về trình duyệt/điện thoại |
| `assets-scdb/id-index/` (26.417 mục) | Lưu provenance; app ưu tiên reverse index của asset-map |
| `assetdata.scindex` 31.679 khóa opaque 128-bit | Giữ binary/metadata gốc để nghiên cứu; không coi là GlobalID, UUID hay ID người dùng |
| Parser logs, audit reports, checksum chi tiết | Dùng cho quản trị/kiểm định, không hiển thị trong luồng người dùng thông thường |
| Audio/video, font, shader và runtime payload | Chỉ tải khi có tính năng thực sự cần; không nạp sẵn cùng danh mục ID |
| Tệp SDK, telemetry, auth/config không liên quan | Không đưa vào app data package |

Không xóa bản gốc APK-derived hoặc hồ sơ audit khỏi kho chỉ vì app không cần tải chúng. “Bỏ” ở đây nghĩa là loại khỏi runtime bundle/API mặc định, không phá hủy chứng cứ nguồn có thể cần cho kiểm tra hoặc khôi phục.

## 3. Các trường hợp phải ẩn khỏi app

- Asset reference có trạng thái `unresolved` hoặc mơ hồ: không gắn tự động; hiện trạng thái không có tài nguyên đã xác minh.
- Asset chỉ có metadata, không có file thực lưu trong kho: không tạo liên kết tải binary.
- SCINDEX key chưa xác định namespace/ngữ nghĩa: không đưa vào ô GlobalID hoặc bộ lọc người dùng.
- File opaque/chưa giải mã hoặc thiếu dependency: không quảng bá là ảnh/mô hình xem được.
- Player Tag/Clan Tag và dữ liệu tài khoản trực tuyến: không giả lập từ APK; chỉ bổ sung khi tích hợp nguồn API trực tuyến hợp lệ.

## 4. Hợp đồng sử dụng của app

Luồng tra cứu chuẩn:

1. Đọc `data/latest.json` để lấy fingerprint đang hoạt động.
2. Tra đối tượng theo GlobalID, tên, TID hoặc InfoTID qua API/app-entity-index.
3. Lấy bản dịch từ localization theo ngôn ngữ hiện chọn.
4. Tìm tài nguyên qua asset-map bằng exact key/path.
5. Chỉ tải binary khi `stored_in_repository=true`, có `storage_path` và checksum.
6. Ưu tiên 2D đã dùng được; chỉ bật trình xem 3D sau khi một mô hình thật vượt qua kiểm thử render và dependency trên web/mobile.

API app hiện được thiết kế cho tra cứu GlobalID, ShortID/UUID/path, localization và hồ sơ game entity. Client nên dùng API read-only thay vì tải toàn bộ raw index.

## 5. Tiêu chí nghiệm thu dữ liệu app

- Tìm kiếm tên/GlobalID/TID/InfoTID trả đúng hồ sơ và không trộn namespace.
- Hồ sơ công trình/quân/phép hiển thị đúng các cấp và chỉ số có trong nguồn.
- Localization tiếng Việt được liên kết đúng TID.
- Mỗi ảnh/tài nguyên được mở từ mapping exact; asset thiếu file hoặc unresolved không được đưa thành link giả.
- Binary tải về có đúng kích thước và SHA-256.
- App chỉ tải các chunk cần thiết; có cache theo fingerprint và fallback khi offline/thiếu tài nguyên.
- 3D chỉ được coi là sử dụng được sau khi render thử thành công mô hình thật, gồm texture/material bắt buộc và thao tác camera.
- Không triển khai player/clan lookup bằng cách suy đoán từ APK.

**Quyết định:** duy trì kho đầy đủ để truy vết; tạo runtime tối giản cho app theo các mục 1–4. Không phát triển hoặc tải vào app dữ liệu chưa có cách sử dụng xác thực.
