# Android — đọc CoC ID LIO trực tiếp từ GitHub

Đường tích hợp này đọc catalog công khai trực tiếp từ raw.githubusercontent.com; không gọi Cloudflare Worker, không cần GitHub token và không cần API server.

## Thêm client

Sao chép GitHubStaticArchiveClient.kt vào source set Android. Tệp hiện dùng package com.huyhoa.cocarchive; sửa package nếu dự án có namespace khác.

Thêm quyền Internet vào AndroidManifest.xml:

~~~xml
<uses-permission android:name="android.permission.INTERNET" />
~~~

## Đọc phiên bản và tra cứu

Các hàm mạng là blocking; luôn gọi trong Dispatchers.IO hoặc background executor, không gọi trên main thread.

~~~kotlin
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

val buildings = withContext(Dispatchers.IO) {
    archive.searchCategory("buildings", "Town Hall", limit = 20)
}
~~~

Client đọc data/latest.json để biết version đang hoạt động; không hard-code fingerprint. Chỉ mục GlobalID được tải từ ba chunk hiện tại và cache theo vòng đời client. Tìm kiếm hỗ trợ GlobalID, Name, TID/InfoTID, bảng và file nguồn. Tra cứu trả lại source provenance, matched/unresolved references và asset metadata riêng biệt.

## Tải binary đã xác minh

Chỉ tải asset record có stored_in_repository=true, storage_path và SHA-256 hợp lệ:

~~~kotlin
val asset = (0 until detail.assets.length())
    .mapNotNull { detail.assets.optJSONObject(it) }
    .firstOrNull { it.optBoolean("stored_in_repository") }

if (asset != null) {
    val verifiedFile = withContext(Dispatchers.IO) {
        archive.downloadAssetRecordToFile(
            asset = asset,
            gameDataVersion = detail.catalog.gameDataVersion,
            destination = File(cacheDir, "coc-assets/" + asset.getString("sha256"))
        )
    }
    // Chuyển tệp cho renderer tương ứng với asset type.
}
~~~

Client stream binary vào file .part, tính SHA-256 trong lúc tải và chỉ chuyển vào cache khi hash khớp. Nên đặt cache key gồm version + asset key + SHA-256.

## Giới hạn

- Repository hiện phải public để tải ẩn danh. Không nhúng PAT/token vào APK nếu repo chuyển private.
- Các ID thuộc GlobalID, ShortID và UUID là những namespace riêng; không chuyển đổi hoặc dùng thay nhau.
- Asset unresolved hoặc metadata-only không được trình bày như binary có thể tải.
- PNG có thể hiển thị trực tiếp; SC/SCTX/SI/GLB cần parser/renderer phù hợp. Client này xử lý lookup, vận chuyển và checksum, không phải renderer game.
- Catalog hiện có coverage partial; ba tham chiếu Town Hall Base còn unresolved. Không tự ghép ảnh cho chúng.
- JSON cache trong memory của client instance; binary đã xác minh nằm trong cacheDirectory do app quản lý. Khi version đổi, giữ cache tách theo fingerprint.

## Chưa tích hợp vào APK

Đây là lớp client để ứng dụng Android hiện tại tích hợp. Nó không tự sửa source app, không tự tạo APK và không thực hiện phát hành ứng dụng.
