# Rà soát artwork Cannon — SC export source-linked — 24/12/2026

## Phạm vi

- Repository: `HUY-HOA/KHO-ID-COC`
- Branch: `audit/complete-apk-extraction-gaps-2026-12-23`
- APK build: `19.32.4`
- Game-data fingerprint: `19.32.2`
- Đối tượng kiểm tra: Cannon, GlobalID `1000008`
- Mục tiêu: xác nhận bằng chứng nguồn của export level 1 và kiểm tra hình preview; không tự nâng artwork candidate thành mapping VERIFIED.

## 1. Chuỗi nguồn chính xác

Bảng logic `logic/buildings.csv`, source row 295, cung cấp:

| Trường | Giá trị |
|---|---|
| Name | `Cannon` |
| GlobalID | `1000008` |
| BuildingLevel | `1` |
| TID | `TID_BUILDING_CANNON` |
| InfoTID | `TID_BASIC_TURRET_INFO` |
| SWF | `sc/buildings.sc` |
| ExportName | `basic_turret_lvl1` |
| ExportNameBase | `basic_cannon_lvl1_base` |

Mapping-candidates report có exact tuple:

- `logic/buildings.csv` row 295 → `SWF=sc/buildings.sc` + `ExportName=basic_turret_lvl1`.
- SCINDEX table: `assetdata.scindex/movie-clip`, row 818.
- SCINDEX key: `0349e101ba5f48389a4f1ad5624d6d22`.
- Asset key: `uuid:4b18244b-4080-fcdd-00cb-8a4990dfdfd8`.
- Container: `attachment-assets/files/sc/buildings.sc`.

Container binary được kiểm tra trong workflow source-linked:

- Kích thước: 2.400.268 bytes.
- SHA-256: `a811e5c247bcbed4e48c56d9e2eb2fc9432be4a846e50192b071dff34172592a`.
- SC v6 parse: PASS.
- Toàn bộ 487 export names được chọn từ hai nhóm provenance đều render; 0 missing export, 0 dependency-blocked container và 0 render failures.
- External SCTX dependencies: 79/79 verified.

## 2. Kiểm tra trực quan candidate

Đã tải artifact từ workflow [51406396282](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51406396282), artifact ID `17694360733`, rồi mở đúng file:

`basic_turret_lvl1__id4380__f0000.png`

Kết quả preview:

- Kích thước ảnh: 36 × 29 pixels, RGBA.
- SHA-256 của PNG preview: `1cd88fcc715e4ddbe5bf9f5116042e36415482d8f73f2446b933cc5ef977bf60`.
- Hình hiển thị một sprite pháo nhỏ, phù hợp về mặt hình dáng với candidate Cannon.
- Đây là ảnh dẫn xuất từ SC-Studio 0.6.2, cấu hình workflow scale 0.55; không phải ảnh raster gốc độc lập trong APK và không phải render Titan Engine/Android runtime.

Visual result chỉ xác nhận preview không trống/lỗi và hình dáng phù hợp candidate. Nó không tự chứng minh toàn bộ level artwork, Base, role hoặc runtime appearance.

## 3. Export được dùng chung — lý do chưa phê duyệt mapping

Render report ghi nhận cùng exact export `basic_turret_lvl1` được tham chiếu bởi 8 GlobalID trực tiếp:

- `1000008` — Cannon.
- `1000044` — BB Cannon.
- `1000060` — Tutorial Cannon.
- `1000087`, `1000088`, `1000094`, `1000095`, `1000096` — các source item có tên Unused2–Unused6 trong bảng hiện tại.

Ngoài ra có một source reference không có GlobalID trực tiếp: `logic/starter_pass_tasks.csv` row 10, `TH2_Home_BuildCannon`, field `IconExportName`. Row này giữ nguyên `globalId=null`; không gán ID kế cận.

Điểm Base:

- `BB Cannon` row 656 có `VillageType=1`; enum `1=BUILDER` được chứng minh từ `deeplinks.csv`.
- Cannon row 295 có `VillageType` trống. Không có literal HOME/BUILDER/GLOBAL tại source row này để đóng Base.
- Canonical artwork registry hiện vẫn ghi Cannon `base=UNKNOWN`.
- `ExportNameBase=basic_cannon_lvl1_base` là trường tên export của base/footprint, không phải trường định nghĩa Base của item. Quy tắc trong `base-field-audit.json` cấm suy diễn Base từ `ExportNameBase`.

Vì cùng một export được tái sử dụng giữa Cannon, BB Cannon và các source item khác, đồng thời Base của Cannon chưa được xác định bằng nguồn, không được coi candidate này là mapping một-một đã VERIFIED.

## 4. Trạng thái registry và kết luận

Giữ nguyên trạng thái hiện tại:

- Candidate type: `EXACT_SC_EXPORT_ARTWORK_BINARY_CANDIDATE`.
- Asset verification: `NEEDS_REVIEW`.
- Asset role: `UNKNOWN`.
- Declared/verified Base: `UNKNOWN`.
- Mapping verified: `false`.
- Runtime approval: không thay đổi.

**Kết luận:** đã truy vết được exact GlobalID/source row → SC container → movie-clip row → export name và đã kiểm tra trực quan preview của Cannon level 1. Candidate có hình pháo phù hợp nhưng dùng chung với các identity khác, trong đó có BB Cannon. Chưa đủ bằng chứng để gán Base/role và phát hành mapping runtime. Không sửa registry, không sửa SC/SCTX binary và không thay đổi runtime approval.

## 5. Nguồn kiểm chứng

- Candidate: `data/generated/19.32.2/artwork-registry/mapping-candidates.json`.
- Canonical item: `data/generated/19.32.2/artwork-registry/registry.json`.
- Base policy/evidence: `data/generated/19.32.2/artwork-registry/base-field-audit.json`.
- Visual preview evidence: [workflow 51406396282](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51406396282), artifact `17694360733`.
- Container review: `docs/reviews/SC-BUILDINGS-SOURCE-LINKED-REVIEW.md`.
