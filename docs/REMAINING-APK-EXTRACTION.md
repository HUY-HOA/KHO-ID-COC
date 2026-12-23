# Kế hoạch hoàn tất truy xuất APK — CoC ID LIO

**Ngày ghi nhận:** 23/12/2026  
**Kho gốc:** `HUY-HOA/KHO-ID-COC`, nhánh `main`  
**APK đang kiểm kê:** `clash-of-clans-19.32.4.apk`  
**Fingerprint dữ liệu:** `19.32.2`  
**SHA-256 APK:** `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`

## Mục tiêu đã chốt

Hoàn tất tối đa việc truy xuất, giải mã, lập chỉ mục và xác minh dữ liệu có thể lấy từ đúng APK trên. Chỉ dùng bằng chứng từ APK và dữ liệu dẫn xuất có provenance của APK. Không nhập GlobalID, tên, ảnh, âm thanh hoặc mô hình từ Wiki, Fandom, repository cộng đồng, private server hay dump bên thứ ba vào catalog APK chuẩn.

Mọi binary phải giữ nguyên nguồn, đường dẫn, kích thước và SHA-256. Không sửa file nguồn SC/SCTX/GLB/SCINDEX. Không dùng fuzzy match, so tên gần giống, basename-only hoặc phỏng đoán để lấp mapping.

## Trạng thái nền đã kiểm tra lại

- 6.136/6.136 mục APK ZIP đã được hạch toán.
- 144/144 CSV đã giải mã, 297.727 dòng.
- 21/21 SCINDEX đã giải mã, 45.069 dòng.
- 22/22 binary index được pipeline hiện hành giải mã; không còn index thất bại.
- 14.014 GlobalID duy nhất và 17.080 dòng tham chiếu GlobalID.
- 11.187 asset records; 5.884 record có binary lưu.
- 14.170 liên kết tài nguyên: 14.167 matched, 3 unresolved.
- Catalog coverage tổng thể vẫn `partial`.

Hạch toán đủ file entry trong APK ZIP không đồng nghĩa mọi binary đều đã giải mã ngữ nghĩa, mọi artwork đã có mapping, hoặc dữ liệu server-delivered đã có trong APK.

## Danh sách việc còn lại

| Ưu tiên | Hạng mục | Baseline đã xác nhận | Việc phải làm |
|---|---|---|---|
| 1 | Âm thanh | 3.420 dòng sound; 1.681 file audio đã trích xuất; 1.739 đường dẫn chưa có trong asset map | Đối chiếu exact với toàn bộ audio manifest, xác minh SHA-256 các file đã lưu, báo cáo rõ phần không có file trong APK |
| 2 | Texture của SWF | 781 khóa 128-bit đang opaque | Kiểm tra các namespace/UUID/source index bằng phép nối exact; giữ opaque nếu không có quan hệ nguồn chứng minh |
| 3 | SWF và giao diện | 803 bản ghi SWF; 341 binary có trong APK; 462 không có binary trong snapshot APK | Tìm exact relation trong APK/attachment inventory; xác định những bundle không thể trích từ APK này |
| 4 | Movie-clip/hoạt ảnh | 26.675 dòng; 17.872 thuộc bundle đã lưu; 8.803 phụ thuộc bundle chưa lưu | Phân loại theo bundle, không xuất nội dung giả khi binary cha vắng |
| 5 | 3D | 1.472 tham chiếu; 215 binary được xác minh; 1.257 metadata-only | Rà dependency, texture, vật liệu, rig, animation và phạm vi có binary thực |
| 6 | Artwork 2D/3D | 1.826 danh tính, 2.161 asset records, 0 mapping VERIFIED; 857 danh tính chưa có candidate link | Giải mã enum/Base nếu có bằng chứng APK; review hình ảnh và mapping đúng đối tượng/cấp độ; không tự gán |
| 7 | 3 tham chiếu mơ hồ | `OverrideExportNameBase` ở row 1964, 1966, 1968 | Tìm bằng chứng phân biệt `sc/building_bases.sc` và `sc/buildings.sc`; nếu không có thì giữ unresolved |
| 8 | Payload không rõ định dạng | `assets/khbieklakjmh.dat`, 529.137 bytes, đã bảo toàn | Chỉ phân tích định dạng hợp lệ; không giải mã trái phép, không lấy khóa/secret, không đưa vào ID index nếu chưa hiểu |
| 9 | Renderer/preview | 945 SCTX đã qua kiểm tra cấu trúc/payload; 422 GLB đã giải mã metadata | Kiểm tra preview, dependency và renderer Android thực tế; không nhầm structural validation với render-ready |

