# Đặc tả artwork 2D, mô hình 3D và hiển thị COC-LIO

**Nguồn gốc:** tổng hợp từ đặc tả artwork lưu trong Library ngày 08/12/2026 và các yêu cầu tiếp theo về lưu trữ mô hình 3D trong kho Clash-of-Clans-ID.  
**Tài liệu yêu cầu chuẩn:** [PROJECT-REQUIREMENTS.md](../PROJECT-REQUIREMENTS.md).

## 1. Mục tiêu

Xây dựng một canonical asset/artwork registry để mọi bề mặt của COC-LIO lấy đúng tài nguyên cho đúng item, Base, category, role, level/form và fingerprint. Kho phải lưu file gốc, kiểm chứng binary riêng với mapping riêng, hỗ trợ 2D + 3D và truy xuất nguồn gốc.

Ưu tiên đúng asset hơn là lấp đủ ảnh. Khi không có bằng chứng đúng, hiển thị placeholder/trạng thái thiếu; không sử dụng ảnh gần giống.

## 2. Đối tượng trong phạm vi

Home Village, Builder Base, Nhà chính, công trình, phòng thủ, tường, tài nguyên, bẫy, obstacle, decoration, scenery, Clan Capital, quân, phép, siege machine, anh hùng, thú cưng, Hero Equipment, Guardians, Squads, projectile, effects và mọi nhóm có trong catalog phiên bản đang hoạt động.

## 3. Các loại tài nguyên

### 2D

PNG/JPG/WebP và raster khác; SCTX texture; SI icon/vector source; SC containers và các export được xác định; UI/layout JSON; sprite/icon; ảnh theo cấp và portrait; resource icons; SC/SCTX trong base attachments. Phân biệt tệp gốc trực tiếp trong APK với payload đã tháo wrapper từ attachment.

### 3D

GLB/glTF và định dạng model được tìm thấy; SC3D; SCTX/PNG texture; material; rig/skeleton; animation; scene/geometry; particle/effects; các dependency mà model hoặc bảng logic tham chiếu.

Không được đánh dấu 3D asset “ready to render” khi thiếu dependency cần thiết hoặc chưa có decoder/renderer tương thích. File lớn không được âm thầm bỏ; lưu metadata/hash và thiết kế Git LFS/object storage phù hợp.

### Animation và hiệu ứng

Tìm animation tĩnh/động, idle, movement, attack, hit, die, deploy, projectile, particle, light/emission, smoke, flame, spark và effect liên kết với công trình/quân. Hiệu ứng lửa cấp tối đa chỉ được gắn nếu logic/asset chứng minh đúng đối tượng và điều kiện xuất hiện; không tự thêm hiệu ứng.

## 4. Artwork roles

Mỗi mapping phải có đúng một role chính:
- `ENTITY_ICON`: portrait không gắn level.
- `LEVEL_ARTWORK`: artwork theo level thường.
- `SUPERCHARGE_ARTWORK`: Supercharge, tách khỏi normal progression.
- `TRANSFORMED_FORM`: dạng biến hình/chiến đấu (ví dụ Druid Bear).
- `SKIN`, `ANIMATION`, `MARKETING`, `RESOURCE_ICON`, `CLAN_BADGE`, `LEAGUE_BADGE`, `CLAN_LABEL`, `UNKNOWN`.

Không dùng portrait thay level artwork, transformed form thay portrait chuẩn, hoặc skin/marketing/animation thay icon item. Base và level là điều kiện lọc cứng.

## 5. Mô hình registry

### Item

Mỗi catalog item phải có entry kể cả chưa có ảnh:
- dataId, name, Base, category, catalogFingerprint.
- entityIcon, levelArtwork, superchargeArtwork, specialForms.
- coverageStatus, reviewStatus, reviewNotes.

### Asset

Mỗi binary:
- assetId/assetKey; sourceProvider, sourcePage, sourceUrl/cdnUrl.
- assetTitle nguyên gốc; declaredBase, verifiedBase; assetRole.
- MIME thực, width/height nếu là image, size bytes, SHA-256.
- assetVerificationStatus, verificationMethod, reviewedAt và notes.
  
### Mapping

