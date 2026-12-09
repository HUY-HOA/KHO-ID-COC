# Clash of Clans — ID Archive

Kho lưu trữ ID Clash of Clans theo phiên bản, lấy từ gói dữ liệu APK/asset package của game. Catalog chính không trộn ID từ Wiki, Fandom, kho cộng đồng hoặc private server.

## Phạm vi dữ liệu

- ID công trình, quân, anh hùng, thú cưng, phép, bẫy, skin, trang bị, chướng ngại vật, vật trang trí, tài nguyên, hiệu ứng, projectile, Clan Capital và các bảng logic khác.
- Bản dịch và TID đa ngôn ngữ.
- GlobalID, TID, tên nội bộ, ExportName, đường dẫn tài nguyên, Icon và các trường tham chiếu; mỗi giá trị giữ nguyên tên trường/bảng nguồn để phân biệt loại ID.
- Chỉ lập catalog artwork 2D. File 3D riêng bị loại; trong bảng hỗn hợp, chỉ trường 3D và đường dẫn `sc3d/`/mô hình 3D bị làm trống, còn bản ghi, GlobalID, TID và biểu tượng 2D được giữ.

## Cấu trúc

- `data/generated/<game-version>/tables/`: JSON đầy đủ theo từng bảng CSV.
- `data/generated/<game-version>/all-id-records/manifest.json`: danh mục bản ghi ID chia nhỏ theo bảng.
- `data/generated/<game-version>/id-index/manifest.json`: chỉ mục GlobalID/TID/tên/tham chiếu chia nhỏ theo bảng.
- `data/generated/<game-version>/binary-indexes/`: SCINDEX/SCDB đã giải nén nhưng chưa phân tích.
- `data/generated/<game-version>/scindex-catalog/`: dữ liệu hàng và GlobalID trích từ SCINDEX.
- `data/generated/<game-version>/assets-scdb/`: các bảng SQLite lấy từ `assets.scdb` và chỉ mục tham chiếu.
- `data/generated/<game-version>/global-id-index/`: GlobalID đã gộp trùng, liên kết tới mọi bảng/dòng CSV, SCINDEX và SQLite.
- `coverage.json` và `source-manifest.json`: độ bao phủ, phiên bản game, dấu vân tay, hash đầu vào và phần còn thiếu.

## Nguồn đầu vào hiện tại

- Repository nguồn: `HUY-HOA/COC-LIO`
- File: `Dữ liệu game.zip`
- Git blob SHA: `7f863377ff910f70fc3f6bd9b56ceca992700662`
- SHA-256: `7831184799ad18cce01e35a20236695c068f43bdb008c7b6219ce7aad0b77e45`
- Phiên bản fingerprint: `19.32.2`

## Quy tắc

1. Catalog chính chỉ lấy từ dữ liệu APK/asset package của Clash of Clans.
2. Không nhập ID cộng đồng vào catalog chính.
3. Tool bên ngoài chỉ được dùng như bộ giải mã; ID đầu ra phải có provenance trỏ về file/bảng/dòng nguồn trong gói APK.
4. Không gộp các phiên bản game; mỗi phiên bản có fingerprint và thư mục riêng.
5. Không tuyên bố 100% khi còn binary index chưa phân tích, bảng lỗi, hoặc asset mapping chưa được xác minh.

## Cập nhật

GitHub Actions tự tải gói nguồn, giải mã bảng CSV, lọc trường 3D khỏi catalog 2D, phân tích SCINDEX, chia tệp lớn thành các phần nhỏ và cập nhật dữ liệu. Khi có APK/gói game phiên bản mới, thay gói nguồn trong COC-LIO; workflow sẽ tạo catalog theo fingerprint mới.

## Trạng thái phiên bản đã nhập

Phiên bản `19.32.2`: 141/141 CSV đã giải mã thành công; 287.404 dòng được giữ lại sau khi loại riêng các trường tham chiếu 3D; 17/17 SCINDEX đã giải mã thành công với 11.749 bản ghi GlobalID. Tệp `assets.scdb` vẫn chưa được diễn giải. Báo cáo `coverage.json` và `global-id-index/manifest.json` ghi số GlobalID duy nhất, số tham chiếu, và mọi phần còn chưa xử lý. Chưa tuyên bố đủ 100% cho đến khi `assets.scdb` và quan hệ asset 2D còn lại được kiểm tra.