# Clash of Clans — ID Archive

Kho lưu trữ ID Clash of Clans theo phiên bản, lấy từ gói dữ liệu APK/asset package của game. Catalog chính không trộn ID từ Wiki, Fandom, kho cộng đồng hoặc private server.

## Phạm vi dữ liệu

- ID công trình, quân, anh hùng, thú cưng, phép, bẫy, skin, trang bị, chướng ngại vật, vật trang trí, tài nguyên, hiệu ứng, projectile, Clan Capital và các bảng logic khác.
- Bản dịch và TID đa ngôn ngữ.
- GlobalID, TID, tên nội bộ, ExportName, đường dẫn tài nguyên, Icon, UUID, ShortID và các khóa tham chiếu. Mỗi giá trị giữ nguyên tên trường và bảng nguồn để không nhầm các loại ID.
- Chỉ lập catalog 2D. Bảng/tệp 3D chuyên biệt bị loại; trong bảng hỗn hợp, trường mô hình/texture 3D và payload 3D bị loại khỏi chỉ mục 2D, nhưng hàng dữ liệu, GlobalID và biểu tượng 2D vẫn được giữ khi phù hợp.

## Cấu trúc

- `data/generated/<game-version>/tables/`: JSON đầy đủ theo từng bảng CSV.
- `data/generated/<game-version>/all-id-records/`: danh mục bản ghi ID chia nhỏ theo bảng.
- `data/generated/<game-version>/id-index/`: chỉ mục TID, tên, đường dẫn và các trường định danh, luôn kèm tên trường/bảng nguồn.
- `data/generated/<game-version>/binary-indexes/`: bản giải nén của 17 SCINDEX và assets.scdb, kèm trạng thái xử lý.
- `data/generated/<game-version>/scindex-catalog/`: dữ liệu hàng và GlobalID trích từ 17 SCINDEX.
- `data/generated/<game-version>/assets-scdb/tables/`: dữ liệu SQLite từ assets.scdb, theo từng bảng và từng phần.
- `data/generated/<game-version>/assets-scdb/shortid-index/`: ShortID của asset 2D, liên kết với path, tên tệp, UUID và assetType.
- `data/generated/<game-version>/global-id-index/`: GlobalID duy nhất đã gộp trùng, liên kết về các hàng CSV/SCINDEX tương ứng.
- `coverage.json` và `source-manifest.json`: độ bao phủ, phiên bản game, fingerprint, hash nguồn, lỗi và phần chưa phân loại.

## Nguồn đầu vào hiện tại

- Repository nguồn: `HUY-HOA/COC-LIO`
- File: `Dữ liệu game.zip`
- Git blob SHA: `7f863377ff910f70fc3f6bd9b56ceca992700662`
- SHA-256: `7831184799ad18cce01e35a20236695c068f43bdb008c7b6219ce7aad0b77e45`
- Phiên bản fingerprint: `19.32.2`

## Quy tắc nguồn và độ tin cậy

1. Catalog chính chỉ lấy từ dữ liệu game/APK do người dùng cung cấp.
2. Không nhập ID cộng đồng vào catalog chính.
3. Bộ giải mã bên ngoài chỉ dùng để giải nén/diễn giải cấu trúc; mọi kết quả phải giữ nguồn gốc file, bảng và dòng.
4. Không gộp các phiên bản game; mỗi phiên bản có fingerprint và thư mục riêng.
5. Không gọi ShortID, UUID, TID hoặc tên nội bộ là GlobalID.
6. Không tuyên bố 100% mọi ID tồn tại trong game, mọi phiên bản lịch sử hoặc dữ liệu máy chủ động. Phạm vi xác minh ở đây là các bảng và chỉ mục có trong gói APK/asset package phiên bản 19.32.2 đã cung cấp.

## Cập nhật tự động

GitHub Actions tải gói nguồn, giải mã bảng CSV, lọc trường 3D khỏi catalog 2D, phân tích SCINDEX và SQLite, chia tệp lớn thành các phần nhỏ, rồi cập nhật dữ liệu. Khi có APK/gói game phiên bản mới, thay gói nguồn trong COC-LIO; workflow sẽ tạo catalog theo fingerprint mới mà không ghi đè phiên bản cũ.

## Trạng thái phiên bản 19.32.2

- CSV: **141/141 bảng giải mã thành công**, 287.404 dòng được giữ lại; không có bảng CSV lỗi.
- SCINDEX: **17/17 tệp giải mã thành công**, trích 11.749 tham chiếu GlobalID.
- assets.scdb: SQLite **1 bảng, 6.515 hàng**; 16.493 trường định danh/tham chiếu được lập chỉ mục.
- Asset ShortID 2D: **357 giá trị duy nhất**, lưu riêng và liên kết với asset path/filename/UUID/type.
- GlobalID: **12.373 giá trị duy nhất**, 13.798 tham chiếu về nguồn CSV/SCINDEX.
- Binary: **18/18 nguồn được giải mã**, 0 nguồn còn unparsed, 0 lỗi trong báo cáo coverage.
- 3D: 6 bảng/tệp 3D chuyên biệt bị loại; trường/đường dẫn/payload 3D trong bảng hỗn hợp được lọc khỏi catalog 2D. Các hàng hỗn hợp vẫn được giữ để bảo toàn ID và metadata không phải 3D.

Đây là catalog cấu trúc lớn nhất có thể xác minh từ gói 19.32.2 hiện có. Nó chưa chứng minh rằng mọi ID ẩn trong các blob nhị phân chưa diễn giải, ID động trên máy chủ hoặc ID của các phiên bản trước đều đã được trích xuất.
