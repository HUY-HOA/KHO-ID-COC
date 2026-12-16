const GH = "https://raw.githubusercontent.com/HUY-HOA/Clash-of-Clans-ID/main";
const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
  "X-Content-Type-Options": "nosniff"
};
const JSON_CACHE_MAX_CHARS = 8 * 1024 * 1024;

function reply(data, status = 200, extra = {}, method = "GET") {
  return new Response(method === "HEAD" ? null : JSON.stringify(data), {
    status,
    headers: {
      ...CORS,
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
      ...extra
    }
  });
}

function safeRelative(path) {
  if (typeof path !== "string") throw new Error("Catalog path must be a string.");
  const value = path.replace(/\\/g, "/").replace(/^\/+/, "");
  if (!value || value.split("/").some(part => !part || part === "." || part === "..") ||
      !/^[A-Za-z0-9._/-]+$/.test(value)) {
    throw new Error("Unsafe or empty catalog path.");
  }
  return value;
}

function validDataPath(path) {
  let decoded;
  try { decoded = decodeURIComponent(path); } catch { return false; }
  return decoded.startsWith("/data/") &&
    !decoded.includes("\\") &&
    !decoded.split("/").includes("..") &&
    /^\/data\/[A-Za-z0-9._/-]+$/.test(decoded) &&
    !/\.(?:apk|aab|apks|xapk|obb)$/i.test(decoded) &&
    (decoded.endsWith(".json") || decoded.startsWith("/data/generated/"));
}

function versionPath(version, relativePath) {
  if (!/^[0-9]+\.[0-9]+\.[0-9]+$/.test(version)) throw new Error("Invalid catalog version.");
  return "/data/generated/" + version + "/" + safeRelative(relativePath);
}

async function cachedJson(path, env, ctx) {
  if (!validDataPath(path) || !path.endsWith(".json")) throw new Error("Invalid JSON catalog path.");
  const key = "gh:" + path;
  try {
    const cached = await env.COC_ID_CACHE.get(key);
    if (cached !== null) return JSON.parse(cached);
  } catch {}

  const upstream = await fetch(GH + path, { headers: { "Accept": "application/json" } });
  if (!upstream.ok) throw new Error("GitHub source returned HTTP " + upstream.status + " for " + path);
  const body = await upstream.text();
  const parsed = JSON.parse(body);
  if (body.length <= JSON_CACHE_MAX_CHARS) {
    const ttl = path === "/data/latest.json" ? 60 : 600;
    ctx.waitUntil(env.COC_ID_CACHE.put(key, body, { expirationTtl: ttl }).catch(() => {}));
  }
  return parsed;
}

async function persistLatestPointer(pointer, env, ctx) {
  try {
    const active = pointer && pointer.active_catalog;
    if (!active || !active.game_data_version || !active.source_apk_sha256) return;
    ctx.waitUntil(env.DB.prepare(
      "INSERT INTO catalog_versions (game_data_version, source_apk_build_version, source_apk_sha256, updated_at_utc, coverage_status, latest_pointer_json) VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(game_data_version) DO UPDATE SET source_apk_build_version=excluded.source_apk_build_version, source_apk_sha256=excluded.source_apk_sha256, updated_at_utc=excluded.updated_at_utc, coverage_status=excluded.coverage_status, latest_pointer_json=excluded.latest_pointer_json"
    ).bind(
      String(active.game_data_version),
      String(active.source_apk_build_version || ""),
      String(active.source_apk_sha256),
      String(pointer.updated_at_utc || ""),
      String(active.coverage_status || "unknown"),
      JSON.stringify(pointer)
    ).run().catch(() => {}));
  } catch {}
}

async function activeCatalog(env, ctx) {
  const pointer = await cachedJson("/data/latest.json", env, ctx);
  const active = pointer && pointer.active_catalog;
  if (!active || !/^[0-9]+\.[0-9]+\.[0-9]+$/.test(String(active.game_data_version || ""))) {
    throw new Error("Latest pointer has no valid active catalog.");
  }
  return {
    pointer,
    version: String(active.game_data_version),
    source_apk_build_version: String(active.source_apk_build_version || "unknown"),
    source_apk_sha256: String(active.source_apk_sha256 || ""),
    coverage_status: String(active.coverage_status || "unknown")
  };
}

async function getGlobalIdRows(version, env, ctx) {
  const manifest = await cachedJson(versionPath(version, "global-id-index/manifest.json"), env, ctx);
  const chunks = Array.isArray(manifest.chunks) ? manifest.chunks : [];
  const payloads = await Promise.all(chunks.map(chunk =>
    cachedJson(versionPath(version, chunk.path), env, ctx)
  ));
  return {
    manifest,
    rows: payloads.flatMap(payload => Array.isArray(payload.ids) ? payload.ids : [])
  };
}

