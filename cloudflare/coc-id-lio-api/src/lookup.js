const GITHUB_ARCHIVE_BASE = "https://raw.githubusercontent.com/HUY-HOA/Clash-of-Clans-ID/main";
const MAX_INDEX_CHUNKS = 20;
const MAX_ASSET_KEYS = 100;
const MAX_ASSET_CHUNKS = 20;
const JSON_CACHE_TTL_SECONDS = 600;
const JSON_CACHE_MAX_BYTES = 8 * 1024 * 1024;

const CORS_HEADERS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
  "X-Content-Type-Options": "nosniff",
};

function jsonResponse(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      ...CORS_HEADERS,
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
    },
  });
}

async function fetchArchiveJson(path, env, executionContext) {
  const cacheKey = "gh:" + path;
  try {
    const cachedBody = await env.COC_ID_CACHE.get(cacheKey);
    if (cachedBody !== null) {
      try {
        return JSON.parse(cachedBody);
      } catch {
        // Ignore malformed cache entries and reload the canonical source.
      }
    }
  } catch {
    // Continue to GitHub when KV is unavailable.
  }

  const upstream = await fetch(GITHUB_ARCHIVE_BASE + path);
  if (!upstream.ok) {
    const error = new Error("Archive source returned HTTP " + upstream.status);
    error.status = upstream.status;
    throw error;
  }

  const body = await upstream.text();
  if (new TextEncoder().encode(body).byteLength > JSON_CACHE_MAX_BYTES) {
    const error = new Error("Archive JSON exceeds the lookup size limit");
    error.status = 413;
    throw error;
  }

  let parsed;
  try {
    parsed = JSON.parse(body);
  } catch {
    const error = new Error("Archive returned invalid JSON");
    error.status = 502;
    throw error;
  }

  if (env.COC_ID_CACHE?.put && executionContext?.waitUntil) {
    executionContext.waitUntil(
      env.COC_ID_CACHE.put(cacheKey, body, { expirationTtl: JSON_CACHE_TTL_SECONDS }).catch(() => {}),
    );
  }
  return parsed;
}

function normalizePath(value) {
  let normalized = String(value || "").trim().replace(/\\/g, "/").replace(/^\/+/, "");
  if (normalized.startsWith("assets/")) normalized = normalized.slice(7);
  while (normalized.includes("//")) normalized = normalized.replaceAll("//", "/");
  return normalized.toLowerCase();
}

function normalizeLookupValue(type, value) {
  if (type === "path") return normalizePath(value);
  if (type === "uuid" || type === "short_id") return value.toLowerCase();
  return value;
}

function validLookup(type, value) {
  if (value.length === 0 || value.length > 512 || /[\u0000-\u001f\u007f]/.test(value)) return false;
  if (type === "global_id" || type === "short_id") return /^\d+$/.test(value);
  if (type === "uuid") return /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(value);
  if (type === "path") {
    const normalized = normalizePath(value);
    return normalized.length > 0 && !normalized.split("/").some((part) => part === "." || part === "..");
  }
  return false;
}

function getMatchedIndexItems(type, chunks, expected) {
  const fieldByType = {
    global_id: "global_id",
    short_id: "short_id",
    uuid: "uuid",
    path: "path",
  };
  const field = fieldByType[type];
  const result = [];
  for (const chunk of chunks) {
    const items = Array.isArray(chunk?.items) ? chunk.items : [];
    for (const item of items) {
      const actual = item?.[field];
      if (actual === undefined || actual === null) continue;
      if (normalizeLookupValue(type, String(actual)) === expected) result.push(item);
    }
  }
  return result;
}

function collectAssetKeys(type, matchedItems) {
  const keys = new Set();
  const references = [];

  if (type === "global_id") {
    for (const item of matchedItems) {
      for (const entity of item.entities || []) {
        for (const reference of entity.asset_references || []) {
          references.push({
            table: entity.table ?? reference.table ?? null,
            source_file: entity.source_file ?? reference.source_file ?? null,
            source_row_index: entity.source_row_index ?? reference.source_row_index ?? null,
            global_id: entity.global_id ?? reference.global_id ?? item.global_id,
            entity_name: entity.name ?? reference.entity_name ?? null,
            field: reference.field ?? null,
            value: reference.value ?? null,
            relation: reference.relation ?? null,
            status: reference.status ?? null,
            match_method: reference.match_method ?? null,
            container_reference: reference.container_reference ?? null,
            export_name: reference.export_name ?? null,
            asset_keys: Array.isArray(reference.asset_keys) ? reference.asset_keys : [],
          });
          if (reference.status === "matched") {
            for (const key of reference.asset_keys || []) keys.add(String(key));
          }
        }
      }
    }
  } else {
    for (const item of matchedItems) {
      for (const key of item.asset_keys || []) keys.add(String(key));
    }
  }

  return { assetKeys: [...keys], references };
}

