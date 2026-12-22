# SC v6: Rà soát ExportName chưa có liên kết trực tiếp

- Catalog fingerprint: `19.32.2`
- Source APK build: `19.32.4`
- Phạm vi: 12 ExportName trong 22 info-container SC v6 không có direct GlobalID → assetdata ExportName evidence trước đó.
- Chế độ: kiểm toán chỉ đọc; không gán GlobalID, không tạo/duyệt artwork mapping.

## Kết luận

1. Năm ExportName ảnh kỹ năng tướng có bằng chứng cặp trường cùng hàng `logic/heroes`: `BigPictureSWF` + `AbilityBigPictureExportName`. Có sáu hàng nguồn vì BB Battle Copter và Dragon Duke dùng chung cùng một tệp/export. Bảng heroes không có cột GlobalID; các cặp này được giữ ở mức row/Name/TID, không gán GlobalID.
2. Bộ tạo `logic-asset-links` trước đây chỉ nhận `BigPictureExportName`, bỏ sót `AbilityBigPictureExportName`. Đã sửa schema-pair rule và thêm regression test. Exact movie-clip lookup vẫn bắt buộc; không có record thì trạng thái là `export_not_found_exact`.
3. `unit_pet_sneezy_big` xuất hiện trong `info_pet_raven.sc` nhưng nguồn logic Sneezy chỉ rõ `sc/info_pet_sneezy.sc`; occurrence trong Raven được phân loại là duplicate/unlinked, không gán cho Raven hoặc Sneezy.
4. Hai GlobalID `124000049` (Pumpkin Barbarian Armored) và `124000050` (Ram Rider) chỉ là ngữ cảnh từ `logic/expendable_combat_items`. Các hàng đó không chứa đường dẫn SC hoặc ExportName; do đó không đủ căn cứ để nối đến `info_pumpkin_barbarian.sc` hay `info_jolly_ram_rider.sc`.
5. `info_elprimo.sc` có ngữ cảnh `ElPrimoPlaceholderAbility`, nhưng record `logic/special_abilities` là placeholder, không có BigPicture path/export. `info_rocketeer.sc` không tìm thấy tham chiếu logic hoặc entity ID phù hợp.

## Danh sách 12 ExportName

| ExportName | Container | Kết luận |
|---|---|---|
| `unit_elder_ability_big` | `info_ancientelder.sc` | Direct same-row source pair, no GlobalID |
| `unit_battlecopter_ability_big` | `info_battlecopter.sc` | Direct same-row source pair; two source rows, no GlobalID |
| `temp_dummya3` | `info_elprimo.sc` | Placeholder context only; no asset pair |
| `unit_ramRider_big` | `info_jolly_ram_rider.sc` | Entity GlobalID context only; no source asset pair |
| `unit_minion_prince_ability_big` | `info_minion_prince.sc` | Direct same-row source pair, no GlobalID |
| `unit_pet_sneezy_big` | `info_pet_raven.sc` | Exact source reference belongs to different container `info_pet_sneezy.sc`; duplicate occurrence in Raven |
| `unit_pet_bubble_spirit_big` | `info_pet_raven.sc` | No exact logic or assetdata reference found |
| `temp_dummya2` | `info_pumpkin_barbarian.sc` | No exact logic export reference found |
| `unit_pumpkin_barbarian_big` | `info_pumpkin_barbarian.sc` | Entity GlobalID context only; no source asset pair |
| `temp_dummy6` | `info_rocketeer.sc` | No logic reference or entity ID found |
| `unit_royal_champion_ability_big` | `info_royal_champion.sc` | Direct same-row source pair, no GlobalID |
| `unit_warmachine_ability_big` | `info_warmachine.sc` | Direct same-row source pair, no GlobalID |

## Sáu hàng nguồn cho năm ability ExportName

| source row | Name | TID | BigPictureSWF | AbilityBigPictureExportName |
|---:|---|---|---|---|
| 233 | Grand Warden | `TID_GRAND_WARDEN` | `sc/info_ancientelder.sc` | `unit_elder_ability_big` |
| 418 | BB Battle Copter | `TID_HERO_BATTLE_COPTER` | `sc/info_battlecopter.sc` | `unit_battlecopter_ability_big` |
| 539 | Dragon Duke | `TID_DRAGON_DUKE` | `sc/info_battlecopter.sc` | `unit_battlecopter_ability_big` |
| 439 | Minion Prince | `TID_MINION_HERO` | `sc/info_minion_prince.sc` | `unit_minion_prince_ability_big` |
| 358 | Royal Champion | `TID_HERO_ROYAL_CHAMPION` | `sc/info_royal_champion.sc` | `unit_royal_champion_ability_big` |
| 323 | BB Battle Machine | `TID_WARMACHINE` | `sc/info_warmachine.sc` | `unit_warmachine_ability_big` |

## Bốn tệp không có logic path reference

| File | Bytes | ExportName(s) | SHA-256 |
|---|---:|---|---|
| `info_elprimo.sc` | 284 | `temp_dummya3` | `dc801b50c1b77fc68bc5c1241603758c0ffdcc37d8fc3e69ed15377cf04aee8e` |
| `info_jolly_ram_rider.sc` | 47,292 | `unit_ramRider_big` | `4d14dc4365d601eff964654ca723b2dcf555ae040c535242b21a18ea5250e31f` |
| `info_pumpkin_barbarian.sc` | 416 | `temp_dummya2`, `unit_pumpkin_barbarian_big` | `b3be2181371b30ef6cc7f513770aeb042f85a261f5eacfda49c58a8b10c30b64` |
| `info_rocketeer.sc` | 280 | `temp_dummy6` | `7ef022106c6ad6d175dc7c607dd864cdf6b2c0ad531dac3643ab05aa8bef2564` |

## Thay đổi mã và CI

- Fix: `scripts/build-logic-asset-links.py`, commit `e49ad04f5379e6b5447a73b7b17b7b2588834845`.
- Regression test: `tests/test-build-logic-asset-links.py`, commit `ac74e6a49e43cc76200974c72950d6fe7a1ac02a`.
- Multi-table SCINDEX / exact asset crosswalk: [run 51155998815](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51155998815) và [run 51156045330](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51156045330) — success.
- ID lookup test: [run 51156045349](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51156045349) — success.

## Hạn chế và trạng thái

- Dữ liệu sinh hiện có trong `data/generated/19.32.2/logic-asset-links/` chưa được rebuild từ quy tắc mới. Script và test đã cập nhật; artifact crosswalk canonical vẫn là output cũ cho đến lần rebuild có kiểm soát.
- Các direct same-row hero pairs không tạo GlobalID vì nguồn `logic/heroes` không có cột GlobalID.
- `globalIdsAssigned=0`; `artworkMappingsCreated=0`; `runtimeApprovalChanged=false`; source SC/SCTX/APK bytes không bị sửa.
- Không build APK, không deploy production, không sửa artwork registry hoặc runtime approvals.
