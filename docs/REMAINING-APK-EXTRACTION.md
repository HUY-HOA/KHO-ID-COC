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

## Kết quả kiểm tra chuyên sâu và trạng thái đóng/mở — 23/12/2026

### 1. Âm thanh — audit đã PASS

Workflow [51261172709](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51261172709) hoàn tất thành công; regression tests và kiểm tra catalog thật đều PASS. Artifact `apk-sound-reference-availability-audit` có các kết quả:

| Kiểm tra | Kết quả |
|---|---:|
| Sound rows | 3.420 |
| `matched_exact` trong asset-map | 1.681 |
| Binary audio tìm thấy đúng qua asset-map `asset_key=apk-path:<source_path>` và storage pointer | 1.681 |
| Sound refs không có asset-map và không có file exact trong APK audio inventory | 1.739 |
| File audio từ attachment manifest | 1.681 |
| File audio từ registered-asset manifest | 31 |
| Tổng file audio kiểm tra size + SHA-256 | 1.712 |
| File bị thiếu / lỗi kích thước / lỗi SHA-256 | 0 / 0 / 0 |
| Liên kết mơ hồ hoặc asset-map storage mismatch | 0 / 0 |

**Lưu ý về chữ hoa/thường:** một số đường dẫn SCINDEX đã được chuẩn hóa chữ thường, còn tên file vật lý trong manifest giữ nguyên cách viết gốc (ví dụ `ability_chainpants_activate.ogg` so với `Ability_ChainPants_Activate.ogg`). Với 1.681 dòng đã map, audit đi theo đúng `asset_key` và `storage_path` của asset-map, rồi so size/SHA-256 với tệp vật lý; không tự nối bằng tên gần giống. Với 1.739 dòng chưa map, audit chỉ tìm đường dẫn tương đối đầy đủ, phân biệt chữ hoa/thường. Không có file trùng exact trong hai audio inventories.

**Kết luận:** đóng được phần audit và xác minh toàn vẹn âm thanh hiện có. 1.739 sound refs vẫn còn metadata trong SCINDEX nhưng không có tệp tương ứng trong APK/audio inventory đã trích xuất. Không có binary để trích thêm từ snapshot này.

### 2. Texture của SWF — đã kiểm tra các khóa/namespace trực tiếp, vẫn opaque

Đã đối chiếu toàn bộ 781 dòng `swf-texture` với các nguồn APK đã giải mã:
- Cả 781 `key_index` đều có value row tương ứng trong SCINDEX; value table không khai báo trường `path` cho các khóa này.
- Exact compare khóa 128-bit với 6.515 UUID (dạng chuẩn và dạng byte-order kiểm tra) cho 0 match.
- Exact compare với `attachment_id` của các SCTX visual attachments cho 0 match.
- Exact compare `checksum_u64` với 772 giá trị FNV-1a64 mipmap được tính từ SCTX audit cho 0 match.

Những phép kiểm tra trên **không chứng minh khóa không thể có quan hệ nào khác**; chúng chỉ loại trừ các quan hệ exact đã thử. Chưa có schema/field relation trong APK chứng minh khóa thuộc namespace UUID, attachment ID hay mipmap hash. Giữ cả 781 khóa ở trạng thái `opaque_unmapped`; không tự gán vào 781 SCTX chỉ vì số lượng trùng nhau.

### 3. SWF và movie-clip — đã phân biệt binary có/không có trong APK

| Hạng mục | Có binary trong kho APK | Không có binary trong APK snapshot |
|---|---:|---:|
| SWF bundle | 341 | 462 |
| Movie-clip rows | 17.872 thuộc bundle đã lưu | 8.803 thuộc bundle chưa lưu |

803 dòng SWF đã có exact liên kết tới metadata `assets.scdb`; 462 bản ghi chỉ có metadata, cờ nguồn xác nhận không có binary tương ứng trong APK. 8.803 dòng movie-clip vẫn có ExportName/quan hệ bundle trong SCINDEX nhưng bundle cha không được đóng gói trong APK đã cung cấp. Vì vậy các dòng này có thể tra cứu metadata nhưng không thể dựng hình/hoạt ảnh nếu thiếu bundle. Không tạo file thay thế hoặc lấy bundle từ nguồn ngoài.

### 4. Mô hình 3D — đã xác định rõ metadata-only

Báo cáo `3d-assets/logic-3d-asset-links.json` có 1.472 direct source references thuộc 339 GlobalID trong `logic/skins`:
- 215 tham chiếu có binary thực và đã xác minh (49 GLB + 166 SCTX).
- 1.257 tham chiếu có exact UUID/path trong `assets.scdb`, nhưng không có binary trong APK (290 GLB + 967 SCTX); trạng thái `EXACT_METADATA_ONLY`, không có `storagePath`.

