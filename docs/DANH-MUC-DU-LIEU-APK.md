# Danh mục dữ liệu đã trích xuất từ APK Clash of Clans

> Tài liệu này liệt kê bằng tiếng Việt những nhóm dữ liệu và tài nguyên hiện có trong kho `HUY-HOA/KHO-ID-COC`. Đây là dữ liệu được trích xuất hoặc lập chỉ mục từ APK do chủ dự án cung cấp; không ghép thêm dữ liệu ID từ Wiki hay kho cộng đồng khác.

## 1. Phiên bản APK đang được kiểm kê

| Thuộc tính | Giá trị |
|---|---|
| Tên APK nguồn | `clash-of-clans-19.32.4.apk` |
| Phiên bản APK | **19.32.4** |
| Phiên bản dữ liệu game bên trong APK | **19.32.2** |
| SHA-256 APK | `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0` |
| Tình trạng bao phủ tổng thể | **Một phần (partial)** |
| Snapshot số liệu | Catalog publish ngày **17/12/2026**, theo `data/latest.json` |

**Lưu ý:** 19.32.4 là phiên bản bản cài APK; 19.32.2 là dấu phiên bản dữ liệu game được dùng để đặt tên thư mục catalog. Hai số này không thay thế cho nhau.

## 2. Danh mục tổng quan

| Nhóm dữ liệu | Đã trích xuất / lập chỉ mục | Dùng để làm gì |
|---|---:|---|
| Mã ID đối tượng (GlobalID) | **14.014 ID** | Nhận diện công trình, quân, phép, vật phẩm và các đối tượng nội bộ |
| Dòng tham chiếu nguồn của GlobalID | **17.080 dòng** | Truy ngược ID về bảng và vị trí trong APK |
| Hồ sơ đối tượng theo nhóm | **1.662 hồ sơ / 26 nhóm** | Tra cứu thông tin đối tượng và các dòng cấp độ có trong bảng nguồn |
| Hồ sơ tài nguyên | **11.187 bản ghi** | Liên kết ID, đường dẫn, UUID, loại tài nguyên |
| Tệp tài nguyên đã lưu trong kho | **5.884 bản ghi tài nguyên** | Tệp nhị phân có thể được ứng dụng tải khi cần |
| Tài nguyên được logic game tham chiếu | **14.170 liên kết** | Nối dữ liệu đối tượng với tệp tài nguyên |
| Liên kết khớp chính xác / chưa giải quyết | **14.167 / 3** | Trạng thái nối tài nguyên, không phải số lượng file |
| Nhóm tệp 2D/UI trực tiếp | **574 tệp** | Ảnh, biểu tượng, texture và dữ liệu bố cục giao diện |
| Tệp đồ họa đính kèm | **1.122 tệp** | Container hình ảnh và texture của game |
| Tệp tài nguyên 3D trực tiếp | **631 tệp** | Mô hình, chuyển động và texture 3D |
| Tệp âm thanh | **1.712 tệp** | Âm thanh hiệu ứng, nhạc và âm thanh được đăng ký trong game |
| Video | **2 tệp MP4** | Video nâng cấp Nhà chính được đóng gói trong APK |
| Phông chữ | **24 tệp** | Chữ hiển thị trong giao diện |
| Bộ đổ bóng đồ họa (shader) | **92 tệp** | Hiệu ứng hiển thị hình ảnh |
| Tệp nguồn có cấu trúc | **167 tệp** | CSV, SCINDEX và cơ sở dữ liệu tài nguyên nguồn |

**Cách đọc số liệu:** các dòng trên thuộc những nhóm kiểm kê khác nhau. Không cộng tất cả thành một con số tổng, vì một số nhóm là bản ghi/chỉ mục, một số là file thật, còn một số là quan hệ tham chiếu tới file.

## 3. Dữ liệu ID và thông tin đối tượng trong game

### 3.1. Các loại mã đã lập chỉ mục

