const DEFAULT_OWNER = "HUY-HOA";
const DEFAULT_REPOSITORY = "KHO-ID-COC";
const DEFAULT_REF = "main";
const VERSION_PATTERN = /^[0-9]+\.[0-9]+\.[0-9]+$/;
const SHA256_PATTERN = /^[a-f0-9]{64}$/i;
const RETRYABLE_HTTP_STATUSES = new Set([408, 425, 429, 500, 502, 503, 504]);

function safeRelativePath(value) {
  if (typeof value !== "string" || value.length === 0) {
    throw new TypeError("Catalog path must be a non-empty string.");
  }
  const normalized = value.replace(/\\/g, "/").replace(/^\/+/, "");
  const segments = normalized.split("/");
  if (
    segments.some((segment) => !segment || segment === "." || segment === "..") ||
    normalized.includes("?") ||
    normalized.includes("#")
  ) {
    throw new TypeError("Unsafe relative catalog path: " + value);
  }
  return normalized;
}

function normalizeText(value) {
  return String(value ?? "").trim().toLocaleLowerCase("en-US");
}

function normalizeAssetPath(value) {
  return String(value ?? "")
    .trim()
    .replace(/\\/g, "/")
    .replace(/^\/+/, "")
    .replace(/^assets\//i, "")
    .replace(/\/+/g, "/")
    .toLocaleLowerCase("en-US");
}

function unique(values) {
  return [...new Set(values.filter(Boolean))];
}

/**
 * Read-only consumer for the public, versioned GitHub catalog.
 *
 * It uses raw.githubusercontent.com directly: no Worker, Cloudflare storage,
 * GitHub token, or server-side proxy is required while the repository is public.
 * JSON is cached in this client instance; a lookup pins itself to one catalog version.
 */
export class GitHubStaticArchiveClient {
  constructor({
    owner = DEFAULT_OWNER,
    repository = DEFAULT_REPOSITORY,
    ref = DEFAULT_REF,
    version = null,
    fetchImpl = globalThis.fetch,
    maxRetries = 2,
    retryBaseDelayMs = 250,
  } = {}) {
    if (typeof fetchImpl !== "function") {
      throw new TypeError("A Fetch-compatible fetch implementation is required.");
    }
    if (!/^[A-Za-z0-9_.-]+$/.test(owner) || !/^[A-Za-z0-9_.-]+$/.test(repository)) {
      throw new TypeError("Invalid GitHub owner or repository name.");
    }
    if (!/^[A-Za-z0-9._/-]+$/.test(ref) || ref.includes("..")) {
      throw new TypeError("Invalid Git reference.");
    }
    if (!Number.isInteger(maxRetries) || maxRetries < 0 || maxRetries > 5) {
      throw new RangeError("maxRetries must be an integer from 0 to 5.");
    }
    if (!Number.isFinite(retryBaseDelayMs) || retryBaseDelayMs < 0 || retryBaseDelayMs > 5000) {
      throw new RangeError("retryBaseDelayMs must be between 0 and 5000 milliseconds.");
    }
    if (version !== null && !VERSION_PATTERN.test(String(version))) {
      throw new TypeError("Catalog version must use X.Y.Z format.");
    }

    this.owner = owner;
    this.repository = repository;
    this.ref = ref;
    this.version = version === null ? null : String(version);
    this.fetchImpl = fetchImpl;
    this.maxRetries = maxRetries;
    this.retryBaseDelayMs = retryBaseDelayMs;
    this.jsonCache = new Map();
    this.catalogPromise = null;
    this.globalIndexPromises = new Map();
  }

  _rawUrl(path) {
    const safePath = safeRelativePath(path);
    const encoded = safePath.split("/").map(encodeURIComponent).join("/");
    return `https://raw.githubusercontent.com/${this.owner}/${this.repository}/${this.ref}/${encoded}`;
  }

  async _fetchWithRetry(url, options = {}) {
    for (let attempt = 0; attempt <= this.maxRetries; attempt += 1) {
      let response;
      try {
        response = await this.fetchImpl(url, options);
      } catch (error) {
        if (attempt >= this.maxRetries) throw error;
        await new Promise((resolve) =>
          setTimeout(resolve, Math.min(this.retryBaseDelayMs * (2 ** attempt), 5000))
        );
        continue;
      }

      if (response?.ok) return response;
      if (!RETRYABLE_HTTP_STATUSES.has(response?.status) || attempt >= this.maxRetries) {
        return response;
      }
      await new Promise((resolve) =>
        setTimeout(resolve, Math.min(this.retryBaseDelayMs * (2 ** attempt), 5000))
      );
    }
    return null;
  }

  async _json(path) {
    const safePath = safeRelativePath(path);
    if (this.jsonCache.has(safePath)) return this.jsonCache.get(safePath);

    const request = (async () => {
      const response = await this._fetchWithRetry(this._rawUrl(safePath), {
        method: "GET",
        headers: { Accept: "application/json" },
      });
      if (!response || !response.ok) {
        const status = response?.status ?? "network-error";
        throw new Error(`GitHub catalog request failed (${status}): ${safePath}`);
      }
      try {
        return await response.json();
      } catch (error) {
        throw new Error(`Invalid JSON from GitHub catalog path ${safePath}: ${error.message}`);
      }
    })();

    this.jsonCache.set(safePath, request);
    try {
      return await request;
    } catch (error) {
      this.jsonCache.delete(safePath);
      throw error;
    }
  }

  async _catalog(requestedVersion = this.version) {
    if (requestedVersion !== null) {
      if (!VERSION_PATTERN.test(String(requestedVersion))) {
        throw new TypeError("Catalog version must use X.Y.Z format.");
      }
      const latest = await this._getLatest();
      return {
        version: String(requestedVersion),
        latest,
        active: latest.active_catalog ?? {},
        versionRoot: `data/generated/${requestedVersion}/`,
      };
    }

    if (!this.catalogPromise) {
      this.catalogPromise = (async () => {
        const latest = await this._getLatest();
        const active = latest.active_catalog ?? {};
        const version = String(active.game_data_version ?? "");
        if (!VERSION_PATTERN.test(version)) {
          throw new Error("data/latest.json has no valid active_catalog.game_data_version.");
        }
        return { version, latest, active, versionRoot: `data/generated/${version}/` };
      })();
      this.catalogPromise.catch(() => { this.catalogPromise = null; });
    }
    return this.catalogPromise;
  }

  _getLatest() {
    return this._json("data/latest.json");
  }

  async getCatalogInfo() {
    const catalog = await this._catalog();
    return {
      gameDataVersion: catalog.version,
      sourceApkBuildVersion: catalog.active.source_apk_build_version ?? null,
      sourceApkSha256: catalog.active.source_apk_sha256 ?? null,
      coverageStatus: catalog.active.coverage_status ?? "unknown",
      counts: catalog.active.counts ?? {},
      latestUpdatedAtUtc: catalog.latest.updated_at_utc ?? null,
    };
  }

  /** Fetch a known catalog JSON file while keeping the version root explicit. */
  async readCatalogJson(relativePath, { version = this.version } = {}) {
    const catalog = await this._catalog(version);
    return this._json(catalog.versionRoot + safeRelativePath(relativePath));
  }

  async _globalIdIndex(catalog) {
    const cacheKey = catalog.version;
    if (this.globalIndexPromises.has(cacheKey)) {
      return this.globalIndexPromises.get(cacheKey);
    }

    const request = (async () => {
      const manifest = await this._json(catalog.versionRoot + "global-id-index/manifest.json");
      const chunks = manifest.chunks ?? [];
      const payloads = await Promise.all(
        chunks.map((chunk) => this._json(catalog.versionRoot + safeRelativePath(chunk.path)))
      );
      return {
        manifest,
        records: payloads.flatMap((payload) => payload.ids ?? []),
      };
    })();

    this.globalIndexPromises.set(cacheKey, request);
    try {
      return await request;
    } catch (error) {
      this.globalIndexPromises.delete(cacheKey);
      throw error;
    }
  }

  /**
   * Search all GlobalID source records by exact ID, name, TID, source table or file.
   * The active catalog currently uses three GlobalID chunks (14,014 unique values).
   * They are downloaded once per client instance and then searched locally.
   */
  async searchGlobalIds(query, { limit = 30, version = this.version } = {}) {
    const term = normalizeText(query);
    if (!term) throw new TypeError("Search query must not be empty.");
    if (!Number.isInteger(limit) || limit < 1 || limit > 100) {
      throw new RangeError("limit must be an integer from 1 to 100.");
    }

    const catalog = await this._catalog(version);
    const index = await this._globalIdIndex(catalog);
    const matches = [];

    for (const record of index.records) {
      const references = record.references ?? [];
      const matchedReferences = references.filter((reference) => {
        const fields = [
          record.global_id,
          reference.name,
          reference.text_id,
          reference.info_text_id,
          reference.table,
          reference.source_file,
          reference.source_type,
        ];
        return fields.some((field) => normalizeText(field).includes(term));
      });
      if (matchedReferences.length) {
        matches.push({
          globalId: String(record.global_id),
          exactGlobalId: normalizeText(record.global_id) === term,
          references: matchedReferences,
          sourceReferenceCount: references.length,
        });
      }
    }

    matches.sort((a, b) => Number(b.exactGlobalId) - Number(a.exactGlobalId));
    return {
      gameDataVersion: catalog.version,
      sourceApkBuildVersion: catalog.active.source_apk_build_version ?? null,
      coverageStatus: catalog.active.coverage_status ?? "unknown",
      query: String(query),
      totalMatches: matches.length,
      results: matches.slice(0, limit),
    };
  }

  async _resolveAssetsByKeys(versionRoot, assetMapManifest, assetKeys) {
    const keyIndexPath = assetMapManifest.asset_key_index_path;
    if (!keyIndexPath || assetKeys.length === 0) return [];
    const keyIndex = await this._json(
      versionRoot + "asset-map/" + safeRelativePath(keyIndexPath)
    );
    const groups = new Map();

    for (const key of assetKeys) {
      const location = keyIndex.items?.[key];
      if (!location) continue;
      const chunkPath = safeRelativePath(location.chunk_path);
      if (!groups.has(chunkPath)) groups.set(chunkPath, []);
      groups.get(chunkPath).push({ key, index: Number(location.record_index) });
    }

    const assets = [];
    for (const [chunkPath, locations] of groups) {
      const payload = await this._json(versionRoot + "asset-map/" + chunkPath);
      const records = payload.assets ?? payload.items ?? [];
      for (const location of locations) {
        const record = records[location.index];
        if (record && record.asset_key === location.key) assets.push(record);
      }
    }
    return assets;
  }

  /**
   * Resolve one GlobalID and its exact asset references.
   * GlobalID source refs and asset-map entities are returned separately; an ID
   * can exist in the APK index without having an artwork/entity mapping.
   */
  async lookupGlobalId(value, { version = this.version } = {}) {
    const globalId = String(value ?? "").trim();
    if (!/^\d+$/.test(globalId)) throw new TypeError("GlobalID must contain decimal digits only.");

    const catalog = await this._catalog(version);
    const index = await this._globalIdIndex(catalog);
    const record = index.records.find((item) => String(item.global_id) === globalId) ?? null;
    if (!record) {
      return {
        gameDataVersion: catalog.version,
        found: false,
        globalId,
        globalIdRecord: null,
        assetMapEntry: null,
        references: [],
        unresolvedReferences: [],
        assets: [],
      };
    }

    const versionRoot = catalog.versionRoot;
    const mapManifest = await this._json(versionRoot + "asset-map/manifest.json");
    const mapChunks = mapManifest.chunks?.by_global_id ?? [];
    const mapPayloads = await Promise.all(
      mapChunks.map((chunk) => this._json(
        versionRoot + "asset-map/" + safeRelativePath(chunk.path)
      ))
    );
    const assetMapEntry = mapPayloads
      .flatMap((payload) => payload.items ?? [])
      .find((item) => String(item.global_id) === globalId) ?? null;

    const references = [];
    const assetKeys = new Set();
    if (assetMapEntry) {
      for (const entity of assetMapEntry.entities ?? []) {
        for (const reference of entity.asset_references ?? []) {
          references.push({
            ...reference,
            entity_table: entity.table ?? null,
            entity_name: entity.name ?? null,
            source_row_index: entity.source_row_index ?? null,
          });
          if (reference.status === "matched") {
            for (const key of reference.asset_keys ?? []) assetKeys.add(String(key));
          }
        }
      }
    }

    const assets = await this._resolveAssetsByKeys(
      versionRoot,
      mapManifest,
      [...assetKeys]
    );

    return {
      gameDataVersion: catalog.version,
      sourceApkBuildVersion: catalog.active.source_apk_build_version ?? null,
      coverageStatus: catalog.active.coverage_status ?? "unknown",
      found: true,
      globalId,
      globalIdRecord: record,
      assetMapEntry,
      references,
      unresolvedReferences: references.filter((reference) => reference.status !== "matched"),
      assets,
    };
  }

  /**
   * Resolve a ShortID, UUID or asset path using the matching reverse-index namespace.
   * No namespace is converted into another identifier type.
   */
  async lookupAssetIdentifier(namespace, value, { version = this.version } = {}) {
    const sections = {
      short_id: { chunkName: "by_short_id", field: "short_id" },
      uuid: { chunkName: "by_uuid", field: "uuid" },
      path: { chunkName: "by_path", field: "path" },
    };
    const selected = sections[namespace];
    if (!selected) throw new TypeError("namespace must be short_id, uuid or path.");
    const rawValue = String(value ?? "").trim();
    if (!rawValue) throw new TypeError("Asset identifier must not be empty.");

    const expected = namespace === "path" ? normalizeAssetPath(rawValue) : normalizeText(rawValue);
    const catalog = await this._catalog(version);
    const versionRoot = catalog.versionRoot;
    const mapManifest = await this._json(versionRoot + "asset-map/manifest.json");
    const chunks = mapManifest.chunks?.[selected.chunkName] ?? [];
    const payloads = await Promise.all(chunks.map((chunk) => this._json(
      versionRoot + "asset-map/" + safeRelativePath(chunk.path)
    )));
    const matches = payloads.flatMap((payload) => payload.items ?? []).filter((item) => {
      const actual = namespace === "path" ? normalizeAssetPath(item[selected.field]) : normalizeText(item[selected.field]);
      return actual === expected;
    });
    const keys = unique(matches.flatMap((item) => item.asset_keys ?? (item.asset_key ? [item.asset_key] : [])));
    const assets = await this._resolveAssetsByKeys(versionRoot, mapManifest, keys);

    return {
      gameDataVersion: catalog.version,
      namespace,
      value: rawValue,
      found: matches.length > 0,
      matches,
      assets,
    };
  }

  /** Search one app-facing category without downloading every category. */
  async searchCategory(category, query, { limit = 30, version = this.version } = {}) {
    const categoryName = String(category ?? "").trim();
    const term = normalizeText(query);
    if (!categoryName || !term) throw new TypeError("category and query are required.");
    if (!Number.isInteger(limit) || limit < 1 || limit > 100) {
      throw new RangeError("limit must be an integer from 1 to 100.");
    }

    const catalog = await this._catalog(version);
    const manifest = await this._json(catalog.versionRoot + "app-entity-index/manifest.json");
    const categoryInfo = manifest.categories?.[categoryName];
    if (!categoryInfo) throw new RangeError("Unknown app entity category: " + categoryName);
    const payloads = await Promise.all((categoryInfo.chunks ?? []).map((chunk) =>
      this._json(catalog.versionRoot + safeRelativePath(chunk.path))
    ));
    const results = payloads.flatMap((payload) => payload.items ?? []).filter((item) => {
      const values = [item.name, item.global_id, item.tid, item.info_tid, item.source_table, item.source_file];
      return values.some((value) => normalizeText(value).includes(term));
    });

    return {
      gameDataVersion: catalog.version,
      category: categoryName,
      query: String(query),
      totalMatches: results.length,
      results: results.slice(0, limit),
    };
  }

  /**
   * Resolve exact APK localization text for one TID and one language.
   * English maps to localization/texts.csv; other language codes map to their
   * same-named localization table. No machine translation or fallback occurs.
   */
  async lookupLocalization(tidValue, language = "vi", { version = this.version } = {}) {
    const tid = String(tidValue ?? "").trim();
    const lang = String(language ?? "vi").trim().toLowerCase();
    if (!/^TID_[A-Z0-9_]+$/.test(tid)) {
      throw new TypeError("TID must be an exact TID_* identifier.");
    }
    if (!/^[a-z]{2,3}$/.test(lang)) {
      throw new TypeError("Language must be a two- or three-letter catalog language code.");
    }

    const catalog = await this._catalog(version);
    const table = lang === "en" ? "texts" : lang;
    const source = await this._json(
      catalog.versionRoot + "tables/localization/" + table + ".json"
    );
    const textField = (source.headers ?? []).find((header) =>
      normalizeText(header) !== "tid"
    ) ?? null;
    const rows = (source.rows ?? []).filter((row) => String(row.TID ?? "") === tid);
    const translations = rows.map((row) => ({
      tid,
      language: lang,
      table: source.table ?? ("localization/" + table),
      source_file: source.source_file ?? ("localization/" + table + ".csv"),
      source_row_index: row._row_index ?? null,
      text_field: textField,
      text: textField ? (row[textField] ?? null) : null,
    }));

    return {
      gameDataVersion: catalog.version,
      sourceApkBuildVersion: catalog.active.source_apk_build_version ?? null,
      query: { tid, language: lang },
      found: translations.length > 0,
      matchedRecords: translations.length,
      translations,
    };
  }

  /**
   * Read the APK-derived 3D dependency crosswalk and return only direct exact
   * GlobalID rows. Candidate/context-only references are not promoted here.
   */
  async lookup3dAssets(globalIdValue, { version = this.version } = {}) {
    const globalId = String(globalIdValue ?? "").trim();
    if (!/^\d+$/.test(globalId)) {
      throw new TypeError("GlobalID must contain decimal digits only.");
    }
    const catalog = await this._catalog(version);
    const report = await this._json(
      catalog.versionRoot + "3d-assets/logic-3d-asset-links.json"
    );
    const sourceReferences = (report.references ?? []).filter((item) =>
      String(item.globalId ?? "") === globalId &&
      item.identityStatus === "DIRECT_GLOBAL_ID"
    );
    const references = sourceReferences.map((item) => {
      const downloadable =
        item.binaryStatus === "STORED_SIZE_SHA256_VERIFIED" &&
        typeof item.storagePath === "string" &&
        SHA256_PATTERN.test(String(item.manifestSha256 ?? ""));
      return {
        global_id: String(item.globalId),
        entity_name: item.entityName ?? null,
        tid: item.tid ?? null,
        source_table: item.sourceTable ?? null,
        source_file: item.sourceFile ?? null,
        source_row_index: item.sourceRowIndex ?? null,
        source_field: item.sourceField ?? null,
        source_value: item.sourceValue ?? null,
        asset_uuid: item.assetUuid ?? null,
        asset_type: item.assetType ?? null,
        asset_filename: item.assetFilename ?? null,
        storage_path: item.storagePath ?? null,
        sha256: item.manifestSha256 ?? null,
        size_bytes: item.manifestSizeBytes ?? null,
        binary_status: item.binaryStatus ?? "UNKNOWN",
        link_status: item.linkStatus ?? "UNKNOWN",
        downloadable,
        download_url: downloadable
          ? this.assetUrl(item.storagePath, catalog.version)
          : null,
      };
    });
    const stored = references.filter((item) => item.downloadable).length;
    return {
      gameDataVersion: catalog.version,
      catalog: {
        game_data_version: catalog.version,
        source_apk_build_version: catalog.active.source_apk_build_version ?? null,
      },
      globalId,
      total_references: references.length,
      stored_reference_count: stored,
      metadata_only_count: references.length - stored,
      references,
    };
  }

  /** Download one catalog binary and verify its SHA-256 before returning bytes. */
  async downloadAsset(asset, { version } = {}) {
    if (!asset || asset.stored_in_repository !== true) {
      throw new Error("Asset is not stored in the repository.");
    }
    const sha256 = String(asset.sha256 ?? "").toLowerCase();
    if (!SHA256_PATTERN.test(sha256)) throw new Error("Asset has no valid SHA-256.");
    const catalog = await this._catalog(version ?? this.version);
    const storagePath = safeRelativePath(asset.storage_path);
    const response = await this._fetchWithRetry(
      this._rawUrl(catalog.versionRoot + storagePath),
      { method: "GET" }
    );
    if (!response?.ok) {
      throw new Error(`GitHub asset download failed (${response?.status ?? "network-error"}): ${storagePath}`);
    }
    const bytes = new Uint8Array(await response.arrayBuffer());
    if (!globalThis.crypto?.subtle) {
      throw new Error("WebCrypto SHA-256 is unavailable in this runtime.");
    }
    const digest = await globalThis.crypto.subtle.digest("SHA-256", bytes);
    const actual = [...new Uint8Array(digest)]
      .map((byte) => byte.toString(16).padStart(2, "0"))
      .join("");
    if (actual !== sha256) {
      throw new Error(`SHA-256 mismatch for ${storagePath}: expected ${sha256}, got ${actual}`);
    }
    return bytes;
  }

  /** Build a public raw URL for a stored file after path validation. */
  assetUrl(storagePath, version) {
    if (!VERSION_PATTERN.test(String(version))) throw new TypeError("A valid catalog version is required.");
    return this._rawUrl(`data/generated/${version}/` + safeRelativePath(storagePath));
  }
}
