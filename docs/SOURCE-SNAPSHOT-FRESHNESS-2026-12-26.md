# Kiểm tra độ mới của snapshot nguồn — 26/12/2026

**Repository:** `HUY-HOA/KHO-ID-COC`  
**Catalog main hiện hành:** APK 19.32.4 / fingerprint 19.32.2  
**Trạng thái:** `SOURCE_UPDATE_REQUIRED` — không tự động đổi catalog pointer.

## Kết luận

Snapshot đang hoạt động trong `data/latest.json` được tạo từ APK build 19.32.4, SHA-256:

`99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`

Release nguồn lịch sử được tham chiếu bởi manifest chỉ có asset APK 19.32.4 (1,077,437,731 bytes), chưa có gói 19.32.21. Vì vậy catalog 19.32.2 không thể được mô tả là dữ liệu mới nhất vào ngày 26/12/2026.

Đối chiếu công khai tại ngày rà soát:

- APKPure ghi nhận Android 19.32.21, build code 190032022, cập nhật 14/12/2026; bản 19.32.4 ghi ngày 16/11/2026. Đây là metadata từ bên phân phối thứ ba, không phải APK do chủ dự án cung cấp.
- BrawlDownload mô tả XAPK Android 19.32.21 là bộ lấy từ Google Play, build code 190032022, ngày 11/12/2026, dung lượng 882,318,463 bytes và SHA-256 `98740c82272fffa8255a693a6ecb2b140967649b55eec5920ce02d80c3abbf61`. Đây là thông tin từ bên thứ ba; checksum và tuyên bố nguồn không thay thế việc kiểm tra gói gốc tại dự án.
- Apple App Store ghi nhận iOS 19.32.24 ngày 16/12/2026 và 19.32.21 ngày 14/12/2026. Phiên bản iOS không được dùng thay thế fingerprint Android.

Nguồn đối chiếu:
- [APKPure — lịch sử Android versions](https://apkpure.net/clash-of-clans-android-app/com.supercell.clashofclans/versions)
- [BrawlDownload — thông tin Android 19.32.21](https://brawldownload.com/en/clash-of-clans/versions/19.32.21/)
- [Apple App Store — version history](https://apps.apple.com/us/app/clash-of-clans/id529479190)
- [GitHub release nguồn đang được manifest tham chiếu](https://github.com/HUY-HOA/COC-LIO/releases/tag/coc-apk-assets)

## Quyết định dữ liệu

1. Giữ nguyên `data/latest.json` và catalog fingerprint 19.32.2. Không được trỏ sang 19.32.21/19.32.24 chỉ dựa trên trang version history.
2. Không đưa checksum/metadata của gói bên thứ ba vào manifest nguồn chính thức. Chúng chỉ là thông tin đối chiếu để đánh dấu việc cập nhật.
3. Chỉ mở một catalog mới sau khi có gói Android gốc do chủ dự án cung cấp hoặc lấy trực tiếp từ nguồn được phép, lưu nguyên gói và xác minh package name, versionCode, signing certificate, kích thước và SHA-256.
4. Sau khi có gói hợp lệ, lập fingerprint mới; chạy lại ZIP accounting, CSV/SCINDEX decode, ID index, asset map, 2D/3D/audio manifests, dependency audit, validators và client smoke tests trước khi thay `data/latest.json`.
5. Không trộn records từ fingerprint 19.32.2 với fingerprint mới. Giữ catalog cũ bất biến để truy xuất lịch sử và so sánh phiên bản.
6. Tiếp tục giữ các binary game-derived trong trạng thái rights review riêng; phát hiện APK mới không đồng nghĩa có quyền tái phân phối tài sản.

## Điều kiện đóng mục này

- [ ] Có gói Android mới từ nguồn được phép và bằng chứng provenance.
- [ ] SHA-256, versionCode, signing certificate và embedded game fingerprint được xác minh.
- [ ] Toàn bộ pipeline extraction chạy xong và có báo cáo chênh lệch so với 19.32.2.
- [ ] ID / asset / 2D / 3D / audio references có trạng thái rõ ràng; không có mapping fuzzy được nâng lên exact.
- [ ] CI validators và client smoke tests PASS.
- [ ] Chủ dự án duyệt catalog pointer mới.

**Trạng thái hiện tại:** Chưa đạt các điều kiện trên. Catalog hiện hành vẫn dùng được như snapshot 19.32.2 đã kiểm toán, nhưng không được quảng bá là bản dữ liệu mới nhất.