function recordMatches(record, query) {
  const id = String(record.global_id || "");
  if (id === query) return true;
  const refs = Array.isArray(record.references) ? record.references : [];
  for (const ref of refs) {
    for (const field of [ref.name, ref.text_id, ref.table, ref.source_file]) {
      if (field !== undefined && String(field).toLocaleLowerCase().includes(query)) return true;
    }
  }
  return false;
}

async function searchGlobalIds(url, env, ctx, method) {
  const query = String(url.searchParams.get("q") || "").trim();
  if (!query || query.length > 100) {
    return reply({ error: "Provide q with 1–100 characters." }, 400, {}, method);
  }
  const parsedLimit = Number.parseInt(url.searchParams.get("limit") || "30", 10);
  const limit = Number.isFinite(parsedLimit) ? Math.max(1, Math.min(80, parsedLimit)) : 30;
  const catalog = await activeCatalog(env, ctx);
  const cacheKey = "search:v1:" + catalog.version + ":" + encodeURIComponent(query.toLocaleLowerCase()) + ":" + limit;
  try {
    const cached = await env.COC_ID_CACHE.get(cacheKey);
    if (cached !== null) return reply(JSON.parse(cached), 200, { "Cache-Control": "public, max-age=60" }, method);
  } catch {}

  const indexed = await getGlobalIdRows(catalog.version, env, ctx);
  const q = query.toLocaleLowerCase();
  const exact = [];
  const partial = [];
  for (const row of indexed.rows) {
    const id = String(row.global_id || "");
    if (id === query) exact.push(row);
    else if (recordMatches(row, q)) partial.push(row);
  }
  const matches = exact.concat(partial);
  const payload = {
    schema_version: 1,
    catalog: {
      game_data_version: catalog.version,
      source_apk_build_version: catalog.source_apk_build_version,
      source_apk_sha256: catalog.source_apk_sha256,
      coverage_status: catalog.coverage_status
    },
    query,
    total_matches: matches.length,
    results: matches.slice(0, limit)
  };
  ctx.waitUntil(env.COC_ID_CACHE.put(cacheKey, JSON.stringify(payload), { expirationTtl: 60 }).catch(() => {}));
  return reply(payload, 200, { "Cache-Control": "public, max-age=60" }, method);
}

async function lookupGlobalId(url, env, ctx, method) {
  const id = String(url.searchParams.get("value") || "").trim();
  if (!/^[0-9]{1,32}$/.test(id)) {
    return reply({ error: "value must be a numeric GlobalID (1–32 digits)." }, 400, {}, method);
  }
  const catalog = await activeCatalog(env, ctx);
  const cacheKey = "lookup:v1:" + catalog.version + ":" + id;
  try {
    const cached = await env.COC_ID_CACHE.get(cacheKey);
    if (cached !== null) return reply(JSON.parse(cached), 200, { "Cache-Control": "public, max-age=60" }, method);
  } catch {}

  const root = "data/generated/" + catalog.version + "/";
  const [globalIndex, assetManifest] = await Promise.all([
    cachedJson("/" + root + "global-id-index/manifest.json", env, ctx),
    cachedJson("/" + root + "asset-map/manifest.json", env, ctx)
  ]);
  const globalChunks = Array.isArray(globalIndex.chunks) ? globalIndex.chunks : [];
  const mapChunks = assetManifest.chunks && Array.isArray(assetManifest.chunks.by_global_id)
    ? assetManifest.chunks.by_global_id : [];
  const [globalPayloads, mapPayloads] = await Promise.all([
    Promise.all(globalChunks.map(chunk => cachedJson(versionPath(catalog.version, chunk.path), env, ctx))),
    Promise.all(mapChunks.map(chunk => cachedJson(versionPath(catalog.version, "asset-map/" + chunk.path), env, ctx)))
  ]);

  let globalRecord = null;
  for (const payload of globalPayloads) {
    globalRecord = (Array.isArray(payload.ids) ? payload.ids : [])
      .find(row => String(row.global_id || "") === id) || null;
    if (globalRecord) break;
  }

  let assetMapEntry = null;
  for (const payload of mapPayloads) {
    assetMapEntry = (Array.isArray(payload.items) ? payload.items : [])
      .find(row => String(row.global_id || "") === id) || null;
    if (assetMapEntry) break;
  }

  const references = [];
  const unresolved = [];
  const keys = new Set();
  const entities = assetMapEntry && Array.isArray(assetMapEntry.entities) ? assetMapEntry.entities : [];
  for (const entity of entities) {
    const refs = Array.isArray(entity.asset_references) ? entity.asset_references : [];
    for (const ref of refs) {
      references.push(ref);
      if (ref.status === "unresolved") unresolved.push(ref);
      if (ref.status === "matched" && Array.isArray(ref.asset_keys)) {
        for (const key of ref.asset_keys) if (typeof key === "string" && key) keys.add(key);
      }
    }
  }

  let assets = [];
  if (keys.size > 0) {
    const indexPath = assetManifest.asset_key_index_path;
    const keyIndex = await cachedJson(versionPath(catalog.version, "asset-map/" + safeRelative(indexPath)), env, ctx);
    const locationsByChunk = new Map();
    for (const key of keys) {
      const location = keyIndex.items && keyIndex.items[key];
      if (!location || !location.chunk_path || !Number.isInteger(location.record_index) || location.record_index < 0) continue;
      const chunkPath = safeRelative(location.chunk_path);
      if (!locationsByChunk.has(chunkPath)) locationsByChunk.set(chunkPath, []);
      locationsByChunk.get(chunkPath).push({ key, record_index: location.record_index });
    }
    const chunkNames = Array.from(locationsByChunk.keys());
    const resolvedChunks = await Promise.all(chunkNames.map(path =>
      cachedJson(versionPath(catalog.version, "asset-map/" + path), env, ctx)
    ));
    for (let i = 0; i < chunkNames.length; i++) {
      const rows = Array.isArray(resolvedChunks[i].assets) ? resolvedChunks[i].assets : [];
      for (const location of locationsByChunk.get(chunkNames[i])) {
        const asset = rows[location.record_index];
        if (asset && String(asset.asset_key) === location.key) assets.push(asset);
      }
    }
  }

  const payload = {
    schema_version: 1,
    catalog: {
      game_data_version: catalog.version,
      source_apk_build_version: catalog.source_apk_build_version,
      source_apk_sha256: catalog.source_apk_sha256,
      coverage_status: catalog.coverage_status
    },
    query: { type: "GlobalID", value: id },
    found: Boolean(globalRecord || assetMapEntry),
    global_id_record: globalRecord,
    asset_map_entry: assetMapEntry,
    references,
    unresolved_references: unresolved,
    assets,
    counts: {
      source_references: globalRecord && Array.isArray(globalRecord.references) ? globalRecord.references.length : 0,
      asset_references: references.length,
      unresolved_asset_references: unresolved.length,
      exact_asset_keys: keys.size,
      asset_records: assets.length,
      stored_asset_records: assets.filter(asset => asset.stored_in_repository === true).length
    }
  };
  ctx.waitUntil(env.COC_ID_CACHE.put(cacheKey, JSON.stringify(payload), { expirationTtl: 300 }).catch(() => {}));
  return reply(payload, 200, { "Cache-Control": "public, max-age=60" }, method);
}