- **GlobalID:** 14.014 mã duy nhất, dùng để nhận diện đối tượng trong dữ liệu logic.
- **ShortID:** 357 mã duy nhất, là một namespace riêng của hệ thống tài nguyên.
- **UUID:** 6.515 mã duy nhất trong dữ liệu đăng ký tài nguyên.
- **Tên nội bộ, TID/InfoTID, tên bảng, tên trường, đường dẫn và ExportName:** được giữ làm thông tin tra cứu hoặc bằng chứng nguồn khi xuất hiện trong APK.

Không được coi GlobalID, ShortID và UUID là cùng một loại mã hoặc tự chuyển đổi chúng cho nhau.

### 3.2. Các nhóm đối tượng có hồ sơ tra cứu

Hiện có 1.662 hồ sơ chia thành 26 nhóm:

| Nhóm dễ hiểu | Số hồ sơ |
|---|---:|
| Công trình | 109 |
| Quân đội | 213 |
| Anh hùng | 8 |
| Phép thuật | 155 |
| Bẫy | 21 |
| Thú cưng | 18 |
| Công trình phòng thủ | 41 |
| Trang bị anh hùng | 64 |
| Hộ vệ | 10 |
| Đội hình | 12 |
| Công trình Thủ đô Clan | 62 |
| Quân Thủ đô Clan | 41 |
| Phép Thủ đô Clan | 16 |
| Bẫy Thủ đô Clan | 5 |
| Khu vực Thủ đô Clan | 9 |
| Đội hình Thủ đô Clan | 9 |
| Chướng ngại vật | 142 |
| Chướng ngại vật Thủ đô Clan | 82 |
| Cảnh quan | 106 |
| Trang phục | 449 |
| Đồ vật trong làng | 44 |
| Đồ vật trong làng Thủ đô | 1 |
| Thợ học việc | 4 |
| Phòng thủ theo mùa | 5 |
| Mẫu phòng thủ theo mùa | 17 |
| Cấp độ phụ / mini-level | 19 |

Các hồ sơ giữ định danh và các dòng dữ liệu cấp độ theo bảng nguồn. Đây là hồ sơ được gom từ dữ liệu APK, không có nghĩa mọi đối tượng đều đã có đủ ảnh hoặc mọi chỉ số đã được diễn giải thành câu tiếng Việt.

### 3.3. Bảng dữ liệu và tên hiển thị

- **144 bảng CSV** đã giải mã, tổng cộng **297.727 dòng**.
- **21 bảng SCINDEX** đã giải mã, tổng cộng **45.069 dòng**.
- Có dữ liệu định danh, thông số logic, bảng cấu hình, dữ liệu hoạt ảnh, dữ liệu tài nguyên và nguồn bản địa hóa.
- Có thể tra cứu TID để lấy chuỗi dịch đúng ngôn ngữ khi chuỗi đó tồn tại trong bảng nguồn tương ứng.

## 4. Hình ảnh 2D và giao diện

### 4.1. Nhóm tệp 2D/UI trực tiếp — 574 tệp

| Định dạng | Số tệp | Giải thích |
|---|---:|---|
| PNG | **269** | Ảnh raster có thể xem trực tiếp |
| SI | **112** | Tệp biểu tượng / hình vector của giao diện |
| SCTX | **26** | Tệp texture hoặc vùng chứa texture |
| SC | **1** | Tệp container giao diện/đồ họa |
| JSON | **166** | Bố cục, mô tả hoặc cấu hình giao diện; không phải toàn bộ đều là ảnh |

Đường dẫn: `data/generated/19.32.2/2d-assets/files/`

### 4.2. Nhóm tệp hình ảnh đính kèm — 1.122 tệp

| Định dạng | Số tệp | Giải thích |
|---|---:|---|
| SC | **341** | Container đồ họa/hoạt ảnh của Supercell |
| SCTX | **781** | Container texture/hình ảnh |

