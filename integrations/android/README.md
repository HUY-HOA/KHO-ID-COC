# Android integration — app-ready client

The archive now exposes app-facing endpoints so the Android app does **not** need to download or understand the raw 14k GlobalID index and asset-map chunk layout.

## What to copy

Copy `ClashArchiveClient.kt` into your Android app's Kotlin source tree. It uses:
- Android built-in `org.json`, `Uri`, HTTPS and file APIs.
- No Retrofit, OkHttp, Room, database, GitHub token or archive-specific Gradle dependency.
- A read-only Cloudflare API. GitHub remains the canonical data source.

Add the internet permission once in `AndroidManifest.xml`:

```xml
<uses-permission android:name="android.permission.INTERNET" />
```

## Initialize once

Create one client at application scope and pass the app cache directory:

```kotlin
val archive = ClashArchiveClient(
    cacheDirectory = applicationContext.cacheDir
)
```

Default API endpoint:

`https://coc-id-lio-api.coc-id-lio.workers.dev/`

You can override `baseUrl` for local/staging environments, but it must use HTTPS.

## Search by ID, name or TID

The app can search by GlobalID, internal source name, TID, source table or source file:

```kotlin
lifecycleScope.launch {
    try {
        val result = withContext(Dispatchers.IO) {
            archive.searchGlobalIds("Town Hall", limit = 30)
        }

        // result.results is a JSONArray of GlobalID records.
        // result.gameDataVersion tells you which catalog produced the results.
        renderSearchResults(result.results, result.gameDataVersion)
    } catch (error: Exception) {
        showError(error.message ?: "Search failed")
    }
}
```

The search API returns exact GlobalID matches first and caps the result count at 80.

## One-call GlobalID detail

Select a result and request the full details:

```kotlin
lifecycleScope.launch {
    try {
        val result = withContext(Dispatchers.IO) {
            archive.lookupGlobalId("1000001")
        }

        if (!result.found) {
            showNotFound()
            return@launch
        }

        val name = result.globalIdRecord
            ?.optJSONArray("references")
            ?.optJSONObject(0)
            ?.optString("name")
            ?: "Unknown item"

        renderGlobalId(
            name = name,
            globalId = "1000001",
            sourceReferences = result.globalIdRecord?.optJSONArray("references"),
            assetReferences = result.references,
            unresolvedReferences = result.unresolvedReferences,
            assets = result.assetRecords,
            gameDataVersion = result.gameDataVersion
        )
    } catch (error: Exception) {
        showError(error.message ?: "GlobalID lookup failed")
    }
}
```

The API performs the exact ID lookup and follows the matching asset keys on the server. The app receives source provenance, matched/unresolved asset references, binary metadata, checksums and the exact catalog version.

## Lookup ShortID, UUID or asset path

The client supports separate exact reverse indexes for these namespaces:

```kotlin
val shortIdResult = archive.lookupShortId("3788967")
val uuidResult = archive.lookupUuid("1a94981f-0244-3a4c-c2af-c19c01806abd")
val pathResult = archive.lookupAssetPath("sc/buildings.sc")
```

Each result carries its own namespace/value, catalog version, matched index record and asset records. A ShortID or UUID is never cast to a GlobalID.

## Resolve TID / InfoTID localization

```kotlin
val translation = archive.lookupLocalization("TID_BUILDING_CANNON", language = "vi")
val text = translation.translations.firstOrNull()?.optString("text")
// English base text is available with language = "en".
```

The result includes the translated text and exact source table/file/row for audit. The default language is Vietnamese (`vi`); the English base table uses `en`. The API only accepts language tables present in the current catalog.

## Exact 3D model and texture dependencies

Resolve the direct APK source-field links for a GlobalID. The result includes geometry, texture, normal map, material map and emission map references; metadata-only links remain visible.

```kotlin
lifecycleScope.launch {
    try {
        val dependencies = withContext(Dispatchers.IO) {
            archive.lookup3dAssets("52000000")
        }

        render3dDependencyRows(
            entityName = dependencies.entityName,
            references = dependencies.references,
            gameDataVersion = dependencies.gameDataVersion
        )

        val geometry = dependencies.references.firstOrNull {
            it.optString("source_field") == "Geometry" &&
                it.optBoolean("downloadable", false)
        }

        if (geometry != null) {
            val modelFile = withContext(Dispatchers.IO) {
                archive.download3dAsset(geometry, dependencies.gameDataVersion)
            }
            // Pass the verified GLB file to a compatible renderer.
        }
    } catch (error: Exception) {
        showError(error.message ?: "3D dependency lookup failed")
    }
}
```