**Kết luận:** quan hệ logic → asset metadata đã có; phần 1.257 binary không thể trích từ APK 19.32.4 này vì file không nằm trong APK. 215 binary hiện có vẫn cần đủ dependency/material/renderer nếu muốn hiển thị hoàn chỉnh trên Android. Không tự nhận model đã render được.

### 5. Artwork 2D/3D — có bằng chứng nguồn nhưng chưa được duyệt mapping

- Canonical artwork registry: 1.826 item identities, 2.161 asset records, 0 `VERIFIED` item-to-artwork mappings; 857 identities chưa có candidate link.
- Base evidence audit: 1.826/1.826 source rows đã được đối chiếu với bảng gốc; 0 literal Base candidates, 104 trường hợp chỉ có enum số cần định nghĩa nguồn, 91 chỉ có name/table hints và 1.631 không có bằng chứng Base.
- Báo cáo `2d-assets/sctx-source-links.json` có 50 direct skin-icon references cho 50 GlobalID, 42 scenery icon/thumbnail references cho 23 source records; 25 SCTX được link exact và 1 SCTX (`image/water.sctx`) chưa có source-field match.

Những liên kết trực tiếp này là bằng chứng nguồn để tiếp tục review, **không phải** mapping artwork đã được xác minh trực quan. Không nâng candidate lên VERIFIED nếu chưa xác nhận nội dung ảnh, Base, role, level/form và shared-asset exceptions.

### 6. Ba Town Hall base exports — vẫn unresolved có chủ ý

Đã kiểm tra lại các dòng gốc trong `logic/special_abilities.csv` tại source rows 1964, 1966 và 1968. Cả ba trường `OverrideSWF` đều trống; các `OverrideExportNameBase` lần lượt là `townhall_base`, `townhall_lvl10_base`, `townhall_base`. Các export name có hai container candidates exact (`sc/building_bases.sc` và `sc/buildings.sc`), nhưng source row không chọn container. Không có bằng chứng đủ để quyết định một trong hai. Giữ cả 3 là `unresolved`.

### 7. Payload DAT — bảo toàn, chưa giải mã

`assets/khbieklakjmh.dat` có 529.137 bytes, entropy đo được 7,9993 bit/byte, không có magic signature nhận diện và không có standard-deflate candidate đã xác minh. File gốc vẫn được bảo toàn với SHA-256; chưa giải mã ngữ nghĩa, không thử lấy khóa/secret hoặc vượt cơ chế bảo vệ. Giữ `preserved_unparsed`, không đưa vào ID index.

### 8. Renderer và giới hạn kết thúc

- 945/945 SCTX đã qua kiểm tra cấu trúc/payload và size/hash; đây chưa phải chuyển toàn bộ thành ảnh PNG hoặc kiểm thử renderer Android.
- 422/422 GLB đã qua xác minh binary và giải mã metadata Odin/FLA2; đây chưa phải kiểm thử hiển thị trên Android.
- 137 container SC v6 thuộc đợt info-container audit đã parse/render preview trong các batch trước (115 + 22); trạng thái artwork vẫn NEEDS_REVIEW, không tự tạo mapping.

## Phân loại công việc sau đợt rà soát

**Đã đóng trong phạm vi APK hiện tại:** audit toàn bộ sound inventory; xác minh 1.681 audio binaries; xác minh 5.892 payload hashes; giải mã 144 CSV/21 SCINDEX; exact map 14.167/14.170 references; xác định chính xác các nhóm binary SWF/3D không có trong APK.

**Đã điều tra, nhưng phải giữ metadata/chờ bằng chứng mới:** 781 SWF-texture keys opaque; 3 Town Hall refs ambiguous; 1 DAT payload chưa hiểu; 857 artwork identities chưa có candidate link; các Base enum chưa có định nghĩa nguồn.

**Không thể trích binary từ đúng APK snapshot này:** 1.739 sound files chưa có trong audio inventory; 462 SWF bundles; 8.803 movie-clip rows phụ thuộc bundle chưa có; 1.257 3D binaries metadata-only. Muốn có binary thật cần một APK khác có chứa chúng hoặc một gói dữ liệu nguồn hợp lệ mới; không thể tạo ra bằng cách chạy lại giải nén cùng APK.

**Điều chưa hoàn tất:** review trực quan và xác minh artwork mappings; thử nghiệm renderer Android thực tế; nếu có APK phiên bản mới thì kiểm kê fingerprint mới riêng, không trộn dữ liệu giữa phiên bản.

### 9. SCTX 2D nguồn liên kết trực tiếp — preview PASS (23/12/2026)

Workflow [51263516990](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51263516990) hoàn tất thành công trên nhánh audit; artifact `source-linked-2d-sctx-review-9981e0dc3b0fb713ce2dfba1a80c96583f09f3c4` được lưu 14 ngày.

