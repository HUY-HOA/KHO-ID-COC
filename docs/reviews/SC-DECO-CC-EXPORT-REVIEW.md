# Review SC v6 — Clan Capital obstacles

**Ngày:** 23/12/2026  
**Kho:** `HUY-HOA/KHO-ID-COC`  
**Nhánh:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Fingerprint:** `19.32.2`

## Phạm vi kiểm tra

Chỉ kiểm tra container:

`attachment-assets/files/sc/decos_cc.sc`

Nguồn tham chiếu logic là `logic/capital_obstacles.SWF`. Inventory có 82 dòng nguồn, 82 GlobalID khác nhau và 82 export khớp chính xác. Preview chỉ lấy các export có quan hệ trực tiếp từ source crosswalk; không tìm theo tên gần giống.

## Kết quả GitHub Actions

Workflow: [51292425521](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51292425521) — **SUCCESS**

| Kiểm tra | Kết quả |
|---|---:|
| Container được chọn | 1 |
| SC v6 parse thành công | 1/1 |
| Size + SHA-256 | 1/1 hợp lệ |
| Dòng bằng chứng nguồn | 82 |
| Export yêu cầu | 82 |
| Export tìm thấy và render | 82/82 |
| Khung hình mẫu | 86 |
| Contact sheet | 3 |
| Thiếu export | 0 |
| Dependency texture bị thiếu/chặn | 0 |
| Lỗi parse/render | 0 |
| Sửa binary nguồn | Không |
| Artwork mapping được tạo | 0 |
| Runtime approval thay đổi | Không |

Dependency ngoài được xác minh theo đường dẫn, kích thước và SHA-256 chính xác. Kết quả kỹ thuật: `EXACT_EXTERNAL_TEXTURES_VERIFIED` và `PREVIEW_BUILT`.

## Artifact

[sc-decos-cc-globalid-preview-cba13160b7aba6b315381b0008c4b2193c2decc1.zip](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51292425521/artifacts/17645403106)

Artifact gồm 3 contact sheets và báo cáo JSON; GitHub đặt hạn lưu đến **06/01/2027**.

## Kết luận và giới hạn

- Đã chứng minh 82 export có source reference chính xác trong container Clan Capital obstacle và có thể parse/render bằng SC-Studio preview hiện tại.
- Đây là preview ngoại tuyến, không phải ảnh render từ Titan Engine hoặc kiểm thử runtime Android.
- Chưa hoàn tất duyệt trực quan từng export trong gói artifact. Vì vậy giữ nguyên trạng thái `NEEDS_REVIEW`; không gán artwork vào GlobalID, Base, role, level hoặc form chỉ dựa vào tên hay hình dáng.
- Không chỉnh sửa source SC/SCTX, không thay đổi registry canonical và không thay đổi runtime approval.

## Bước kế tiếp

Ưu tiên tiếp theo là `sc/decos2.sc` — nhóm obstacle village chính, có 28 dòng tham chiếu GlobalID trực tiếp trong inventory. Chỉ chạy sau khi xem xét kết quả batch hiện tại; tiếp đó mới lần lượt kiểm tra `sc/emotes.sc`, `sc/buildings2.sc`, `sc/ui_cc.sc`. Container lớn `sc/ui.sc` (215 dòng GlobalID) sẽ được tách thành nhóm nhỏ, không render hàng loạt một lần.