Nhóm này có đường dẫn mẫu như `ui/sc/`, `sc/` và các thư mục nhân vật. Các tệp đã được trích xuất và lưu, nhưng **không đồng nghĩa cả 1.122 tệp đã được chuyển thành PNG xem trước**. Muốn hiển thị đúng cần bộ đọc/giải mã định dạng tương ứng.

Đường dẫn: `data/generated/19.32.2/attachment-assets/files/`

### 4.3. Danh mục artwork

Kho đã lập danh sách **1.826 danh tính artwork** và **2.161 bản ghi tài nguyên ứng viên**. Tuy nhiên, hiện có **0 mapping artwork được xác nhận VERIFIED**. Vì vậy không được tự gắn một ảnh vào công trình, quân, skin hoặc cấp độ chỉ dựa trên tên gần giống.

## 5. Mô hình và tài nguyên 3D

### 5.1. Tệp 3D đã lưu — 631 tệp

| Định dạng | Số tệp | Giải thích |
|---|---:|---|
| GLB | **422** | Mô hình hình học 3D và các đoạn chuyển động |
| PNG | **71** | Ảnh texture dùng cho mô hình |
| SCTX | **138** | Texture hoặc dữ liệu texture của mô hình |

Đường dẫn: `data/generated/19.32.2/3d-assets/sc3d/`

### 5.2. Liên kết từ dữ liệu logic sang 3D

Báo cáo liên kết 3D hiện ghi nhận:

- **1.472** tham chiếu tới tài nguyên trong thư mục 3D.
- **339** GlobalID trực tiếp có bằng chứng trong bảng nguồn.
- **215** liên kết có file nhị phân đã lưu và xác minh kích thước/SHA-256.
- **1.257** liên kết mới có metadata, chưa có file nhị phân tương ứng được xác minh trong báo cáo liên kết.

Đây là hai cách đếm khác nhau: **631** là số tệp trong kho 3D; **1.472** là số dòng tham chiếu từ bảng logic. Không được hiểu 1.472 là 1.472 mô hình 3D đã tải đủ.

## 6. Âm thanh, nhạc và video

### 6.1. Âm thanh — 1.712 tệp

| Nguồn/định dạng | Số tệp | Nội dung |
|---|---:|---|
| Âm thanh đính kèm OGG | **1.681** | Tiếng đánh, tiếng quân, thao tác giao diện và các hiệu ứng âm thanh |
| Âm thanh đăng ký bổ sung OGG | **17** | Nhạc hoặc âm thanh được khai báo trong danh mục tài nguyên |
| Âm thanh đăng ký bổ sung MP3 | **14** | Nhạc/âm thanh MP3 được khai báo trong danh mục tài nguyên |
| **Tổng** | **1.712** | Tệp âm thanh đã trích xuất |

Đường dẫn chính:
- `data/generated/19.32.2/media-assets/files/sfx/`
- `data/generated/19.32.2/registry-assets/files/music/`

Tên file cho biết một phần ngữ cảnh, ví dụ âm thanh giao diện, tiếng tấn công, nhạc trận đấu hoặc âm thanh nhân vật. Tên file không thay thế cho việc nghe và xác minh nội dung.

### 6.2. Video — 2 tệp MP4

- `video/TH17Upgrade.mp4`
- `video/th18upgrade.mp4`

Đường dẫn: `data/generated/19.32.2/media-assets/files/video/`

## 7. Hiệu ứng, chuyển động và dữ liệu đồ họa kỹ thuật

Có **5 tệp tài nguyên bổ sung** thuộc nhóm hiệu ứng/dữ liệu chạy trong game:

| Định dạng | Số tệp | Vai trò |
|---|---:|---|
| ZFLEX | 1 | Dữ liệu hiệu ứng, có tệp phát hạt 3D |
| SPE | 2 | Dữ liệu hiệu ứng |
| SPG | 2 | Dữ liệu hiệu ứng |

Ví dụ: `data/particle_emitters_3d.zflex`.