async function lookupAssetIdentifier(url, env, ctx, method) {
  const namespace = String(url.searchParams.get("namespace") || "").trim().toLowerCase();
  const rawValue = String(url.searchParams.get("value") || "").trim();
  const value = namespace === "uuid" ? rawValue.toLowerCase() : rawValue;
  const definitions = {
    short_id: {
      chunkKey: "by_short_id",
      field: "short_id",
      valid: candidate => /^[0-9]{1,20}$/.test(candidate)
    },
    uuid: {
      chunkKey: "by_uuid",
      field: "uuid",
      valid: candidate => /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(candidate)
    },
    path: {
      chunkKey: "by_path",
      field: "path",
      valid: candidate => {
        try {
          return candidate.length <= 180 &&
            safeRelative(candidate) === candidate &&
            /^[A-Za-z0-9._/-]+$/.test(candidate);
        } catch {
          return false;
        }
      }
    }
  };
  const definition = definitions[namespace];
  if (!definition) {
    return reply({
      error: "Invalid namespace.",
      allowed_namespaces: ["short_id", "uuid", "path"]
    }, 400, {}, method);
  }
  if (!value || !definition.valid(value)) {
    return reply({ error: "Invalid value for namespace " + namespace + "." }, 400, {}, method);
  }

  const catalog = await activeCatalog(env, ctx);
  const cacheKey = "asset-id:v1:" + catalog.version + ":" + namespace + ":" + value;
  try {
    const cached = await env.COC_ID_CACHE.get(cacheKey);
    if (cached !== null) {
      return reply(JSON.parse(cached), 200, { "Cache-Control": "public, max-age=60" }, method);
    }
  } catch {}

  const version = catalog.version;
  const manifest = await cachedJson(
    versionPath(version, "asset-map/manifest.json"),
    env,
    ctx
  );
  const chunks = manifest.chunks && Array.isArray(manifest.chunks[definition.chunkKey])
    ? manifest.chunks[definition.chunkKey]
    : [];
  const payloads = await Promise.all(chunks.map(chunk =>
    cachedJson(versionPath(version, "asset-map/" + chunk.path), env, ctx)
  ));

  let matchedIndexRecord = null;
  for (const payload of payloads) {
    matchedIndexRecord = (Array.isArray(payload.items) ? payload.items : [])
      .find(item => String(item[definition.field] || "") === value) || null;
    if (matchedIndexRecord) break;
  }

  const assetKeys = new Set(
    matchedIndexRecord && Array.isArray(matchedIndexRecord.asset_keys)
      ? matchedIndexRecord.asset_keys.filter(key => typeof key === "string" && key)
      : []
  );
  const assets = [];
  if (assetKeys.size > 0) {
    const indexPath = manifest.asset_key_index_path;
    const keyIndex = await cachedJson(
      versionPath(version, "asset-map/" + safeRelative(indexPath)),
      env,
      ctx
    );
    const locationsByChunk = new Map();
    for (const key of assetKeys) {
      const location = keyIndex.items && keyIndex.items[key];
      if (!location || !location.chunk_path ||
          !Number.isInteger(location.record_index) || location.record_index < 0) continue;
      const chunkPath = safeRelative(location.chunk_path);
      if (!locationsByChunk.has(chunkPath)) locationsByChunk.set(chunkPath, []);
      locationsByChunk.get(chunkPath).push({
        key,
        record_index: location.record_index
      });
    }

    const chunkNames = Array.from(locationsByChunk.keys());
    const resolvedChunks = await Promise.all(chunkNames.map(path =>
      cachedJson(versionPath(version, "asset-map/" + path), env, ctx)
    ));
    for (let i = 0; i < chunkNames.length; i++) {
      const rows = Array.isArray(resolvedChunks[i].assets) ? resolvedChunks[i].assets : [];
      for (const location of locationsByChunk.get(chunkNames[i])) {
        const asset = rows[location.record_index];
        if (asset && String(asset.asset_key) === location.key) assets.push(asset);
      }
    }
  }

  const response = {
    schema_version: 1,
    catalog: {
      game_data_version: catalog.version,
      source_apk_build_version: catalog.source_apk_build_version,
      source_apk_sha256: catalog.source_apk_sha256,
      coverage_status: catalog.coverage_status
    },
    query: { namespace, value },
    found: Boolean(matchedIndexRecord),
    matched_index_record: matchedIndexRecord,
    assets,
    counts: {
      asset_keys: assetKeys.size,
      asset_records: assets.length,
      stored_asset_records: assets.filter(asset => asset.stored_in_repository === true).length
    }
  };
  ctx.waitUntil(env.COC_ID_CACHE.put(
    cacheKey,
    JSON.stringify(response),
    { expirationTtl: 300 }
  ).catch(() => {}));
  return reply(response, 200, { "Cache-Control": "public, max-age=60" }, method);
}


