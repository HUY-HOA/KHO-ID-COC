# SC v6 — Rà soát hình ảnh 18 container info có tham chiếu logic nhưng chưa có GlobalID

- Catalog fingerprint: \`19.32.2\`; APK nguồn: \`19.32.4\`.
- Workflow: [run 51162828376](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51162828376) — success.
- Workflow/script commit: \`3d7925b42e7a7551bfc5527c62657b421c2c94df\`.

## Kết quả

| Hạng mục | Kết quả |
|---|---:|
| Container chọn đúng | 18/18 |
| Xác minh size + SHA-256 | 18/18 |
| Giải mã SC v6 | 18/18 |
| Dependency texture kiểm tra exact | 18/18 |
| Dòng logic tham chiếu đường dẫn | 38 |
| Cặp assetdata exact path + ExportName | 44 |
| Named exports | 39 |
| Render thành công | 39/39 |
| Lỗi render | 0 |
| GlobalID được gán | 0 |
| Artwork mapping được tạo/phê duyệt | 0 |

## 18 container đã kiểm tra

| Container | Logic refs | Bảng nguồn | Named exports |
|---|---:|---|---:|
| \`info_ancientelder.sc\` | 1 | heroes | 2 |
| \`info_battlecopter.sc\` | 2 | heroes | 2 |
| \`info_flying_fortress.sc\` | 3 | capital_characters | 3 |
| \`info_minion_prince.sc\` | 2 | collection_items, heroes | 3 |
| \`info_mountain_golem.sc\` | 1 | capital_characters | 1 |
| \`info_pet_diggy.sc\` | 2 | collection_items, pets | 2 |
| \`info_pet_electro_owl.sc\` | 4 | collection_items, pets | 2 |
| \`info_pet_lassi.sc\` | 4 | collection_items, pets | 2 |
| \`info_pet_mightyyak.sc\` | 2 | collection_items, pets | 2 |
| \`info_pet_phasefennec.sc\` | 2 | collection_items, pets | 2 |
| \`info_pet_phoenix.sc\` | 3 | collection_items, pets | 2 |
| \`info_pet_poison_lizard.sc\` | 2 | collection_items, pets | 2 |
| \`info_pet_rage_jelly.sc\` | 2 | collection_items, pets | 2 |
| \`info_pet_raven.sc\` | 2 | collection_items, pets | 4 |
| \`info_pet_unicorn.sc\` | 2 | collection_items, pets | 2 |
| \`info_royal_champion.sc\` | 2 | collection_items, heroes | 3 |
| \`info_warmachine.sc\` | 1 | heroes | 2 |
| \`info_zappywagon.sc\` | 1 | capital_characters | 1 |

## Vì sao chưa thể gán GlobalID

38/38 dòng logic có \`identityContextStatus=no_direct_global_id\`. Đã kiểm tra schema của bốn bảng nguồn; tất cả đều không có cột GlobalID:

| Bảng nguồn | Số dòng | Có cột GlobalID |
|---|---:|---|
| \`logic/heroes\` | 566 | Không |
| \`logic/capital_characters\` | 165 | Không |
| \`logic/pets\` | 175 | Không |
| \`logic/collection_items\` | 121 | Không |

Đối chiếu chính xác 19 TID từ nhóm trên với \`logic/characters\` chỉ thu được sáu bản ghi \`TID_SKELETON\`, mang sáu GlobalID khác nhau: \`4000016\`, \`4000116\`, \`4000073\`, \`4000074\`, \`4000019\`, \`4000040\`. Không có trường trong APK chỉ ra dòng \`Skeleton\` thuộc một trong sáu ID này.

TID pet cũng bị lặp trong \`logic/pets\`: \`TID_PET_MELEEJUMPER\` xuất hiện ở LASSI, JumpAuraPet và Turtle (hai hàng deprecated); \`TID_PET_RANGEDATTACKER\` xuất hiện ở Electro Owl, SpeedupPet và AirSplitPetSpawnRemoved (hai hàng deprecated). Do đó TID/InfoTID chỉ được giữ làm ngữ cảnh, không dùng làm khóa GlobalID duy nhất.

## Export phụ trong Raven

\`info_pet_raven.sc\` chứa thêm hai named exports không được các dòng logic tham chiếu tới chính container này:
- \`unit_pet_sneezy_big\`: logic nguồn exact trỏ tới \`sc/info_pet_sneezy.sc\`, không phải Raven.
- \`unit_pet_bubble_spirit_big\`: chưa tìm được logic hoặc assetdata reference exact.

Cả hai giữ trạng thái \`UNMAPPED_NEEDS_REVIEW\`.

## Ảnh preview trùng byte

Ba cặp export tạo PNG có SHA-256 giống hệt nhau:
- Grand Warden: \`unit_elder_ability_big\` / \`unit_elder_big\`.
- Minion Prince: \`unit_minion_prince_ability_big\` / \`unit_minion_prince_big\`.
- Royal Champion: \`unit_royal_champion_ability_big\` / \`unit_royal_champion_big\`.

Đây chỉ là quan sát preview; không gộp asset canonical và không thay đổi role/mapping.

## Bảo toàn

Không gán GlobalID, không tạo artwork mapping, không thay đổi runtime approval, không sửa bytes SC/SCTX/APK hoặc registry canonical. SC-Studio là renderer offline xấp xỉ, không phải Titan Engine. Render thành công không chứng minh runtime mapping.

Bản JSON chi tiết được lưu tại \`data/generated/19.32.2/artwork-registry/reviews/sc6-18-logic-referenced-info-visual-review.json\`.