| Kiểm tra | Kết quả |
|---|---:|
| SCTX thuộc namespace 2D được chọn | 26 |
| Binary size + SHA-256 xác minh lại | 26/26 |
| ASTC mipmap-0 preview giải mã thành công | 26/26 |
| Lỗi giải mã | 0 |
| Contact sheet tạo ra | 2 |
| Source-linked skin icon refs | 50 (50 GlobalID trực tiếp) |
| Scenery icon/thumbnail refs | 42 (23 source records) |
| Unique SCTX links exact | 25 |
| SCTX chưa có source-field match | 1 (`image/water.sctx`) |

Đã xem trực quan cả hai contact sheets:
- 14 ảnh nền/cảnh quan và 11 biểu tượng nhân vật/anh hùng/hộ vệ hiển thị được.
- 1 texture `water.sctx` giải mã được thành ảnh texture nước màu xanh; chưa có source-field match.
- Không thấy ô preview bị lỗi giải mã hoặc trống ngoài vùng canvas không sử dụng của contact sheet thứ hai.

**Giới hạn:** đây là kiểm tra hiển thị mipmap 0 của chính 26 file 2D; không xác nhận mọi mipmap, không chứng minh từng icon thuộc đúng cấp độ skin, không chuyển candidate thành VERIFIED, không tạo mapping artwork và không thay đổi runtime approval. Cả 26 asset vẫn `NEEDS_REVIEW`; 1 SCTX chưa nối nguồn vẫn là unresolved. Preview không thay thế kiểm thử renderer Android.

Workflow hiện chỉ đọc file nguồn, không sửa binary SCTX hay registry. Artifact gồm 2 contact sheets và report JSON; có thể mở qua tab Artifacts của workflow ở liên kết phía trên.
### 10. Kiểm tra việc dùng chung skin icon — exact source rows


### 10. Kiểm tra việc dùng chung skin icon — exact source rows

Rà 50 direct `logic/skins.Icon` references và đối chiếu lại các dòng gốc trong `tables/logic/skins.json`. Kết quả có **11 đường dẫn SCTX duy nhất** được dùng bởi 50 GlobalID; đây là quan hệ dùng chung ghi rõ trong source, không phải 50 ảnh khác nhau.

| Đường dẫn SCTX | Số dòng nguồn trỏ tới | Nhận xét kiểm tra |
|---|---:|---|
| `bk_original.sctx` | **35** | Dùng chung cho nhiều dòng, trong đó có Barbarian King, nhiều thú cưng, thợ học việc và nhân vật khác |
| `guardian_longshot.sctx` | **4** | Dùng chung cho Longshot, Sniffer, Logger và Returner |
| `bc_original.sctx` | 2 | Hai dòng Battle Copter |
| `builder_original.sctx` | 2 | Default Builder và Builder Guardian |
| `aq_original.sctx` | 1 | Archer Queen |
| `bm_original.sctx` | 1 | Battle Machine |
| `dd_original.sctx` | 1 | Dragon Duke |
| `guardian_smasher.sctx` | 1 | Smasher Guardian |
| `gw_original.sctx` | 1 | Grand Warden |
| `mp_original.sctx` | 1 | Minion Prince |
| `rc_original.sctx` | 1 | Royal Champion |

**Phát hiện cần review:** ảnh `bk_original.sctx` xem trước là chân dung Barbarian King, nhưng cùng đường dẫn được khai báo trong 35 dòng GlobalID, gồm cả nhiều nhân vật không phải Barbarian King. Báo cáo giữ nguyên từng source row và quan hệ dùng chung; không giả định ảnh đó là portrait đúng cho mọi nhân vật, không tự thay ảnh, không tạo mapping VERIFIED. Tương tự, bốn dòng guardian cùng tham chiếu `guardian_longshot.sctx` cần được giữ dưới dạng shared source reference cho tới khi semantics được xác nhận.

Điều này giải thích vì sao 50 direct source references không đồng nghĩa 50 artwork riêng biệt. Exact source path là bằng chứng về trường `Icon` trong bảng gốc, không tự chứng minh ý nghĩa thị giác/role/level của candidate.


### 11. SCTX texture đi kèm mô hình 3D — preview PASS (23/12/2026)

Workflow [51264313549](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51264313549) hoàn tất thành công. Artifact `3d-companion-sctx-review-feabe9125fe2267bf2f052f124dd8dcb2971a886` chứa 7 contact sheets và JSON report.

| Kiểm tra | Kết quả |
|---|---:|
| SCTX trong manifest 3D | 138 |
| Binary size + SHA-256 xác minh lại | 138/138 |
| ASTC mipmap-0 preview giải mã thành công | 138/138 |
| Lỗi giải mã | 0 |
| Contact sheets | 7 |
| Asset approval status | 138 `NEEDS_REVIEW` |