async function lookupLocalization(url, env, ctx, method) {
  const tid = String(url.searchParams.get("tid") || "").trim();
  const requestedLanguage = String(url.searchParams.get("language") || "vi")
    .trim()
    .toLowerCase();
  if (!/^[A-Za-z0-9_]{1,120}$/.test(tid)) {
    return reply({ error: "tid must contain 1–120 letters, numbers or underscores." }, 400, {}, method);
  }
  if (!/^[a-z]{2,3}$/.test(requestedLanguage)) {
    return reply({ error: "language must be a supported 2–3 letter language code." }, 400, {}, method);
  }

  const catalog = await activeCatalog(env, ctx);
  const cacheKey = "localization:v1:" + catalog.version + ":" + requestedLanguage + ":" + tid;
  try {
    const cached = await env.COC_ID_CACHE.get(cacheKey);
    if (cached !== null) {
      return reply(JSON.parse(cached), 200, { "Cache-Control": "public, max-age=60" }, method);
    }
  } catch {}

  const indexManifest = await cachedJson(
    versionPath(catalog.version, "id-index/manifest.json"),
    env,
    ctx
  );
  const localeTables = (Array.isArray(indexManifest.tables) ? indexManifest.tables : [])
    .filter(item => {
      const table = String(item.table || "");
      return table.startsWith("localization/") &&
        table !== "localization/texts_patch" &&
        table !== "localization/texts";
    });
  const availableLanguages = localeTables
    .map(item => String(item.table).slice("localization/".length))
    .sort();
  const tableKey = requestedLanguage === "en" ? "texts" : requestedLanguage;
  const supported = requestedLanguage === "en"
    ? (Array.isArray(indexManifest.tables) &&
        indexManifest.tables.some(item => item.table === "localization/texts"))
    : availableLanguages.includes(requestedLanguage);
  if (!supported) {
    return reply({
      error: "Language is not present in this catalog.",
      language: requestedLanguage,
      available_languages: ["en", ...availableLanguages]
    }, 400, {}, method);
  }

  const table = "localization/" + tableKey;
  const payload = await cachedJson(
    versionPath(catalog.version, "tables/" + table + ".json"),
    env,
    ctx
  );
  const headers = Array.isArray(payload.headers) ? payload.headers : [];
  const textField = headers.find(header => String(header).toLowerCase() !== "tid") || null;
  const rows = Array.isArray(payload.rows) ? payload.rows : [];
  const matches = rows
    .filter(row => String(row.TID || "") === tid)
    .map(row => ({
      tid,
      language: requestedLanguage,
      table,
      source_file: payload.source_file || "localization/" + tableKey + ".csv",
      source_row_index: row._row_index === undefined ? null : row._row_index,
      text_field: textField,
      text: textField ? row[textField] ?? null : null
    }));

  const response = {
    schema_version: 1,
    catalog: {
      game_data_version: catalog.version,
      source_apk_build_version: catalog.source_apk_build_version,
      source_apk_sha256: catalog.source_apk_sha256,
      coverage_status: catalog.coverage_status
    },
    query: { type: "TID", value: tid, language: requestedLanguage },
    found: matches.some(item => item.text !== null && item.text !== undefined),
    matched_records: matches.length,
    translations: matches
  };
  ctx.waitUntil(env.COC_ID_CACHE.put(
    cacheKey,
    JSON.stringify(response),
    { expirationTtl: 600 }
  ).catch(() => {}));
  return reply(response, 200, { "Cache-Control": "public, max-age=60" }, method);
}


