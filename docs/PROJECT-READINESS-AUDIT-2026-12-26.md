# Rà soát mức độ sẵn sàng toàn kho — 26/12/2026

**Repository:** HUY-HOA/KHO-ID-COC  
**Nhánh chuẩn được rà soát:** main  
**HEAD khi bắt đầu rà soát:** bbcf1d13f0c797ebd6662d73bce8c3531eb45cac  
**Catalog active:** APK 19.32.4 / fingerprint 19.32.2  
**Kết luận:** KHO ĐÃ CÓ NỀN TẢNG TRA CỨU VÀ KIỂM TOÁN CÓ THỂ TÁI LẬP; CHƯA ĐỦ ĐIỀU KIỆN PHÁT HÀNH CỘNG ĐỒNG MỞ HOẶC TRIỂN KHAI SẢN PHẨM ANDROID HOÀN CHỈNH.

## 1. Tóm tắt kết quả

| Khu vực | Trạng thái tại ngày rà soát | Nhận định |
|---|---|---|
| APK ZIP accounting | PASS | 6.136/6.136 entries đã được hạch toán |
| CSV / SCINDEX | PASS theo snapshot | 144/144 CSV; 21/21 SCINDEX; coverage ngữ nghĩa vẫn partial |
| ID index | PASS | 14.014 GlobalID duy nhất, giữ namespace và provenance |
| Asset map | PARTIAL | 14.167/14.170 refs matched; 3 ambiguous unresolved |
| Binary archive | PARTIAL | 5.884/11.187 asset records có binary lưu |
| 2D / SC / SCTX | PARTIAL | Nhiều container và texture đã hash/decode; artwork mapping canonical chưa được duyệt |
| 3D / GLB | PARTIAL | 631 file trong 3D manifest; dependency và runtime không đồng nghĩa đã đầy đủ |
| Pet Yak audit | PASS theo phạm vi | Audit nguồn, LOD, 2D, 3D, audio và 7 animation đã kiểm thử |
| JavaScript client / lookup | PASS theo CI | Static GitHub client và lookup tests có workflow |
| Android integration | SDK source only | Chưa có Android Studio product project / APK CoC ID LIO trong repository |
| Discord | SDK integration guidance | Chưa có bot application, slash-command deployment hoặc hosting |
| PWA | Source + PR validation | Pages chưa được xác nhận hoạt động; PR #15 còn mở |
| Quyền phát hành cộng đồng | BLOCKED | Chưa có license/rights clearance cho dữ liệu và binaries |
| Branch protection | Chưa bật | main báo protected=false |

## 2. Catalog và coverage

Nguồn snapshot đang hoạt động là APK build 19.32.4, SHA-256 `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`, fingerprint 19.32.2. File `data/latest.json` vẫn trỏ tới snapshot này và không được thay đổi trong đợt Pet Yak.

Số liệu từ manifests hiện hành:
- 6.136 APK ZIP entries; 5.906 entries trong assets/res; 230 package-level entries được giữ dạng metadata; không còn ZIP entry chưa giải trình.
- 144/144 CSV decoded, 297.727 dòng retained.
- 21/21 SCINDEX decoded, 45.069 parsed rows; assetdata multi-table có 31.679 rows.
- assets.scdb có 6.515 rows, 357 ShortID duy nhất.
- 14.014 GlobalID duy nhất; 17.080 GlobalID source references.
- Asset map có 11.187 records; 5.884 records có binary lưu.
- 14.170 asset references: 14.167 matched; 3 unresolved.
- 3D manifest: 631 file, tổng 90.878.068 bytes (422 GLB, 138 SCTX, 71 PNG companions).
- Structured raw sources: 167/167 files được lưu và hash-verified.

Các khoảng trống tổng thể vẫn được giữ nguyên, không lấp bằng suy đoán:
- 462 SWF bundle binaries vắng mặt trong APK snapshot.
- 8.803 movie-clip records phụ thuộc bundle vắng mặt.
- 1.739 sound paths chưa có exact stored binary/asset-map mapping.
- 1.257 tham chiếu 3D ở trạng thái metadata-only.
- 781 SWF-texture keys vẫn opaque, chưa nối path/UUID.
- 3 Town Hall OverrideExportNameBase refs còn ambiguous giữa hai container.
- Canonical artwork registry vẫn có 0 mappings VERIFIED; candidates không tự động trở thành artwork đúng Base/role/level.