Đối chiếu report logic 3D:
- 166 dòng tham chiếu SCTX có binary được lưu, trỏ tới **125 đường dẫn SCTX duy nhất**.
- Các field của 166 dòng stored SCTX: `MaterialMap` 49, `NormalMap` 49, `Texture` 49, `EmissionMap` 19.
- 967 dòng tham chiếu SCTX còn lại là `EXACT_METADATA_ONLY`, không có binary lưu trong APK; đây là một phần của 1.257 tham chiếu 3D metadata-only tổng cộng.
- Có 13 tệp SCTX trong thư mục 3D không xuất hiện trong 125 đường dẫn của logic 3D crosswalk hiện tại. Chỉ kết luận là chưa được nối bởi crosswalk này; không kết luận chúng vô dụng hoặc không có quan hệ ở bảng khác.

Đã xem trực quan cả 7 contact sheets. Các tệp giải mã được thành texture atlases/bản đồ bề mặt; một số bản đồ normal hiển thị dạng nổi màu xám, một số material/emission map sáng hoặc tối theo kênh dữ liệu. Đây là kết quả preview mipmap 0, không phải ghép texture với model bằng shader, không chứng minh UV/material dependency đã hoàn chỉnh và không phải runtime render test.

Không tạo artwork mapping, không thay đổi Base/role/level/form, không đổi `NEEDS_REVIEW` hoặc runtime approval. Source SCTX không bị sửa.
### 12. Reconcile 3D SCTX files against the separate `csv/3d` source table


### 12. Reconcile 3D SCTX files against the separate `csv/3d` source table

The 13 SCTX paths that were not present in the 125 unique `logic/skins` paths were checked against `3d-assets/3d-table-asset-links.json`. **10 of those 13 have exact source links in `csv/3d`**, so they are not unreferenced; they belong to a separate direct 3D table crosswalk.

The `csv/3d` crosswalk contains 24 exact source references, 6 direct GlobalIDs, 19 unique asset paths and 19 verified stored binaries (6 GLB + 13 SCTX). The six GlobalIDs are:
- `69000000` — Mortar Rocket.
- `69000001` — Mortar Rocket 2.
- `69000002` — Mortar Rocket 5.
- `69000003` — April25_RRAltProjectile.
- `69000004` — April25_RRProjectile.
- `69000005` — Firecracker Tower Projectile lvl1.

This exact crosswalk accounts for these ten SCTX paths that were outside the logic/skins path set:
- Mortar Rocket 01: Texture, NormalMap, MaterialMap.
- Mortar Rocket 02: its Texture; its NormalMap and MaterialMap reuse Mortar Rocket 01 paths.
- Mortar Rocket 05: Texture, NormalMap, MaterialMap.
- Firecracker Tower Projectile lvl1: Texture, NormalMap, MaterialMap.

The two April25 projectile GlobalIDs also use exact shared Texture/NormalMap/MaterialMap paths; those paths are already included among the logic/skins-linked set and are not counted again in the ten above.

**Three remaining SCTX paths** are still not joined by either current direct 3D crosswalk:
- `sc3d/grandwarden_default_01.sctx`
- `sc3d/grandwarden_default_01_emission.sctx`
- `sc3d/grandwarden_default_01_material.sctx`

All three files exist in the 3D asset manifest and asset-map by-path index (with exact UUID metadata), but the current `logic/skins` and `csv/3d` source link reports do not show an exact source-field reference. Keep them stored/previewable, but do not attach them to Grand Warden or any other GlobalID until a direct APK source relation is found.

**Correction to the initial 13-file note:** 13 means “not present in the logic/skins crosswalk”; after checking the independent `csv/3d` crosswalk, 10 are source-linked and only the three Grand Warden files remain without a source-field link in these two reports.
### 13. All stored PNG assets — visual preview and classification PASS


### 13. All stored PNG assets — visual preview and classification PASS (23/12/2026)

Workflow [51265385446](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51265385446) PASS. It checked the canonical artwork registry PNG inventory, recalculated size/SHA-256, decoded each file with Pillow, created 12 contact sheets and verified namespace counts.

| Namespace | PNG count | Preview sheets |
|---|---:|---:|
| 2D/UI | 269 | 9 |
| 3D environment | 71 | 3 |
| **Total** | **340** | **12** |

All 340 files passed byte-integrity and PNG decode checks. All remain `NEEDS_REVIEW`; artwork mappings created = 0; runtime approval changed = false.

