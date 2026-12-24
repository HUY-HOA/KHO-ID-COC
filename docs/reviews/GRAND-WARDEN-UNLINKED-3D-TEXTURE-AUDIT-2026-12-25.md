# Audit ba texture SCTX Grand Warden chưa có liên kết nguồn trực tiếp — 25/12/2026

**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Fingerprint:** `19.32.2`

## Mục tiêu và phạm vi

Kiểm tra ba tệp SCTX đang có trong `3d-assets/manifest.json` nhưng chưa xuất hiện trong hai crosswalk 3D trực tiếp hiện hành:

- `data/generated/19.32.2/3d-assets/logic-3d-asset-links.json` — các trường nguồn trực tiếp trong `logic/skins`.
- `data/generated/19.32.2/3d-assets/3d-table-asset-links.json` — các trường nguồn trong `csv/3d`.

Việc đối chiếu dùng đường dẫn đầy đủ, phân biệt chữ hoa/thường. Không dùng basename, fuzzy matching, tên gần giống hoặc phỏng đoán từ tên nhân vật.

## 1. Binary tồn tại và có định danh trong asset-map

Cả ba đường dẫn xuất hiện đúng một lần trong manifest 3D, có `size_bytes`, SHA-256 và `stored_path`. Asset-map by-path ghi UUID như sau:

| Đường dẫn APK | Kích thước | SHA-256 | UUID |
|---|---:|---|---|
| `sc3d/grandwarden_default_01.sctx` | 279.011 bytes | `c99f2f0653207efc315eb6be57bd1370a0bedb313302851d7d82d1a9d1303726` | `7e654e71-1e5a-3dfe-be62-075639f706b8` |
| `sc3d/grandwarden_default_01_emission.sctx` | 9.364 bytes | `0674c03283b54e22ae5374c3c52b117d68233a13bfc07f3ab50c00281f919916` | `7e654e71-ae88-f516-ae3b-92a431e4214c` |
| `sc3d/grandwarden_default_01_material.sctx` | 211.682 bytes | `000f7a212bfcb3c65943895cc7101b6fb63ebf2041f774e45c14a91e7e894d7c` | `7e654e71-523e-bd8b-b2bd-1b2edc63ab7b` |

Kết quả xác minh ở bước này chỉ là **binary có trong APK catalog và path đã có UUID trong asset-map**. Không được diễn giải thành liên kết GlobalID hoặc mapping artwork.

## 2. Đối chiếu hai crosswalk nguồn trực tiếp

### `logic/skins`

Báo cáo có 5.284 source rows được quét, 1.472 tham chiếu `sc3d/`, 339 GlobalID và 1.415 source paths duy nhất. Trong đó 215 tham chiếu có binary lưu trữ đã xác minh; 1.257 tham chiếu còn metadata-only.

Không có bất kỳ đường dẫn nào trong ba tệp ở trên trong danh sách `references` của crosswalk này.

### `csv/3d`

Báo cáo có 6 source rows, 6 GlobalID, 24 tham chiếu chính xác và 19 đường dẫn tài nguyên duy nhất. Cả ba đường dẫn `grandwarden_default_01*.sctx` đều không xuất hiện trong crosswalk này.

Vì vậy, hiện chưa có direct source-field evidence nối ba UUID này với một GlobalID, skin, model geometry hoặc vai trò texture cụ thể.

## 3. Kiểm tra tránh gán nhầm GlobalID Grand Warden mặc định

Bảng nguồn `logic/skins.csv`, source row 7, định danh `GrandWardenDefault`, GlobalID `52000003`, khai báo trực tiếp bộ tài nguyên khác:

- Geometry: `sc3d/rig_gw_default_26_ig.glb`
- Texture: `sc3d/tex_gw_default_26_ig_d.sctx`
- NormalMap: `sc3d/tex_gw_default_26_ig_n.sctx`
- MaterialMap: `sc3d/tex_gw_default_26_ig_m.sctx`
- EmissionMap: `sc3d/tex_gw_default_26_ig_e.sctx`

Các đường dẫn này không phải ba tệp `grandwarden_default_01*.sctx`. Do đó, **không gán ba tệp đang kiểm tra cho GlobalID `52000003`** chỉ dựa vào chữ `grandwarden_default` trong tên file.

## 4. Quyết định audit

- Giữ nguyên cả ba binary và UUID trong catalog/asset-map.
- Ghi nhận trạng thái mô tả: `STORED_BUT_NO_DIRECT_SOURCE_LINK_IN_CURRENT_CROSSWALKS`.
- Không tạo GlobalID mapping, artwork mapping, model dependency hoặc role Material/Emission/Texture mới.
- Không thay đổi SHA-256, file nguồn, registry hay runtime approval.

**Kết luận:** đã kiểm tra được sự tồn tại, kích thước, SHA-256 và UUID của ba tệp; nhưng chưa tìm được direct source-field relation trong hai crosswalk 3D hiện có. Chúng không phải binary bị thiếu. Chúng là tài nguyên đã lưu nhưng chưa được nối nguồn trong phạm vi dữ liệu hiện được chứng minh.

## 5. Điều kiện để tiếp tục

Chỉ được nối các tài nguyên này khi tìm thấy một trong các bằng chứng có thể tái lập: source row khác khai báo exact path/UUID; schema tài nguyên trong APK chỉ rõ quan hệ; hoặc một APK/fingerprint khác có source table tương ứng. Không dùng tên file hoặc việc cùng nhóm nhân vật làm bằng chứng thay thế.

Không build APK ứng dụng, không deploy, không merge PR và không thay đổi hạ tầng trong audit này.
