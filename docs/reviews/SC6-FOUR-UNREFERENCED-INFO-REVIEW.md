# SC v6 — Rà soát 4 container info chưa có logic path

- Catalog fingerprint: \`19.32.2\`
- APK build: \`19.32.4\`
- Workflow: [run 51159628807](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51159628807) — success
- Scope: \`info_elprimo.sc\`, \`info_jolly_ram_rider.sc\`, \`info_pumpkin_barbarian.sc\`, \`info_rocketeer.sc\`.

## Kết quả kiểm tra

| Hạng mục | Kết quả |
|---|---:|
| Container đã xác minh size/SHA-256 | 4/4 |
| Container giải mã SC v6 | 4/4 |
| Named exports | 5 |
| Named resources render | 5/5 |
| Lỗi render | 0 |
| Exact assetdata movie-clip pairs | 5/5 |
| Bundle được lưu trong catalog | 5/5 |
| Logic path references trực tiếp tới bốn file | 0 |

## Kết quả hình ảnh

| Container | ExportName | PNG | Kết quả |
|---|---|---:|---|
| \`info_elprimo.sc\` | \`temp_dummya3\` | 1×1 | Alpha = 0, không có nội dung nhìn thấy |
| \`info_jolly_ram_rider.sc\` | \`unit_ramRider_big\` | 218×254 | Có hình người cưỡi Ram, trang trí theo chủ đề lễ hội |
| \`info_pumpkin_barbarian.sc\` | \`temp_dummya2\` | 1×1 | Alpha = 0, không có nội dung nhìn thấy |
| \`info_pumpkin_barbarian.sc\` | \`unit_pumpkin_barbarian_big\` | 1×1 | Alpha = 0, không có nội dung nhìn thấy |
| \`info_rocketeer.sc\` | \`temp_dummy6\` | 1×1 | Alpha = 0, không có nội dung nhìn thấy |

Bốn PNG trong suốt đều là file 70 byte, 1×1 pixel, alpha hoàn toàn bằng 0. Đây là trạng thái preview của renderer offline; không kết luận file/container không được game sử dụng ở runtime.

## Đối chiếu assetdata

Năm named exports có exact tuple \`(SWF path, ExportName)\` trong \`assetdata.scindex/movie-clip\`; tất cả bundle đều có trong kho APK:

| Container | ExportName | movie-clip row | Bundle UUID |
|---|---|---:|---|
| \`info_elprimo.sc\` | \`temp_dummya3\` | 19275 | \`4b18244b-6083-b049-20e9-af1febcf8925\` |
| \`info_jolly_ram_rider.sc\` | \`unit_ramRider_big\` | 19319 | \`4b18244b-9459-61fd-1496-b8da3ef88fe4\` |
| \`info_pumpkin_barbarian.sc\` | \`temp_dummya2\` | 19372 | \`4b18244b-4e17-eda1-2e5b-08e7da2e0b4b\` |
| \`info_pumpkin_barbarian.sc\` | \`unit_pumpkin_barbarian_big\` | 19373 | \`4b18244b-4e17-eda1-2e5b-08e7da2e0b4b\` |
| \`info_rocketeer.sc\` | \`temp_dummy6\` | 19378 | \`4b18244b-e832-38c9-a833-e3679829eb2b\` |

Exact assetdata match chỉ xác nhận export tồn tại trong bundle; nó không tự xác định GlobalID hoặc entity sở hữu.

## Đối chiếu logic để tránh gán nhầm

- **Pumpkin Barbarian Armored:** \`logic/characters\` row 765 có GlobalID \`4000048\`, TID \`TID_PUMPKIN_BARBARIAN\`, nhưng source art của row là \`sc/info_barbarian.sc\` / \`unit_barbarian_big\`, không phải \`info_pumpkin_barbarian.sc\`. Bản ghi \`124000049\` trong \`logic/expendable_combat_items\` chỉ có Name/GlobalID/TID/InfoTID, không có asset path hay ExportName.
- **Ram Rider:** \`logic/characters\` row 843 có GlobalID \`4000094\`, TID \`TID_CHARACTER_RAM_RIDER\`; source art trỏ tới \`sc/info_cookie_ramrider.sc\` / \`unit_cookie_ramrider_big\`, không phải \`info_jolly_ram_rider.sc\`. Bản ghi \`124000050\` trong \`logic/expendable_combat_items\` không có asset path hay ExportName.
- **El Primo:** \`ElPrimoPlaceholderAbility\` tại \`logic/special_abilities\` row 1291 có \`IsPlaceholder=TRUE\`; \`BigPicture\` và \`BigPictureSWF\` đều rỗng. Không có GlobalID trực tiếp hoặc source asset pair trong row này.
- **Rocketeer:** không tìm thấy entity/logic row Rocketeer phù hợp trong các bảng logic đã giải mã.

Có 37 kết quả tìm theo từ khóa trong logic tables, nhưng chúng chỉ là ngữ cảnh từ khóa; không được chuyển thành asset links. Crosswalk xác nhận số dòng tham chiếu đường dẫn trực tiếp tới bốn file là 0.

## Trạng thái và giới hạn

- Tất cả preview là SC-Studio approximate offline rendering, không phải Titan Engine.
- \`globalIdsAssigned=0\`; \`artworkMappingsCreated=0\`; \`runtimeApprovalChanged=false\`.
- Không thay đổi SC/SCTX/APK gốc, registry canonical hoặc source manifests.
- \`info_jolly_ram_rider.sc\` giữ ở \`UNMAPPED_NEEDS_REVIEW\` dù ảnh hiển thị được; không gán nó cho GlobalID Ram Rider.
- Ba container còn lại có export 1×1 trong suốt; tiếp tục giữ trong danh mục, không xóa và không gán ID.
