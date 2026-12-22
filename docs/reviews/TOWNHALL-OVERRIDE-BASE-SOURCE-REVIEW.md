# Town Hall variant — rà soát nguồn cho 3 OverrideExportNameBase unresolved

- Catalog fingerprint: \`19.32.2\`; APK build: \`19.32.4\`.
- Scope: chỉ ba refs \`logic/special_abilities.OverrideExportNameBase\`, rows 1964, 1966, 1968.
- Read-only source review. Không đổi asset-map, runtime refs, SC/SCTX/APK hoặc artwork approval.

## Kết luận

\`sc/buildings.sc\` là ứng viên có ngữ cảnh nguồn hỗ trợ mạnh hơn, nhưng chưa có trường nguồn trực tiếp nào gắn riêng \`OverrideExportNameBase\` với SWF path. Cả \`sc/buildings.sc\` và \`sc/building_bases.sc\` đều chứa các exact ExportName cần tìm, đều có dual path evidence hợp lệ, asset UUID riêng và binary lưu trong kho. Ba tham chiếu vì vậy **tiếp tục unresolved**.

## 1. Chuỗi liên kết logic

| special_abilities row | OverrideExportName | OverrideExportNameBase | OverrideSWF |
|---|---|---|---|
| 1964 ArcherTownHallVariantAbility | \`town_hall_lvl19_archer\` | \`townhall_base\` | rỗng |
| 1966 BarbarianTownHallVariantAbility | \`town_hall_lvl19_barbarian\` | \`townhall_lvl10_base\` | rỗng |
| 1968 WizardTownHallVariantAbility | \`town_hall_lvl19_wizard\` | \`townhall_base\` | rỗng |

Mỗi ability nối chính xác tới một hàng \`logic/building_variants\` qua \`SpecialAbilities\`. Cả ba hàng variant đều chỉ rõ \`Building=Town Hall\`, \`IconSWF=sc/buildings.sc\`; \`IconExportName\` bằng chính xác \`OverrideExportName\` tương ứng.

| building_variants row | Variant | SpecialAbilities | IconExportName |
|---|---|---|---|
| 3 | Wizard Town Hall | WizardTownHallVariantAbility | town_hall_lvl19_wizard |
| 5 | Archer Town Hall | ArcherTownHallVariantAbility | town_hall_lvl19_archer |
| 7 | Barbarian Town Hall | BarbarianTownHallVariantAbility | town_hall_lvl19_barbarian |

Đây là liên kết trực tiếp giữa variant ability và bundle \`sc/buildings.sc\` cho các export chính/biểu tượng. Nhưng \`IconSWF\` là field đi cùng \`IconExportName\`; nguồn không tuyên bố trực tiếp nó là container của \`OverrideExportNameBase\`.

## 2. Nguồn Town Hall gốc và hàng cấp 10

Trong \`logic/buildings\`:

- Row 3: \`Name=Town Hall\`, \`GlobalID=1000001\`, \`SWF=sc/buildings.sc\`, \`ExportNameBase=townhall_base\`.
- Row 12: \`BuildingLevel=10\`, \`ExportNameBase=townhall_lvl10_base\`; SWF rỗng trên hàng tiếp diễn.
- Crosswalk \`logic-asset-links/tables/logic_buildings/part-0001.json\` xác nhận row 12 là \`continuation_row_candidate\`, anchor row 3 / GlobalID \`1000001\`, path nguồn là row 3, và \`sc/buildings.sc\` được xác minh bằng exact movie-clip tuple cho \`town_hall_lvl10\`.

Các giá trị \`ExportNameBase\` của Town Hall trùng chính xác với các giá trị trong ba ability rows. Đây là bằng chứng ngữ cảnh mạnh cho \`sc/buildings.sc\`, nhưng không phải một trường \`SWF + OverrideExportNameBase\` cùng hàng tại \`logic/special_abilities\`.

## 3. Hai candidate assetdata chính xác vẫn tồn tại

SCINDEX movie-clip có **hai** container độc lập cho từng tên. Trong mỗi record, value-index path và FlatBuffer SWF path đều khớp; assets.scdb UUID chính xác; binary hiện diện và đã lưu SHA-256.

| ExportName | Container | movie-clip row | key hex | asset UUID |
|---|---|---:|---|---|
| townhall_base | sc/building_bases.sc | 459 | 6c939eb53d514d43a2eb560ac4074f15 | 4b18244b-6f50-75d6-afbd-cecae55f9a3c |
| townhall_base | sc/buildings.sc | 3275 | f0a38eeaf73c45869b67a4b3ba668a9a | 4b18244b-4080-fcdd-00cb-8a4990dfdfd8 |
| townhall_lvl10_base | sc/building_bases.sc | 461 | bf25c6c033134d4983542b37885bfc29 | 4b18244b-6f50-75d6-afbd-cecae55f9a3c |
| townhall_lvl10_base | sc/buildings.sc | 3276 | d05af8dbbce942df9c326bbe7a61c790 | 4b18244b-4080-fcdd-00cb-8a4990dfdfd8 |

**Binary evidence:**

- \`sc/building_bases.sc\`: stored at \`attachment-assets/files/sc/building_bases.sc\`; SHA-256 \`6c80a63cec32993169e1f5c3d9380fe11e38e3d6f21b4b9c0253a65c69965c8c\`.
- \`sc/buildings.sc\`: stored at \`attachment-assets/files/sc/buildings.sc\`; SHA-256 \`a811e5c247bcbed4e48c56d9e2eb2fc9432be4a846e50192b071dff34172592a\`.

Asset UUIDs are asset-registry identifiers, not game GlobalIDs.

## 4. Vì sao chưa đổi mapping

1. \`OverrideSWF\` trống ở cả ba \`special_abilities\` rows.
2. \`building_variants.IconSWF\` ghép với \`IconExportName\` (được đối chiếu chính xác với \`OverrideExportName\`), không ghép trực tiếp với \`OverrideExportNameBase\`.
3. \`logic/buildings\` có path \`sc/buildings.sc\` trong ngữ cảnh Town Hall và base export values trùng chính xác, nhưng mapping engine hiện không có schema rule được xác nhận rằng \`ExportNameBase\` phải kế thừa chính SWF của \`ExportName\` khi hai trường không có path field riêng.
4. Cả hai candidate đều là exact, stored, hash-verified APK assets. Candidate đếm theo export-name đơn thuần vẫn là 2 container/path, không phải unique match.

Do đó, không áp dụng \`exact_unique_export_name_from_assetdata_scindex\`; không chọn path chỉ vì một nguồn có vẻ hợp lý hơn. Để giải quyết dứt điểm cần một quan hệ APK-side xác định SWF dành riêng cho \`OverrideExportNameBase\` (ví dụ field path cùng hàng, hoặc schema relation/runtime metadata được giải mã từ APK).

## Trạng thái sau rà soát

| Mục | Trạng thái |
|---|---|
| Ba refs trong asset-map | \`unresolved\`, giữ nguyên |
| Candidate ngữ cảnh hỗ trợ mạnh hơn | \`sc/buildings.sc\` |
| Candidate khác vẫn hợp lệ | \`sc/building_bases.sc\` |
| Mapping được giải quyết | 0 |
| Runtime mapping được thay đổi | Không |
| Artwork mapping/approval được thay đổi | Không |
| Source APK/SC/SCTX được sửa | Không |

Rà soát này bổ sung provenance cho quyết định giữ unresolved; nó không thay thế hoặc làm yếu đi chính sách exact/unique mapping.