## Kết quả rà soát bổ sung ngày 23/12/2026

### Âm thanh

Đã đối chiếu 3.420 dòng `sound` với:
- `media-assets/attachments-manifest.json` (1.681 audio attachments).
- `registry-assets/manifest.json` (31 file category audio).

So khớp theo đường dẫn tương đối đầy đủ, phân biệt chữ hoa/thường và chỉ bỏ hậu tố audio khi định dạng manifest lưu path không có phần mở rộng. Không dùng basename-only hoặc tên gần giống. Kết quả đối chiếu trực tiếp: 1.681 dòng khớp tệp đã trích; 1.739 đường dẫn không có tệp trùng exact trong hai audio inventory; không tìm thấy tệp audio bổ sung nào để khôi phục 1.739 đường dẫn đó. Các dòng SCINDEX và khóa 128-bit vẫn phải giữ lại làm metadata/provenance.

Đã thêm công cụ kiểm toán chuyên biệt và regression tests trên nhánh công việc này. CI phải xác minh thêm mọi file audio đã lưu đúng size/SHA-256 trước khi chấp nhận kết quả.

### Texture

Đã thử nối exact 781 `source_key_hex` với toàn bộ 6.515 UUID đã lập chỉ mục sau khi chuẩn hóa 32 ký tự hex thành dạng không dấu gạch. Kết quả: **0 exact UUID matches**. Phép thử này không chứng minh khóa texture không có quan hệ với asset khác; chỉ xác nhận không thể coi khóa đó là UUID trong namespace UUID hiện tại. Cần tiếp tục tìm schema/field relation trong APK. Không đổi trạng thái `opaque_unmapped`.

## Quy tắc kết thúc từng hạng mục

Một hạng mục chỉ được đóng khi đạt một trong các kết quả có bằng chứng:
1. **Đã trích xuất:** binary thực có trong kho, đúng size/SHA-256 và có provenance.
2. **Đã giải mã:** parser/decoder hiểu cấu trúc; có test và report; giữ nguyên binary gốc.
3. **Đã nối chính xác:** exact source row/key/path/UUID/container chứng minh quan hệ; mapping được validator chấp nhận.
4. **Không có trong APK này:** kiểm kê ZIP/attachment/source manifest đã đủ và không có binary; giữ metadata + trạng thái thiếu, không tìm thay thế ở nguồn ngoài.
5. **Chưa thể giải quyết:** thiếu schema/bằng chứng hoặc có nhiều ứng viên; giữ `opaque`/`unresolved` và ghi rõ câu hỏi còn mở.

Không dùng “đã hạch toán 100% APK ZIP” để tuyên bố “100% dữ liệu game đã giải mã”.

## Thứ tự thực hiện

1. Hoàn tất audit âm thanh, test size/SHA-256 và đóng nhóm thiếu file bằng bằng chứng.
2. Điều tra texture keys, SWF và movie-clip theo exact source relation.
3. Hoàn thiện dependency 3D có thể chứng minh từ APK.
4. Giải mã Base/enum và review artwork; chỉ tạo mapping sau khi có bằng chứng.
5. Xem xét ba tham chiếu Town Hall và tệp DAT.
6. Chạy kiểm thử đọc/preview/render ở phạm vi phù hợp.
7. Cập nhật `docs/CURRENT-STATUS.md` và danh mục tiếng Việt sau từng nhóm được xác minh.

## Giới hạn thao tác

- Mỗi phần nhỏ có test mục tiêu; không chạy build/workflow hàng loạt.
- Không BUILD APK ứng dụng trừ khi người dùng gửi đúng lệnh `BUILD APK`.
- Không deploy production/website và không bật hạ tầng live nếu chưa được cho phép.
- GitHub `HUY-HOA/KHO-ID-COC` là kho dữ liệu gốc; không thêm Cloudflare làm kho trung gian.
- Không xóa hoặc ghi đè dữ liệu cũ để làm đẹp số liệu.