Ngoài các file này, dữ liệu chuyển động còn xuất hiện trong bảng hoạt ảnh và các file GLB. Chưa phải mọi hiệu ứng đều đã được dựng thành bản xem trước trực quan.

## 8. Phông chữ, shader và tài nguyên giao diện ứng dụng

### 8.1. Phông chữ — 24 tệp

- 21 tệp TTF.
- 1 tệp OTF.
- 2 tệp FNT.

Dùng để hiển thị kiểu chữ và giao diện.

### 8.2. Shader — 92 tệp

Shader là chương trình đồ họa nhỏ dùng để tạo cách hiển thị bề mặt, ánh sáng và hiệu ứng hình ảnh. Đây không phải ảnh tĩnh.

### 8.3. Tài nguyên Android/Flutter — 1.728 tệp

Nhóm này gồm:

- **918** tài nguyên Android: XML, chuỗi, cấu hình và tài nguyên hệ thống của ứng dụng.
- **645** tài nguyên giao diện được đóng gói kèm ứng dụng.
- **104** tệp nguồn logic game.
- **32** tệp nguồn CSV logic.
- **23** nguồn bản địa hóa.
- **3** tệp metadata game.
- **1** tệp dữ liệu chạy trong game.
- **1** trang hỗ trợ.
- **1** cấu hình thiết bị đồ họa.

Đường dẫn: `data/generated/19.32.2/apk-resource-assets/files/`

## 9. Tệp nguồn thô và dữ liệu kỹ thuật

Có **167 tệp nguồn có cấu trúc** đã lưu, trong đó có bảng CSV, chỉ mục SCINDEX và cơ sở dữ liệu tài nguyên `assets.scdb`. Đây là nguồn để tạo chỉ mục ID, bảng logic và liên kết tài nguyên.

Các thư mục quan trọng:

| Thư mục | Nội dung |
|---|---|
| `tables/` | Bảng JSON đã chuẩn hóa từ CSV |
| `sig-csv-decoded/` | Bảng CSV sau giải mã |
| `scindex-catalog/` | Các bảng được giải mã từ SCINDEX |
| `global-id-index/` | Chỉ mục GlobalID |
| `id-index/` | Chỉ mục các loại ID/tên/khóa khác |
| `asset-map/` | Bản đồ nối ID với tài nguyên |
| `app-entity-index/` | Hồ sơ đối tượng theo nhóm |
| `logic-asset-links/` | Liên kết từ trường logic tới container/ExportName |
| `assetdata-links/` | Liên kết dữ liệu SWF, movie-clip, sound và texture |

## 10. Những gì đã kiểm kê nhưng chưa được giải mã hoặc chưa thể xác nhận

Để tránh nhầm lẫn, kho có phân biệt rõ các trường hợp sau:

1. **Đã trích xuất và lưu:** có file trong kho, có đường dẫn và thông tin kiểm tra toàn vẹn.
2. **Có metadata/tham chiếu:** biết tên, ID, UUID hoặc đường dẫn, nhưng chưa có file nhị phân tương ứng được xác minh.
3. **Chưa giải quyết:** chưa thể nối chính xác dữ liệu logic với tài nguyên; hiện asset map còn **3 liên kết** như vậy.
4. **Chưa xác minh artwork:** đã có danh sách ứng viên nhưng chưa được duyệt ghép vào đối tượng.
5. **Payload chưa rõ định dạng:** có **1 tệp DAT (529.137 byte)** được giữ nguyên từ APK, chưa giải mã và không đưa vào chỉ mục ID.
6. **Tệp bị loại có chủ đích:** 13 mục cấu hình/xác thực/dịch vụ/telemetry/tối ưu nền tảng được ghi lại metadata và lý do loại, không đưa vào thư mục tài nguyên game.

### Mức độ hoàn tất APK

