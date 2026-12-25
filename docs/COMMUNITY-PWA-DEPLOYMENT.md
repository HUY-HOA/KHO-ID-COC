# Xuất bản CoC ID LIO bằng GitHub Pages

## Mục tiêu

PWA được xuất bản từ `docs/community/` trên GitHub Pages. Dữ liệu catalog và các asset được đọc trực tiếp từ GitHub Raw theo SDK; workflow này không thêm Cloudflare Worker, KV, D1, R2 hoặc API proxy.

## Cấu hình bắt buộc một lần

Chủ repository cần mở:

1. `Settings` → `Pages`.
2. Trong `Build and deployment`, chọn `Source = GitHub Actions`.

Sau khi chọn và lưu, workflow `Deploy community PWA to GitHub Pages` sẽ tự xuất bản khi thay đổi PWA trên `main`. Có thể chạy lại thủ công ở tab `Actions` bằng `Run workflow`.

## Nội dung được xuất bản

- `/community/`: PWA CoC ID LIO.
- `/INTEGRATION.md`: hướng dẫn tích hợp.
- `/CURRENT-STATUS.md`: trạng thái kỹ thuật và các giới hạn coverage.
- Trang gốc chuyển hướng tới `/community/`.

Workflow chỉ đóng gói các tệp trên; không publish APK game, không thêm binary nằm ngoài danh mục hiện có và không đưa dữ liệu mới vào catalog.

## Giới hạn

Catalog vẫn có trạng thái `partial`. Việc PWA chạy không đồng nghĩa APK extraction đã đủ 100%, không xác nhận quyền tái phân phối tài nguyên Supercell và không tạo ứng dụng Android hoặc Discord bot hoàn chỉnh.