Mỗi quan hệ item–asset–ngữ cảnh:
- dataId, Base, category, assetId, role, level, progressionType, form.
- mappingStatus, evidence, reviewNotes, reviewedAt, approvedBy, aliasGroup nếu dùng chung nhiều level.

Không gộp asset verification với mapping verification.

## 6. Status model

- `VERIFIED`: binary có nguồn hợp lệ và mapping đúng item/Base/role/level đã được xác minh.
- `NEEDS_REVIEW`: candidate còn thiếu bằng chứng, không render.
- `UNRESOLVED`: chưa xác định/mâu thuẫn, không render.
- `NOT_AVAILABLE`: đã kiểm tra phạm vi nguồn nhưng chưa có asset phù hợp; render placeholder.
- `REJECTED`: asset sai item/Base/role/level, không render.

Các trạng thái này dành cho artwork registry. Trong asset archive vẫn tiếp tục dùng status theo đúng nghĩa riêng: decoded, preserved_unparsed, failed, matched, unresolved, metadata_only, not_in_apk và stored_in_repository.

## 7. Nguồn và thu thập

Nguồn ID/game-data chính: APK Clash of Clans do chủ dự án cung cấp. Không nhập ID từ Wiki, Fandom, private server hoặc GitHub cộng đồng.

Nguồn binary artwork bổ sung cho runtime: ưu tiên file trích trực tiếp từ APK và nguồn Supercell chính thức có thể truy xuất như FanKit, API đối với resource API định nghĩa, trang hỗ trợ/phát hành chính thức. Giữ URL/metadata nguồn. Không tự ghép CDN URL từ title hoặc ID; không đánh dấu asset là VERIFIED chỉ vì host CDN hoặc file download thành công.

Repo cộng đồng/Wiki/null server/third-party chỉ có thể là manh mối, không là bằng chứng xác minh; không đưa chúng vào runtime registry VERIFIED. Không dùng ảnh screenshot/crop không có xác minh.

Với mỗi binary: validate HTTPS/host/redirect/content-type, MIME từ bytes thực, size, pixel dimensions, SHA-256; từ chối HTML/error page có phần mở rộng ảnh; giữ source path và checksum.

## 8. Base / identity / level — luật bắt buộc

### Base
- HOME item không nhận BUILDER asset.
- BUILDER item không nhận HOME asset.
- GLOBAL chỉ khi nguồn chứng minh dùng chung.
- UNKNOWN không được xuất bản mapping runtime.
- Nếu title/metadata có Base đối nghịch, reject.

### Level
- Normal và Supercharge là hai progression độc lập.
- Chỉ parse các title pattern đã có fixture/test.
- Không suy luận `Level_2_3_4`, `level_12_3` hoặc suffix nhiều số thành nhiều level khi chưa có bằng chứng.
- Không tự dùng level 1, nearest level, first available hay image đầu tiên khi thiếu level yêu cầu.
- Asset dùng chung nhiều level chỉ được phép bằng aliasGroup và evidence review.

### Identity
- Fuzzy/substring/name normalization chỉ được tạo candidate.
- Exact mapping cần evidence về item, Base, category, role và level.
- Một asset ID gán cho nhiều item/Base phải fail trừ shared-asset exception đã duyệt tường minh.

## 9. Resolver runtime

Resolver request có dataId, Base, category, requestedLevel, progressionType, requestedRole và form.

Khi yêu cầu level N:
1. Chỉ tìm exact mapping VERIFIED với cùng dataId, Base, category, role, progressionType, level/form.
2. Nếu không có, trả MISSING/NOT_AVAILABLE và placeholder.
3. Không fallback sang level khác, portrait, skin, transformed form hoặc asset khác Base.

Khi yêu cầu portrait:
1. Chỉ trả ENTITY_ICON VERIFIED đúng item/Base.
2. Không tự dùng LEVEL_ARTWORK làm icon chung.

Các trạng thái NEEDS_REVIEW, UNRESOLVED, REJECTED không được render trong runtime.

## 10. Chuẩn hóa render và tích hợp Android