const GAME_ENTITY_CATEGORIES = [
  "buildings", "defenses", "troops", "heroes", "spells", "traps", "pets",
  "hero_equipment", "guardians", "squads",
  "capital_buildings", "capital_troops", "capital_spells", "capital_traps",
  "capital_districts", "capital_squads", "obstacles", "capital_obstacles",
  "scenery", "skins", "village_objects", "capital_village_objects",
  "apprentices", "seasonal_defenses", "seasonal_defense_archetypes", "mini_levels"
];

function gameEntitySummary(entity) {
  return {
    category: entity.category,
    name: entity.name,
    global_id: entity.global_id || null,
    tid: entity.tid || null,
    info_tid: entity.info_tid || null,
    village_type: entity.village_type || null,
    building_class: entity.building_class || null,
    production_building: entity.production_building || null,
    source_table: entity.source_table,
    source_file: entity.source_file,
    source_row_index: entity.source_row_index,
    level_count: entity.level_count,
    source_row_count: entity.source_row_count ?? entity.level_count ?? 0
  };
}

function gameEntityMatchScore(entity, query) {
  const q = query.toLowerCase();
  const id = String(entity.global_id || "");
  const tid = String(entity.tid || "").toLowerCase();
  const infoTid = String(entity.info_tid || "").toLowerCase();
  const name = String(entity.name || "").toLowerCase();

  if (id && id === query) return 0;
  if (tid && tid === q) return 0;
  if (infoTid && infoTid === q) return 0;
  if (name === q) return 1;
  if (tid.startsWith(q) || infoTid.startsWith(q) || name.startsWith(q)) return 2;
  if (name.includes(q) || tid.includes(q) || infoTid.includes(q)) return 3;
  return -1;
}

async function loadGameEntities(version, categories, env, ctx) {
  const manifest = await cachedJson(
    versionPath(version, "app-entity-index/manifest.json"),
    env,
    ctx
  );
  const records = [];
  for (const category of categories) {
    const definition = manifest.categories && manifest.categories[category];
    if (!definition) continue;
    const chunks = Array.isArray(definition.chunks) ? definition.chunks : [];
    const payloads = await Promise.all(chunks.map(chunk =>
      cachedJson(versionPath(version, chunk.path), env, ctx)
    ));
    for (const payload of payloads) {
      for (const item of (Array.isArray(payload.items) ? payload.items : [])) {
        records.push(item);
      }
    }
  }
  return { manifest, records };
}

function validateGameEntityCategory(value) {
  if (!value) return null;
  const category = String(value).trim().toLowerCase();
  return GAME_ENTITY_CATEGORIES.includes(category) ? category : false;
}

async function searchGameEntities(url, env, ctx, method) {
  const query = String(url.searchParams.get("q") || "").trim();
  const requestedCategory = validateGameEntityCategory(url.searchParams.get("category"));
  if (!query || query.length > 100) {
    return reply({ error: "Provide q with 1–100 characters." }, 400, {}, method);
  }
  if (requestedCategory === false) {
    return reply({
      error: "Invalid category.",
      allowed_categories: GAME_ENTITY_CATEGORIES
    }, 400, {}, method);
  }
  const parsedLimit = Number.parseInt(url.searchParams.get("limit") || "30", 10);
  const limit = Number.isFinite(parsedLimit) ? Math.max(1, Math.min(80, parsedLimit)) : 30;
  const catalog = await activeCatalog(env, ctx);
  const categoryKey = requestedCategory || "all";
  const cacheKey = "game-entity-search:v1:" + catalog.version + ":" +
    categoryKey + ":" + encodeURIComponent(query.toLowerCase()) + ":" + limit;
  try {
    const cached = await env.COC_ID_CACHE.get(cacheKey);
    if (cached !== null) {
      return reply(JSON.parse(cached), 200, { "Cache-Control": "public, max-age=60" }, method);
    }
  } catch {}

  // "all" excludes the defense-only view because defenses are already a subset of buildings.
  const categories = requestedCategory
    ? [requestedCategory]
    : GAME_ENTITY_CATEGORIES.filter(category => category !== "defenses");
  const loaded = await loadGameEntities(catalog.version, categories, env, ctx);
  const matches = [];
  for (const entity of loaded.records) {
    const score = gameEntityMatchScore(entity, query);
    if (score >= 0) matches.push({ score, entity });
  }
  matches.sort((a, b) =>
    a.score - b.score ||
    String(a.entity.name || "").localeCompare(String(b.entity.name || "")) ||
    String(a.entity.category).localeCompare(String(b.entity.category))
  );
  const response = {
    schema_version: 1,
    catalog: {
      game_data_version: catalog.version,
      source_apk_build_version: catalog.source_apk_build_version,
      source_apk_sha256: catalog.source_apk_sha256,
      coverage_status: catalog.coverage_status
    },
    query: { value: query, category: requestedCategory },
    total_matches: matches.length,
    results: matches.slice(0, limit).map(match => gameEntitySummary(match.entity))
  };
  ctx.waitUntil(env.COC_ID_CACHE.put(
    cacheKey,
    JSON.stringify(response),
    { expirationTtl: 60 }
  ).catch(() => {}));
  return reply(response, 200, { "Cache-Control": "public, max-age=60" }, method);
}