Use `downloadable=true` as the gate. The client also validates SHA-256 during download and pins the transfer to the lookup's catalog version. Metadata-only records are not downloadable. A successful download does not prove the 3D model is renderer-ready: the app must still handle the actual GLB/Odin format and its exact material/texture dependencies.

The blocking methods are `lookup3dAssets()` and `download3dAsset()`; network calls must run on a background thread. An Executor wrapper, `lookup3dAssetsAsync()`, is also available.

## Download a verified binary

Only entries with `stored_in_repository=true` contain a stored binary. Pin the download to the version returned by the lookup:

```kotlin
val storedAsset = result.assetRecords.firstOrNull {
    it.optBoolean("stored_in_repository", false)
}

if (storedAsset == null) {
    showAssetUnavailable()
} else {
    val file = withContext(Dispatchers.IO) {
        archive.downloadAsset(storedAsset, result.gameDataVersion)
    }
    // Decode PNG with Android; use a compatible renderer/parser for SC/SCTX/SI/GLB.
}
```

Downloads are streamed into app cache and checked against SHA-256 before the file is returned. Metadata-only assets are rejected. Passing `result.gameDataVersion` prevents a catalog update between lookup and download from mixing versions.

## Optional Executor callbacks

The client also provides `lookupGlobalIdAsync` and `searchGlobalIdsAsync`. These execute network work on the supplied `Executor`; callbacks run on that same executor. Use a background executor for I/O and post UI changes to the main thread (for example with `Handler(Looper.getMainLooper()).post { ... }`).

## Suggested app flow

1. Initialize one `ClashArchiveClient` in the app/application-scoped repository.
2. Call `searchGlobalIds(query)` from a ViewModel/repository background context.
3. Render the returned GlobalID rows.
4. Call `lookupGlobalId(id)` when the user opens a row.
5. Show provenance and availability separately. Do not represent unresolved references as available art.
6. Offer download only for `stored_in_repository=true`.
7. Pass the lookup's `gameDataVersion` to `downloadAsset`.
8. Decode/render according to the actual asset type.

Use `refreshCatalog()` when the app deliberately needs the current version pointer refreshed.

## API and data limits

- API health: `/v1/health`
- Latest catalog: `/v1/catalog/latest`
- Search: `/v1/search/global-ids?q=Town%20Hall&limit=30`
- Lookup: `/v1/lookup/global-id?value=1000001`
- Exact 3D model/texture dependencies: `/v1/lookup/3d-assets?global_id=52000000`
- Binary delivery: `/data/generated/{version}/{storage_path}`

The active catalog currently has partial coverage. The three ambiguous Town Hall Base export references remain unresolved; artwork approval/mapping is a separate process. SC/SCTX/SI/GLB files are delivered as raw binaries and still require compatible renderers. This client is the data/search/download integration layer, not a universal game asset renderer or a compiled APK.

Never embed a personal GitHub access token or Cloudflare secret in the application. The API is public, read-only and uses Worker/KV caching.


## Search and load game entity profiles

```kotlin
val found = archive.searchGameEntities("Barbarian", category = "troops")
val profile = archive.lookupTroop("4000000").entity

profile?.levels?.forEach { level ->
    val hp = level.fields.optString("Hitpoints")
    val dps = level.fields.optString("DPS")
    val attackSpeedValue = level.fields.optString("AttackSpeed")
    // Preserve source values; parse explicitly if calculations are needed.
}
```

Generic methods: `searchGameEntities(query, category?, limit)` and `lookupGameEntity(value, category?)`. Convenience methods: `lookupBuilding()`, `lookupDefense()`, `lookupTroop()`, `lookupHero()` and `lookupSpell()`. Profiles include ordered levels, source table/file/row indices and raw source fields. Numeric-looking values remain strings as stored; the SDK does not invent conversions or fill blank data, and does not assign a time unit to the source `AttackSpeed` field.


### All supported categories

The same generic search and lookup methods accept 26 category views: `buildings`, `defenses`, `troops`, `heroes`, `spells`, `traps`, `pets`, `hero_equipment`, `guardians`, `squads`, `capital_buildings`, `capital_troops`, `capital_spells`, `capital_traps`, `capital_districts`, `capital_squads`, `obstacles`, `capital_obstacles`, `scenery`, `skins`, `village_objects`, `capital_village_objects`, `apprentices`, `seasonal_defenses`, `seasonal_defense_archetypes`, and `mini_levels`. The `defenses` view is a subset of `buildings`.
