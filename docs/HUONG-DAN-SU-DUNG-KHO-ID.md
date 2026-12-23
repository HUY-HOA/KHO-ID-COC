# Hướng dẫn sử dụng kho ID CoC ID LIO

**Kho dữ liệu gốc:** `HUY-HOA/KHO-ID-COC`  
**Nguồn đọc:** GitHub Raw trực tiếp  
**Catalog hiện hành:** APK build `19.32.4`, fingerprint dữ liệu `19.32.2`

## 1. Có thể dùng kho vào việc gì?

Kho hiện đã có các dữ liệu và chỉ mục để:
- Tìm kiếm 14.014 GlobalID.
- Tra cứu chi tiết ID và các dòng nguồn từ APK.
- Tìm theo tên, TID, tên bảng và file nguồn.
- Tra cứu ngược riêng biệt theo ShortID, UUID và đường dẫn.
- Lấy tên/chuỗi tiếng Việt theo TID và ngôn ngữ.
- Tra cứu liên kết tài nguyên 2D, 3D, SC/SCTX, âm thanh và file media.
- Tải binary chỉ khi catalog xác nhận file đã lưu; client kiểm tra SHA-256 trước khi sử dụng.

Đây là kho dữ liệu tĩnh có version. Không cần Cloudflare Worker, KV, D1, R2 hoặc API trung gian để đọc catalog công khai.

## 2. Đường dẫn dữ liệu

Luôn đọc file mới nhất trước:

```text
https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main/data/latest.json
```

Đọc trường `active_catalog.game_data_version`, sau đó dùng thư mục:

```text
https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main/data/generated/<game_data_version>/
```

Không hard-code version. Không ghép metadata của hai fingerprint khác nhau.

Các manifest chính:
- `global-id-index/manifest.json`: chỉ mục GlobalID và nguồn gốc.
- `app-entity-index/manifest.json`: hồ sơ đối tượng và các cấp dữ liệu.
- `asset-map/manifest.json`: đường dẫn tra cứu tài nguyên.
- `logic-asset-links/manifest.json`: liên kết bảng logic → SWF/export.
- `assetdata-links/manifest.json`: dữ liệu SCINDEX về SWF, movie-clip, âm thanh và texture.
- `2d-assets/manifest.json`, `3d-assets/manifest.json`: tài nguyên trực tiếp.
- `media-assets/attachments-manifest.json`: âm thanh đã trích.
- `apk-resource-assets/manifest.json`: tài nguyên Android/app trong APK.

## 3. Dùng trong JavaScript (website hoặc Discord bot)

Module đã có trên nhánh `main`:

```text
integrations/javascript/coc-id-archive.mjs
```

Ví dụ:

```js
import { GitHubStaticArchiveClient } from "./coc-id-archive.mjs";

const archive = new GitHubStaticArchiveClient();
const catalog = await archive.getCatalogInfo();
const results = await archive.searchGlobalIds("Town Hall", { limit: 20 });
const detail = await archive.lookupGlobalId("1000001");

console.log(catalog.gameDataVersion);
console.log(results.results);
console.log(detail.references);
```

Website/Discord nên tạo một client dùng chung để tận dụng cache trong bộ nhớ. Chỉ hiển thị binary khi asset record có trạng thái stored; không hiển thị metadata-only hoặc unresolved như tệp đã tải được.

## 4. Dùng trong Android

Client đã có trên nhánh `main`:

```text
integrations/android/GitHubStaticArchiveClient.kt
```

Sao chép file vào source set Android; điều chỉnh package nếu ứng dụng có namespace khác. Thêm quyền:

```xml
<uses-permission android:name="android.permission.INTERNET" />
```

Ví dụ Kotlin:

```kotlin
val archive = GitHubStaticArchiveClient()

val catalog = withContext(Dispatchers.IO) {
    archive.getCatalogInfo()
}
val matches = withContext(Dispatchers.IO) {
    archive.searchGlobalIds("Town Hall", limit = 20)
}
val detail = withContext(Dispatchers.IO) {
    archive.lookupGlobalId("1000001")
}
val cannonVietnamese = withContext(Dispatchers.IO) {
    archive.lookupLocalization("TID_BUILDING_CANNON", "vi")
}
```

Các hàm mạng là blocking, bắt buộc gọi trong `Dispatchers.IO` hoặc executor nền, không gọi trên UI thread. Client tải binary vào file tạm và chỉ đưa vào cache sau khi SHA-256 khớp.

## 5. Ba quy tắc không được bỏ qua

1. **Không trộn namespace:** GlobalID, ShortID và UUID là các loại mã khác nhau. Chỉ dùng đúng API/lookup namespace.
2. **Không tự gán tài nguyên:** chỉ dùng mapping có exact source evidence. Các trạng thái unresolved, opaque, metadata-only và NEEDS_REVIEW phải được giữ nguyên.
3. **Không tải file không có binary:** một metadata record không có nghĩa là có tệp để tải. Chỉ dùng record có storage path, stored flag và hash hợp lệ.

## 6. Mức độ sẵn sàng và các giới hạn còn biết

Catalog có thể được tiêu thụ cho tra cứu ID và metadata. Độ bao phủ tổng thể vẫn `partial`; không tuyên bố toàn bộ game assets đã có.

Các khoảng trống đã xác minh trong APK snapshot:
- 3 liên kết tài nguyên còn unresolved.
- 1.739 sound references không có binary tương ứng trong audio inventory.
- 462 SWF bundle không có binary trong APK snapshot.
- 8.803 movie-clip rows phụ thuộc bundle chưa được lưu.
- 1.257 tham chiếu 3D có metadata nhưng không có binary.
- 781 khóa SWF-texture vẫn opaque.
- Artwork registry có 1.826 danh tính nhưng chưa có mapping VERIFIED.

Không thể tạo binary vắng mặt bằng cách giải nén lại cùng APK. Chỉ được bổ sung khi có APK/gói nguồn mới hợp lệ chứa file đó và cần tạo version catalog riêng.

## 7. Phân biệt kho dữ liệu với APK ứng dụng

Kho `KHO-ID-COC` đã có thư viện đọc Android, nhưng nhánh `main` hiện **không chứa source project của ứng dụng Android hoàn chỉnh** (không có app module/Gradle project/manifest của sản phẩm). Vì vậy:
- Website hoặc bot có thể tích hợp JavaScript client.
- Một dự án Android có source code có thể tích hợp Kotlin client.
- Một APK đã build sẵn không tự động đọc kho chỉ vì thư viện này nằm trong repository.

Muốn tích hợp vào APK CoC ID LIO, cần source project Android Studio của ứng dụng. Không thể ghép mã client an toàn vào APK binary đã biên dịch mà không có source project tương ứng.

## 8. Triển khai và phát hành

GitHub Pages/website public chưa được bật trong trạng thái repo đã kiểm tra; tài liệu và mã nguồn đã có trên GitHub nhưng chưa đồng nghĩa website đã được publish. Không build APK hoặc deploy production trong quá trình kiểm toán kho.
