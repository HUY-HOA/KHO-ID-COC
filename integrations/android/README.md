# Android integration — copy-in client

The easiest integration path is a single Kotlin source file. It has no Retrofit, OkHttp, database or archive-specific Gradle dependency; it uses Android's built-in `org.json`, HTTPS and file APIs.

Copy [ClashArchiveClient.kt](ClashArchiveClient.kt) into your app's source tree. Its default endpoint is the live read-only Cloudflare catalog API: `https://coc-id-lio-api.coc-id-lio.workers.dev/`. The API proxies the versioned GitHub catalog and uses the existing KV cache.

## 1. Manifest permission

Add this to the app manifest:

```xml
<uses-permission android:name="android.permission.INTERNET" />
```

## 2. Create the client

```kotlin
private val archive by lazy {
    ClashArchiveClient(cacheDirectory = applicationContext.cacheDir)
}
```

For an Activity or Fragment, pass `applicationContext.cacheDir`. Do not use a personal GitHub token in the APK.

## 3. Look up a GlobalID

The client reads `data/latest.json`, resolves the active fingerprint, scans the three GlobalID index chunks and finds exact asset-map records. Network calls are blocking, so run them off the main thread:

```kotlin
lifecycleScope.launch {
    try {
        val result = withContext(Dispatchers.IO) {
            archive.lookupGlobalId("1000001")
        }

        val source = result.globalIdRecord
        val name = source?.optJSONArray("references")
            ?.optJSONObject(0)
            ?.optString("name")
            ?: "Unknown item"

        // Render name, source references and available asset metadata in your UI.
        titleTextView.text = name
        statusTextView.text =
            "Version ${result.gameDataVersion} · ${result.assetRecords.size} stored asset(s)"
    } catch (error: Exception) {
        statusTextView.text = error.message ?: "Archive lookup failed"
    }
}
```

## 4. Download a verified binary

```kotlin
lifecycleScope.launch {
    val asset = result.assetRecords.firstOrNull {
        it.optBoolean("stored_in_repository", false)
    }

    if (asset == null) {
        // Show a placeholder: the catalog has no stored binary for this lookup.
        return@launch
    }

    val file = withContext(Dispatchers.IO) {
        archive.downloadAsset(asset)
    }

    // Use a PNG decoder, SC/SCTX parser or GLB renderer appropriate to the file type.
    // downloadAsset verifies SHA-256 before returning the cached file.
}
```

## 5. What the client does

- Resolves the active game-data fingerprint using `data/latest.json`; it does not hard-code 19.32.2.
- Searches all 14,014 distinct GlobalID values in the current index.
- Preserves source table, source row, name and TID references.
- Follows exact `asset_key` locations via `asset-key-index.json`; it does not download every asset chunk.
- Returns only binary records marked `stored_in_repository=true`.
- Downloads to app cache and checks SHA-256 before returning a file.
- Retains unresolved references separately; it never fills gaps with a guessed or fuzzy asset.

## 6. Important format limits

The client is a data transport/lookup layer, not an artwork renderer. PNG can be decoded by Android. GLB needs a glTF renderer such as Filament. SC, SCTX and SI need compatible parsers; a downloaded file is not automatically viewable. The canonical artwork registry is a separate verification layer: an exact resource reference does not approve item, Base, role or level.

The community browser is live at `https://coc-id-lio-community.coc-id-lio.workers.dev/community/`. The Android client uses the separate read-only API endpoint above. Do not embed a GitHub PAT or other long-lived secret in the app. R2 is not enabled; current delivery uses the Worker proxy to public GitHub files.
