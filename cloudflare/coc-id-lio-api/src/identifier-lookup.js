const GITHUB_ARCHIVE_BASE = "https://raw.githubusercontent.com/HUY-HOA/Clash-of-Clans-ID/main";
const MAX_BUCKET_CHUNKS = 16;
const MAX_JSON_BYTES = 8 * 1024 * 1024;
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
        // Ignore corrupted cache content and read the origin again.
      }
    }
  } catch {
    // A KV outage must not prevent a read from the canonical GitHub archive.
  }

  const upstream = await fetch(GITHUB_ARCHIVE_BASE + path);
  if (!upstream.ok) {
    const error = new Error("Archive source returned HTTP " + upstream.status);
    error.status = upstream.status;
    throw error;
  }
  const body = await upstream.text();
  if (new TextEncoder().encode(body).byteLength > MAX_JSON_BYTES) {
    const error = new Error("Lookup JSON exceeds the response size limit");
    error.status = 413;
    throw error;
  }
  let value;
  try {
    value = JSON.parse(body);
  } catch {
    const error = new Error("Archive returned invalid JSON");
    error.status = 502;
    throw error;
  }
  if (env.COC_ID_CACHE?.put && executionContext?.waitUntil) {
    executionContext.waitUntil(
      env.COC_ID_CACHE.put(cacheKey, body, { expirationTtl: 600 }).catch(() => {}),
    );
  }
  return value;
}

function normalizeField(value) {
  return String(value || "").toLowerCase().replace(/[^a-z0-9]/g, "");
}

async function hashPrefix(value) {
  const input = new TextEncoder().encode(value.toLowerCase());
  const digest = await crypto.subtle.digest("SHA-256", input);
  return [...new Uint8Array(digest)].slice(0, 1).map((byte) => byte.toString(16).padStart(2, "0"))[0];
}

function isTypeMatch(type, item, fieldFilter) {
  const field = String(item.normalized_field || normalizeField(item.field));
  if (type === "tid") return ["tid", "textid", "nametid", "displaytid"].includes(field);
  if (type === "info_tid") return ["infotid", "infotextid"].includes(field);
  if (type === "name") return field.includes("name") || ["filename", "objectname"].includes(field);
  if (type === "field") return field === fieldFilter;
  return type === "identifier";
}

export async function handleIdentifierLookup(url, request, env, executionContext) {
  const type = String(url.searchParams.get("type") || "").trim().toLowerCase();
  const value = String(url.searchParams.get("value") || "").trim();
  const field = String(url.searchParams.get("field") || "").trim();
  const table = String(url.searchParams.get("table") || "").trim();
  const requestedVersion = String(url.searchParams.get("version") || "").trim();
  const limitValue = Number(url.searchParams.get("limit") || 50);
  const normalizedValue = value.toLowerCase();
  const fieldFilter = normalizeField(field);

  if (!["tid", "info_tid", "name", "identifier", "field"].includes(type)) {
    return jsonResponse({ error: "type must be one of: tid, info_tid, name, identifier, field" }, 400);
  }
  if (!value || value.length > 1024 || /[\u0000-\u001f\u007f]/.test(value)) {
    return jsonResponse({ error: "Invalid lookup value" }, 400);
  }
  if (type === "field" && !fieldFilter) {
    return jsonResponse({ error: "field is required when type=field" }, 400);
  }
  if (field.length > 128 || table.length > 256 || /[\u0000-\u001f\u007f]/.test(field + table)) {
    return jsonResponse({ error: "Invalid field or table filter" }, 400);
  }
  if (!Number.isInteger(limitValue) || limitValue < 1 || limitValue > 100) {
    return jsonResponse({ error: "limit must be an integer between 1 and 100" }, 400);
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
    const manifest = await fetchArchiveJson(versionRoot + "/identifier-lookup-index/manifest.json", env, executionContext);
    if (manifest?.index_kind !== "exact_value_hash_shards" || !manifest?.buckets) {
      return jsonResponse({
        error: "Identifier lookup index is not available for this catalog version",
        game_data_version: version,
      }, 503);
    }

    const prefix = await hashPrefix(normalizedValue);
    const chunks = manifest.buckets[prefix];
    if (!Array.isArray(chunks) || chunks.length === 0) {
      return jsonResponse({
        game_data_version: version,
        query: { type, value, field: field || null, table: table || null },
        matched_index_records: 0,
        returned_records: [],
        truncated: false,
        exact_match_only: true,
      }, 404);
    }

    const candidates = chunks.filter((chunk) =>
      typeof chunk.first_value === "string" &&
      typeof chunk.last_value === "string" &&
      chunk.first_value <= normalizedValue &&
      normalizedValue <= chunk.last_value,
    );
    if (candidates.length > MAX_BUCKET_CHUNKS) {
      return jsonResponse({ error: "This identifier has too many index chunks; narrow the field or table filter" }, 413);
    }
    if (candidates.length === 0) {
      return jsonResponse({
        game_data_version: version,
        query: { type, value, field: field || null, table: table || null },
        matched_index_records: 0,
        returned_records: [],
        truncated: false,
        exact_match_only: true,
      }, 404);
    }

    const payloads = await Promise.all(candidates.map((chunk) => {
      const relativePath = String(chunk.path || "");
      const expectedPrefix = "by-value/" + prefix + "/part-";
      if (!relativePath.startsWith(expectedPrefix) || !/^by-value\/[0-9a-f]{2}\/part-\d{4}\.json$/.test(relativePath)) {
        const error = new Error("Unsafe identifier lookup shard path");
        error.status = 502;
        throw error;
      }
      return fetchArchiveJson(versionRoot + "/identifier-lookup-index/" + relativePath, env, executionContext);
    }));

    const matches = [];
    for (const payload of payloads) {
      for (const item of payload.items || []) {
        if (String(item.normalized_value ?? String(item.value || "").toLowerCase()) !== normalizedValue) continue;
        if (!isTypeMatch(type, item, fieldFilter)) continue;
        if (table && String(item.table || "").toLowerCase() !== table.toLowerCase()) continue;
        if ((type === "tid" || type === "info_tid") && String(item.table || "").startsWith("localization/")) continue;
        matches.push(item);
      }
    }

    const response = jsonResponse({
      game_data_version: version,
      query: { type, value, field: field || null, table: table || null },
      bucket: prefix,
      index_chunks_read: candidates.length,
      matched_index_records: matches.length,
      returned_records: matches.slice(0, limitValue),
      truncated: matches.length > limitValue,
      exact_match_only: true,
      localized_texts_included: false,
    });
    if (request.method === "HEAD") return new Response(null, { status: response.status, headers: response.headers });
    if (matches.length === 0) return new Response(response.body, { status: 404, headers: response.headers });
    return response;
  } catch (error) {
    const status = Number.isInteger(error?.status) ? error.status : 502;
    if (status === 404) {
      return jsonResponse({
        error: "Identifier lookup index is missing or incomplete for this catalog version",
        game_data_version: versionFromPath(url) || requestedVersion || null,
      }, 503);
    }
    return jsonResponse({
      error: "Identifier lookup failed",
      status,
      message: status === 502 ? "The identifier index could not be read safely" : error.message,
    }, status);
  }
}

function versionFromPath(url) {
  const value = String(url.searchParams.get("version") || "");
  return /^\d+\.\d+\.\d+$/.test(value) ? value : null;
}