- Đã hạch toán **6.136/6.136** mục trong APK ZIP, không còn mục ZIP chưa được hạch toán.
- Trong đó **5.906** mục thuộc `assets/` và `res/`; **230** mục cấp gói ứng dụng chỉ lưu thông tin metadata.
- **5.892** tệp payload đã được kiểm tra lại SHA-256, không có lỗi theo snapshot kỹ thuật.
- Tuy vậy, trạng thái bao phủ ý nghĩa dữ liệu vẫn là **partial**: hạch toán đủ mục trong APK ZIP không có nghĩa đã giải mã được mọi định dạng, xác minh mọi artwork hoặc thu thập dữ liệu được tải từ máy chủ game.

## 11. Cách các ứng dụng sử dụng kho

Website, APK CoC ID LIO và bot Discord dùng chung kho GitHub, nhưng chỉ tải nhóm cần thiết:

- Tra cứu đối tượng: dùng GlobalID và hồ sơ theo nhóm.
- Tìm ảnh 2D: dùng asset map và tệp hình ảnh đã lưu; định dạng SC/SCTX cần bộ đọc phù hợp.
- Hiển thị 3D: chỉ dùng mô hình/texture có tệp thực và liên kết đã xác minh; cần bộ dựng 3D.
- Phát nhạc/hiệu ứng: dùng tệp OGG/MP3 đã trích xuất.
- Phát video: dùng MP4.
- Cập nhật phiên bản: đọc `data/latest.json` trước để biết catalog đang hoạt động.

Kho GitHub là nguồn dữ liệu gốc. Không cần Cloudflare làm kho trung gian. Ứng dụng phải giữ cache theo phiên bản dữ liệu và không tự suy đoán liên kết còn thiếu.

---

**Đường dẫn dữ liệu gốc:** `data/generated/19.32.2/`  
**Manifest phiên bản:** `data/latest.json`  
**Nguồn thống kê:** các manifest trong từng nhóm tài nguyên và `docs/CURRENT-STATUS.md`.

## Cập nhật xem trước hình ảnh SCTX 2D — 23/12/2026

Đã chạy workflow [51263516990](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51263516990) thành công:

- 26 tệp SCTX thuộc nhóm 2D được kiểm tra lại kích thước và SHA-256.
- 26/26 giải mã được ảnh xem trước từ mipmap đầu tiên; không có lỗi.
- Tạo 2 bảng ảnh xem trước: 14 ảnh nền/cảnh quan, 11 biểu tượng nhân vật/anh hùng/hộ vệ và 1 texture nước.
- 50 liên kết icon skin có GlobalID trực tiếp; 42 liên kết icon/thumbnail cảnh quan từ 23 dòng nguồn; 25 tệp có liên kết nguồn chính xác, 1 tệp `image/water.sctx` chưa tìm được trường nguồn khớp.

Đây là bản xem trước để kiểm tra nội dung ảnh. Không đồng nghĩa đã duyệt ảnh cho từng GlobalID/cấp độ. Toàn bộ 26 tệp vẫn cần review; chưa có artwork mapping nào được nâng lên VERIFIED.
## Lưu ý về ảnh biểu tượng skin dùng chung


## Lưu ý về ảnh biểu tượng skin dùng chung

Trong 50 dòng nguồn `logic/skins.Icon` có liên kết chính xác tới 11 tệp SCTX duy nhất. Một số tệp được nhiều GlobalID cùng tham chiếu:
- `bk_original.sctx`: 35 dòng nguồn.
- `guardian_longshot.sctx`: 4 dòng nguồn.
- `bc_original.sctx` và `builder_original.sctx`: mỗi tệp 2 dòng nguồn.
- Bảy biểu tượng khác: mỗi tệp 1 dòng nguồn.

Vì vậy, 50 dòng liên kết không có nghĩa là có 50 ảnh khác nhau. Ví dụ `bk_original.sctx` nhìn thấy là chân dung Barbarian King nhưng được nhiều nhân vật/thú cưng khác nhau tham chiếu trong bảng gốc. Kho giữ nguyên quan hệ nguồn này, không tự gán ảnh đó thành artwork đã xác minh cho tất cả các GlobalID.


## Cập nhật xem trước texture đi kèm mô hình 3D — 23/12/2026