- Giữ raw model/texture/animation.
- Render preview theo camera, scale, frame, centering, lighting và background nhất quán; không kéo giãn mô hình.
- PNG/WebP ảnh tĩnh; Animated WebP hoạt ảnh nhẹ; GLB cho trang chi tiết; JSON canonical mapping.
- Lazy-load tài nguyên theo màn hình/chi tiết; không tải toàn bộ mô hình lớn lúc khởi chạy.
- Cache theo fingerprint/version + asset key + SHA-256; có cache metadata, binary và render riêng.
- Offline/cache miss/network failure phải có placeholder ổn định; không hiển thị nhầm ảnh.
- GLB có thể cần renderer glTF như Filament; SC/SCTX/SI cần decoder tương thích riêng và chưa được coi là render-ready chỉ vì file đã lưu.

## 11. Validator và kiểm tra trực quan

CI/validator bắt buộc:
- Mọi catalog item có record và coverage state.
- Không trùng dataId hoặc assetId sai quy tắc.
- Không cross-base.
- Không wrong item/category/role/level/form.
- Không trộn normal/Supercharge.
- Không render mapping chưa VERIFIED.
- Binary MIME, size, dimensions và SHA-256 hợp lệ.
- Manifest runtime được sinh từ canonical registry, không sửa tay lệch registry.
- Candidate mới phải có report; không auto-approve fuzzy.

Sinh contact sheets theo Base/category/role/level; mỗi ô có dataId, name, Base, role, level/form, assetId, title và status. Reviewer xem binary thật, đưa PASS/REJECTED/NEEDS_REVIEW. Case rủi ro phải đối chiếu game client hoặc nguồn FanKit với fingerprint/version ghi rõ.

## 12. Baseline cũ để regression — không coi là trạng thái hiện tại

Artwork audit theo APK COC-LIO-v1.0.1 ghi: 246 catalog IDs, 231 có artwork, 921 image records, 50 IDs đủ normal levels, 33 thiếu một số level, 148 portrait-only, 15 chưa có mapping, 9 resource icons. Đây là baseline riêng của artwork registry cũ. Không gộp với 10.295 asset records của kho APK hiện tại.

Regression cases:
- Baby Dragon HOME dataId 4000023 không được dùng Icon_BB_Baby_Dragon; Builder dataId 4000041 có Base khác.
- Druid 4000123 và Druid Bear phải phân biệt.
- Archer Tower Level 22, Dark Elixir Storage Level 19 không được nhận như normal level nếu catalog hiện tại không có level đó.
- Builder's Hut title Level_2_3_4 và title nhiều suffix cần review, không tự parse.

## 13. Điều kiện nghiệm thu

Hoàn tất khi:
- Không còn mapping sai Base/item/role/level.
- Không có fallback sai cấp hoặc dùng portrait thay level art.
- Mọi item/level có trạng thái coverage trung thực.
- Tất cả binary runtime có provenance và hash.
- Mapping VERIFIED có bằng chứng và review.
- 3D model dependencies được nạp đúng và render được trên thiết bị thử nghiệm hoặc được ghi rõ chưa render được.
- Contact sheets/coverage/test reports được tạo.
- Android lazy loading/cache/offline không làm crash hoặc hiện ảnh sai.

Không đặt mục tiêu 100% bằng mọi giá. NOT_AVAILABLE/UNRESOLVED là kết quả hợp lệ khi nguồn không có hoặc chưa đủ bằng chứng.


## 14. Schema và validator đã được bổ sung

Repository hiện có:
- `schemas/artwork-registry.schema.json`: JSON Schema cho item, binary asset, mapping, source reference, evidence và ngoại lệ dùng chung asset.
- `scripts/build-artwork-item-inventory.py`: lấy GlobalID có nguồn trực tiếp từ CSV logic, đối chiếu raw source row và giữ TID/InfoTID.
- `scripts/build-artwork-registry.py`: tạo canonical item identity registry từ candidate inventory; không tự thêm binary hoặc mapping.
- `scripts/validate-artwork-registry.py`: validator độc lập, kiểm item source row, asset binary và mapping riêng biệt; không tự nâng candidate thành VERIFIED.
- Tests: `tests/test-build-artwork-item-inventory.py`, `tests/test-build-artwork-registry.py`, `tests/test-validate-artwork-registry.py`.
- CI: `.github/workflows/test-artwork-registry.yml` và `.github/workflows/test-artwork-item-inventory.yml`.

