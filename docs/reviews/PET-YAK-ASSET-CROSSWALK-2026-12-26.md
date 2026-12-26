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

Trường `ArmyTrainingPicture = hero_art_pet_yak` có trong Pet row và trỏ tới `sc/ui.sc`. SC-Studio đã xác định resource này là movieclip ID `22388` trong container đó và render được một frame. Workflow hậu-merge trên `main` [SC-Studio #51854516146](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854516146) xác nhận đây là named resource `movieclips`, resource ID `22388`, một frame và render thành công; dependency của container đã sẵn sàng. Artifact [17875765082](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854516146/artifacts/17875765082) chứa PNG preview cùng JSON evidence.

Bản ghi `assetdata.scindex/movie-clip` exact row/key cho tên này vẫn chưa có trong index hiện tại. Vì vậy lưu đây là **SC-Studio named-resource verification** dựa trên source field + container + parser resource, không bịa movie-clip row/key. Chưa gán GlobalID và chưa duyệt canonical artwork mapping; trạng thái review vẫn cần con người kiểm tra ý nghĩa artwork.

Skin row 93 cũng có `Icon = image/skin_icons/bk_original.sctx`; binary có hash, nhưng đây là icon mặc định chung, không được tuyên bố là ảnh Mighty Yak độc quyền.

## 4. Mô hình 3D, texture và biến thể

Skin GlobalID 52000082 có bốn đường dẫn 3D trực tiếp từ row 93 của `logic/skins.csv`; tất cả đều có asset registry link và binary size/SHA-256 khớp:

| Trường nguồn | Tài nguyên | Trạng thái |
|---|---|---|
| Geometry | `sc3d/yak_default_geo.glb` | Exact source path + binary verified |
| Texture | `sc3d/yak_default_a.sctx` | Exact source path + binary verified |
| NormalMap | `sc3d/yak_default_n.sctx` | Exact source path + binary verified |
| MaterialMap | `sc3d/yak_default_m.sctx` | Exact source path + binary verified |

### Geometry LOD family đã xác minh từ SCDB

| Biến thể | SCDB row | UUID | ErrorEstimateLOD | Size | SHA-256 |
|---|---:|---|---:|---:|---|
| Base geometry | 6320 | `ec79f249-5e5d-2633-9ecb-235f5bdadd8e` | 0.005 | 171.716 B | `3f71905ae22564e447794e44f219193bf978cc6ba0db4b70ac9d653c8c9b178f` |
| LOD1 | 6321 | `ec79f249-51c7-61a2-3118-dc3fc50846a8` | 0.1 | 161.924 B | `41100cf5af562a4ad872119327f07b9cbc32d967c43dc722453355858de305e2` |
| LOD2 | 6322 | `ec79f249-98c2-619f-1813-dc3fc50546a8` | 0.18 | 130.484 B | `a25ed39a80ab69a29c14f287e2ef515d579733bf4a0016422711553d3aaf90de` |

Cả ba SCDB records có cùng ba texture dependency `yak_default_a.sctx`, `yak_default_m.sctx`, `yak_default_n.sctx`; Odin decode của ba GLB đều báo `VALID`, 6 meshes, 6 primitives, 33 nodes và 1 skin. LOD1/LOD2 là quan hệ geometry-family exact theo SCDB metadata và UUID/manifest, nhưng không phải trường bổ sung trong `logic/skins.csv`.

Ngoài bốn file trên, bản ghi `PetYakDefault` trong `csv/animations_logic.scindex` (row 452, source index 4508, GlobalID 5000452) chứa bảy path token GLB exact trong cùng raw record: Attack, Cheer, Idle, Menu, Sleep, Stunned và Walk. Đây là **same-record SCINDEX path references**, không còn chỉ là ứng viên theo tên. Bản ghi có 9 state names: walk, idle, attack, celebrate, die, sleep, menu, upgrade và wardrobe. Các clip GLB đều có metadata Odin hợp lệ và SHA-256 khớp manifest. Bảy clip đã được chạy qua pinned Supercell Odin importer trong Blender 5.2.5 và retarget vào đúng rig của base geometry: **7/7 PASS**. Cả bảy action đều có F-curves, có chuyển động xương đo được và chuyển động vertex đo được; cả bảy ảnh midpoint preview và contact sheet đều được render thành công. Kết quả hậu-merge trên `main` là run [51854516080](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854516080), job 160314889275. Artifact [17874808026](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854516080/artifacts/17874808026) đã được upload thành công, dung lượng 6.370.907 bytes. Đây là offline Blender retarget/render, chưa phải Android/Titan runtime playback. Có thêm hai geometry LOD, và quan hệ đã được xác minh ở cấp **SCDB geometry-family metadata** (không phải direct logic/skins field). Base geometry row 6320, LOD1 row 6321 và LOD2 row 6322 là ba SCW assets có UUID riêng; cả ba cùng khai báo đúng ba texture dependencies `yak_default_a/m/n.sctx`, cùng cấu trúc 6 meshes / 6 primitives / 33 nodes / 1 skin trong Odin metadata. Trường `errorEstimateLOD` được decode lần lượt là 0.005, 0.1 và 0.18. Binary SHA-256/size của cả hai LOD đều khớp manifest. Do logic/skins row 93 chỉ khai báo base `Geometry`, hai LOD được đánh dấu **EXACT_SCDB_LOD_FAMILY_METADATA**, không giả lập thành hai direct fields của logic/skins.

Bộ giải mã metadata ghi nhận:
- Attack: 27 keyframes, khoảng 30 fps.
- Cheer: 129 keyframes, khoảng 30 fps.
- Idle: 79 keyframes, khoảng 30 fps.
- Menu: 144 keyframes, khoảng 30 fps.
- Sleep: 79 keyframes, khoảng 30 fps.
- Stunned: 79 keyframes, khoảng 30 fps.
- Walk: 27 keyframes, khoảng 30 fps.

Workflow Pet Yak static preview **51670153282** đã PASS. Artifact **17801368866** xác minh bốn file nguồn trực tiếp, giải mã ba SCTX texture và render mô hình geometry thành một khung hình tĩnh. Đây là offline Blender / Principled BSDF approximation, không phải Titan/Android runtime render. MaterialMap được giữ chưa kết nối vì chưa đủ bằng chứng sampler/channel; bảy animation clip đã được retarget và render riêng trong workflow Blender offline; static geometry preview ở trên vẫn là một khung hình.

## 5. Âm thanh

Ba tệp audio có binary trong APK snapshot và đều có SHA-256/size đã đối chiếu. Lượt audit bổ sung đã tìm được **bản ghi exact trong bảng `assetdata.scindex/sound`** cho cả ba:

| Hiệu ứng tên tệp | Sound row | Asset key | Kích thước file | SHA-256 |
|---|---:|---|---:|---|
| `clash_pet_yak_atk_01.ogg` | 853 | `apk-path:sfx/clash_pet_yak_atk_01.ogg` | 11.701 B | `919aa5cf2de14e5bf3e828cb10a8832d2bf04f43b6a3f090a8cce314a0c55226` |
| `clash_pet_yak_dep_01.ogg` | 854 | `apk-path:sfx/clash_pet_yak_dep_01.ogg` | 10.694 B | `1fbd92eac95ded211e310eb9b9ed614aafda05d04f876cced301cbdce6a133b3` |
| `clash_pet_yak_die_01.ogg` | 855 | `apk-path:sfx/clash_pet_yak_die_01.ogg` | 12.654 B | `0f76d386481e99d65d248b38a67d8e627c29aa7fd80c25103c654645ef8bed10` |

Mỗi hàng có thêm source key 128-bit, checksum, payload offset/size/SHA-256 trong binary `binary-indexes/data__assetdata.scindex.bin`. Validator kiểm tra liên tục ba bước: sound-table `source_path` khớp tuyệt đối → asset-map key/path/storage/SHA khớp → 104-byte SCINDEX payload slice có SHA-256 đúng; đồng thời hash lại file OGG đã lưu.

**Quan hệ ngữ nghĩa đang ở mức ứng viên:** `AttackEffect = Bulldozer Attack` ↔ `*_atk_01.ogg`, `DeployEffect = Bulldozer Deploy` ↔ `*_dep_01.ogg`, và `DieEffect = Bulldozer Die` ↔ `*_die_01.ogg`. Các hậu tố khớp nhãn trường logic, nhưng không có source-field-to-sound-path key trực tiếp trong các bảng trích xuất. Vì vậy hồ sơ lưu ba cặp này là `CANDIDATE_NAME_SUFFIX_CONCORDANCE_ONLY`, không nâng thành exact semantic join.

## 6. Quy tắc trạng thái trong kho

1. **Exact / hash-verified:** đường dẫn nguồn trực tiếp được đối chiếu asset registry, manifest, kích thước và SHA-256.
2. **Candidate:** tài nguyên có trong manifest/SCDB và khớp họ tên hoặc cấu trúc, nhưng thiếu field nguồn nối trực tiếp.
3. **Needs visual review / NOT_VERIFIED:** đã tìm thấy hoặc render được hình, nhưng chưa phê duyệt quan hệ artwork canonical.
4. **Unresolved:** source field tồn tại nhưng chưa có exact export/path relation.

Crosswalk canonical trong PR #16 hiện có năm candidate links của Skin 52000082; tất cả vẫn `NOT_VERIFIED`. Không thay đổi runtime approval. Audit mới bổ sung lớp entity Pet riêng thay vì ghi Pet thành một GlobalID giả.

## 7. Phần còn thiếu để tuyên bố hoàn tất tuyệt đối

- Nguồn APK hiện tại không cung cấp GlobalID trực tiếp cho bản ghi Pet Mighty Yak.
- Chưa có exact movie-clip export cho `hero_art_pet_yak`.
- Bảy GLB animation path đã được tìm thấy chính xác trong raw `PetYakDefault` animation SCINDEX record (GlobalID 5000452); chưa có kiểm thử Android/Titan runtime import/playback.
- Chưa nối ba audio path tới các effect field của Pet bằng một source relation xác định.
- Canonical artwork mapping vẫn cần duyệt và phê duyệt; visual preview không tự động phê duyệt mapping.
- Chưa có kiểm thử renderer Titan/Android đầy đủ cho mô hình, texture và animation.

**Kết luận:** dữ liệu Pet Yak được kiểm toán sâu và đã có nhiều binary/nguồn liên kết được xác minh, nhưng trạng thái tổng thể vẫn là **PARTIALLY_COMPLETE_WITH_SOURCE_VERIFIED_ASSETS**. Không thể gọi là hoàn tất 100% hoặc production/runtime verified cho tới khi các khoảng thiếu trên có bằng chứng nguồn và kiểm thử tương ứng.

> Bản ghi này không cấp quyền tái phân phối tài nguyên Supercell. Quyền sử dụng, license và allowlist phát hành vẫn phải được rà soát riêng.