Do đó coverage status chính xác là `partial`, không phải 100% toàn bộ game.

## 3. Pet Yak / Mighty Yak — phần đã được tích hợp vào main

PR #16 đã merge vào main tại commit `f9e59bffb17277901c336eee68de2217f1e4dbd8`; thêm 30 files, không xóa file và không thêm Supercell binary payload mới.
- Pet identity: `TID_PET_WALLBUSTER`; nguồn không có Pet GlobalID trực tiếp.
- Default Skin: `PetYakDefault`, Skin GlobalID `52000082`; không gán ID Skin cho Pet.
- Animation logic: `PetYakDefault`, GlobalID `5000452`, namespace riêng.
- 15 cấp logic được lưu.
- 2D exports `icon_unit_pet_bulldozer`, `unit_pet_mightyyak_big`, `card_pet_mightyyak_big` được nối container/export chính xác.
- `hero_art_pet_yak` được SC-Studio nhận diện là movieclip resource ID 22388 trong `sc/ui.sc`, render thành công; row/key exact trong assetdata movie-clip index còn thiếu và canonical artwork chưa duyệt.
- Base geometry + LOD1 + LOD2 được xác minh từ SCDB rows 6320–6322, UUID riêng, cùng texture dependencies, Odin metadata VALID; LOD là SCDB geometry-family relation chứ không phải direct field thêm vào logic/skins.
- Bảy animation clip đã retarget vào rig Mighty Yak bằng Blender 5.2.5 + pinned Odin importer, 7/7 có F-curves, chuyển động xương/mesh đo được và 7 midpoint previews. Đây là offline Blender test, không phải Titan/Android runtime.
- Ba sound paths có exact sound-row-to-binary joins, nhưng effect-field-to-sound mapping vẫn candidate only.

Post-merge CI:
- Pet Yak validator PASS: [51854515976](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854515976).
- ID lookup PASS: [51854515927](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854515927).
- Crosswalk PASS: [51854516127](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854516127).
- SC-Studio hero artwork PASS: [51854516146](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854516146), artifact [17875765082](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854516146/artifacts/17875765082).
- Blender animation retarget PASS 7/7: [51854516080](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854516080), artifact [17874808026](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51854516080/artifacts/17874808026).

## 4. PWA / GitHub Pages

PWA source nằm trong `docs/community/` và đọc catalog trực tiếp từ GitHub Raw. Đây là nguồn giao diện, không tự chứng minh website đã được publish.

PR #15 — [Deploy CoC ID LIO community PWA with GitHub Pages](https://github.com/HUY-HOA/KHO-ID-COC/pull/15) — vẫn OPEN và chưa merge. Trên nhánh PR đã:
- Thêm thông báo nội dung không chính thức và liên kết Fan Content Policy của Supercell.
- Sửa nhãn "GITHUB-PUBLISHED" thành "GITHUB-BASED" để không nói website đã public trước khi deploy.
- Tắt link tải trực tiếp GLB/SC/SCTX/OGG và binary từ UI PWA khi rights review chưa hoàn tất; vẫn cho xem raster preview để nhận diện.
- Bump service-worker cache lên v10.
- Thêm regression test để ngăn quay lại UI tải binary hoặc bỏ disclaimer.
- Bổ sung kiểm tra contract vào workflow Pages.

Kiểm thử nhánh PR:
- Community integration: PASS [51855223361](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51855223361).
- PWA input validation: PASS [51855223307](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51855223307); deploy step SKIPPED đúng vì event là pull_request.
- ID lookup: PASS [51855223469](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51855223469).

Lưu ý: tắt nút download trong PWA chỉ là UI safeguard; repository và GitHub Raw vẫn public. Người dùng có thể truy cập files trực tiếp qua GitHub. Nó không tạo quyền phân phối và không thay thế rights review. Pages còn cần chủ repository chọn `Settings → Pages → Build and deployment → Source = GitHub Actions`; việc đó không thể thực hiện qua kết nối hiện tại.

## 5. Android và Discord

**Android:** `integrations/android/GitHubStaticArchiveClient.kt` là SDK copy-in, đọc GitHub Raw, kiểm tra SHA-256 và blocking I/O. Không tìm thấy Gradle settings, app module, AndroidManifest hoặc source project Android Studio hoàn chỉnh trong repository. Vì vậy chưa thể build APK CoC ID LIO sản phẩm chỉ từ repository này. Cần source project thật của ứng dụng và yêu cầu BUILD APK riêng.

