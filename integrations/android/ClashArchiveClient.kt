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

/**
 * Minimal, dependency-free Android client for the public, static COC ID archive.
 *
 * Network methods are blocking. Call them from Dispatchers.IO or another worker thread.
 * Binary downloads are accepted only when the catalog says stored_in_repository=true
 * and the downloaded bytes match the catalog SHA-256.
 */
class ClashArchiveClient(
    private val cacheDirectory: File,
    private val baseUrl: String = "https://raw.githubusercontent.com/HUY-HOA/Clash-of-Clans-ID/main/",
    private val connectTimeoutMs: Int = 15_000,
    private val readTimeoutMs: Int = 45_000
) {
    data class LookupResult(
        val gameDataVersion: String,
        val sourceApkBuildVersion: String,
        val globalIdRecord: JSONObject?,
        val assetMapEntry: JSONObject?,
        val references: JSONArray,
        val unresolvedReferences: JSONArray,
        val assetRecords: List<JSONObject>
    )

    private data class Catalog(
        val version: String,
        val sourceApkBuildVersion: String,
        val versionRoot: String,
        val globalIdManifest: JSONObject,
        val assetMapManifest: JSONObject
    )

    @Volatile
    private var cachedCatalog: Catalog? = null

    private val jsonCache = HashMap<String, JSONObject>()

    /**
     * Looks up an exact GlobalID across the complete 14k-value GlobalID index,
     * then resolves any exact asset-map references that have stored binaries.
     */
    @Throws(IOException::class)
    fun lookupGlobalId(globalId: String): LookupResult {
        val id = globalId.trim()
        require(id.isNotEmpty()) { "GlobalID must not be empty." }
        val catalog = catalog()

        var globalRecord: JSONObject? = null
        val globalChunks = catalog.globalIdManifest.getJSONArray("chunks")
        for (i in 0 until globalChunks.length()) {
            val chunkInfo = globalChunks.getJSONObject(i)
            val payload = json(catalog.versionRoot + safeRelative(chunkInfo.getString("path")))
            val rows = payload.optJSONArray("ids") ?: JSONArray()
            for (rowIndex in 0 until rows.length()) {
                val candidate = rows.optJSONObject(rowIndex) ?: continue
                if (candidate.optString("global_id") == id) {
                    globalRecord = candidate
                    break
                }
            }
            if (globalRecord != null) break
        }

        var assetMapEntry: JSONObject? = null
        val mapChunks = catalog.assetMapManifest
            .getJSONObject("chunks")
            .optJSONArray("by_global_id") ?: JSONArray()
        for (i in 0 until mapChunks.length()) {
            val chunkInfo = mapChunks.getJSONObject(i)
            val payload = json(
                catalog.versionRoot + "asset-map/" + safeRelative(chunkInfo.getString("path"))
            )
            val rows = payload.optJSONArray("items") ?: JSONArray()
            for (rowIndex in 0 until rows.length()) {
                val candidate = rows.optJSONObject(rowIndex) ?: continue
                if (candidate.optString("global_id") == id) {
                    assetMapEntry = candidate
                    break
                }
            }
            if (assetMapEntry != null) break
        }

        val allReferences = JSONArray()
        val unresolved = JSONArray()
        val assetKeys = linkedSetOf<String>()
        val entities = assetMapEntry?.optJSONArray("entities") ?: JSONArray()
        for (entityIndex in 0 until entities.length()) {
            val entity = entities.optJSONObject(entityIndex) ?: continue
            val refs = entity.optJSONArray("asset_references") ?: JSONArray()
            for (refIndex in 0 until refs.length()) {
                val ref = refs.optJSONObject(refIndex) ?: continue
                allReferences.put(ref)
                if (ref.optString("status") == "unresolved") unresolved.put(ref)
                if (ref.optString("status") == "matched") {
                    val keys = ref.optJSONArray("asset_keys") ?: JSONArray()
                    for (keyIndex in 0 until keys.length()) {
                        val key = keys.optString(keyIndex)
                        if (key.isNotBlank()) assetKeys.add(key)
                    }
                }
            }
        }

        val assets = resolveAssetKeys(catalog, assetKeys)
        return LookupResult(
            gameDataVersion = catalog.version,
            sourceApkBuildVersion = catalog.sourceApkBuildVersion,
            globalIdRecord = globalRecord,
            assetMapEntry = assetMapEntry,
            references = allReferences,
            unresolvedReferences = unresolved,
            assetRecords = assets
        )
    }

    /**
     * Downloads one catalog asset into app cache and validates its SHA-256.
     * SC/SCTX/SI/GLB files are returned as raw files; the app still needs the
     * appropriate decoder or renderer for the specific format.
     */
    @Throws(IOException::class)
    fun downloadAsset(asset: JSONObject): File {
        val catalog = catalog()
        if (!asset.optBoolean("stored_in_repository", false)) {
            throw IOException("This asset has metadata only; no binary is stored in the archive.")
        }

        val storagePath = safeRelative(asset.optString("storage_path", ""))
        val expectedSha = asset.optString("sha256", "").lowercase()
        if (!expectedSha.matches(Regex("^[0-9a-f]{64}$"))) {
            throw IOException("Asset does not have a valid SHA-256 checksum.")
        }

        val directory = File(cacheDirectory, "coc-id-archive/${catalog.version}/$expectedSha")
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

        val temporary = File.createTempFile("archive-", ".part", directory)
        val connection = openConnection(catalog.versionRoot + storagePath)
        try {
            val status = connection.responseCode
            if (status !in 200..299) throw IOException("Asset download failed with HTTP $status.")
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
                temporary.delete()
                throw IOException("SHA-256 mismatch; the downloaded file was discarded.")
            }
            if (!temporary.renameTo(destination)) {
                temporary.copyTo(destination, overwrite = true)
                temporary.delete()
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

    private fun resolveAssetKeys(catalog: Catalog, assetKeys: Set<String>): List<JSONObject> {
        if (assetKeys.isEmpty()) return emptyList()

        val locatorPath = catalog.assetMapManifest.optString("asset_key_index_path", "")
        if (locatorPath.isBlank()) throw IOException("Asset map has no asset_key_index_path.")
        val locator = json(catalog.versionRoot + "asset-map/" + safeRelative(locatorPath))
            .optJSONObject("items") ?: JSONObject()

        val byChunk = linkedMapOf<String, MutableList<Pair<String, Int>>>()
        for (key in assetKeys) {
            val location = locator.optJSONObject(key) ?: continue
            val chunkPath = location.optString("chunk_path", "")
            val recordIndex = location.optInt("record_index", -1)
            if (chunkPath.isBlank() || recordIndex < 0) continue
            byChunk.getOrPut(safeRelative(chunkPath)) { mutableListOf() }
                .add(key to recordIndex)
        }

        val result = mutableListOf<JSONObject>()
        for ((chunkPath, locations) in byChunk) {
            val payload = json(catalog.versionRoot + "asset-map/" + chunkPath)
            val rows = payload.optJSONArray("assets") ?: JSONArray()
            for ((key, index) in locations) {
                val asset = rows.optJSONObject(index) ?: continue
                if (asset.optString("asset_key") == key) result.add(asset)
            }
        }
        return result
    }

    private fun catalog(): Catalog {
        cachedCatalog?.let { return it }
        synchronized(this) {
            cachedCatalog?.let { return it }
            val latest = json("data/latest.json")
            val active = latest.optJSONObject("active_catalog")
                ?: throw IOException("data/latest.json has no active_catalog.")
            val version = active.optString("game_data_version", "")
            if (version.isBlank()) throw IOException("Active game-data version is missing.")
            val versionRoot = "data/generated/" + safeRelative(version) + "/"
            val built = active.optString("source_apk_build_version", "unknown")
            val loaded = Catalog(
                version = version,
                sourceApkBuildVersion = built,
                versionRoot = versionRoot,
                globalIdManifest = json(versionRoot + "global-id-index/manifest.json"),
                assetMapManifest = json(versionRoot + "asset-map/manifest.json")
            )
            cachedCatalog = loaded
            return loaded
        }
    }

    private fun json(relativePath: String): JSONObject {
        val path = safeRelative(relativePath)
        synchronized(jsonCache) { jsonCache[path]?.let { return it } }
        val parsed = JSONObject(readText(path))
        synchronized(jsonCache) { jsonCache[path] = parsed }
        return parsed
    }

    private fun readText(relativePath: String): String {
        val connection = openConnection(relativePath)
        try {
            val status = connection.responseCode
            if (status !in 200..299) throw IOException("Catalog request failed with HTTP $status: $relativePath")
            return connection.inputStream.bufferedReader(Charsets.UTF_8).use { it.readText() }
        } finally {
            connection.disconnect()
        }
    }

    private fun openConnection(relativePath: String): HttpURLConnection {
        val path = safeRelative(relativePath)
        val encodedPath = path.split("/")
            .joinToString("/") { Uri.encode(it) }
        val connection = URL(baseUrl.trimEnd('/') + "/" + encodedPath).openConnection() as HttpURLConnection
        connection.requestMethod = "GET"
        connection.connectTimeout = connectTimeoutMs
        connection.readTimeout = readTimeoutMs
        connection.setRequestProperty("Accept", "*/*")
        connection.setRequestProperty("User-Agent", "COC-ID-Archive-Android/1.0")
        return connection
    }

    private fun safeRelative(path: String): String {
        val value = path.replace('\\', '/').trimStart('/')
        if (value.isBlank() || value.split("/").any { it.isBlank() || it == "." || it == ".." }) {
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