**Visual classification from all 12 sheets:**
- The 2D/UI group has 2 debug-font PNGs, 10 game sprite/effect/range/atlas PNGs under `image/png/`, and 257 Android/app resource PNGs under `res/drawable-*/`.
- Android resource PNGs include Android widget states (checkbox/radio/switch, text selection handles, scrubber, spinner, list/menu backgrounds), Google sign-in artwork, Braze notification/content icons, Helpshift support/chat icons, connectivity/error/reload symbols, notification resources and launcher icon density variants. These are app/interface resources, not item portraits for every GlobalID.
- Some launcher image variants depict the Barbarian icon; this does not establish an item-to-artwork mapping for a Barbarian unit or skin. Use exact table source fields before any semantic association.
- The 71 3D PNGs are environment and irradiance maps for game, menu, wardrobe and themed environments. They are lighting/reflection environment resources, not independent building/troop portraits and not substitutes for model geometry or per-model SCTX maps.

No visual corruption or Pillow decoding error was observed in the contact sheets. Tiny 1x1 and small Android density variants are legitimate inventory entries; they must not be discarded simply because they are not useful as user-facing illustrations.

Artifact `all-apk-png-review-f036605143aff16fdb8b1820ab1dd32248df2169` contains all 12 sheets and the integrity report; retention is 14 days. The preview does not approve item/Base/role/level/form mappings and does not prove Android runtime rendering.
### 14. Kiểm toán header cho toàn bộ SC container — PASS


### 14. Kiểm toán header cho toàn bộ SC container — PASS (23/12/2026)

Workflow [51266755816](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51266755816) PASS; regression tests cho parser header SC cũng PASS.

| Kiểm tra | Kết quả |
|---|---:|
| SC trong canonical artwork registry | 342 |
| SC từ visual attachment | 341 |
| SC trực tiếp trong nhóm 2D/UI | 1 (`supercell_id.sc`) |
| Size + SHA-256 đúng | 342/342 |
| Header SC v6 có descriptor range hợp lệ | 342/342 |
| SC v5 candidate | 0 |
| Header không hợp lệ/không xác định | 0 |

Tất cả 342 tệp có magic `SC`, version field = 6, descriptor range nằm trong file. Kết quả này chỉ xác minh header và tính toàn vẹn; chưa đọc toàn bộ bảng/export, chưa chứng minh dependency sẵn sàng hoặc ảnh có thể render.

Trong 342 container, **137 file `info_*.sc`** thuộc các nhóm đã được preview theo hai batch trước (115 + 22). Còn **205 SC container không phải info** (204 attachment + `2d-assets/files/sc/supercell_id.sc`) cần inventory/preview theo các nhóm nhân vật, công trình, nền cảnh, UI, hiệu ứng và sự kiện. Chưa render toàn bộ 205 file trong bước này.

Artifact `apk-sc-container-header-audit-b1cdc3fb620d7ea2ab2527691f284188b09578ee` chứa báo cáo 342 header; retention 14 ngày. Không sửa SC source bytes hoặc artwork approval.

### 15. `sc/buildings.sc` — lần preview đầu và điều chỉnh cổng kiểm tra (23/12/2026)

Workflow đầu tiên [51267371777](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51267371777) đã:
- Xác minh size/SHA-256 và phân tích SC v6 thành công cho đúng 1 container.
- Xác minh toàn bộ external texture dependency bằng đường dẫn, size và SHA-256 chính xác.
- Tìm đủ mọi export được yêu cầu, không thiếu export, không parse/dependency/render failure.
- Render **180 tài nguyên duy nhất**, tổng **333 frame mẫu**, tạo **12 contact sheets**.

Bước hậu kiểm ban đầu thất bại vì đặt kỳ vọng 70 export dựa riêng vào `logic/buildings`. Số **70** là export names riêng của các dòng công trình trong bảng này; bộ chọn của preview dùng toàn bộ crosswalk trực tiếp từ tất cả bảng logic, vì thế container `sc/buildings.sc` có **180 unique export names** gắn với direct GlobalID trên toàn bộ logic tables. Đây không phải lỗi parser/render hay thiếu dữ liệu.

Workflow đã được sửa để yêu cầu 180 export và luôn upload artifact kể cả khi hậu kiểm thất bại. Chạy lại là bước tiếp theo; chỉ sau khi workflow mới PASS và 12 sheets được mở kiểm tra mới ghi nhận kết quả visual review chính thức. Không tạo artwork mapping/GlobalID mới, không thay đổi runtime approval.


### 16. `sc/buildings.sc` — exact GlobalID exports and visual review PASS (23/12/2026)

The corrected workflow [51267967091](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51267967091) completed the SC v6 parse/render stage successfully and uploaded the contact sheets. The export result is valid even though that run's final gate still contained the earlier 70-export expectation; the report itself records 180 rendered resources. Artifact: `sc-buildings-globalid-preview-a1649c341213f7ff33d5d308d8672122c67bf4ef`.

**Exact source evidence in the report:**

