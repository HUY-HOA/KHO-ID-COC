# Tích hợp CoC ID LIO — GitHub static catalog

## 1. Nguồn dữ liệu và kiến trúc hiện hành

**GitHub repository HUY-HOA/KHO-ID-COC, branch main, là nguồn dữ liệu gốc.** Website, ứng dụng Android và bot Discord đọc các tệp catalog trực tiếp từ GitHub.

~~~text
APK do chủ dự án cung cấp
        |
        v
GitHub Actions trích xuất / kiểm tra / xuất bản
        |
        v
HUY-HOA/KHO-ID-COC (main)
        |
        +---- data/latest.json
        +---- data/generated/<fingerprint>/...
                    |
                    +---- Website / PWA
                    +---- Android app
                    +---- Discord bot
~~~

Đường đọc catalog hiện hành **không dùng** Cloudflare Worker, KV, D1, R2 hoặc API proxy làm lớp trung gian. Không cần GitHub token khi repository giữ public. Không nhúng PAT, bot token hoặc credentials vào frontend/APK.

Tài liệu Worker cũ được giữ trong lịch sử để truy vết, không phải hướng tích hợp đang dùng.


### Trạng thái triển khai giao diện và Android host

- PWA source nằm tại `docs/community/` (index, JavaScript, CSS, manifest và service worker). Đây là source giao diện tĩnh; chưa có bằng chứng GitHub Pages đã publish một URL công khai đang hoạt động. Không gọi source folder là website đã deploy.
- `integrations/javascript/coc-id-archive.mjs` là client dùng được cho browser/Node/Discord; repository public cung cấp catalog qua GitHub Raw.
- `integrations/android/GitHubStaticArchiveClient.kt` là SDK source để copy vào Android app hiện hữu. Repository này không chứa Gradle app project/AndroidManifest/source app của CoC ID LIO và chưa có APK sản phẩm build từ SDK.
- Live smoke test chạy ở CI phải ghim vào SHA commit đang kiểm tra (không đọc nhầm `main` khi kiểm tra PR). Nó kiểm tra CORS, GlobalID, category, ShortID, UUID, path, localization, 3D lookup và stored asset metadata.

## 2. Xác định version đang hoạt động

Đọc file:

~~~text
https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main/data/latest.json
~~~

Lấy active_catalog.game_data_version, sau đó tạo version root:

~~~text
data/generated/<game_data_version>/
~~~

Không hard-code fingerprint. Mỗi lookup phải giữ một version cố định để metadata và binary không bị trộn giữa các catalog.

Catalog snapshot hiện tại:
- APK build: 19.32.4.
- Embedded game-data fingerprint: 19.32.2.
- APK SHA-256: 99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0.
- Overall coverage: partial.

## 3. Lớp tra cứu có sẵn

### GlobalID

Manifest:

~~~text
data/generated/<version>/global-id-index/manifest.json
~~~

Các chunk được liệt kê trong chunks[]. Mỗi record giữ global_id và source references từ APK: table, source file, row, name, TID/text ID và source type.

Chỉ mục hiện có 14.014 GlobalID duy nhất và 17.080 source references. Một phần ID thuộc particle, effect, resource và các bảng kỹ thuật; chỉ trình bày như game entity khi source evidence phù hợp.

### App entity profiles

Manifest:

~~~text
data/generated/<version>/app-entity-index/manifest.json
~~~

Index này nhóm bảng logic thành category và profile theo cấp. Chỉ tải chunks của category cần dùng. Giá trị vẫn là raw strings từ bảng nguồn; client không tự tính hoặc suy diễn chỉ số game.

### Asset map và reverse lookup

Manifest:

~~~text
data/generated/<version>/asset-map/manifest.json
~~~

Hỗ trợ các namespace:
- by_global_id
- by_short_id
- by_uuid
- by_path

Asset key được phân giải qua asset_key_index_path, sau đó đọc chính xác chunk_path + record_index. Kiểm tra lại asset_key tại vị trí trả về trước khi sử dụng record.

Không hoán đổi GlobalID, ShortID và UUID.

### Logic-to-asset crosswalk

Manifest:

~~~text
data/generated/<version>/logic-asset-links/manifest.json
~~~

Dùng cho tra cứu mức thấp: source table/row/field, SWF path, named ExportName, movie-clip record và trạng thái match. Crosswalk bổ sung thông tin, không thay thế GlobalID asset map. Continuation rows tiếp tục phải được đánh dấu candidate, không nâng thành GlobalID trực tiếp.

## 4. Tích hợp JavaScript — website và Discord bot

Dùng module:

~~~text
integrations/javascript/coc-id-archive.mjs
~~~

Ví dụ:

~~~js
import { GitHubStaticArchiveClient } from "./coc-id-archive.mjs";

const archive = new GitHubStaticArchiveClient();

const catalog = await archive.getCatalogInfo();
const found = await archive.searchGlobalIds("Town Hall", { limit: 20 });
const detail = await archive.lookupGlobalId("1000001");

console.log(catalog.gameDataVersion);
console.log(found.results);
console.log(detail.references);
console.log(detail.unresolvedReferences);
~~~

Các method:
- getCatalogInfo() — latest version, APK provenance, coverage và counts.
- searchGlobalIds(query, options) — search GlobalID, name, TID, table và source file.
- lookupGlobalId(id, options) — source index, exact asset-map refs, stored assets và unresolved refs.
- lookupAssetIdentifier(namespace, value, options) — exact lookup ShortID/UUID/path.
- searchCategory(category, query, options) — tra một category app profile.
- readCatalogJson(path, options) — đọc JSON theo version root.
- downloadAsset(asset, options) — tải binary và xác minh SHA-256.
- assetUrl(path, version) — tạo URL raw version-pinned sau khi kiểm tra path.
- lookupLocalization(tid, language, options) — đọc chính xác TID trong bảng localization theo ngôn ngữ, không fallback.
- lookup3dAssets(globalId, options) — truy xuất 3D crosswalk chỉ với direct GlobalID; tách binary đã xác minh khỏi metadata-only.

PWA tại docs/community/ dùng cùng JavaScript client được đặt trong docs/community/github-static-client.mjs để chạy trên GitHub Pages/static hosting. Trang đọc catalog, localization, app entity profiles, asset map và 3D crosswalk trực tiếp từ raw GitHub; không gọi endpoint /v1 của Worker.

GlobalID search tải ba chunk index và cache JSON trong client instance. Website nên tạo một client dùng chung, không khởi tạo lại cho từng ký tự nhập. Với binary lớn, không dùng downloadAsset() vì method này giữ toàn bộ file trong memory; dùng stream download do host app triển khai từ assetUrl() và xác minh SHA-256 sau khi lưu.

Discord bot:
- Tạo một GitHubStaticArchiveClient dùng chung ở module/service scope.
- Slash command gọi searchGlobalIds() hoặc lookupGlobalId().
- Chỉ hiển thị assets khi record có stored_in_repository=true.
- Không hiển thị asset unresolved như hình đã xác minh.

Hướng dẫn: integrations/javascript/README.md.

## 5. Tích hợp Android

Dùng:
- integrations/android/GitHubStaticArchiveClient.kt
- integrations/android/README.md

Client đọc raw GitHub trực tiếp và dùng Android org.json, HttpURLConnection, File và SHA-256. Không cần API Worker hoặc GitHub token.

Ví dụ:

~~~kotlin
val archive = GitHubStaticArchiveClient()

val latest = withContext(Dispatchers.IO) {
    archive.getCatalogInfo()
}
val found = withContext(Dispatchers.IO) {
    archive.searchGlobalIds("Town Hall", limit = 20)
}
val townHall = withContext(Dispatchers.IO) {
    archive.lookupGlobalId("1000001")
}
val buildings = withContext(Dispatchers.IO) {
    archive.searchCategory("buildings", "Town Hall", limit = 20)
}
~~~

Android client methods bổ sung:
- searchCategory(category, query, limit) — tải riêng các chunk của category cần dùng.
- lookupCategoryEntity(category, value) — exact lookup, giữ mọi kết quả nếu tên/TID bị trùng.
- lookupAssetIdentifier(namespace, value) — exact reverse lookup cho short_id, uuid hoặc path.
- lookupLocalization(tid, language) — đọc đúng bản dịch APK theo TID và ngôn ngữ.
- lookup3dAssets(globalId) — trả tham chiếu 3D chỉ khi có direct GlobalID, giữ metadata-only riêng.
- download3dReferenceToFile(reference, version, destination) — chỉ tải binary 3D đã xác minh SHA-256.
- downloadAssetRecordToFile(asset, version, destination) — chỉ tải asset record có stored_in_repository=true và kiểm tra SHA-256.

Tất cả network methods blocking; luôn chạy trong Dispatchers.IO hoặc background executor.

Binary được tải vào file tạm, stream SHA-256 trong quá trình ghi và chỉ đưa vào cache sau khi checksum trùng với catalog. Cache key cần chứa version + asset key + SHA-256.

## 6. Hợp đồng tải binary

