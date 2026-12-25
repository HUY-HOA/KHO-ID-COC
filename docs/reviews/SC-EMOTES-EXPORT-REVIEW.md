# Review SC v6 — Emotes

**Ngày:** 23/12/2026  
**Kho:** `HUY-HOA/KHO-ID-COC`  
**Nhánh:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Fingerprint:** `19.32.2`

## Phạm vi

Container duy nhất: `attachment-assets/files/sc/emotes.sc`.

Crosswalk có 40 source references trong bảng logic emotes. Các dòng nguồn quy về 35 ExportName duy nhất; vì vậy số export render được không bằng số dòng nguồn. Bộ preview chỉ chọn export bằng exact container path + source ExportName.

## Kết quả

Workflow [51338714986](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51338714986) — **SUCCESS**.

| Kiểm tra | Kết quả |
|---|---:|
| Container được chọn | 1 |
| Size + SHA-256 | 1/1 hợp lệ |
| SC v6 parse | 1/1 |
| Dòng tham chiếu nguồn | 40 |
| Export duy nhất yêu cầu | 35 |
| Export tìm thấy và render | 35/35 |
| Khung hình mẫu | 95 |
| Contact sheet | 4 |
| Export thiếu | 0 |
| Dependency bị chặn | 0 |
| Lỗi parse/render | 0 |
| Sửa binary gốc | Không |
| Mapping artwork tự tạo | 0 |
| Runtime approval thay đổi | Không |

Tất cả strict checks đều PASS. Không có dependency bị chặn, không có render failure và không có partial render.

## Artifact

[sc-emotes-globalid-preview-28214ba915dc91535483bb0ad36393ce7b219c6b.zip](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51338714986/artifacts/17665350927)

Gói gồm 4 contact sheets và JSON report; hết hạn **06/01/2027**.

## Giới hạn

Đây là preview offline SC-Studio và bằng chứng parse/render kỹ thuật. Chưa duyệt trực quan từng emote trong từng context sử dụng; không đồng nghĩa mapping GlobalID-to-artwork đã VERIFIED hoặc Android/game renderer đã được kiểm thử. Giữ nguyên registry, source SC/SCTX và runtime approval.

## Bước tiếp theo

Kiểm tra riêng `sc/buildings2.sc` (28 source references có GlobalID trực tiếp), không gộp với các container khác.
