# Xuất bản CoC ID LIO bằng GitHub Pages

## Mục tiêu

PWA được xuất bản từ `docs/community/` trên GitHub Pages. Dữ liệu catalog và các asset được đọc trực tiếp từ GitHub Raw theo SDK; workflow này không thêm Cloudflare Worker, KV, D1, R2 hoặc API proxy.

## Cấu hình bắt buộc một lần

Chủ repository cần mở:

1. `Settings` → `Pages`.
2. Trong `Build and deployment`, chọn `Source = GitHub Actions`.

Sau khi chọn và lưu, GitHub Pages mới có cấu hình hosting. Workflow vẫn **không tự xuất bản** cho tới khi chủ repository chủ động thêm repository variable `COC_ID_LIO_PWA_RELEASE_APPROVED=true` trong `Settings → Secrets and variables → Actions → Variables`, sau khi hoàn tất rights review và duyệt allowlist. Không lưu quyết định này bằng secret/token; đây là cờ phê duyệt công khai trong cấu hình repository. Khi cờ chưa được đặt đúng chuỗi `true`, job deploy sẽ bị bỏ qua kể cả khi workflow chạy trên `main` hoặc được chạy thủ công. Có thể chạy lại thủ công ở tab `Actions` bằng `Run workflow` sau khi đã qua các cổng phát hành.

## Nội dung được xuất bản

- `/community/`: PWA CoC ID LIO.
- `/INTEGRATION.md`: hướng dẫn tích hợp.
- `/CURRENT-STATUS.md`: trạng thái kỹ thuật và các giới hạn coverage.
- Trang gốc chuyển hướng tới `/community/`.

Workflow chỉ đóng gói các tệp trên; không publish APK game, không thêm binary nằm ngoài danh mục hiện có và không đưa dữ liệu mới vào catalog.

## Giới hạn và cổng phát hành

- Catalog vẫn có trạng thái `partial`; việc PWA chạy không đồng nghĩa APK extraction đã đủ 100%.
- PWA có thông báo nội dung người hâm mộ và liên kết tới Fan Content Policy của Supercell.
- Giao diện chỉ hiển thị ảnh raster đã lưu để nhận diện; các liên kết tải trực tiếp tới GLB, SC/SCTX, audio và binary game đã bị tắt mặc định.
- Việc tắt nút tải không phải biện pháp kiểm soát truy cập: repository và GitHub Raw vẫn public. Người dùng có thể truy cập các tệp đã công khai qua repository.
- Không merge/bật Pages cho website công khai cho tới khi chủ dự án hoàn thành rights review và xác nhận rõ phạm vi nội dung được phép hiển thị/phân phối. Fan Content Policy không tự động cấp quyền phân phối mọi binary APK đã trích xuất.
- Không build APK Android hoặc phát hành Discord bot từ workflow này.
- PR/workflow chỉ chuẩn bị hosting tĩnh; URL Pages chỉ được xác nhận sau khi chủ repository bật `Settings → Pages → Source = GitHub Actions` và workflow deploy thành công.

## Đồng bộ nhánh — 26/12/2026

Nhánh triển khai đã được đồng bộ với `main` hiện hành bằng merge commit hai parent; các thay đổi Pages vẫn chỉ nằm trong PR #15. Việc đồng bộ không bật Pages, không publish URL và không thay đổi trạng thái quyền phân phối. Chạy lại contract tests trên commit PR sau đồng bộ trước khi xem xét merge.
