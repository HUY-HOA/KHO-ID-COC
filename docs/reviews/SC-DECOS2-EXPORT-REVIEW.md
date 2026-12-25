# Review SC v6 — Village obstacles (decos2)

**Ngày:** 23/12/2026  
**Kho:** `HUY-HOA/KHO-ID-COC`  
**Nhánh:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Fingerprint:** `19.32.2`

## Phạm vi

Container duy nhất được kiểm tra: `attachment-assets/files/sc/decos2.sc`.

Crosswalk APK có 28 dòng tham chiếu GlobalID trực tiếp đến container này. Chỉ dùng source path, GlobalID và ExportName từ crosswalk; không dò tên gần giống.

## Kết quả

Workflow [51338118523](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51338118523) — **SUCCESS**.

| Kiểm tra | Kết quả |
|---|---:|
| Container SC được chọn | 1 |
| Size + SHA-256 hợp lệ | 1/1 |
| SC v6 parse thành công | 1/1 |
| Dòng GlobalID source | 28 |
| Export duy nhất yêu cầu | 28 |
| Export tìm thấy và render | 28/28 |
| Khung hình mẫu | 68 |
| Contact sheet | 3 |
| Export thiếu | 0 |
| Dependency bị chặn | 0 |
| Lỗi parse/render | 0 |
| Sửa binary nguồn | Không |
| Mapping artwork được tự tạo | 0 |
| Runtime approval thay đổi | Không |

Tất cả điều kiện kiểm tra strict trong workflow đều là `true`. Dependency status: `EXACT_EXTERNAL_TEXTURES_VERIFIED`; preview status: `PREVIEW_BUILT`.

## Artifact

[sc-decos2-globalid-preview-2ddd2cd34cdb2141442ed6a791f68d090f54d4d3.zip](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51338118523/artifacts/17664581861)

Gói có 3 contact sheets và JSON report; hết hạn **06/01/2027**.

## Giới hạn

Kết quả chứng minh container có thể parse/render trong preview SC-Studio offline với dependency chính xác. Đây không phải runtime renderer của game hoặc Android. Bản preview chưa được duyệt trực quan tại từng GlobalID trong phiên này; vì vậy mọi candidate vẫn `NEEDS_REVIEW`. Không gán Base/role/level/form, không thay registry canonical và không sửa SC/SCTX nguồn.

## Hạng mục tiếp theo

Kiểm tra riêng `sc/emotes.sc` (40 tham chiếu GlobalID), sau đó `sc/buildings2.sc` (28 tham chiếu GlobalID). Giữ nguyên nguyên tắc một container mỗi workflow.