async function lookupGameEntity(url, env, ctx, method) {
  const value = String(url.searchParams.get("value") || "").trim();
  const requestedCategory = validateGameEntityCategory(url.searchParams.get("category"));
  if (!value || value.length > 120) {
    return reply({ error: "value must contain 1–120 characters." }, 400, {}, method);
  }
  if (requestedCategory === false) {
    return reply({
      error: "Invalid category.",
      allowed_categories: GAME_ENTITY_CATEGORIES
    }, 400, {}, method);
  }
  const catalog = await activeCatalog(env, ctx);
  const categoryKey = requestedCategory || "all";
  const cacheKey = "game-entity-lookup:v1:" + catalog.version + ":" +
    categoryKey + ":" + encodeURIComponent(value.toLowerCase());
  try {
    const cached = await env.COC_ID_CACHE.get(cacheKey);
    if (cached !== null) {
      return reply(JSON.parse(cached), 200, { "Cache-Control": "public, max-age=60" }, method);
    }
  } catch {}

  const categories = requestedCategory
    ? [requestedCategory]
    : GAME_ENTITY_CATEGORIES.filter(category => category !== "defenses");
  const loaded = await loadGameEntities(catalog.version, categories, env, ctx);
  const q = value.toLowerCase();
  const matches = loaded.records.filter(entity => {
    return (entity.global_id && String(entity.global_id) === value) ||
      (entity.tid && String(entity.tid).toLowerCase() === q) ||
      (entity.info_tid && String(entity.info_tid).toLowerCase() === q) ||
      (entity.name && String(entity.name).toLowerCase() === q);
  });
  const response = {
    schema_version: 1,
    catalog: {
      game_data_version: catalog.version,
      source_apk_build_version: catalog.source_apk_build_version,
      source_apk_sha256: catalog.source_apk_sha256,
      coverage_status: catalog.coverage_status
    },
    query: { value, category: requestedCategory },
    found: matches.length > 0,
    ambiguous: matches.length > 1,
    match_count: matches.length,
    matches: matches.map(gameEntitySummary),
    entity: matches.length === 1 ? matches[0] : null
  };
  ctx.waitUntil(env.COC_ID_CACHE.put(
    cacheKey,
    JSON.stringify(response),
    { expirationTtl: 300 }
  ).catch(() => {}));
  return reply(response, 200, { "Cache-Control": "public, max-age=60" }, method);
}