Workflow [51264313549](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51264313549) đã xem trước riêng 138 tệp SCTX thuộc thư mục 3D:

- 138/138 tệp được kiểm tra lại kích thước và SHA-256.
- 138/138 giải mã thành công ảnh xem trước mipmap đầu tiên; không có lỗi.
- Tạo 7 bảng ảnh xem trước.
- 166 dòng logic tham chiếu tới texture SCTX đã lưu, gồm 125 đường dẫn khác nhau. Trong 166 dòng: MaterialMap 49, NormalMap 49, Texture 49 và EmissionMap 19.
- 967 dòng texture SCTX khác chỉ có metadata, không có binary trong APK hiện tại.

Các ảnh preview cho thấy atlas màu và các bản đồ dữ liệu bề mặt. Chúng chưa phải mô hình 3D hoàn chỉnh: muốn dựng đúng cần ghép đúng model, UV, vật liệu và shader. Không có artwork mapping nào được duyệt từ bước xem trước này; 138 file vẫn ở trạng thái cần review.
## Các liên kết texture 3D từ bảng dữ liệu `csv/3d`


## Các liên kết texture 3D từ bảng dữ liệu `csv/3d`

Ngoài 1.472 tham chiếu 3D trong `logic/skins`, APK còn có bảng `csv/3d` với 24 liên kết nguồn chính xác tới tài nguyên của 6 GlobalID:
- 69000000 — Mortar Rocket.
- 69000001 — Mortar Rocket 2.
- 69000002 — Mortar Rocket 5.
- 69000003 — April25_RRAltProjectile.
- 69000004 — April25_RRProjectile.
- 69000005 — Firecracker Tower Projectile lvl1.

Bảng này tham chiếu 19 đường dẫn tài nguyên duy nhất, gồm 6 GLB và 13 SCTX; tất cả 19 tệp đều đã có trong APK và được xác minh. Một số texture được dùng chung chính xác giữa hai đối tượng, ví dụ Mortar Rocket 2 dùng lại NormalMap và MaterialMap của Mortar Rocket 1.

Trong 13 tệp SCTX nằm ngoài nhóm 125 đường dẫn của crosswalk `logic/skins`, 10 tệp đã được xác định qua bảng `csv/3d`. Còn 3 tệp Grand Warden (`grandwarden_default_01.sctx`, `grandwarden_default_01_emission.sctx`, `grandwarden_default_01_material.sctx`) hiện mới có đường dẫn/UUID trong asset map, chưa có trường nguồn trực tiếp được chứng minh trong hai crosswalk trên. Không tự gán chúng vào GlobalID Grand Warden.
## Phân loại hình PNG sau khi xem trước


## Phân loại hình PNG sau khi xem trước

Đã mở và kiểm tra trực quan cả **12 bảng ảnh** của 340 tệp PNG. Workflow [51265385446](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51265385446) đã xác minh lại SHA-256/kích thước và giải mã 340/340 tệp, không có lỗi.

### 269 tệp thuộc nhóm 2D/UI

- **2 ảnh debug phông chữ**.
- **10 ảnh hiệu ứng/đồ họa game**: atlas tài nguyên, mũi tên, vùng tầm ảnh hưởng, vệt/hiệu ứng và flare.
- **257 ảnh giao diện ứng dụng Android**: nút chọn, nút radio, thanh trượt, tay nắm chọn chữ, nền menu, biểu tượng đăng nhập Google, biểu tượng hỗ trợ/chat, thông báo, trạng thái mất mạng/lỗi/tải lại và các kích thước launcher icon.

Nhóm Android có nhiều bản cùng hình nhưng khác mật độ màn hình (`ldpi`, `mdpi`, `hdpi`, `xhdpi`, `xxhdpi`, `xxxhdpi`). Đây là các file riêng cần giữ đúng đường dẫn và không gộp chỉ vì hình trông giống nhau.

### 71 tệp thuộc nhóm 3D