| Source table / field | Source references | Direct GlobalIDs | Unique ExportNames |
|---|---:|---:|---:|
| `logic/buildings.SWF` | 84 | 84 | 70 |
| `logic/obstacles.SWF` | 111 | 111 | 95 |
| `logic/traps.SWF` | 18 | 18 | 13 |
| `logic/traps.BigPictureSWF` | 5 | included above | shared with exact SWF bundle evidence |
| `logic/skins.ShadowSWF` | 15 | 15 | 2 |
| **Total evidence rows** | **233** | **228 unique IDs** | **180 unique export names** |

The earlier 70 figure was not the total for this SC bundle; it was only the unique ExportName count from `logic/buildings.SWF`. The all-table direct GlobalID crosswalk also selects obstacles, traps and skin shadow references. There are 180 unique exports, 233 exact evidence rows and 228 distinct GlobalIDs in the selected evidence.

**Render and dependency results:**
- Exactly one source container: `attachment-assets/files/sc/buildings.sc`.
- Size **2,400,268 bytes**, SHA-256 `a811e5c247bcbed4e48c56d9e2eb2fc9432be4a846e50192b071dff34172592a`.
- SC v6 parsed; 20,885 indexed resources and 3,076 declared export names.
- 180/180 requested unique exports found and rendered; 333 sampled frames; 12 contact sheets.
- All external SCTX dependencies found through exact relative paths and passed size/SHA-256 checks.
- 0 missing exports, 0 dependency-blocked containers, 0 parse failures and 0 resource render failures.
- SC-Studio is an approximate offline preview, sampling up to three frames per animated export; not Titan Engine or Android runtime rendering.

**Visual inspection:** all 12 contact sheets opened. They show a mixture of village/building levels and defenses, Builder Base objects, traps, obstacle rocks/trees, seasonal/event decorations, birthday/anniversary props, tombstones, scenery props and animation samples. The bundle is shared by different logic groups: it is **not** a buildings-only image pack. The 15 `logic/skins.ShadowSWF` references are shadow exports, not the full skin character artwork; do not label them as skin portraits.

This review confirms the exact bundle exports are parseable/renderable with current external dependencies. It does **not** approve any GlobalID-to-artwork mapping, infer Base/level/role from the rendered appearance, or change `NEEDS_REVIEW`/runtime approval. Source SC/SCTX files remain unchanged.

The initial strict check used 70 instead of 180; the workflow assertion has now been corrected to 180 and is being rerun. A corrected run must PASS before marking the workflow gate complete.


### 17. `sc/building_bases.sc` — exact GlobalID export preview PASS (23/12/2026)

Workflow [51377925959](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51377925959) completed successfully. It selected only `attachment-assets/files/sc/building_bases.sc`.

- Direct source: `logic/obstacles` row 121; GlobalID `8000118`, `DeployAreaMarker`; exact SWF path `sc/building_bases.sc`; exact movie-clip ExportName `ground_endTop`; assetdata row 308 and key `5f5a704f4f884f40a8d60b2ac3d7432a`.
- SC v6 container is 45,100 bytes with SHA-256 `6c80a63cec32993169e1f5c3d9380fe11e38e3d6f21b4b9c0253a65c69965c8c`; parse passed.
- Exactly 1/1 requested export was found and rendered; one frame and one contact sheet; no missing export, dependency block, parse failure or render failure.
- External dependencies `building_bases_0.sctx` (641,627 bytes, SHA-256 `6bc35b86398b457643446ed8d86e24a1fe68d1daadf9155cfe94e13c4840d9fd`) and `building_bases_1.sctx` (26,827 bytes, SHA-256 `75f551d435a50aac33730eab5037b6155571e9dfbeefebd0bcecdf8147dd4ebc`) were found at exact paths and verified.
- Opened the one contact sheet; the export displays a small ground/terrain fragment. This is visible preview evidence only and does not independently validate its game semantics or artwork role.
- No SC/SCTX source modified, no canonical artwork mapping created, no runtime approval changed. Candidate remains `NEEDS_REVIEW`; SC-Studio offline preview is not Titan Engine or Android runtime render.

Artifact: [17680913104](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51377925959/artifacts/17680913104), retained until 06/01/2027. Full notes: [SC-BUILDING-BASES-EXPORT-REVIEW.md](reviews/SC-BUILDING-BASES-EXPORT-REVIEW.md).

Next identified exact-linked container: `sc/april25.sc`, with two direct GlobalID exports (rows 132–133 in `logic/obstacles`).

## Cập nhật 25/12/2026 — audit payload SWF-texture