**Snapshot đã populate:** `data/generated/19.32.2/artwork-registry/registry.json` có **1.826 item identities** từ direct CSV GlobalID rows của 12 bảng logic. Mỗi item giữ raw source file/table/row, GlobalID, Name, TID/InfoTID. Candidate input `item-inventory.candidates.json` có SHA-256 được ghi trong `registry.sourceInventory`. Nguồn là APK build 19.32.4, fingerprint 19.32.2, SHA-256 `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`.

**Chưa hoàn thành:** registry hiện có 1.826 item identities, **1.904 binary asset candidates và 0 mappings**. Cả 1.904 candidate vẫn `assetVerificationStatus=NEEDS_REVIEW`, `verifiedBase=UNKNOWN`, `assetRole=UNKNOWN`; hash/size đã được kiểm tra nhưng nội dung/role/Base/level chưa được review. Tất cả 1.826 item vẫn `Base=UNKNOWN`, `coverageStatus=UNKNOWN`, `reviewStatus=NOT_REVIEWED` vì chưa có enum/literal evidence đủ để xác định HOME/BUILDER/GLOBAL. 1.826 là direct logic CSV item identities, không phải toàn bộ 14.014 GlobalID và không bao gồm SCINDEX resource references.

Quy tắc validator gồm: item Base phải khớp mapping Base; asset verifiedBase phải khớp mapping Base; GLOBAL asset dùng cho HOME/BUILDER cần sharedAssetException được duyệt; LEVEL_ARTWORK bắt buộc level + NORMAL; SUPERCHARGE_ARTWORK bắt buộc level + SUPERCHARGE; ENTITY_ICON không được gắn level/form; TRANSFORMED_FORM cần form; mapping VERIFIED đòi hỏi binary VERIFIED, file lưu, SHA-256, evidence, reviewer và timestamp. Asset dùng chung nhiều cấp phải có aliasGroup và evidence; asset dùng qua nhiều item/Base phải có ngoại lệ được duyệt. Validator kiểm tra source row GlobalID/Name/TID/InfoTID và sourceInventory hash. Có thể chạy `--check-files` để xác minh file thật, kích thước và SHA-256.

CI generation + full raw-source validation + versioned registry commit đã passed: [workflow run 48452354447](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48452354447).


## 15. Item-level Base evidence review

Repository có scripts/build-artwork-base-evidence-review.py và report data/generated/19.32.2/artwork-registry/base-evidence-review.json. Snapshot hiện tại kiểm tra đúng source row cho 1.826/1.826 item identities; 104 có numeric VillageType cần enum definition, 91 chỉ có name/table hints và 1.631 chưa có Base evidence. Không mục nào được auto-assign Base từ numeric enum hoặc name. Canonical Base vẫn UNKNOWN cho tới khi có định nghĩa enum hoặc literal APK evidence. Xem [ARTWORK-BASE-EVIDENCE-REVIEW.md](ARTWORK-BASE-EVIDENCE-REVIEW.md).

## 16. APK visual binary candidate inventory — 10/12/2026

Workflow 48526141775 thêm 1.904 binary records vào canonical registry: 151 direct 2D/UI, 631 direct 3D và 1.122 visual attachment payloads. Mỗi record có APK source path, storage path, size và SHA-256; CI chạy validator với \`--check-files\`. Tất cả binary records vẫn NEEDS_REVIEW/Base UNKNOWN/role UNKNOWN và không có mapping nào được tạo. Binary hash integrity không thay thế visual review hay item/Base/level mapping evidence.


## 17. Exact source logic links for 3D assets

The APK logic link report identifies explicit 3D Geometry/Texture/NormalMap/MaterialMap/EmissionMap references by direct source row. Current fingerprint 19.32.2: 1,472 exact sc3d references from 339 direct GlobalIDs in \`logic/skins\`; 215 reference stored binaries with size/SHA-256 verified and 1,257 are metadata-only. Shared Geometry paths across several GlobalIDs are retained as shared candidates, not automatically approved mappings. The report does not resolve Base or render readiness.