async function lookup3dAssets(url, env, ctx, method) {
  const globalId = String(url.searchParams.get("global_id") || "").trim();
  if (!/^[0-9]{1,32}$/.test(globalId)) {
    return reply({ error: "global_id must be a numeric GlobalID (1–32 digits)." }, 400, {}, method);
  }

  const catalog = await activeCatalog(env, ctx);
  const cacheKey = "game-3d-assets:v1:" + catalog.version + ":" + globalId;
  try {
    const cached = await env.COC_ID_CACHE.get(cacheKey);
    if (cached !== null) {
      return reply(JSON.parse(cached), 200, { "Cache-Control": "public, max-age=60" }, method);
    }
  } catch {}

  const report = await cachedJson(
    versionPath(catalog.version, "3d-assets/logic-3d-asset-links.json"),
    env,
    ctx
  );
  const sourceReferences = Array.isArray(report.references) ? report.references : [];
  const matches = sourceReferences.filter(reference =>
    String(reference.globalId || "") === globalId &&
    reference.identityStatus === "DIRECT_GLOBAL_ID"
  );

  const references = matches.map(reference => {
    let storagePath = null;
    if (typeof reference.storagePath === "string" && reference.storagePath) {
      try {
        storagePath = safeRelative(reference.storagePath);
      } catch {}
    }
    const sha256 = String(reference.manifestSha256 || "").toLowerCase();
    const sizeBytes = Number(reference.manifestSizeBytes);
    const downloadable =
      reference.linkStatus === "EXACT_APK_LINK_AND_BINARY_VERIFIED" &&
      reference.binaryStatus === "STORED_SIZE_SHA256_VERIFIED" &&
      storagePath !== null &&
      storagePath.startsWith("3d-assets/") &&
      /^[0-9a-f]{64}$/.test(sha256) &&
      Number.isSafeInteger(sizeBytes) && sizeBytes > 0;
    return {
      source_table: reference.sourceTable || null,
      source_file: reference.sourceFile || null,
      source_row_index: reference.sourceRowIndex ?? null,
      source_field: reference.sourceField || null,
      source_value: reference.sourceValue || null,
      extension: reference.extension || null,
      entity_name: reference.entityName || null,
      tid: reference.tid || null,
      asset_uuid: reference.assetUuid || null,
      asset_type: reference.assetType || null,
      asset_registry_status: reference.assetRegistryStatus || null,
      binary_status: reference.binaryStatus || null,
      link_status: reference.linkStatus || null,
      downloadable,
      storage_path: storagePath,
      size_bytes: Number.isSafeInteger(sizeBytes) && sizeBytes > 0 ? sizeBytes : null,
      sha256: /^[0-9a-f]{64}$/.test(sha256) ? sha256 : null,
      download_url: downloadable
        ? "/data/generated/" + catalog.version + "/" + storagePath
        : null
    };
  });

  const stored = references.filter(reference => reference.downloadable);
  const metadataOnly = references.filter(reference =>
    reference.binary_status === "EXACT_METADATA_ONLY"
  );
  const response = {
    schema_version: 1,
    catalog: {
      game_data_version: catalog.version,
      source_apk_build_version: catalog.source_apk_build_version,
      source_apk_sha256: catalog.source_apk_sha256,
      coverage_status: catalog.coverage_status
    },
    query: { global_id: globalId },
    found: references.length > 0,
    entity_name: references[0]?.entity_name || null,
    tid: references[0]?.tid || null,
    total_references: references.length,
    stored_reference_count: stored.length,
    unique_stored_binary_count: new Set(stored.map(reference => reference.storage_path)).size,
    metadata_only_count: metadataOnly.length,
    references
  };
  ctx.waitUntil(env.COC_ID_CACHE.put(
    cacheKey,
    JSON.stringify(response),
    { expirationTtl: 300 }
  ).catch(() => {}));
  return reply(response, 200, { "Cache-Control": "public, max-age=60" }, method);
}

