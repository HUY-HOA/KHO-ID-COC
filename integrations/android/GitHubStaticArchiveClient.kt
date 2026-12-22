package com.huyhoa.cocarchive

import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest
import java.util.Locale

/**
 * Read-only Android client for the public GitHub catalog.
 *
 * This client reads raw GitHub files directly. It does not call Cloudflare,
 * require a GitHub token, or depend on a Worker/API deployment.
 *
 * All methods perform blocking network I/O. Call them from Dispatchers.IO
 * or another background executor, never from the Android main thread.
 */
class GitHubStaticArchiveClient(
    private val rawBaseUrl: String =
        "https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main/",
    private val connectTimeoutMs: Int = 15_000,
    private val readTimeoutMs: Int = 60_000
) {
    data class CatalogInfo(
        val gameDataVersion: String,
        val sourceApkBuildVersion: String,
        val sourceApkSha256: String,
        val coverageStatus: String,
        val counts: JSONObject
    )

    data class GlobalIdLookup(
        val catalog: CatalogInfo,
        val globalId: String,
        val found: Boolean,
        val globalIdRecord: JSONObject?,
        val assetMapEntry: JSONObject?,
        val references: JSONArray,
        val unresolvedReferences: JSONArray,
        val assets: JSONArray
    )

    private val jsonCache = HashMap<String, JSONObject>()
    private val normalizedBaseUrl = rawBaseUrl.trimEnd('/') + "/"

    init {
        require(normalizedBaseUrl.startsWith("https://raw.githubusercontent.com/")) {
            "Catalog source must be an HTTPS raw.githubusercontent.com URL."
        }
        require(connectTimeoutMs > 0) { "connectTimeoutMs must be positive." }
        require(readTimeoutMs > 0) { "readTimeoutMs must be positive." }
    }

    /** Resolve the active game-data version through data/latest.json. */
    @Throws(IOException::class)
    fun getCatalogInfo(): CatalogInfo {
        val latest = getJson("data/latest.json")
        val active = latest.optJSONObject("active_catalog")
            ?: throw IOException("data/latest.json has no active_catalog object.")
        val version = active.optString("game_data_version")
        requireVersion(version)
        return CatalogInfo(
            gameDataVersion = version,
            sourceApkBuildVersion = active.optString("source_apk_build_version", "unknown"),
            sourceApkSha256 = active.optString("source_apk_sha256", ""),
            coverageStatus = active.optString("coverage_status", "unknown"),
            counts = active.optJSONObject("counts") ?: JSONObject()
        )
    }

    /**
     * Search the APK-derived GlobalID index by ID, name, TID, table or source file.
     * The current catalog has three GlobalID chunks; they are cached after first use.
     */
    @Throws(IOException::class)
    fun searchGlobalIds(
        query: String,
        limit: Int = 30,
        version: String? = null
    ): JSONArray {
        val term = query.trim().lowercase(Locale.ROOT)
        require(term.isNotEmpty()) { "Search query must not be empty." }
        require(limit in 1..100) { "limit must be between 1 and 100." }

        val catalog = catalogFor(version)
        val records = loadGlobalIdRecords(catalog.gameDataVersion)
        val matches = ArrayList<Pair<Boolean, JSONObject>>()

        for (record in records) {
            val refs = record.optJSONArray("references") ?: JSONArray()
            val matchedRefs = JSONArray()
            for (index in 0 until refs.length()) {
                val ref = refs.optJSONObject(index) ?: continue
                val candidates = listOf(
                    record.optString("global_id"),
                    ref.optString("name"),
                    ref.optString("text_id"),
                    ref.optString("info_text_id"),
                    ref.optString("table"),
                    ref.optString("source_file"),
                    ref.optString("source_type")
                )
                if (candidates.any { it.lowercase(Locale.ROOT).contains(term) }) {
                    matchedRefs.put(ref)
                }
            }
            if (matchedRefs.length() > 0) {
                val exact = record.optString("global_id") == query.trim()
                val result = JSONObject()
                    .put("global_id", record.optString("global_id"))
                    .put("exact_global_id", exact)
                    .put("source_reference_count", refs.length())
                    .put("matches", matchedRefs)
                matches.add(exact to result)
            }
        }

        matches.sortByDescending { it.first }
        val output = JSONArray()
        matches.take(limit).forEach { output.put(it.second) }
        return output
    }

    /** One-call exact GlobalID lookup, including exact asset metadata and unresolved refs. */
    @Throws(IOException::class)
    fun lookupGlobalId(globalIdValue: String, version: String? = null): GlobalIdLookup {
        val globalId = globalIdValue.trim()
        require(globalId.matches(Regex("^[0-9]+$"))) {
            "GlobalID must contain decimal digits only."
        }
        val catalog = catalogFor(version)
        val globalRecord = loadGlobalIdRecords(catalog.gameDataVersion)
            .firstOrNull { it.optString("global_id") == globalId }

        if (globalRecord == null) {
            return GlobalIdLookup(
                catalog, globalId, false, null, null,
                JSONArray(), JSONArray(), JSONArray()
            )
        }

        val versionRoot = "data/generated/${catalog.gameDataVersion}/"
        val mapManifest = getJson(versionRoot + "asset-map/manifest.json")
        val byGlobalIdChunks = mapManifest
            .optJSONObject("chunks")
            ?.optJSONArray("by_global_id") ?: JSONArray()

        var assetMapEntry: JSONObject? = null
        for (index in 0 until byGlobalIdChunks.length()) {
            val chunk = byGlobalIdChunks.optJSONObject(index) ?: continue
            val path = safePath(chunk.optString("path"))
            val payload = getJson(versionRoot + "asset-map/" + path)
            val items = payload.optJSONArray("items") ?: JSONArray()
            for (itemIndex in 0 until items.length()) {
                val item = items.optJSONObject(itemIndex) ?: continue
                if (item.optString("global_id") == globalId) {
                    assetMapEntry = item
                    break
                }
            }
            if (assetMapEntry != null) break
        }

        val references = JSONArray()
        val unresolved = JSONArray()
        val assetKeys = LinkedHashSet<String>()
        val entities = assetMapEntry?.optJSONArray("entities") ?: JSONArray()
        for (entityIndex in 0 until entities.length()) {
            val entity = entities.optJSONObject(entityIndex) ?: continue
            val entityRefs = entity.optJSONArray("asset_references") ?: JSONArray()
            for (refIndex in 0 until entityRefs.length()) {
                val ref = entityRefs.optJSONObject(refIndex) ?: continue
                val enriched = JSONObject(ref.toString())
                    .put("entity_table", entity.optString("table"))
                    .put("entity_name", entity.optString("name"))
                    .put("source_row_index", entity.optInt("source_row_index", -1))
                references.put(enriched)
                if (ref.optString("status") == "matched") {
                    val keys = ref.optJSONArray("asset_keys") ?: JSONArray()
                    for (keyIndex in 0 until keys.length()) {
                        keys.optString(keyIndex).takeIf { it.isNotBlank() }?.let(assetKeys::add)
                    }
                } else {
                    unresolved.put(enriched)
                }
            }
        }

        val assets = resolveAssetRecords(
            versionRoot = versionRoot,
            mapManifest = mapManifest,
            assetKeys = assetKeys
        )
        return GlobalIdLookup(
            catalog = catalog,
            globalId = globalId,
            found = true,
            globalIdRecord = globalRecord,
            assetMapEntry = assetMapEntry,
            references = references,
            unresolvedReferences = unresolved,
            assets = assets
        )
    }

    /**
     * Exact reverse lookup for the separate ShortID, UUID or asset-path namespaces.
     * The returned JSON contains every exact index match and its resolved asset records.
     */
    @Throws(IOException::class)
    fun lookupAssetIdentifier(
        namespace: String,
        value: String,
        version: String? = null
    ): JSONObject {
        val config = when (namespace) {
            "short_id" -> "by_short_id" to "short_id"
            "uuid" -> "by_uuid" to "uuid"
            "path" -> "by_path" to "path"
            else -> throw IllegalArgumentException("namespace must be short_id, uuid or path.")
        }
        val rawValue = value.trim()
        require(rawValue.isNotEmpty()) { "Asset identifier must not be empty." }
        val expected = if (namespace == "path") {
            normalizeAssetPath(rawValue)
        } else {
            rawValue.lowercase(Locale.ROOT)
        }

        val catalog = catalogFor(version)
        val root = "data/generated/\${catalog.gameDataVersion}/"
        val mapManifest = getJson(root + "asset-map/manifest.json")
        val chunkList = mapManifest.optJSONObject("chunks")
            ?.optJSONArray(config.first) ?: JSONArray()
        val matches = JSONArray()
        val keys = LinkedHashSet<String>()

        for (chunkIndex in 0 until chunkList.length()) {
            val chunkInfo = chunkList.optJSONObject(chunkIndex) ?: continue
            val payload = getJson(root + "asset-map/" + safePath(chunkInfo.optString("path")))
            val items = payload.optJSONArray("items") ?: JSONArray()
            for (itemIndex in 0 until items.length()) {
                val item = items.optJSONObject(itemIndex) ?: continue
                val actualValue = item.optString(config.second)
                val actual = if (namespace == "path") {
                    normalizeAssetPath(actualValue)
                } else {
                    actualValue.lowercase(Locale.ROOT)
                }
                if (actual == expected) {
                    matches.put(item)
                    val assetKeys = item.optJSONArray("asset_keys") ?: JSONArray()
                    for (keyIndex in 0 until assetKeys.length()) {
                        assetKeys.optString(keyIndex).takeIf { it.isNotBlank() }?.let(keys::add)
                    }
                }
            }
        }

        val assets = resolveAssetRecords(root, mapManifest, keys)
        return JSONObject()
            .put("game_data_version", catalog.gameDataVersion)
            .put("namespace", namespace)
            .put("value", rawValue)
            .put("found", matches.length() > 0)
            .put("matches", matches)
            .put("assets", assets)
    }

    private fun normalizeAssetPath(value: String): String {
        return value.trim()
            .replace(92.toChar(), '/')
            .trimStart('/')
            .replace(Regex("^assets/"), "")
            .replace(Regex("/+"), "/")
            .lowercase(Locale.ROOT)
    }

    /**
     * Resolve one exact TID from the APK's selected localization table.
     * English uses localization/texts.csv; other supported language codes use
     * their same-named localization tables. No fallback or machine translation.
     */
    @Throws(IOException::class)
    fun lookupLocalization(
        tidValue: String,
        language: String = "vi",
        version: String? = null
    ): JSONObject {
        val tid = tidValue.trim()
        val lang = language.trim().lowercase(Locale.ROOT)
        require(tid.matches(Regex("^TID_[A-Z0-9_]+$"))) {
            "TID must be an exact TID_* identifier."
        }
        require(lang.matches(Regex("^[a-z]{2,3}$"))) {
            "Language must be a two- or three-letter catalog language code."
        }

        val catalog = catalogFor(version)
        val table = if (lang == "en") "texts" else lang
        val source = getJson(
            "data/generated/\${catalog.gameDataVersion}/tables/localization/$table.json"
        )
        val headers = source.optJSONArray("headers") ?: JSONArray()
        var textField: String? = null
        for (index in 0 until headers.length()) {
            val field = headers.optString(index)
            if (!field.equals("TID", ignoreCase = true)) {
                textField = field
                break
            }
        }

        val rows = source.optJSONArray("rows") ?: JSONArray()
        val translations = JSONArray()
        for (index in 0 until rows.length()) {
            val row = rows.optJSONObject(index) ?: continue
            if (row.optString("TID") != tid) continue
            translations.put(
                JSONObject()
                    .put("tid", tid)
                    .put("language", lang)
                    .put("table", source.optString("table", "localization/$table"))
                    .put("source_file", source.optString("source_file", "localization/$table.csv"))
                    .put("source_row_index", row.opt("_row_index") ?: JSONObject.NULL)
                    .put("text_field", textField ?: JSONObject.NULL)
                    .put(
                        "text",
                        if (textField == null || row.isNull(textField)) JSONObject.NULL
                        else row.opt(textField)
                    )
            )
        }

        return JSONObject()
            .put("game_data_version", catalog.gameDataVersion)
            .put("source_apk_build_version", catalog.sourceApkBuildVersion)
            .put("query", JSONObject().put("tid", tid).put("language", lang))
            .put("found", translations.length() > 0)
            .put("matched_records", translations.length())
            .put("translations", translations)
    }

    /**
     * Return only exact direct GlobalID rows from the APK-derived 3D crosswalk.
     * Context-only and candidate references are deliberately excluded.
     */
    @Throws(IOException::class)
    fun lookup3dAssets(
        globalIdValue: String,
        version: String? = null
    ): JSONObject {
        val globalId = globalIdValue.trim()
        require(globalId.matches(Regex("^[0-9]+$"))) {
            "GlobalID must contain decimal digits only."
        }
        val catalog = catalogFor(version)
        val report = getJson(
            "data/generated/\${catalog.gameDataVersion}/3d-assets/logic-3d-asset-links.json"
        )
        val sourceReferences = report.optJSONArray("references") ?: JSONArray()
        val references = JSONArray()
        var storedCount = 0

        for (index in 0 until sourceReferences.length()) {
            val reference = sourceReferences.optJSONObject(index) ?: continue
            if (reference.optString("globalId") != globalId ||
                reference.optString("identityStatus") != "DIRECT_GLOBAL_ID") continue
            val binaryStored =
                reference.optString("binaryStatus") == "STORED_SIZE_SHA256_VERIFIED" &&
                reference.optString("storagePath").isNotBlank() &&
                reference.optString("manifestSha256").matches(Regex("^[a-fA-F0-9]{64}$"))
            if (binaryStored) storedCount++
            references.put(JSONObject(reference.toString()).put("downloadable", binaryStored))
        }

        return JSONObject()
            .put("game_data_version", catalog.gameDataVersion)
            .put("catalog", report.optJSONObject("catalog") ?: JSONObject())
            .put("global_id", globalId)
            .put("total_references", references.length())
            .put("stored_reference_count", storedCount)
            .put("metadata_only_count", references.length() - storedCount)
            .put("references", references)
    }

    /**
     * Download an exact 3D crosswalk row only when the catalog marks the binary
     * as stored and its manifest SHA-256 has been verified.
     */
    @Throws(IOException::class)
    fun download3dReferenceToFile(
        reference: JSONObject,
        gameDataVersion: String,
        destination: File
    ): File {
        if (reference.optString("identityStatus") != "DIRECT_GLOBAL_ID" ||
            reference.optString("binaryStatus") != "STORED_SIZE_SHA256_VERIFIED") {
            throw IOException("3D reference is not a verified, direct-GlobalID stored binary.")
        }
        val path = reference.optString("storagePath", "")
        val sha = reference.optString("manifestSha256", "")
        if (path.isBlank()) throw IOException("3D reference has no storagePath.")
        return downloadAssetToFile(gameDataVersion, path, sha, destination)
    }

    /**
     * Search one APK-derived app-entity category without loading other categories.
     * Category names are read from app-entity-index/manifest.json.
     */
    @Throws(IOException::class)
    fun searchCategory(
        category: String,
        query: String,
        limit: Int = 30,
        version: String? = null
    ): JSONArray {
        val categoryName = category.trim()
        val term = query.trim().lowercase(Locale.ROOT)
        require(categoryName.matches(Regex("^[a-z][a-z0-9_]*$"))) {
            "Invalid app-entity category."
        }
        require(term.isNotEmpty()) { "Search query must not be empty." }
        require(limit in 1..100) { "limit must be between 1 and 100." }

        val catalog = catalogFor(version)
        val root = "data/generated/\${catalog.gameDataVersion}/"
        val manifest = getJson(root + "app-entity-index/manifest.json")
        val categoryInfo = manifest.optJSONObject("categories")
            ?.optJSONObject(categoryName)
            ?: throw IllegalArgumentException("Unknown app-entity category: $categoryName")
        val chunks = categoryInfo.optJSONArray("chunks") ?: JSONArray()
        val matches = JSONArray()

        for (chunkIndex in 0 until chunks.length()) {
            val chunk = chunks.optJSONObject(chunkIndex) ?: continue
            val path = safePath(chunk.optString("path"))
            val payload = getJson(root + path)
            val items = payload.optJSONArray("items") ?: JSONArray()
            for (itemIndex in 0 until items.length()) {
                val item = items.optJSONObject(itemIndex) ?: continue
                val fields = listOf(
                    item.optString("name"),
                    item.optString("global_id"),
                    item.optString("tid"),
                    item.optString("info_tid"),
                    item.optString("source_table"),
                    item.optString("source_file")
                )
                if (fields.any { it.lowercase(Locale.ROOT).contains(term) }) {
                    matches.put(item)
                }
            }
        }

        val limited = JSONArray()
        for (index in 0 until minOf(matches.length(), limit)) {
            limited.put(matches.getJSONObject(index))
        }
        return limited
    }

    /**
     * Exact lookup within one named category. Returns all exact matches so
     * duplicate names/TIDs are not silently collapsed into a guessed entity.
     */
    @Throws(IOException::class)
    fun lookupCategoryEntity(
        category: String,
        value: String,
        version: String? = null
    ): JSONArray {
        val expected = value.trim().lowercase(Locale.ROOT)
        require(expected.isNotEmpty()) { "Entity lookup value must not be empty." }
        val candidates = searchCategory(category, value, limit = 100, version = version)
        val exact = JSONArray()
        for (index in 0 until candidates.length()) {
            val item = candidates.optJSONObject(index) ?: continue
            val fields = listOf(
                item.optString("name"),
                item.optString("global_id"),
                item.optString("tid"),
                item.optString("info_tid")
            )
            if (fields.any { it.lowercase(Locale.ROOT) == expected }) exact.put(item)
        }
        return exact
    }

    /**
     * Download only an asset-map record explicitly marked as stored.
     * This wrapper prevents callers from accidentally requesting metadata-only assets.
     */
    @Throws(IOException::class)
    fun downloadAssetRecordToFile(
        asset: JSONObject,
        gameDataVersion: String,
        destination: File
    ): File {
        if (!asset.optBoolean("stored_in_repository", false)) {
            throw IOException("Asset is not stored in the repository.")
        }
        val storagePath = asset.optString("storage_path", "")
        val expectedSha256 = asset.optString("sha256", "")
        if (storagePath.isBlank()) throw IOException("Stored asset has no storage_path.")
        return downloadAssetToFile(
            gameDataVersion = gameDataVersion,
            storagePath = storagePath,
            expectedSha256 = expectedSha256,
            destination = destination
        )
    }

    /** Read a catalog JSON file beneath the selected version root. */
    @Throws(IOException::class)
    fun readCatalogJson(relativePath: String, version: String? = null): JSONObject {
        val catalog = catalogFor(version)
        return getJson(
            "data/generated/${catalog.gameDataVersion}/" + safePath(relativePath)
        )
    }

    /**
     * Stream a stored binary into the app cache and verify SHA-256 before exposing it.
     * storagePath must come from an APK-derived asset record with stored_in_repository=true.
     */
    @Throws(IOException::class)
    fun downloadAssetToFile(
        gameDataVersion: String,
        storagePath: String,
        expectedSha256: String,
        destination: File
    ): File {
        requireVersion(gameDataVersion)
        val path = safePath(storagePath)
        val expected = expectedSha256.lowercase(Locale.ROOT)
        require(expected.matches(Regex("^[a-f0-9]{64}$"))) {
            "A valid SHA-256 is required before downloading an asset."
        }

        if (destination.isFile && sha256(destination) == expected) return destination
        destination.parentFile?.let { parent ->
            if (!parent.exists() && !parent.mkdirs()) {
                throw IOException("Could not create cache directory: ${parent.absolutePath}")
            }
        }
        val temporary = File(destination.parentFile, destination.name + ".part")
        if (temporary.exists()) temporary.delete()

        val connection = openConnection(
            "data/generated/$gameDataVersion/$path"
        )
        try {
            val digest = MessageDigest.getInstance("SHA-256")
            connection.inputStream.use { input ->
                FileOutputStream(temporary).use { output ->
                    val buffer = ByteArray(DEFAULT_BUFFER_SIZE)
                    while (true) {
                        val count = input.read(buffer)
                        if (count < 0) break
                        digest.update(buffer, 0, count)
                        output.write(buffer, 0, count)
                    }
                    output.fd.sync()
                }
            }
            val actual = digest.digest().joinToString("") { (it.toInt() and 0xff).toString(16).padStart(2, '0') }
            if (actual != expected) {
                temporary.delete()
                throw IOException("SHA-256 mismatch for $path: expected $expected, got $actual")
            }

            if (destination.exists() && !destination.delete()) {
                temporary.delete()
                throw IOException("Could not replace cached file: ${destination.absolutePath}")
            }
            if (!temporary.renameTo(destination)) {
                temporary.delete()
                throw IOException("Could not move verified asset into cache.")
            }
            return destination
        } catch (error: Exception) {
            if (temporary.exists()) temporary.delete()
            if (error is IOException) throw error
            throw IOException("Asset download failed for $path: ${error.message}", error)
        } finally {
            connection.disconnect()
        }
    }

    private fun catalogFor(version: String?): CatalogInfo {
        val active = getCatalogInfo()
        if (version == null || version == active.gameDataVersion) return active
        requireVersion(version)
        return active.copy(gameDataVersion = version)
    }

    private fun loadGlobalIdRecords(version: String): List<JSONObject> {
        val root = "data/generated/$version/"
        val manifest = getJson(root + "global-id-index/manifest.json")
        val chunks = manifest.optJSONArray("chunks") ?: JSONArray()
        val result = ArrayList<JSONObject>()
        for (index in 0 until chunks.length()) {
            val chunkInfo = chunks.optJSONObject(index) ?: continue
            val path = safePath(chunkInfo.optString("path"))
            val payload = getJson(root + path)
            val ids = payload.optJSONArray("ids") ?: JSONArray()
            for (recordIndex in 0 until ids.length()) {
                ids.optJSONObject(recordIndex)?.let(result::add)
            }
        }
        return result
    }

    private fun resolveAssetRecords(
        versionRoot: String,
        mapManifest: JSONObject,
        assetKeys: Set<String>
    ): JSONArray {
        val result = JSONArray()
        if (assetKeys.isEmpty()) return result
        val locatorPath = safePath(mapManifest.optString("asset_key_index_path"))
        val locator = getJson(versionRoot + "asset-map/" + locatorPath)
            .optJSONObject("items") ?: JSONObject()

        val groups = LinkedHashMap<String, MutableList<Pair<String, Int>>>()
        for (key in assetKeys) {
            val location = locator.optJSONObject(key) ?: continue
            val chunkPath = safePath(location.optString("chunk_path"))
            val index = location.optInt("record_index", -1)
            if (index >= 0) groups.getOrPut(chunkPath) { ArrayList() }.add(key to index)
        }

        for ((chunkPath, locations) in groups) {
            val chunk = getJson(versionRoot + "asset-map/" + chunkPath)
            val items = chunk.optJSONArray("assets") ?: chunk.optJSONArray("items") ?: JSONArray()
            for ((key, index) in locations) {
                val record = items.optJSONObject(index) ?: continue
                if (record.optString("asset_key") == key) result.put(record)
            }
        }
        return result
    }

    private fun getJson(relativePath: String): JSONObject {
        val safe = safePath(relativePath)
        synchronized(jsonCache) {
            jsonCache[safe]?.let { return it }
            val connection = openConnection(safe)
            try {
                val body = connection.inputStream.bufferedReader(Charsets.UTF_8).use { it.readText() }
                val json = JSONObject(body)
                jsonCache[safe] = json
                return json
            } finally {
                connection.disconnect()
            }
        }
    }

    private fun openConnection(relativePath: String): HttpURLConnection {
        val path = safePath(relativePath)
        val connection = URL(normalizedBaseUrl + path).openConnection() as HttpURLConnection
        connection.requestMethod = "GET"
        connection.connectTimeout = connectTimeoutMs
        connection.readTimeout = readTimeoutMs
        connection.setRequestProperty("Accept", "application/json, application/octet-stream")
        val status = connection.responseCode
        if (status !in 200..299) {
            connection.disconnect()
            throw IOException("GitHub returned HTTP $status for $path")
        }
        return connection
    }

    private fun sha256(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buffer = ByteArray(DEFAULT_BUFFER_SIZE)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                digest.update(buffer, 0, count)
            }
        }
        return digest.digest().joinToString("") { (it.toInt() and 0xff).toString(16).padStart(2, '0') }
    }

    private fun safePath(value: String): String {
        val path = value.replace(92.toChar(), '/').trimStart('/')
        require(path.isNotBlank()) { "Catalog path is empty." }
        require(path.split('/').none { it.isBlank() || it == "." || it == ".." }) {
            "Unsafe catalog path: $value"
        }
        require(path.matches(Regex("^[A-Za-z0-9._/-]+$"))) {
            "Catalog path contains unsupported characters: $value"
        }
        return path
    }

    private fun requireVersion(value: String) {
        require(value.matches(Regex("^[0-9]+\\.[0-9]+\\.[0-9]+$"))) {
            "Invalid game-data version: $value"
        }
    }
}
