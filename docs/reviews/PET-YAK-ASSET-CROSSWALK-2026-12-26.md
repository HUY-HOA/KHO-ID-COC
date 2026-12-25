# Pet Yak / Mighty Yak — kiểm toán ID và tài nguyên APK

**Ngày kiểm toán:** 26/12/2026  
**Nguồn:** APK build 19.32.4, game-data fingerprint 19.32.2  
**Kho dữ liệu chuẩn:** `HUY-HOA/KHO-ID-COC`  
**Bản ghi cấu trúc:** `data/generated/19.32.2/entity-audits/pet-yak.json`

## 1. Kết luận về danh tính — không gộp nhầm ID

Pet **Mighty Yak** được tìm thấy tại `logic/pets.csv`, row 18. Bản ghi có:

- `TID_PET_WALLBUSTER`
- `InfoTID = TID_PET_WALLBUSTER_INFO`
- `DefaultSkin = PetYakDefault`

Bảng `logic/pets` không cung cấp GlobalID trực tiếp cho dòng Pet này. Vì vậy, bản ghi Pet giữ `globalId = null`.

Skin mặc định `PetYakDefault` nằm trong `logic/skins.csv`, row 93 và có GlobalID **52000082**. Hai dòng nối nhau bằng phép so khớp chính xác:

`logic/pets.DefaultSkin = PetYakDefault` → `logic/skins.Name = PetYakDefault`

Đây là quan hệ **Pet → DefaultSkin**, không phải bằng chứng rằng Pet có GlobalID 52000082. GlobalID skin được giữ riêng.

Một record khác trong `csv/animations_logic.scindex` có tên `PetYakDefault`, GlobalID **5000452**. Đây là ID của record animation logic trong namespace riêng, không thay thế ID của Pet hoặc Skin.

## 2. Dữ liệu Pet và các cấp

Đã lưu 15 dòng cấp Mighty Yak từ source table, gồm toàn bộ trường không rỗng theo đúng kiểu chuỗi nguồn, kèm row index gốc. Không tự chuyển đổi đơn vị hoặc bổ sung giá trị còn trống.

Một số trường quan trọng ở cấp 1: HP 3.750, DPS 60, tốc độ 300, tầm đánh 120, AttackSpeed 2100, HousingSpace 20, LaboratoryLevel 3. Bảng đầy đủ theo cấp nằm trong JSON kiểm toán.

Pet source còn khai báo các giá trị hiệu ứng:
- DeployEffect: `Bulldozer Deploy`
- AttackEffect: `Bulldozer Attack`
- HitEffect: `Golem Hit`
- DieEffect: `Bulldozer Die`
- Animation: `PetYakDefault`
- SpecialAbilities: `BulldozerPlaceholderAbility`

## 3. Hình ảnh 2D

Hai SWF container có trong kho và có size/SHA-256:

| Container | UUID | Vai trò nguồn |
|---|---|---|
| `sc/ui.sc` | `4b18244b-a6ab-e17d-c661-81e88a5ff731` | Icon / ArmyTrainingPicture container |
| `sc/info_pet_mightyyak.sc` | `4b18244b-c7da-35ea-a7a5-73327f09b5b9` | BigPicture / collection large icon |

Đã xác minh các export join chính xác:
- `icon_unit_pet_bulldozer` — `sc/ui.sc`, movie-clip row 23980.
- `unit_pet_mightyyak_big` — `sc/info_pet_mightyyak.sc`, movie-clip row 19354.
- `card_pet_mightyyak_big` — `sc/info_pet_mightyyak.sc`, movie-clip row 19353.

Visual review run **51162828376** đã render 39 exports, trong đó container Mighty Yak render được cả hai export `card_pet_mightyyak_big` và `unit_pet_mightyyak_big`. Tuy nhiên báo cáo vẫn đánh dấu `UNMAPPED_NEEDS_REVIEW`, không tạo GlobalID hoặc canonical artwork mapping. Đây là trạng thái đúng vì hai bảng logic nguồn không có GlobalID trực tiếp.

Trường `ArmyTrainingPicture = hero_art_pet_yak` có trong Pet row, nhưng hiện chưa tìm thấy movie-clip export exact trong báo cáo link. Giữ unresolved, không ghép theo tên.

Skin row 93 cũng có `Icon = image/skin_icons/bk_original.sctx`; binary có hash, nhưng đây là icon mặc định chung, không được tuyên bố là ảnh Mighty Yak độc quyền.

## 4. Mô hình 3D, texture và biến thể

Skin GlobalID 52000082 có bốn đường dẫn 3D trực tiếp từ row 93 của `logic/skins.csv`; tất cả đều có asset registry link và binary size/SHA-256 khớp:

| Trường nguồn | Tài nguyên | Trạng thái |
|---|---|---|
| Geometry | `sc3d/yak_default_geo.glb` | Exact source path + binary verified |
| Texture | `sc3d/yak_default_a.sctx` | Exact source path + binary verified |
| NormalMap | `sc3d/yak_default_n.sctx` | Exact source path + binary verified |
| MaterialMap | `sc3d/yak_default_m.sctx` | Exact source path + binary verified |

Ngoài bốn file trên, manifest/SCDB còn có bảy GLB trong họ file `yak_default_*` mang animation data Odin hợp lệ: Attack, Cheer, Idle, Menu, Sleep, Stunned và Walk. Có thêm hai phiên bản geometry LOD1/LOD2. Các binary này đều được hash-verify và metadata decode; tuy nhiên Skin source row không có field chứa trực tiếp các path animation/LOD. Do đó chúng được ghi là **asset-family candidates**, không tự nâng thành direct source links.

Bộ giải mã metadata ghi nhận:
- Attack: 27 keyframes, khoảng 30 fps.
- Cheer: 129 keyframes, khoảng 30 fps.
- Idle: 79 keyframes, khoảng 30 fps.
- Menu: 144 keyframes, khoảng 30 fps.
- Sleep: 79 keyframes, khoảng 30 fps.
- Stunned: 79 keyframes, khoảng 30 fps.
- Walk: 27 keyframes, khoảng 30 fps.

Workflow Pet Yak static preview **51670153282** đã PASS. Artifact **17801368866** xác minh bốn file nguồn trực tiếp, giải mã ba SCTX texture và render mô hình geometry thành một khung hình tĩnh. Đây là offline Blender / Principled BSDF approximation, không phải Titan/Android runtime render. MaterialMap được giữ chưa kết nối vì chưa đủ bằng chứng sampler/channel; bảy animation clip chưa được import vào preview.

## 5. Âm thanh

Ba file có mặt trong `media-assets/attachments-manifest.json`, có stored binary và SHA-256:

- `sfx/clash_pet_yak_atk_01.ogg`
- `sfx/clash_pet_yak_dep_01.ogg`
- `sfx/clash_pet_yak_die_01.ogg`

Chúng được lưu là **name-based candidates**. Chưa có direct source row nối ba path này tới `Bulldozer Attack`, `Bulldozer Deploy` và `Bulldozer Die`. Không gán mapping âm thanh theo suy đoán tên.

## 6. Quy tắc trạng thái trong kho

1. **Exact / hash-verified:** đường dẫn nguồn trực tiếp được đối chiếu asset registry, manifest, kích thước và SHA-256.
2. **Candidate:** tài nguyên có trong manifest/SCDB và khớp họ tên hoặc cấu trúc, nhưng thiếu field nguồn nối trực tiếp.
3. **Needs visual review / NOT_VERIFIED:** đã tìm thấy hoặc render được hình, nhưng chưa phê duyệt quan hệ artwork canonical.
4. **Unresolved:** source field tồn tại nhưng chưa có exact export/path relation.

Crosswalk canonical trong PR #16 hiện có năm candidate links của Skin 52000082; tất cả vẫn `NOT_VERIFIED`. Không thay đổi runtime approval. Audit mới bổ sung lớp entity Pet riêng thay vì ghi Pet thành một GlobalID giả.

## 7. Phần còn thiếu để tuyên bố hoàn tất tuyệt đối

- Nguồn APK hiện tại không cung cấp GlobalID trực tiếp cho bản ghi Pet Mighty Yak.
- Chưa có exact movie-clip export cho `hero_art_pet_yak`.
- Chưa có direct source-path join từ record animation logic 5000452 tới bảy GLB animation clips.
- Chưa nối ba audio path tới các effect field của Pet bằng một source relation xác định.
- Canonical artwork mapping vẫn cần duyệt và phê duyệt; visual preview không tự động phê duyệt mapping.
- Chưa có kiểm thử renderer Titan/Android đầy đủ cho mô hình, texture và animation.

**Kết luận:** dữ liệu Pet Yak được kiểm toán sâu và đã có nhiều binary/nguồn liên kết được xác minh, nhưng trạng thái tổng thể vẫn là **PARTIALLY_COMPLETE_WITH_SOURCE_VERIFIED_ASSETS**. Không thể gọi là hoàn tất 100% hoặc production/runtime verified cho tới khi các khoảng thiếu trên có bằng chứng nguồn và kiểm thử tương ứng.

> Bản ghi này không cấp quyền tái phân phối tài nguyên Supercell. Quyền sử dụng, license và allowlist phát hành vẫn phải được rà soát riêng.