Đã kiểm tra lại 781/781 `swf-texture` payload và đối chiếu thêm toàn bộ 803 bản ghi `swf` từ cùng `data/assetdata.scindex`. Kết quả xác minh SHA-256/bounds đều PASS; không có exact join qua key index, checksum, outer key hay trailing 16-byte field. Cấu trúc payload có một block 48 byte với prefix 32 byte lặp lại và suffix 16 byte duy nhất; không có schema đủ để định danh suffix. Vì vậy vẫn giữ 781 key là `opaque_unmapped`, không sinh mapping. Chi tiết và phương pháp tái chạy tại `docs/reviews/SWF-TEXTURE-PAYLOAD-FIELD-AUDIT-2026-12-25.md`; crosswalk 781 dòng nằm tại `data/exports/19.32.2/swf-texture-payload-field-audit.csv`. Workflow [51653199584](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51653199584) đã PASS.



## Cập nhật 25/12/2026 — ba texture 3D Grand Warden có binary nhưng chưa có direct source link

Đã kiểm tra ba SCTX `sc3d/grandwarden_default_01.sctx`, `sc3d/grandwarden_default_01_emission.sctx` và `sc3d/grandwarden_default_01_material.sctx`. Cả ba hiện có trong `3d-assets/manifest.json`, được asset-map by-path nối tới UUID và có size/SHA-256 đầy đủ. Tuy nhiên không có đường dẫn exact tương ứng trong hai direct source crosswalk đang dùng: `logic-3d-asset-links.json` (logic/skins) và `3d-table-asset-links.json` (csv/3d).

Đã đối chiếu thêm source row 7 của `logic/skins.csv`, GlobalID `52000003` (`GrandWardenDefault`): bộ tài nguyên trực tiếp khai báo là `rig_gw_default_26_ig.glb` và `tex_gw_default_26_ig_d/n/m/e.sctx`, không phải ba `grandwarden_default_01*.sctx`. Giữ ba file ở trạng thái **đã lưu nhưng chưa có direct source link trong crosswalk hiện tại**; không gán vào GlobalID 52000003 hoặc tự tạo dependency.

Chi tiết kiểm toán: [GRAND-WARDEN-UNLINKED-3D-TEXTURE-AUDIT-2026-12-25.md](reviews/GRAND-WARDEN-UNLINKED-3D-TEXTURE-AUDIT-2026-12-25.md). Đây là cập nhật tài liệu, không sửa binary, asset-map, GlobalID index, registry hoặc runtime mapping.


## Bổ sung 25/12/2026 — `image/water.sctx` có exact UI-config reference

Đã tra cứu `2d-assets/files/ui/character_renderer.json`: component `Image` của child `placeholder` tham chiếu literal `image/water | 7e654e71-3ef5-79b4-3ec5-61ff4d2af77d`. UUID khớp asset-map by-path; binary và SCTX 256×256 đã xác minh integrity. Đây là UI-config reference, không phải GlobalID/item mapping. Báo cáo: [WATER-SCTX-UI-CONFIG-SOURCE-LINK-REVIEW-2026-12-25.md](reviews/WATER-SCTX-UI-CONFIG-SOURCE-LINK-REVIEW-2026-12-25.md).

Lưu ý phạm vi: `sctx-source-links.json` vẫn phản ánh đúng 1 unresolved nếu chỉ tính direct logic fields của `logic/skins` và `logic/village_backgrounds`. Tham chiếu UI được lưu riêng, không sửa/ghi đè crosswalk logic-only.


## Grand Warden Default 3D static preview completed — 25/12/2026

Workflow [51661734933](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51661734933) PASS 13/13 bước. Với GlobalID `52000003`, exact `logic/skins.csv` row 7 xác nhận Geometry/Texture/NormalMap/MaterialMap/EmissionMap. Năm source binaries passed exact size/SHA-256; bốn SCTX companions decode; Blender 5.2.5/Odin import và static render PASS: 18 meshes, 9.937 vertices, 15.216 polygons, 1 armature, 157 bones, 1 PNG frame. Artifact [17799186422](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51661734933/artifacts/17799186422).

Giữ giới hạn rõ: PBR là approximation; character sampler binding và EmissionMap runtime binding chưa được chứng minh; animation chưa import do không có exact GLB path trong source row; không phải Android/Titan runtime render. Không nâng artwork mapping/runtime approval. Chi tiết: [GRAND-WARDEN-DEFAULT-3D-PREVIEW-REVIEW-2026-12-25.md](reviews/GRAND-WARDEN-DEFAULT-3D-PREVIEW-REVIEW-2026-12-25.md).


## Kết quả hoàn tất dependency SC → SCTX attachment — 25/12/2026

Đã khép kín phần liên kết binary container-to-texture cho toàn bộ visual attachment trong APK:

- 341/341 file .sc: size/SHA-256 và header hợp lệ, đều là SC v6.
- 340 file được đọc bằng SC-Studio đầy đủ; 1 file event_wwe_chest.sc dùng fallback chỉ đọc bảng Textures do DataStorage có trường mới; 0 parse failure.
- 949 texture records được kiểm tra.
- 781/781 external SCTX references có đường dẫn chính xác tới sidecar, đồng thời size/SHA-256 trùng manifest và SCTX integrity audit.
- 0 reference unresolved; 0 sidecar không được tham chiếu.
- 176 container có external SCTX; 165 container không dùng external SCTX.

