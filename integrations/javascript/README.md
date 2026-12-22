# JavaScript — GitHub static catalog client

Đọc catalog công khai trực tiếp từ GitHub raw files. Không cần Cloudflare Worker, backend proxy, GitHub token hoặc API server khi repository vẫn public.

## Browser / website

~~~js
import { GitHubStaticArchiveClient } from "./coc-id-archive.mjs";

const archive = new GitHubStaticArchiveClient();
const catalog = await archive.getCatalogInfo();
const results = await archive.searchGlobalIds("Town Hall", { limit: 20 });
const townHall = await archive.lookupGlobalId("1000001");

console.log(catalog.gameDataVersion);
console.log(results.results);
console.log(townHall.references, townHall.unresolvedReferences);
const vietnamese = await archive.lookupLocalization("TID_BUILDING_CANNON", "vi");
const threeD = await archive.lookup3dAssets("52000000");
console.log(vietnamese.translations, threeD.references);
~~~

## Node.js / Discord bot

~~~js
import { GitHubStaticArchiveClient } from "./coc-id-archive.mjs";

const archive = new GitHubStaticArchiveClient();

export async function findGameId(input) {
  const result = await archive.searchGlobalIds(input, { limit: 10 });
  return result.results;
}

export async function getGameIdDetails(globalId) {
  return archive.lookupGlobalId(globalId);
}
~~~

Gọi các hàm này từ slash-command hoặc message handler sẵn có của bot. Không đặt bot token, GitHub token hay credentials riêng trong client catalog.

## Methods

- getCatalogInfo(): đọc phiên bản đang hoạt động từ data/latest.json.
- searchGlobalIds(query, { limit, version }): tìm theo GlobalID, name, TID, source table hoặc source file.
- lookupGlobalId(globalId, { version }): trả source references, asset references exact, unresolved references và asset records đã lưu.
- lookupAssetIdentifier(namespace, value, { version }): tra exact namespace short_id, uuid hoặc path.
- searchCategory(category, query, { limit, version }): chỉ tải chunks của nhóm app-entity được chọn.
- readCatalogJson(relativePath, { version }): đọc JSON trong catalog version đã chọn.
- downloadAsset(asset, { version }): tải file đã lưu và kiểm tra SHA-256 trước khi trả bytes.
- assetUrl(storagePath, version): tạo raw URL có version pinning sau khi kiểm tra path.
- lookupLocalization(tid, language, options): đọc TID chính xác từ bảng localization APK; không tự chuyển ngôn ngữ.
- lookup3dAssets(globalId, options): trả tham chiếu 3D chỉ khi có direct GlobalID, phân biệt binary đã xác minh và metadata-only.

JSON index được cache trong client instance. GlobalID search tải ba chunk hiện tại (14.014 ID) một lần; category search chỉ tải các chunk của category được chọn.

## Giới hạn

- Client sử dụng repository khi nó public. Nếu chuyển private, cần thiết kế authenticated delivery khác; tuyệt đối không nhúng GitHub PAT vào browser hoặc mobile code.
- downloadAsset() giữ toàn bộ binary trong memory để kiểm tra SHA-256, phù hợp file nhỏ/vừa. Với model/container lớn, dùng assetUrl() kết hợp stream download/cache do host app triển khai, sau đó tự xác minh checksum.
- Asset đã lưu không có nghĩa artwork mapping đã được duyệt. Tôn trọng trạng thái từng reference, giữ unresolved tách biệt.
- SC/SCTX/SI/GLB cần renderer riêng. Client này là lớp lookup/transport, không phải game renderer.
- Catalog coverage hiện partial; ba Town Hall base export references vẫn unresolved.