async function resolveAssetRecords(assetKeys, versionRoot, env, executionContext) {
  if (assetKeys.length === 0) return { assets: [], truncated: false };

  const selectedKeys = assetKeys.slice(0, MAX_ASSET_KEYS);
  const locator = await fetchArchiveJson(versionRoot + "/asset-map/asset-key-index.json", env, executionContext);
  const locatorItems = locator?.items || {};
  const byChunk = new Map();

  for (const key of selectedKeys) {
    const location = locatorItems[key];
    if (!location) continue;
    const chunkPath = String(location.chunk_path || "");
    if (!/^assets\/part-\d{4}\.json$/.test(chunkPath)) continue;
    const recordIndex = Number(location.record_index);
    if (!Number.isInteger(recordIndex) || recordIndex < 0 || recordIndex > 1000) continue;
    if (!byChunk.has(chunkPath)) byChunk.set(chunkPath, []);
    byChunk.get(chunkPath).push({ key, recordIndex });
  }

  if (byChunk.size > MAX_ASSET_CHUNKS) {
    const error = new Error("Lookup resolves to too many asset chunks; narrow the query");
    error.status = 413;
    throw error;
  }

  const assets = [];
  const entries = [...byChunk.entries()];
  const chunkPayloads = await Promise.all(
    entries.map(([chunkPath]) => fetchArchiveJson(versionRoot + "/asset-map/" + chunkPath, env, executionContext)),
  );

  for (let index = 0; index < entries.length; index += 1) {
    const [, locations] = entries[index];
    const records = Array.isArray(chunkPayloads[index]?.assets) ? chunkPayloads[index].assets : [];
    for (const location of locations) {
      const asset = records[location.recordIndex];
      if (asset && String(asset.asset_key) === location.key) assets.push(asset);
    }
  }

  return { assets, truncated: assetKeys.length > selectedKeys.length };
}

export async function handleAssetLookup(url, request, env, executionContext) {
  const type = String(url.searchParams.get("type") || "").trim().toLowerCase();
  const value = String(url.searchParams.get("value") || "").trim();
  const requestedVersion = String(url.searchParams.get("version") || "").trim();

  if (!validLookup(type, value)) {
    const message = ["global_id", "short_id", "uuid", "path"].includes(type)
      ? "Invalid lookup value"
      : "type must be one of: global_id, short_id, uuid, path";
    return jsonResponse({ error: message }, 400);
  }
  if (requestedVersion && !/^\d+\.\d+\.\d+$/.test(requestedVersion)) {
    return jsonResponse({ error: "Invalid version" }, 400);
  }

  try {
    let version = requestedVersion;
    if (!version) {
      const pointer = await fetchArchiveJson("/data/latest.json", env, executionContext);
      version = String(pointer?.active_catalog?.game_data_version || "");
      if (!/^\d+\.\d+\.\d+$/.test(version)) {
        return jsonResponse({ error: "Latest catalog pointer has no valid game-data version" }, 502);
      }
    }

    const versionRoot = "/data/generated/" + version;
    const manifest = await fetchArchiveJson(versionRoot + "/asset-map/manifest.json", env, executionContext);
    const sectionByType = {
      global_id: "by_global_id",
      short_id: "by_short_id",
      uuid: "by_uuid",
      path: "by_path",
    };
    const section = sectionByType[type];
    const chunkInfo = manifest?.chunks?.[section];
    if (!Array.isArray(chunkInfo) || chunkInfo.length === 0) {
      return jsonResponse({ error: "Catalog index is missing: " + section, game_data_version: version }, 502);
    }
    if (chunkInfo.length > MAX_INDEX_CHUNKS) {
      return jsonResponse({ error: "Catalog index exceeds the lookup chunk limit", game_data_version: version }, 413);
    }

    const chunkPayloads = await Promise.all(
      chunkInfo.map((chunk) => {
        const relativePath = String(chunk?.path || "");
        const expectedPrefix = section.replaceAll("_", "-");
        if (!(new RegExp("^" + expectedPrefix + "/part-[0-9]{4}[.]json$")).test(relativePath)) {
          const error = new Error("Unsafe index chunk path in catalog manifest");
          error.status = 502;
          throw error;
        }
        return fetchArchiveJson(versionRoot + "/asset-map/" + relativePath, env, executionContext);
      }),
    );

    const expected = normalizeLookupValue(type, value);
    const matchedItems = getMatchedIndexItems(type, chunkPayloads, expected);
    if (matchedItems.length === 0) {
      return jsonResponse({
        game_data_version: version,
        query: { type, value },
        matched_index_records: 0,
        asset_key_count: 0,
        asset_records_found: 0,
        references: [],
        assets: [],
      }, 404);
    }

    const { assetKeys, references } = collectAssetKeys(type, matchedItems);
    const resolved = await resolveAssetRecords(assetKeys, versionRoot, env, executionContext);
    const payload = {
      game_data_version: version,
      source_apk_build_version: manifest.source_apk_build_version || null,
      source_apk_sha256: manifest.source_apk_sha256 || null,
      query: { type, value },
      matched_index_records: matchedItems.length,
      asset_key_count: assetKeys.length,
      asset_records_found: resolved.assets.length,
      references,
      assets: resolved.assets,
      truncated: resolved.truncated,
      exact_match_only: true,
    };

    const response = jsonResponse(payload);
    if (request.method === "HEAD") return new Response(null, { status: response.status, headers: response.headers });
    return response;
  } catch (error) {
    const status = Number.isInteger(error?.status) ? error.status : 502;
    return jsonResponse({
      error: "Catalog lookup failed",
      status,
      message: status === 502 ? "The catalog source or index could not be read safely" : error.message,
    }, status);
  }
}