Workflow [51676260351](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51676260351) PASS; artifact [17803694062](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51676260351/artifacts/17803694062). Chi tiết: [SC-SCTX-CONTAINER-DEPENDENCY-AUDIT-2026-12-25.md](reviews/SC-SCTX-CONTAINER-DEPENDENCY-AUDIT-2026-12-25.md).

Không đánh đồng dependency link với mapping artwork của vật thể: vẫn còn 3 SCTX thuộc SC3D Grand Warden không có direct CSV/UI reference; 0 artwork mapping VERIFIED; overall coverage vẫn partial. Phần swf-texture 781 khóa opaque là namespace SCINDEX riêng, không phải 781 SCTX attachment sidecars vừa hoàn tất.


## Cập nhật kiểm toán cuối ngày 25/12/2026 — bằng chứng mới và việc còn thiếu

Workflow batch trên commit `e8710d6f4fbeb3f42bf330330c26badab55f391a` đã PASS 12/12. Báo cáo chi tiết: [FINAL-APK-EXTRACTION-GAP-AUDIT-2026-12-25.md](reviews/FINAL-APK-EXTRACTION-GAP-AUDIT-2026-12-25.md).

### Phần đã kiểm tra sâu hơn

- **Global ExportNameBase:** 619 source references, 195 source-container/export pairs; 102 exact SCINDEX pairs. 93 pairs không có exact path+name, nhưng đều có cùng tên trong `sc/building_bases.sc`. Đây là candidate-only; không thay thế path gốc.
- **Builder Base secondary exports:** 335 reference occurrences; 202 có exact pair, 133 không có exact pair. 51 name-only candidates đã được trace qua 2 SC containers; đủ 51 symbol, đủ shape commands, 9 texture indices, 0 traversal errors. Không thay đổi canonical mappings.
- **Global candidate graph:** 93 source pairs, 89 unique symbols, 89 tìm thấy, 87 có shape commands, 0 traversal errors. Chỉ là bằng chứng candidate.
- **Builder Base BaseGfx:** 13 buildings, 125 primary level rows; BaseGfx có một sentinel GlobalID `1000043`, 12 công trình còn lại để trống. Không có mapping trực tiếp mới.
- **Grand Warden Default:** exact geometry + 4 texture maps đã được import/render static trong Blender; 18 meshes, 9.937 vertices, 15.216 polygons, 157 bones; PBR preview approximation, không phải Titan/Android runtime.

### Trạng thái xử lý từng nhóm thiếu

| Nhóm | Trạng thái hiện tại | Hành động đúng |
|---|---|---|
| Sound 1.739 refs | Đã kiểm toán; không có exact binary trong audio inventories của APK | Chỉ bổ sung khi có APK snapshot/nguồn được phép mới |
| SWF 462 binaries | Metadata có; binary vắng trong APK snapshot | Giữ metadata-only |
| Movie-clip 8.803 rows | Bundle cha vắng trong APK snapshot | Giữ dependency thiếu, không dựng giả |
| 3D 1.257 refs | Exact UUID/path metadata, không có binary | Giữ metadata-only |
| SWF-texture 781 keys | Payload/hash đã audit, chưa có schema nối | Giữ `opaque_unmapped` |
| 3 Grand Warden SCTX | Binary tồn tại, chưa có direct source field | Không gán vào GlobalID theo tên |
| 3 Town Hall refs | Hai container đều có exact candidate | Giữ `unresolved` |
| Artwork 857 identities | Chưa có candidate link; 0 VERIFIED mappings toàn registry | Tiếp tục visual/provenance review |

### Cần nguồn nào để bổ sung dữ liệu thực sự

1. APK/game-data snapshot mới do chủ kho cung cấp; lưu thành fingerprint/version mới và so sánh exact path/SHA với bản cũ.
2. Source field hoặc schema/runtime evidence từ APK xác định duy nhất container cho Town Hall `OverrideExportNameBase`.
3. Schema/decoder evidence hợp lệ cho 781 SWF-texture keys.
4. Nguồn Supercell chính thức hoặc quyền bằng văn bản cho binary không có trong APK; không thay thế bằng dump, wiki, private server hay repository bên thứ ba.
5. Review trực quan có provenance cho candidate artwork; không đổi trạng thái `VERIFIED` chỉ từ file tồn tại/hash/preview.

**Kết luận:** không còn phép kiểm toán hiện có nào được phép tự tạo 462 SWF, 8.803 movie-clip bundle, 1.739 audio hay 1.257 3D binaries vốn không nằm trong APK đã cung cấp. Kho vẫn `partial`; không được tuyên bố hoàn chỉnh 100%.
