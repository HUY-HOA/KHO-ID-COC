# Review SC v6 — Clan Capital UI (ui_cc)

**Ngày:** 23/12/2026  
**Kho:** `HUY-HOA/KHO-ID-COC`  
**Nhánh:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Fingerprint:** `19.32.2`

## Phạm vi

Container duy nhất: `attachment-assets/files/sc/ui_cc.sc`.

Crosswalk ghi nhận 9 source rows có GlobalID trực tiếp, nhưng cả 9 dòng cùng quy về 1 ExportName duy nhất trong container. Vì vậy preview yêu cầu và render 1 export, không phải 9 hình khác nhau.

## Kết quả

Workflow [51339384394](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51339384394) — **SUCCESS**.

| Kiểm tra | Kết quả |
|---|---:|
| Container được chọn | 1 |
| Size + SHA-256 | 1/1 hợp lệ |
| SC v6 parse | 1/1 |
| Source rows có GlobalID | 9 |
| Export duy nhất yêu cầu | 1 |
| Export tìm thấy và render | 1/1 |
| Khung hình mẫu | 1 |
| Contact sheet | 1 |
| Export thiếu | 0 |
| Dependency bị chặn | 0 |
| Lỗi parse/render | 0 |
| Sửa binary nguồn | Không |
| Artwork mapping được tạo | 0 |
| Runtime approval thay đổi | Không |

Dependency status: `EXACT_EXTERNAL_TEXTURES_VERIFIED`; preview status: `PREVIEW_BUILT`. Strict checks đều PASS.


## Kiểm tra contact sheet bằng mắt — 23/12/2026

Đã mở artifact contact sheet của run #51339384394 (1 trang, 1 resource). Thumbnail `generic_district_icon` hiển thị được dưới dạng biểu tượng isometric nhỏ trên đế tối; không thấy dấu hiệu hỏng ảnh rõ ràng ở mức thumbnail.

Đánh giá này chỉ xác nhận ảnh preview có nội dung hiển thị. Kích thước thumbnail nhỏ và renderer là SC-Studio offline, không phải Titan Engine; chưa đủ để chứng minh hình đúng với từng khu vực trong game hoặc xác nhận vai trò/Base/level. Canonical artwork mapping tiếp tục giữ nguyên trạng thái chưa VERIFIED.


## Artifact

[sc-ui-cc-globalid-preview-d028f933aa0683d7807212afe43b82b31d256a0a.zip](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51339384394/artifacts/17666005514)

Gói gồm một contact sheet và JSON report; hết hạn **06/01/2027**.

## Giới hạn

Kết quả xác nhận export có thể parse/render trong preview ngoại tuyến. Chưa duyệt artwork theo Base/role/level/form; không thay đổi canonical mapping, `NEEDS_REVIEW` hoặc runtime approval. Không chứng minh renderer Android/game runtime.

## Bước tiếp theo

Các container nhỏ có direct GlobalID evidence đã được preview riêng: `decos_cc.sc`, `decos2.sc`, `emotes.sc`, `buildings2.sc` và `ui_cc.sc`. Nhóm lớn `ui.sc` (215 source references) cần chia thành các đợt preview hẹp, giữ exact source evidence và không render hàng loạt toàn bộ một lần.
