# Clash of Clans — ID Archive

Kho lưu trữ ID Clash of Clans lấy từ dữ liệu game do chủ kho cung cấp, không nhập danh mục ID cộng đồng làm nguồn dữ liệu chính.

## Mục tiêu

- Lưu ID nội bộ và khóa định danh của các bảng dữ liệu Clash of Clans.
- Giữ quan hệ giữa ID, tên nội bộ, TID/tên hiển thị, loại đối tượng, bảng nguồn và các tham chiếu tài nguyên.
- Tách dữ liệu theo fingerprint/phiên bản game; không ghi đè lịch sử.
- Chỉ đưa tài nguyên 2D vào phạm vi ánh xạ artwork. Loại các bảng và tài nguyên 3D/SC3D khỏi catalog 2D.
- Ghi rõ nguồn, phiên bản, fingerprint, SHA của gói đầu vào, bảng đã xử lý và bảng chưa xử lý.

## Nguồn đầu vào hiện tại

Gói dữ liệu được lấy từ kho mã nguồn COC-LIO:

- Repository: `HUY-HOA/COC-LIO`
- Path: `Dữ liệu game.zip`
- Git blob SHA-1: `7f863377ff910f70fc3f6bd9b56ceca992700662`
- Kích thước: 7,212,883 bytes
- Số mục ZIP đã kiểm kê: 172

Gói có các nhóm `logic/`, `csv/`, `localization/`, `assets.scdb` và `fingerprint.json`. Nhiều bảng CSV dùng chữ ký Supercell `Sig:`, vì vậy phải giải nén lớp ZIP và giải mã định dạng Supercell trước khi đọc dữ liệu.

## Quy tắc nguồn

1. Catalog chính chỉ được sinh từ gói game APK/asset package ở nguồn đầu vào nêu trên.
2. Không chép ID từ Clash of Clans Wiki, Fandom, kho GitHub cộng đồng hoặc server riêng vào catalog chính.
3. Công cụ giải mã bên ngoài chỉ được dùng để giải mã byte dữ liệu; chúng không được dùng làm nguồn ID.
4. Mọi bản ghi phải giữ `source_file`, `table`, `row_index` và fingerprint phiên bản.
5. ID chưa xác định hoặc quan hệ ảnh chưa rõ phải được đánh dấu là chưa ánh xạ; không tự đoán.

## Cấu trúc dữ liệu

- `data/generated/<game-version>/tables/`: JSON đã giải mã từ từng bảng nguồn được chọn.
- `data/generated/<game-version>/all-id-records.json`: bản ghi đầy đủ theo từng dòng bảng.
- `data/generated/<game-version>/id-index.json`: chỉ mục các trường ID/key tham chiếu.
- `data/generated/<game-version>/coverage.json`: số liệu kiểm kê, bảng xử lý, bảng loại trừ và lỗi.
- `data/generated/<game-version>/source-manifest.json`: fingerprint và nguồn đầu vào.

Các file sinh tự động sẽ chỉ được coi là hoàn tất sau khi workflow giải mã thành công và báo cáo coverage được kiểm tra.

## Trạng thái ban đầu

Kho mới được tạo và chưa có catalog ID đã giải mã. ZIP hiện có đủ nhiều bảng nguồn để bắt đầu, nhưng các file `Sig:` chưa thể đọc trực tiếp. Không tuyên bố đủ 100% trước khi pipeline giải mã, lập chỉ mục và kiểm tra coverage hoàn tất.

## Giới hạn

Đây là kho dữ liệu do cộng đồng/fan project quản lý, không phải kho do Supercell phát hành hoặc xác nhận. Dữ liệu game và nhãn hiệu thuộc quyền của chủ sở hữu tương ứng. Không lưu mô hình 3D hoặc file SC3D trong catalog 2D.