Là các bản đồ môi trường và ánh sáng như `env_game`, `env_menu`, `env_wardrobe`, `irradiance_game`, `irradiance_menu` và các biến thể theo chủ đề/nhân vật. Chúng hỗ trợ ánh sáng/phản chiếu trong cảnh 3D; không phải hình chân dung công trình hoặc quân, cũng không thay thế mô hình GLB và texture SCTX theo model.

**Trạng thái:** 340/340 file đạt kiểm tra kỹ thuật và xem trước; tất cả vẫn `NEEDS_REVIEW`. Chưa tạo mapping artwork hoặc cho phép runtime sử dụng tự động. Hình biểu tượng Barbarian trong launcher icon chỉ xác nhận đó là hình launcher của ứng dụng, không phải bằng chứng để gán ảnh cho mọi GlobalID Barbarian.
## Kiểm tra định dạng các container SC


## Kiểm tra định dạng các container SC

Đã kiểm tra toàn bộ **342 tệp SC** có trong danh mục tài nguyên:

- 341 tệp SC nằm trong nhóm hình ảnh đính kèm.
- 1 tệp `supercell_id.sc` nằm trong nhóm 2D/UI trực tiếp.
- 342/342 tệp đã xác minh kích thước và SHA-256.
- 342/342 có chữ ký `SC`, phiên bản container **v6**, vùng descriptor hợp lệ.
- Không có tệp SC v5 hoặc header lỗi/không xác định.

Có 137 tệp `info_*.sc` đã được xem trước ở các đợt trước. Còn 205 tệp SC không thuộc nhóm info (gồm container nhân vật, công trình, nền cảnh, giao diện, hiệu ứng và sự kiện) cần được kiểm tra nội dung/export theo từng nhóm. Header v6 hợp lệ không có nghĩa là mọi ảnh/hoạt ảnh trong container đã được giải mã hoặc dựng thành công.

Báo cáo: [SC header audit — workflow 51266755816](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51266755816). Toàn bộ file nguồn vẫn nguyên trạng; không tự tạo mapping artwork.


## Xem trước container đồ họa `sc/buildings.sc`

Đã đọc một container SC v6 có đường dẫn `attachment-assets/files/sc/buildings.sc`:

- Dung lượng: **2.400.268 byte**; SHA-256 đã kiểm tra.
- Có 20.885 tài nguyên được lập chỉ mục và 3.076 tên export được khai báo bên trong container.
- Từ các bảng nguồn APK, tìm được **233 dòng tham chiếu chính xác**, thuộc **228 GlobalID riêng**, trỏ tới **180 tên hình riêng biệt**.
- 84 tham chiếu từ bảng công trình tạo 70 tên hình; 111 tham chiếu từ bảng chướng ngại vật tạo 95 tên; bảng bẫy có 18 tham chiếu hình và 5 tham chiếu ảnh lớn; bảng trang phục có 15 tham chiếu hình bóng.
- Đã tìm đủ và render 180/180 tên hình; lấy mẫu 333 khung hình; tạo 12 bảng ảnh. Không có lỗi đọc container, thiếu texture hoặc lỗi render. Các texture SCTX ngoài container được kiểm tra đúng đường dẫn, kích thước và SHA-256.

Ảnh xem trước gồm công trình, phòng thủ, đồ vật Nhà thợ xây, bẫy, đá/cây/chướng ngại vật, đồ trang trí sự kiện và mùa lễ. Do nhiều bảng logic cùng sử dụng `sc/buildings.sc`, đây không chỉ là kho ảnh công trình. Những mục `ShadowSWF` là hình bóng, không phải ảnh chân dung đầy đủ của trang phục.

Đây là bản xem trước gần đúng bằng bộ đọc/render offline, không phải hình render chính thức của game. Chưa gán mapping ảnh cho GlobalID, chưa xác nhận cấp độ/Base/role và chưa cho phép runtime tự sử dụng. Tất cả trạng thái duyệt artwork được giữ nguyên.
