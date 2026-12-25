# Review SC v6 — Main UI icons, spells and trap illustrations (ui.sc)

**Ngày kiểm tra trực quan:** 23/12/2026  
**Repository:** `HUY-HOA/KHO-ID-COC`  
**Nhánh:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`

## Phạm vi và source evidence

Container duy nhất: `attachment-assets/files/sc/ui.sc`.

Báo cáo exact-source crosswalk từ workflow #48731836905 ghi nhận:
- 215 source rows có GlobalID trực tiếp, tương ứng 215 GlobalID duy nhất.
- 152 ExportName duy nhất; nhiều item dùng chung một export nên không được hiểu là 215 ảnh khác nhau.
- 202 source rows sử dụng `IconSWF`; 13 source rows sử dụng `BigPictureSWF`.
- Theo bảng nguồn: `logic/characters` 165 rows, `logic/spells` 39 rows, `logic/traps` 11 rows.

Mỗi evidence row được nối bằng exact tuple (SC path, ExportName) và giữ source table/row/field, GlobalID, assetdata movie-clip row/key và asset-map key. Không dùng fuzzy matching.

## Kết quả parse, dependency và render

Workflow [48731836905](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/48731836905) — **SUCCESS**.

| Kiểm tra | Kết quả |
|---|---:|
| Container SC v6 được kiểm tra trong đợt header audit | 342/342 |
| Container được chọn cho preview | 1 (`ui.sc`) |
| Size + SHA-256 | Hợp lệ |
| SC v6 parse | Thành công |
| Direct GlobalID source rows | 215 |
| Unique GlobalIDs | 215 |
| Unique ExportNames yêu cầu | 152 |
| Export tìm thấy | 152/152 |
| Export render | 152/152 |
| Contact sheets | 6 |
| External SCTX dependencies | Exact path/size/SHA-256 verified |
| Parse failure cho container này | 0 |
| Dependency-blocked container | 0 |
| Render failure cho container này | 0 |

Thông tin binary lấy từ report: size **2.875.580 bytes**; SHA-256 được lưu trong report workflow, không thay đổi source SC.

## Kiểm tra contact sheets bằng mắt

Đã mở và kiểm tra đủ 6 contact sheets của `ui.sc`:
- Sheet 1–4: icon quân lính, siege machines, squad icons và nhiều troop variations.
- Sheet 5–6: hình minh họa bẫy và icon phép thuật.
- Các export có nội dung hình hiển thị, không thấy ô preview lỗi decode hoặc ảnh trống ngoài vùng contact sheet không sử dụng.
- Có các export ký hiệu chữ `A` và `B` (`icon_unit_a`, `icon_unit_b`); giữ chúng như export riêng có bằng chứng, không suy diễn đó là hình chân dung đơn vị hoặc xóa khỏi catalog.

## Giới hạn và trạng thái mapping

Đây là preview ngoại tuyến bằng SC-Studio, không phải Titan Engine và không phải kiểm thử renderer Android. Contact sheet xác nhận tài nguyên đã parse/render được trong công cụ preview; không tự chứng minh ảnh đó là artwork chính thức cho từng item, không suy luận Base/role/level/form từ hình, và không chứng minh model/SWF dependency khác đã hoàn chỉnh.

Không tạo hoặc sửa canonical artwork mappings; không thay đổi trạng thái `NEEDS_REVIEW`, `VERIFIED` hay runtime approval. Giữ source SC/SCTX nguyên trạng.

## Artifact

Artifact tổng hợp: [active-catalog-consistency-audit](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/48731836905) (artifact ID `16495223083`; có các contact sheets `sc6-0321-ui/contact-sheets/sc6-contact-sheet-001.png` đến `006.png`).

## Kết luận

Nhóm `ui.sc` đã hoàn tất ở mức exact-source crosswalk + SC v6 parse + external dependency verification + 152/152 preview render + kiểm tra trực quan contact sheets. Artwork item mapping và runtime rendering vẫn chưa được phê duyệt; các hạng mục đó tiếp tục thuộc danh sách còn thiếu chung.