async function proxy(path, request, env, ctx) {
  const isJson = path.endsWith(".json");
  const key = "gh:" + path;
  if (isJson) {
    try {
      const cached = await env.COC_ID_CACHE.get(key);
      if (cached !== null) return new Response(request.method === "HEAD" ? null : cached, {
        headers: {
          ...CORS,
          "Content-Type": "application/json; charset=utf-8",
          "Cache-Control": path === "/data/latest.json" ? "public, max-age=60" : "public, max-age=300",
          "X-COC-ID-Cache": "HIT",
          "X-COC-ID-Source": "GitHub"
        }
      });
    } catch {}
  }
  const upstream = await fetch(GH + path);
  if (!upstream.ok) return reply({
    error: "GitHub source unavailable",
    upstream_status: upstream.status,
    path
  }, upstream.status === 404 ? 404 : 502, {}, request.method);

  const headers = {
    ...CORS,
    "Content-Type": upstream.headers.get("Content-Type") || (isJson ? "application/json; charset=utf-8" : "application/octet-stream"),
    "Cache-Control": isJson ? "public, max-age=300" : "public, max-age=3600",
    "X-COC-ID-Cache": "MISS",
    "X-COC-ID-Source": "GitHub"
  };
  if (!isJson) return new Response(request.method === "HEAD" ? null : upstream.body, { headers });
  const body = await upstream.text();
  if (body.length <= JSON_CACHE_MAX_CHARS) {
    const ttl = path === "/data/latest.json" ? 60 : 600;
    ctx.waitUntil(env.COC_ID_CACHE.put(key, body, { expirationTtl: ttl }).catch(() => {}));
  }
  if (path === "/data/latest.json") {
    try { await persistLatestPointer(JSON.parse(body), env, ctx); } catch {}
  }
  return new Response(request.method === "HEAD" ? null : body, { headers });
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const path = url.pathname;
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
    if (!["GET", "HEAD"].includes(request.method)) {
      return reply({ error: "Read-only API. Only GET, HEAD and OPTIONS are allowed." },
        405, { "Allow": "GET, HEAD, OPTIONS" }, request.method);
    }

    if (path === "/" || path === "/index.html") {
      return new Response(
        '<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>COC-ID-LIO</title><body style="font:16px system-ui;max-width:760px;margin:40px auto;padding:0 16px;background:#101722;color:#eef"><h1>COC-ID-LIO · API</h1><p>Read-only API. GitHub is canonical; Worker distributes versioned data with KV cache and D1 version history.</p><ul><li><a href="/v1/health">Health</a></li><li><a href="/v1/catalog/latest">Latest catalog</a></li><li><a href="/v1/catalog/versions">Catalog versions</a></li><li><a href="/v1/search/global-ids?q=Town%20Hall">Search GlobalIDs</a></li><li><a href="/v1/lookup/global-id?value=1000001">Lookup a GlobalID</a></li></ul><p><a href="https://github.com/HUY-HOA/Clash-of-Clans-ID">GitHub archive</a></p></body></html>',
        { headers: { ...CORS, "Content-Type": "text/html; charset=utf-8", "Cache-Control": "public, max-age=300" } }
      );
    }

    if (path === "/v1/health") {
      let d1 = "ok";
      let kv = "ok";
      try { await env.DB.prepare("SELECT 1 AS ok").first(); } catch { d1 = "error"; }
      try { await env.COC_ID_CACHE.get("__health__"); } catch { kv = "error"; }
      return reply({
        status: d1 === "ok" && kv === "ok" ? "ok" : "degraded",
        service: "coc-id-lio-api",
        mode: "free-tier-read-only",
        source: "github-public",
        kv,
        d1,
        r2: "disabled",
        capabilities: ["catalog", "global-id-search", "global-id-lookup", "asset-identifier-lookup", "tid-localization-lookup", "game-entity-search", "game-entity-lookup", "game-3d-asset-lookup", "verified-asset-download"],
        entity_categories: GAME_ENTITY_CATEGORIES,
        generated_at: new Date().toISOString()
      }, 200, {}, request.method);
    }

    if (path === "/v1/catalog/latest") return proxy("/data/latest.json", request, env, ctx);
    if (path === "/v1/catalog/manifest") {
      const version = url.searchParams.get("version") || "";
      if (!/^[0-9]+\.[0-9]+\.[0-9]+$/.test(version)) return reply({ error: "Invalid version." }, 400, {}, request.method);
      return proxy("/data/generated/" + version + "/asset-map/manifest.json", request, env, ctx);
    }
    if (path === "/v1/catalog/versions") {
      try {
        const result = await env.DB.prepare(
          "SELECT game_data_version, source_apk_build_version, source_apk_sha256, updated_at_utc, coverage_status FROM catalog_versions ORDER BY updated_at_utc DESC LIMIT 50"
        ).all();
        return reply({ versions: result.results || [] }, 200, {}, request.method);
      } catch {
        return reply({ error: "D1 query failed." }, 503, {}, request.method);
      }
    }
    if (path === "/v1/search/global-ids") {
      try { return await searchGlobalIds(url, env, ctx, request.method); }
      catch (error) {
        return reply({ error: "GlobalID search failed.", detail: String(error && error.message || error) },
          502, {}, request.method);
      }
    }
    if (path === "/v1/search/game-entities") {
      try { return await searchGameEntities(url, env, ctx, request.method); }
      catch (error) {
        return reply({ error: "Game entity search failed.", detail: String(error && error.message || error) },
          502, {}, request.method);
      }
    }
    if (path === "/v1/lookup/game-entity") {
      try { return await lookupGameEntity(url, env, ctx, request.method); }
      catch (error) {
        return reply({ error: "Game entity lookup failed.", detail: String(error && error.message || error) },
          502, {}, request.method);
      }
    }
    if (path === "/v1/lookup/3d-assets") {
      try { return await lookup3dAssets(url, env, ctx, request.method); }
      catch (error) {
        return reply({ error: "3D asset lookup failed.", detail: String(error && error.message || error) },
          502, {}, request.method);
      }
    }
    if (path === "/v1/lookup/localization") {
      try { return await lookupLocalization(url, env, ctx, request.method); }
      catch (error) {
        return reply({ error: "Localization lookup failed.", detail: String(error && error.message || error) },
          502, {}, request.method);
      }
    }
    if (path === "/v1/lookup/asset-identifier") {
      try { return await lookupAssetIdentifier(url, env, ctx, request.method); }
      catch (error) {
        return reply({ error: "Asset identifier lookup failed.", detail: String(error && error.message || error) },
          502, {}, request.method);
      }
    }
    if (path === "/v1/lookup/global-id") {
      try { return await lookupGlobalId(url, env, ctx, request.method); }
      catch (error) {
        return reply({ error: "GlobalID lookup failed.", detail: String(error && error.message || error) },
          502, {}, request.method);
      }
    }
    if (path.startsWith("/data/")) {
      if (!validDataPath(path)) return reply({ error: "Path not allowed." }, 400, {}, request.method);
      try { return await proxy(path, request, env, ctx); }
      catch (error) {
        return reply({ error: "Catalog source unavailable.", detail: String(error && error.message || error) },
          502, {}, request.method);
      }
    }
    return reply({ error: "Not found." }, 404, {}, request.method);
  }
};