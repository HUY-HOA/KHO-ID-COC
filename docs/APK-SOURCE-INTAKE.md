# Quy trình nạp APK nguồn có kiểm soát

## Mục tiêu

Workflow `.github/workflows/build-apk-asset-catalog.yml` nhận một APK Android được chủ dự án cho phép sử dụng, kiểm tra nguồn gốc và tạo catalog versioned. Workflow không còn tải mặc định APK 19.32.4 từ kho lịch sử.

Nguồn APK nên đặt trong **GitHub repository riêng tư** do chủ dự án kiểm soát, dưới dạng một GitHub Release asset. Không tải APK game vào kho công khai KHO-ID-COC chỉ để chạy pipeline.

## Chuẩn bị nguồn

1. Đưa APK hợp pháp được phép dùng vào một GitHub Release của repository nguồn riêng tư.
2. Ghi lại tag Release, tên asset `.apk`, SHA-256 tính trực tiếp từ file, versionName và game-data fingerprint bên trong APK.
3. Xác định versionCode và signing-certificate SHA-256 bằng nguồn tin cậy hoặc từ APK chính chủ đã xác minh. SHA từ một trang mirror không tự chứng minh nguồn gốc.
4. Tạo fine-grained personal access token chỉ có quyền **Contents: Read-only** trên repository chứa APK. Lưu token dưới dạng repository secret `SOURCE_APK_ACCESS_TOKEN` trong KHO-ID-COC. Không dùng token có quyền ghi.
5. Không nhập/publish nếu chưa hoàn thành quyền sử dụng và phạm vi dữ liệu được phép đưa vào kho.

## Chạy kiểm toán nguồn

Mở Actions → **Build APK-derived Clash of Clans ID catalog (2D + 3D)** → Run workflow trên nhánh `main`.

Nhập đầy đủ:
- `source_repository`: `OWNER/PRIVATE-APK-REPOSITORY` (hiện giới hạn owner HUY-HOA).
- `source_release_tag`: tag Release chính xác.
- `source_apk_asset_name`: tên file asset chính xác, kết thúc bằng `.apk`.
- `apk_build_version`: versionName, ví dụ `19.32.21`.
- `expected_game_data_fingerprint`: fingerprint dữ liệu nhúng đã xác minh, không được tự suy diễn từ versionName.
- `expected_sha256`: SHA-256 64 ký tự của APK.
- `expected_version_code`: nên nhập khi có giá trị đối chiếu đáng tin cậy. Có thể bỏ trống khi chỉ chạy kiểm toán nguồn.
- `publish_to_main`: để **false** cho lần kiểm toán đầu tiên.

Workflow xác minh SHA-256, ZIP integrity, package name `com.supercell.clashofclans`, versionName, versionCode hợp lệ, chữ ký APK và fingerprint được giải mã. Workflow sau đó chạy các validator catalog, source accounting, asset map, SCDB, SCINDEX, 2D/3D, artwork registry và mapping candidates. Báo cáo nhỏ `.work/source-intake-validation.json` được tải lên như Actions artifact; file APK không được tải lên thành artifact.

## Phát hành catalog sau khi kiểm toán

Mặc định workflow chỉ xác minh và tạo report; `data/latest.json` không bị đổi.

Chỉ khi quyền sử dụng/allowlist và review catalog hoàn tất, chủ repository mới:
1. Đặt repository variable `COC_ID_LIO_CATALOG_PUBLISH_APPROVED=true` trong Settings → Secrets and variables → Actions → Variables.
2. Chạy workflow lại với APK nguồn đã duyệt và đặt `publish_to_main=true`.

Cả input và repository variable phải là `true`; thiếu một trong hai, workflow không ghi versioned output hoặc di chuyển `data/latest.json`. Không bật gate chỉ để thử nghiệm. Mỗi fingerprint mới giữ thư mục riêng. Khi fingerprint chưa từng có, workflow tạo item identity registry mới từ dữ liệu logic trực tiếp; không sao chép mapping đã duyệt từ fingerprint khác. Nếu không có bằng chứng Base từ chính fingerprint mới, Base vẫn là `UNKNOWN`.

## Giới hạn

- Kiểm tra chữ ký chỉ chứng minh chữ ký của file có thể xác minh; nó không tự xác định signer nào là nguồn chính thức. Khi phát hành, workflow yêu cầu certificate SHA-256 được đối chiếu với giá trị đã xác minh độc lập.
- Nếu APK không chứa CSV/logic/fingerprint đủ để tạo catalog, workflow dừng ở kiểm tra fingerprint; không tạo catalog ID giả.
- Asset không có trong APK vẫn unresolved/metadata-only. Pipeline không tải ngẫu nhiên asset, không fuzzy-match và không tự nâng candidate artwork thành VERIFIED.
- Pass của CI không đồng nghĩa quyền phân phối tài sản game đã được cấp.
- PWA có cổng phát hành riêng `COC_ID_LIO_PWA_RELEASE_APPROVED=true`; không thay thế gate catalog này.