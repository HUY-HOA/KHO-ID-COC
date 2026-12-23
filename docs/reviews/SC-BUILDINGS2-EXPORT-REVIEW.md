# Review SC v6 — Second building bundle (buildings2)

**Ngày:** 23/12/2026  
**Kho:** `HUY-HOA/KHO-ID-COC`  
**Nhánh:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Fingerprint:** `19.32.2`

## Phạm vi

Container duy nhất: `attachment-assets/files/sc/buildings2.sc`.

Logic crosswalk có 28 source rows chứa GlobalID trực tiếp. Các source rows trỏ đến 27 ExportName duy nhất trong container; bộ preview chọn đúng 27 export đó theo exact container + source evidence.

## Kết quả

Workflow [51339085241](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51339085241) — **SUCCESS**.

| Kiểm tra | Kết quả |
|---|---:|
| Container được chọn | 1 |
| Size + SHA-256 | 1/1 hợp lệ |
| SC v6 parse | 1/1 |
| Source rows có GlobalID | 28 |
| ExportName duy nhất yêu cầu | 27 |
| Export tìm thấy và render | 27/27 |
| Khung hình mẫu | 45 |
| Contact sheet | 2 |
| Export thiếu | 0 |
| Dependency bị chặn | 0 |
| Lỗi parse/render | 0 |
| Sửa binary nguồn | Không |
| Artwork mapping được tạo | 0 |
| Runtime approval thay đổi | Không |

Strict checks đều PASS; không có export bị thiếu, dependency bị chặn hoặc resource render failure.

## Artifact

[sc-buildings2-globalid-preview-15ada80aa9840a7e48e43907d862a6847aa2e669.zip](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51339085241/artifacts/17663694285)

Gói gồm 2 contact sheets và JSON report; hết hạn **06/01/2027**.

## Giới hạn

Đây là parse/render preview offline của SC v6. Nó không tự xác minh artwork tương ứng đúng Base/role/level/form, không thay đổi trạng thái `NEEDS_REVIEW`, và không chứng minh renderer Android/Titan Engine hoạt động. Source SC/SCTX và canonical artwork registry không bị sửa.

## Bước tiếp theo

Kiểm tra riêng `sc/ui_cc.sc` (9 GlobalID references theo direct source crosswalk). Sau đó chọn tiếp các container nhỏ có direct GlobalID evidence; các container lớn như `sc/ui.sc` phải chia theo phạm vi hẹp.