**Discord:** JavaScript archive client có thể tái sử dụng trong bot hiện có. Repository không có bot application, slash command registration, Discord application ID, runtime hosting hoặc secret management. Không được tự tạo token hay nhúng bot token vào kho dữ liệu. Để hoàn thiện bot cần source/project và credentials được cấu hình trong môi trường bảo mật của chủ bot.

## 6. Quyền, phát hành và an toàn

`COMMUNITY-RELEASE-STATUS.md` vẫn là **BLOCKED — not cleared for open redistribution**. `LICENSE-STATUS.md` xác nhận chưa có root LICENSE; không được tự ý thêm MIT/Apache/GPL/CC0 cho dữ liệu hoặc mã nguồn mà người cấp phép không có quyền cấp.

Fan Content Policy của Supercell cho phép một số fan content trong phạm vi có điều kiện; policy không phải blanket license cho mọi APK-extracted image/model/texture/audio/game file. Terms of Service cũng đặt giới hạn với nội dung game và hoạt động reverse engineering. Cần rights review riêng cho từng loại nội dung, code, metadata, previews và binaries trước khi phát hành.

### GitHub Actions artifact inventory

Tại thời điểm rà soát, API liệt kê 917 Actions artifacts trên 10 trang, tổng 844.910.154 bytes (~844,9 MB decimal); tất cả còn hạn. Phân loại theo tên artifact (chỉ metadata):
- 137 preview/render-like.
- 3 animation.
- 632 audit/report-like.
- 145 other.

Đây **không phải** content-level inspection của 917 ZIP files. Trước khi quảng bá thành kho cộng đồng mở, phải rà nội dung artifact, nguồn binary, quyền lưu giữ/phát hành và lịch sử commit/release. Không xóa artifacts hoặc Git history tự động; cần owner approval và backup nếu cần remediation.

## 7. Các trạng thái PR/branch

- PR #16 đã merge: Pet Yak audit + crosswalk.
- PR #15 còn mở: PWA GitHub Pages; CI validate pass, chưa deploy.
- PR #11 còn là draft, branch đã behind main 381 commits, chứa preview PNG và pipeline Odin cũ; cần rebase/rights review trước khi xem xét.
- PR #10 còn là draft, behind main 381 commits; cần rebase và CI mới trước khi xem xét.
- Branch main hiện báo `protected=false`. Nên bật branch protection/rulesets yêu cầu CI trước merge; quyền kết nối hiện tại không đọc/chỉnh protection settings nên chủ repo cần thao tác trong GitHub Settings.

## 8. Kết luận và thứ tự phần việc còn lại

| Ưu tiên | Việc còn lại | Điều kiện hoàn tất |
|---|---|---|
| 1 | Rights review / allowlist | Chủ dự án xác định nội dung nào có quyền lưu trữ/công khai; không suy ra từ public URL |
| 2 | Pages publish | Rights gate được duyệt + owner bật Pages Source = GitHub Actions + deploy workflow PASS |
| 3 | Android sản phẩm | Có source Android Studio thực tế, sau đó build/test theo lệnh BUILD APK |
| 4 | Discord bot | Có bot source và cấu hình bảo mật; CI + test slash commands |
| 5 | Artwork registry | Xác định Base/role/level, review hình và chỉ nâng VERIFIED khi exact mapping có evidence |
| 6 | Asset gaps | Chỉ bổ sung từ APK/fingerprint hoặc nguồn chính thức được phép; giữ unresolved nếu nguồn không có |
| 7 | Android/Titan renderer | Kiểm thử trên runtime/device đích; Blender/SC-Studio preview không thay thế runtime test |
| 8 | Branch protection | Owner bật ruleset, required checks và review protection |

**Kết luận cuối:** Pet Yak audit và phần tra cứu/kiểm thử nguồn hiện có đã được đưa vào main. PWA hardening đã được kiểm thử trên PR #15 nhưng chưa merge/deploy. Kho vẫn là catalog kỹ thuật có coverage partial, không phải sản phẩm Android đã build hoặc kho dữ liệu cộng đồng mở được cấp quyền. Không có file nào bị xóa trong đợt rà soát này.
