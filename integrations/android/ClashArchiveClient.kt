package com.huyhoa.cocarchive

import android.net.Uri
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest
import java.util.concurrent.Executor

/**
 * Small Android integration client for the COC-ID-LIO read-only archive API.
 *
 * Network methods are blocking. Call them on Dispatchers.IO, an Executor, or another
 * background thread. The app does not need to parse the archive's chunk/index layout.
 */
class ClashArchiveClient(
    private val cacheDirectory: File,
    private val baseUrl: String = "https://coc-id-lio-api.coc-id-lio.workers.dev/",
    private val connectTimeoutMs: Int = 15_000,
    private val readTimeoutMs: Int = 45_000
) {
    data class SearchResult(
        val gameDataVersion: String,
        val sourceApkBuildVersion: String,
        val sourceApkSha256: String,
        val coverageStatus: String,
        val query: String,
        val totalMatches: Int,
        val results: JSONArray
    )

    data class LookupResult(
        val gameDataVersion: String,
        val sourceApkBuildVersion: String,
        val sourceApkSha256: String,
        val coverageStatus: String,
        val found: Boolean,
        val globalIdRecord: JSONObject?,
        val assetMapEntry: JSONObject?,
        /** All exact asset-map references, including unresolved references. */
        val references: JSONArray,
        val unresolvedReferences: JSONArray,
        /** All exact asset records; check stored_in_repository before downloading. */
        val assetRecords: List<JSONObject>
    )

    data class AssetIdentifierResult(
        val gameDataVersion: String,
        val namespace: String,
        val value: String,
        val found: Boolean,
        val matchedIndexRecord: JSONObject?,
        val assetRecords: List<JSONObject>
    )

    data class LocalizationResult(
        val gameDataVersion: String,
        val tid: String,
        val language: String,
        val found: Boolean,
        val matchedRecords: Int,
        val translations: List<JSONObject>
    )

    data class ThreeDAssetLookupResult(
        val gameDataVersion: String,
        val sourceApkBuildVersion: String,
        val sourceApkSha256: String,
        val coverageStatus: String,
        val globalId: String,
        val found: Boolean,
        val entityName: String?,
        val tid: String?,
        val totalReferences: Int,
        val storedReferenceCount: Int,
        val uniqueStoredBinaryCount: Int,
        val metadataOnlyCount: Int,
        /** Direct APK source-field references; metadata-only entries remain visible. */
        val references: List<JSONObject>
    )

    data class GameEntityLevel(
        val level: String?,
        val sourceRowIndex: Int,
        val fields: JSONObject,
        val levelField: String? = null,
        val rowKind: String = "level"
    )

    data class GameEntitySummary(
        val category: String,
        val name: String,
        val globalId: String?,
        val tid: String?,
        val infoTid: String?,
        val villageType: String?,
        val buildingClass: String?,
        val productionBuilding: String?,
        val sourceTable: String,
        val sourceFile: String,
        val sourceRowIndex: Int,
        val levelCount: Int,
        val sourceRowCount: Int = levelCount
    )

    data class GameEntityProfile(
        val summary: GameEntitySummary,
        val levels: List<GameEntityLevel>,
        val raw: JSONObject
    )

    data class GameEntitySearchResult(
        val gameDataVersion: String,
        val query: String,
        val category: String?,
        val totalMatches: Int,
        val results: List<GameEntitySummary>
    )

    data class GameEntityLookupResult(
        val gameDataVersion: String,
        val value: String,
        val category: String?,
        val found: Boolean,
        val ambiguous: Boolean,
        val matchCount: Int,
        val matches: List<GameEntitySummary>,
        val entity: GameEntityProfile?
    )

    @Volatile
    private var cachedLatestVersion: String? = null

    private val normalizedBaseUrl = baseUrl.trimEnd('/')

    init {
        require(connectTimeoutMs > 0) { "connectTimeoutMs must be positive." }
        require(readTimeoutMs > 0) { "readTimeoutMs must be positive." }
        val parsed = URL(normalizedBaseUrl)
        require(parsed.protocol.equals("https", ignoreCase = true)) {
            "The archive API must use HTTPS."
        }
        require(parsed.host.isNotBlank()) { "The archive API host is missing." }
    }

    /**
     * Search by exact GlobalID, internal name, TID, source table or source file.
     * Limit is clamped by the API to 1..80. Exact GlobalID matches come first.
     */
    @Throws(IOException::class)
    fun searchGlobalIds(query: String, limit: Int = 30): SearchResult {
        val normalizedQuery = query.trim()
        require(normalizedQuery.isNotEmpty()) { "Search query must not be empty." }
        require(normalizedQuery.length <= 100) { "Search query must be at most 100 characters." }
        require(limit in 1..80) { "Search limit must be between 1 and 80." }

        val payload = getJson(
            "v1/search/global-ids",
            mapOf("q" to normalizedQuery, "limit" to limit.toString())
        )
        val catalog = payload.optJSONObject("catalog") ?: JSONObject()
        return SearchResult(
            gameDataVersion = catalog.optString("game_data_version", ""),
            sourceApkBuildVersion = catalog.optString("source_apk_build_version", "unknown"),
            sourceApkSha256 = catalog.optString("source_apk_sha256", ""),
            coverageStatus = catalog.optString("coverage_status", "unknown"),
            query = payload.optString("query", normalizedQuery),
            totalMatches = payload.optInt("total_matches", 0),
            results = payload.optJSONArray("results") ?: JSONArray()
        )
    }

    private val gameEntityCategories = setOf(
        "buildings", "defenses", "troops", "heroes", "spells", "traps", "pets",
        "hero_equipment", "guardians", "squads",
        "capital_buildings", "capital_troops", "capital_spells", "capital_traps",
        "capital_districts", "capital_squads", "obstacles", "capital_obstacles",
        "scenery", "skins", "village_objects", "capital_village_objects",
        "apprentices", "seasonal_defenses", "seasonal_defense_archetypes", "mini_levels"
    )

    private fun normalizeGameEntityCategory(category: String?): String? {
        if (category == null) return null
        val normalized = category.trim().lowercase()
        require(normalized in gameEntityCategories) {
            "Category must be one of: " + gameEntityCategories.joinToString(", ")
        }
        return normalized
    }

    private fun parseGameEntitySummary(json: JSONObject): GameEntitySummary {
        fun optional(key: String): String? {
            if (json.isNull(key)) return null
            return json.optString(key, "").takeIf { it.isNotEmpty() }
        }
        return GameEntitySummary(
            category = json.optString("category", ""),
            name = json.optString("name", ""),
            globalId = optional("global_id"),
            tid = optional("tid"),
            infoTid = optional("info_tid"),
            villageType = optional("village_type"),
            buildingClass = optional("building_class"),
            productionBuilding = optional("production_building"),
            sourceTable = json.optString("source_table", ""),
            sourceFile = json.optString("source_file", ""),
            sourceRowIndex = json.optInt("source_row_index", 0),
            levelCount = json.optInt("level_count", 0),
            sourceRowCount = json.optInt("source_row_count", json.optInt("level_count", 0))
        )
    }

    private fun parseGameEntityProfile(json: JSONObject): GameEntityProfile {
        val levelArray = json.optJSONArray("levels") ?: JSONArray()
        val levels = ArrayList<GameEntityLevel>(levelArray.length())
        for (index in 0 until levelArray.length()) {
            val row = levelArray.optJSONObject(index) ?: continue
            val level = if (row.isNull("level")) null else row.optString("level", "")
            levels += GameEntityLevel(
                level = level,
                sourceRowIndex = row.optInt("source_row_index", 0),
                fields = row.optJSONObject("fields") ?: JSONObject(),
                levelField = if (row.isNull("level_field")) null else row.optString("level_field", ""),
                rowKind = row.optString("row_kind", "level")
            )
        }
        return GameEntityProfile(
            summary = parseGameEntitySummary(json),
            levels = levels,
            raw = json
        )
    }

    /**
     * Search APK-derived game entity profiles by exact GlobalID/TID or name.
     * Omit category to search all views (the defense-only view is excluded
     * because defenses are already included in buildings).
     */
    @Throws(IOException::class)
    fun searchGameEntities(
        query: String,
        category: String? = null,
        limit: Int = 30
    ): GameEntitySearchResult {
        val normalizedQuery = query.trim()
        require(normalizedQuery.isNotEmpty() && normalizedQuery.length <= 100) {
            "Search query must contain 1–100 characters."
        }
        require(limit in 1..80) { "Search limit must be between 1 and 80." }
        val normalizedCategory = normalizeGameEntityCategory(category)
        val params = mutableMapOf("q" to normalizedQuery, "limit" to limit.toString())
        if (normalizedCategory != null) params["category"] = normalizedCategory

        val payload = getJson("v1/search/game-entities", params)
        val catalog = payload.optJSONObject("catalog") ?: JSONObject()
        val queryObject = payload.optJSONObject("query") ?: JSONObject()
        val rows = payload.optJSONArray("results") ?: JSONArray()
        val results = ArrayList<GameEntitySummary>(rows.length())
        for (index in 0 until rows.length()) {
            rows.optJSONObject(index)?.let { results += parseGameEntitySummary(it) }
        }
        return GameEntitySearchResult(
            gameDataVersion = catalog.optString("game_data_version", ""),
            query = queryObject.optString("value", normalizedQuery),
            category = normalizedCategory,
            totalMatches = payload.optInt("total_matches", 0),
            results = results
        )
    }

    /**
     * Exact profile lookup by GlobalID, entity name, TID or InfoTID.
     * If a name is ambiguous across categories, entity is null and matches
     * lists the available choices.
     */
    @Throws(IOException::class)
    fun lookupGameEntity(value: String, category: String? = null): GameEntityLookupResult {
        val normalizedValue = value.trim()
        require(normalizedValue.isNotEmpty() && normalizedValue.length <= 120) {
            "Entity lookup value must contain 1–120 characters."
        }
        val normalizedCategory = normalizeGameEntityCategory(category)
        val params = mutableMapOf("value" to normalizedValue)
        if (normalizedCategory != null) params["category"] = normalizedCategory

        val payload = getJson("v1/lookup/game-entity", params)
        val catalog = payload.optJSONObject("catalog") ?: JSONObject()
        val matchArray = payload.optJSONArray("matches") ?: JSONArray()
        val matches = ArrayList<GameEntitySummary>(matchArray.length())
        for (index in 0 until matchArray.length()) {
            matchArray.optJSONObject(index)?.let { matches += parseGameEntitySummary(it) }
        }
        val entityJson = payload.optJSONObject("entity")
        return GameEntityLookupResult(
            gameDataVersion = catalog.optString("game_data_version", ""),
            value = normalizedValue,
            category = normalizedCategory,
            found = payload.optBoolean("found", false),
            ambiguous = payload.optBoolean("ambiguous", false),
            matchCount = payload.optInt("match_count", 0),
            matches = matches,
            entity = entityJson?.let(::parseGameEntityProfile)
        )
    }

    fun lookupBuilding(value: String): GameEntityLookupResult =
        lookupGameEntity(value, "buildings")

    fun lookupDefense(value: String): GameEntityLookupResult =
        lookupGameEntity(value, "defenses")

    fun lookupTroop(value: String): GameEntityLookupResult =
        lookupGameEntity(value, "troops")

    fun lookupHero(value: String): GameEntityLookupResult =
        lookupGameEntity(value, "heroes")

    fun lookupSpell(value: String): GameEntityLookupResult =
        lookupGameEntity(value, "spells")

    /**
     * One-call exact GlobalID lookup. The API resolves source rows and all exact
     * asset-map references. The returned gameDataVersion must be passed to
     * downloadAsset so a catalog update cannot mix metadata from two versions.
     */
    @Throws(IOException::class)
    fun lookupGlobalId(globalId: String): LookupResult {
        val id = globalId.trim()
        require(id.matches(Regex("^[0-9]{1,32}$"))) {
            "GlobalID must contain 1–32 digits."
        }

        val payload = getJson("v1/lookup/global-id", mapOf("value" to id))
        val catalog = payload.optJSONObject("catalog") ?: JSONObject()
        val assetArray = payload.optJSONArray("assets") ?: JSONArray()
        val assets = ArrayList<JSONObject>(assetArray.length())
        for (index in 0 until assetArray.length()) {
            assetArray.optJSONObject(index)?.let(assets::add)
        }

        return LookupResult(
            gameDataVersion = catalog.optString("game_data_version", ""),
            sourceApkBuildVersion = catalog.optString("source_apk_build_version", "unknown"),
            sourceApkSha256 = catalog.optString("source_apk_sha256", ""),
            coverageStatus = catalog.optString("coverage_status", "unknown"),
            found = payload.optBoolean("found", false),
            globalIdRecord = payload.optJSONObject("global_id_record"),
            assetMapEntry = payload.optJSONObject("asset_map_entry"),
            references = payload.optJSONArray("references") ?: JSONArray(),
            unresolvedReferences = payload.optJSONArray("unresolved_references") ?: JSONArray(),
            assetRecords = assets
        )
    }

    /**
     * Resolve an exact ShortID, UUID or asset path in its original namespace.
     * These identifiers are never converted into GlobalIDs or each other.
     */
    @Throws(IOException::class)
    fun lookupAssetIdentifier(namespace: String, value: String): AssetIdentifierResult {
        val normalizedNamespace = namespace.trim().lowercase()
        val normalizedValue = value.trim()
        when (normalizedNamespace) {
            "short_id" -> require(normalizedValue.matches(Regex("^[0-9]{1,20}$"))) {
                "ShortID must contain 1–20 digits."
            }
            "uuid" -> require(normalizedValue.matches(
                Regex("(?i)^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
            )) { "UUID must use the canonical 8-4-4-4-12 format." }
            "path" -> safeRelative(normalizedValue)
            else -> throw IllegalArgumentException("Namespace must be short_id, uuid or path.")
        }

        val payload = getJson(
            "v1/lookup/asset-identifier",
            mapOf("namespace" to normalizedNamespace, "value" to normalizedValue)
        )
        val catalog = payload.optJSONObject("catalog") ?: JSONObject()
        val assetArray = payload.optJSONArray("assets") ?: JSONArray()
        val assets = ArrayList<JSONObject>(assetArray.length())
        for (index in 0 until assetArray.length()) {
            assetArray.optJSONObject(index)?.let(assets::add)
        }
        return AssetIdentifierResult(
            gameDataVersion = catalog.optString("game_data_version", ""),
            namespace = normalizedNamespace,
            value = normalizedValue,
            found = payload.optBoolean("found", false),
            matchedIndexRecord = payload.optJSONObject("matched_index_record"),
            assetRecords = assets
        )
    }

    fun lookupShortId(shortId: String): AssetIdentifierResult =
        lookupAssetIdentifier("short_id", shortId)

    fun lookupUuid(uuid: String): AssetIdentifierResult =
        lookupAssetIdentifier("uuid", uuid)

    fun lookupAssetPath(assetPath: String): AssetIdentifierResult =
        lookupAssetIdentifier("path", assetPath)

    /**
     * Resolves an exact TID or InfoTID to source-backed localized text.
     * Defaults to Vietnamese; use "en" for the English texts table.
     */
    @Throws(IOException::class)
    fun lookupLocalization(tid: String, language: String = "vi"): LocalizationResult {
        val normalizedTid = tid.trim()
        val normalizedLanguage = language.trim().lowercase()
        require(normalizedTid.matches(Regex("^[A-Za-z0-9_]{1,120}$"))) {
            "TID must contain 1–120 letters, digits or underscores."
        }
        require(normalizedLanguage.matches(Regex("^[a-z]{2,3}$"))) {
            "Language must be a 2–3 letter language code."
        }

        val payload = getJson(
            "v1/lookup/localization",
            mapOf("tid" to normalizedTid, "language" to normalizedLanguage)
        )
        val catalog = payload.optJSONObject("catalog") ?: JSONObject()
        val rows = payload.optJSONArray("translations") ?: JSONArray()
        val translations = ArrayList<JSONObject>(rows.length())
        for (index in 0 until rows.length()) {
            rows.optJSONObject(index)?.let(translations::add)
        }
        return LocalizationResult(
            gameDataVersion = catalog.optString("game_data_version", ""),
            tid = normalizedTid,
            language = normalizedLanguage,
            found = payload.optBoolean("found", false),
            matchedRecords = payload.optInt("matched_records", 0),
            translations = translations
        )
    }

    /**
     * Resolve exact APK-authored GLB/SCTX dependencies for one direct GlobalID.
     * This includes metadata-only references; only downloadable references can
     * be passed to download3dAsset().
     */
    @Throws(IOException::class)
    fun lookup3dAssets(globalId: String): ThreeDAssetLookupResult {
        val id = globalId.trim()
        require(id.matches(Regex("^[0-9]{1,32}$"))) {
            "GlobalID must contain 1–32 digits."
        }

        val payload = getJson("v1/lookup/3d-assets", mapOf("global_id" to id))
        val catalog = payload.optJSONObject("catalog") ?: JSONObject()
        val rows = payload.optJSONArray("references") ?: JSONArray()
        val references = ArrayList<JSONObject>(rows.length())
        for (index in 0 until rows.length()) {
            rows.optJSONObject(index)?.let(references::add)
        }
        return ThreeDAssetLookupResult(
            gameDataVersion = catalog.optString("game_data_version", ""),
            sourceApkBuildVersion = catalog.optString("source_apk_build_version", "unknown"),
            sourceApkSha256 = catalog.optString("source_apk_sha256", ""),
            coverageStatus = catalog.optString("coverage_status", "unknown"),
            globalId = id,
            found = payload.optBoolean("found", false),
            entityName = payload.optString("entity_name").takeIf { it.isNotBlank() && it != "null" },
            tid = payload.optString("tid").takeIf { it.isNotBlank() && it != "null" },
            totalReferences = payload.optInt("total_references", references.size),
            storedReferenceCount = payload.optInt("stored_reference_count", 0),
            uniqueStoredBinaryCount = payload.optInt("unique_stored_binary_count", 0),
            metadataOnlyCount = payload.optInt("metadata_only_count", 0),
            references = references
        )
    }

    /**
     * Download a 3D reference returned by lookup3dAssets(), pinned to that
     * lookup's game-data version. Metadata-only or unverified references fail closed.
     */
    @Throws(IOException::class)
    fun download3dAsset(reference: JSONObject, gameDataVersion: String): File {
        if (!reference.optBoolean("downloadable", false)) {
            throw IOException("This 3D reference is metadata-only or has not passed binary verification.")
        }
        val asset = JSONObject()
            .put("stored_in_repository", true)
            .put("storage_path", reference.optString("storage_path", ""))
            .put("sha256", reference.optString("sha256", ""))
        return downloadAsset(asset, gameDataVersion)
    }

    /**
     * Downloads a catalog asset to app cache and validates its SHA-256.
     *
     * Pass LookupResult.gameDataVersion to keep lookup and download pinned to the
     * same catalog version. Only assets marked stored_in_repository=true are accepted.
     * SC/SCTX/SI/GLB are returned as raw files and still need format-specific renderers.
     */
    @Throws(IOException::class)
    fun downloadAsset(asset: JSONObject, gameDataVersion: String? = null): File {
        if (!asset.optBoolean("stored_in_repository", false)) {
            throw IOException("This asset has metadata only; no binary is stored in the archive.")
        }

        val version = (gameDataVersion ?: activeCatalogVersion()).trim()
        if (!version.matches(Regex("^[0-9]+\\.[0-9]+\\.[0-9]+$"))) {
            throw IOException("A valid catalog version is required to download this asset.")
        }

        val storagePath = safeRelative(asset.optString("storage_path", ""))
        val expectedSha = asset.optString("sha256", "").lowercase()
        if (!expectedSha.matches(Regex("^[0-9a-f]{64}$"))) {
            throw IOException("Asset does not have a valid SHA-256 checksum.")
        }

        val directory = File(cacheDirectory, "coc-id-archive/$version/$expectedSha")
        if (!directory.exists() && !directory.mkdirs()) {
            throw IOException("Cannot create the archive cache directory.")
        }

        val fileName = storagePath.substringAfterLast('/')
            .replace(Regex("[^A-Za-z0-9._-]"), "_")
            .ifBlank { "asset.bin" }
        val destination = File(directory, fileName)
        if (destination.isFile && sha256(destination) == expectedSha) return destination
        if (destination.exists() && !destination.delete()) {
            throw IOException("Cannot replace an invalid cached asset.")
        }

        val relativePath = "data/generated/$version/$storagePath"
        val connection = openConnection(relativePath)
        val temporary = File.createTempFile("archive-", ".part", directory)
        try {
            val status = connection.responseCode
            if (status !in 200..299) throw httpError(connection, status, "Asset download")
            val digest = MessageDigest.getInstance("SHA-256")
            connection.inputStream.use { input ->
                FileOutputStream(temporary).use { output ->
                    val buffer = ByteArray(64 * 1024)
                    while (true) {
                        val count = input.read(buffer)
                        if (count < 0) break
                        digest.update(buffer, 0, count)
                        output.write(buffer, 0, count)
                    }
                    output.fd.sync()
                }
            }

            val actualSha = digest.digest().joinToString("") { "%02x".format(it) }
            if (actualSha != expectedSha) {
                throw IOException("SHA-256 mismatch; the downloaded file was discarded.")
            }
            if (!temporary.renameTo(destination)) {
                temporary.copyTo(destination, overwrite = true)
                if (!temporary.delete()) temporary.deleteOnExit()
            }
            return destination
        } catch (error: Exception) {
            temporary.delete()
            if (error is IOException) throw error
            throw IOException("Asset download failed.", error)
        } finally {
            connection.disconnect()
        }
    }

    /**
     * Clears the locally remembered version pointer. The next download without an
     * explicit version will ask the API for the current catalog again.
     */
    fun refreshCatalog() {
        cachedLatestVersion = null
    }

    /**
     * Convenience wrappers. The callback is invoked on the supplied Executor's
     * thread; use a main-thread Executor before touching Android UI views.
     */
    fun lookupGlobalIdAsync(
        globalId: String,
        executor: Executor,
        callback: (Result<LookupResult>) -> Unit
    ) {
        executor.execute { callback(runCatching { lookupGlobalId(globalId) }) }
    }

    fun lookup3dAssetsAsync(
        globalId: String,
        executor: Executor,
        callback: (Result<ThreeDAssetLookupResult>) -> Unit
    ) {
        executor.execute { callback(runCatching { lookup3dAssets(globalId) }) }
    }

    fun searchGlobalIdsAsync(
        query: String,
        limit: Int = 30,
        executor: Executor,
        callback: (Result<SearchResult>) -> Unit
    ) {
        executor.execute { callback(runCatching { searchGlobalIds(query, limit) }) }
    }

    private fun activeCatalogVersion(): String {
        cachedLatestVersion?.let { return it }
        synchronized(this) {
            cachedLatestVersion?.let { return it }
            val latest = getJson("v1/catalog/latest")
            val active = latest.optJSONObject("active_catalog")
                ?: throw IOException("Latest catalog response has no active_catalog.")
            val version = active.optString("game_data_version", "")
            if (!version.matches(Regex("^[0-9]+\\.[0-9]+\\.[0-9]+$"))) {
                throw IOException("Latest catalog version is missing or invalid.")
            }
            cachedLatestVersion = version
            return version
        }
    }

    private fun getJson(
        relativePath: String,
        query: Map<String, String> = emptyMap()
    ): JSONObject {
        val connection = openConnection(relativePath, query)
        try {
            val status = connection.responseCode
            if (status !in 200..299) throw httpError(connection, status, "API request")
            val body = connection.inputStream.bufferedReader(Charsets.UTF_8).use { it.readText() }
            return try {
                JSONObject(body)
            } catch (error: Exception) {
                throw IOException("Archive API returned invalid JSON.", error)
            }
        } finally {
            connection.disconnect()
        }
    }

    private fun openConnection(
        relativePath: String,
        query: Map<String, String> = emptyMap()
    ): HttpURLConnection {
        val path = safeRelative(relativePath)
        val encodedPath = path.split("/")
            .joinToString("/") { Uri.encode(it) }
        val encodedQuery = query.entries.joinToString("&") { (key, value) ->
            Uri.encode(key) + "=" + Uri.encode(value)
        }
        val querySuffix = if (encodedQuery.isEmpty()) "" else "?$encodedQuery"
        val connection = URL("$normalizedBaseUrl/$encodedPath$querySuffix")
            .openConnection() as HttpURLConnection
        connection.requestMethod = "GET"
        connection.connectTimeout = connectTimeoutMs
        connection.readTimeout = readTimeoutMs
        connection.instanceFollowRedirects = true
        connection.useCaches = false
        connection.setRequestProperty("Accept", "application/json, application/octet-stream")
        connection.setRequestProperty("User-Agent", "COC-ID-Archive-Android/2.0")
        return connection
    }

    private fun httpError(
        connection: HttpURLConnection,
        status: Int,
        operation: String
    ): IOException {
        val detail = try {
            connection.errorStream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }
                ?.take(500)
        } catch (_: Exception) {
            null
        }
        val suffix = if (detail.isNullOrBlank()) "" else " $detail"
        return IOException("$operation failed with HTTP $status.$suffix")
    }

    private fun safeRelative(path: String): String {
        val value = path.replace('\\', '/').trimStart('/')
        if (value.isBlank() || value.split("/").any {
                it.isBlank() || it == "." || it == ".."
            } || !value.matches(Regex("^[A-Za-z0-9._/-]+$"))) {
            throw IOException("Unsafe or empty catalog path.")
        }
        return value
    }

    private fun sha256(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buffer = ByteArray(64 * 1024)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                digest.update(buffer, 0, count)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(it) }
    }
}