# Review 3D source links: Mortar Rocket — 2026-12-24

## Phạm vi

- Repository: `HUY-HOA/KHO-ID-COC`
- APK build: `19.32.4`
- Embedded game-data fingerprint: `19.32.2`
- PR branch: `audit/complete-apk-extraction-gaps-2026-12-23`
- Mục tiêu: chọn một mẫu 3D có đủ quan hệ nguồn để kiểm tra đường dẫn Geometry → Texture → NormalMap → MaterialMap sau hai mẫu nhân vật Barbarian King và Archer Queen.

## Kết luận về mẫu công trình phòng thủ

Không tìm thấy direct source-linked GLB nào được khai báo là hình học công trình phòng thủ trong các crosswalk 3D hiện hành:

1. `3d-assets/3d-table-asset-links.json` là báo cáo cho bảng `3d.csv`, được phân loại là liên kết projectile/effect. Báo cáo có 6 source rows, 6 GlobalID trực tiếp, 24 source references, 24/24 exact-resolved references và 0 unresolved/ambiguous.
2. `3d-assets/logic-3d-asset-links.json` ghi rõ phạm vi là direct source-field paths từ `logic/skins`; 1.472 references thuộc 339 GlobalID. Đây là crosswalk model/skin, không phải bảng công trình.
3. Do đó không được dùng một mô hình projectile, skin hoặc hiệu ứng rồi gọi là mô hình 3D của Mortar/Cannon/phòng thủ. Điều này **không** chứng minh game không có artwork công trình; các hình công trình có thể nằm trong SC/SCTX hoặc nguồn khác và cần một crosswalk riêng.

## Mẫu thay thế có đủ nguồn: Mortar Rocket

Đã chọn `Mortar Rocket`, GlobalID `69000000`, source row index 3 của `3d.csv`. Đây là **đạn/projectile**, không phải công trình Mortar phòng thủ.

Bốn trường nguồn đều nối exact, phân biệt hoa/thường, tới asset manifest và có cờ `presentInApk=true`, `storedInRepository=true`:

| Source field | APK asset path | Kích thước | SHA-256 |
|---|---|---:|---|
| Geometry | `sc3d/mortar_rocket_01.glb` | 8.372 B | `e89cd0a17a5a3f08a5b4681e1e8f8bfb5a27537eb4d9f991b0ef6732bb4a3a05` |
| Texture | `sc3d/mortar_rocket_01_tex.sctx` | 15.706 B | `5436d9544273eadbca6f6a347366629327b9145e5c9e93f9279f9cd7b1854cb6` |
| NormalMap | `sc3d/mortar_rocket_01_normal.sctx` | 23.942 B | `7b05f466f2f1d31c7798aab1d7eee77e43eb55529d4a379248248302714e4cd8` |
| MaterialMap | `sc3d/mortar_rocket_01_material.sctx` | 14.125 B | `f905b92cb3b2848d95c32c1fe1259ee88637813c0271ba158079d886252240e9` |

Các số liệu và hashes lấy từ `3d-assets/3d-table-asset-links.json`, vốn nối source path exact với `3d-assets/manifest.json`. Chúng xác nhận inventory/crosswalk, không thay thế việc chạy lại decoder trực tiếp cho bốn file trong một workflow riêng.

## Metadata GLB đã có trong báo cáo decode

`mortar_rocket_01.glb` có:

- GLB container và FLA2/BIN chunks đã được xác minh; toàn file 8.372 bytes, SHA-256 khớp manifest.
- Odin metadata: `status=VALID`, buffer layout `VALID`, không có validation errors.
- 1 mesh, 1 primitive, 1 node, 1 material; 0 animation và 0 skin.
- Material name: `Rocket_Mortar_Projectile_lvl_1`; shader: `character`; variables ghi nhận `textures`.
- Không có image/texture URI nhúng trong GLB; quan hệ texture được lấy từ source table `3d.csv`, không suy ra từ URI trong GLB.

Báo cáo tổng hợp hiện ghi `modelsRenderTested=0`, `runtimeApprovedAssets=0` và `artworkMappingsApproved=0`. Vì vậy mẫu này chưa được đánh dấu rendered, runtime-approved hoặc artwork VERIFIED.

## Trạng thái và bước tiếp theo

- Đã xác định một bộ 3D projectile có đủ bốn source references và binary trong kho.
- Đã loại trừ việc gán nhầm mẫu này thành công trình phòng thủ.
- Chưa chạy một workflow decoder/render riêng cho Mortar Rocket; không ghi nhận là preview/render PASS.
- Để kiểm tra đúng công trình phòng thủ, cần lần theo các bảng SC/SCTX, source Base/ExportName và artwork registry dành cho building; không thể lấy mẫu thay thế từ `sc3d` projectile/skin.