Chỉ tải khi:
- Asset record có stored_in_repository=true.
- storage_path tồn tại.
- sha256 hợp lệ.
- Reference có trạng thái phù hợp (matched); giữ unresolved records riêng để audit.

URL binary có dạng:

~~~text
https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main/data/generated/<version>/<storage_path>
~~~

Tệp phải được lưu theo version, asset key và SHA-256. Không tải toàn bộ asset directory khi mở app.

| Định dạng | Xử lý |
|---|---|
| PNG | Hiển thị raster trực tiếp |
| GLB | Cần glTF renderer và dependency textures/material |
| SCTX | Cần Supercell texture decoder/runtime tương thích |
| SC | Cần SC parser/renderer và exact ExportName |
| SI | Cần vector/icon parser phù hợp |
| JSON/CSV | Đọc theo schema tương ứng |
| OGG/MP3/MP4 | Media player riêng, không phân loại thành ảnh/model |

Binary đã lưu không đồng nghĩa có renderer. Exact asset reference không đồng nghĩa artwork role/base/level đã được kiểm duyệt.

## 7. Cache và sử dụng trên Android/mobile data

Cache chia hai lớp:
1. Metadata cache: data/latest.json, manifests, index chunks và entity profiles. Cache theo catalog version.
2. Binary cache: lưu theo <version>/<asset_key>/<sha256>. Chỉ dùng sau khi hash pass.

Khi mở app:
1. Refresh data/latest.json theo TTL hoặc thao tác refresh.
2. Nếu version không đổi, tiếp tục dùng metadata cache.
3. Nếu version đổi, đọc manifest mới; không trộn cache giữa hai version.
4. Tải binary theo nhu cầu.
5. Giữ file đã xác minh để dùng offline; không xóa version cũ khi màn hình hoặc dữ liệu lưu còn phụ thuộc.

URL GitHub raw yêu cầu Internet; dữ liệu đã cache có thể dùng offline. Không suy diễn dữ liệu server-side từ catalog offline.

## 8. Trạng thái coverage và fallback

Snapshot catalog hiện:
- 6.136/6.136 APK ZIP entries đã được hạch toán.
- 144/144 CSV decoded; 21/21 SCINDEX decoded.
- 14.014 GlobalID duy nhất trong GlobalID index.
- 14.170 asset references; 14.167 matched, 3 unresolved.
- 11.187 asset records; 5.884 records có binary lưu.
- 1.826 direct item identities trong artwork registry.
- 0 artwork mappings ở trạng thái VERIFIED.

Ba unresolved Town Hall OverrideExportNameBase vẫn unresolved vì hai container chứa cùng exact ExportName. Không chọn container bằng phỏng đoán.

Fallback:
- Không tìm thấy GlobalID: hiển thị not found.
- ID có source refs nhưng không có asset map: hiển thị thông tin nguồn và trạng thái chưa có mapping.
- Asset unresolved/metadata-only: placeholder, không có download action.
- Asset missing/checksum mismatch: dừng hiển thị asset và ghi lỗi.
- SC/SCTX/SI/GLB thiếu renderer/dependency: ghi rõ chưa xem được, không giả lập preview.

## 9. Giới hạn public repository

Đường raw GitHub phụ thuộc repository public. Nếu đổi repo thành private, anonymous raw URLs sẽ không còn phù hợp. Không nhúng personal GitHub PAT trong APK hoặc frontend. Khi cần private delivery, phải thiết kế backend có authentication theo quyết định mới của chủ dự án; không tự đưa Cloudflare trở lại.

## 10. Checklist nghiệm thu tích hợp

- [ ] data/latest.json đọc thành công và trả đúng active fingerprint.
- [ ] Search GlobalID theo số, name, TID trả kết quả có provenance.
- [ ] lookupGlobalId() giữ matched và unresolved references tách biệt.
- [ ] ShortID, UUID và path lookup không hoán namespace.
- [ ] Asset record được resolve bằng asset_key_index và xác minh asset_key.
- [ ] Binary chỉ tải khi stored_in_repository=true.
- [ ] SHA-256 được xác minh trước khi đưa file vào cache.
- [ ] Website chạy trực tiếp từ browser origin và vượt CORS smoke test.
- [ ] Android requests chạy nền, không chặn UI.
- [ ] Discord bot dùng chung JavaScript client; bot token không nằm trong catalog.
- [ ] Unresolved, metadata-only và renderer limitations được hiển thị trung thực.

Không báo catalog coverage 100% hoặc renderer 2D/3D hoàn chỉnh chỉ vì search/lookup trả được dữ liệu.
