import test, { afterEach } from "node:test";
import assert from "node:assert/strict";
import worker from "../cloudflare/coc-id-lio-api/src/index.js";

const originalFetch = globalThis.fetch;

afterEach(() => {
  globalThis.fetch = originalFetch;
});

function createEnv(overrides = {}) {
  const calls = { kvGets: [], kvPuts: [], sql: [], bindings: [] };
  const env = {
    COC_ID_CACHE: {
      async get(key) {
        calls.kvGets.push(key);
        return overrides.cachedValue ?? null;
      },
      async put(key, value, options) {
        calls.kvPuts.push({ key, value, options });
      },
    },
    DB: {
      prepare(sql) {
        calls.sql.push(sql);
        return {
          bind(...values) {
            calls.bindings.push(values);
            return {
              async first() {
                return { ok: 1 };
              },
              async all() {
                return { results: overrides.versionRows ?? [] };
              },
              async run() {
                return { success: true };
              },
            };
          },
          async first() {
            return { ok: 1 };
          },
          async all() {
            return { results: overrides.versionRows ?? [] };
          },
        };
      },
    },
    ...overrides.env,
  };
  return { env, calls };
}

function createExecutionContext() {
  const pending = [];
  return {
    pending,
    waitUntil(promise) {
      pending.push(Promise.resolve(promise));
    },
    async flush() {
      await Promise.all(pending);
    },
  };
}

async function call(path, { method = "GET", envOptions = {} } = {}) {
  const { env, calls } = createEnv(envOptions);
  const ctx = createExecutionContext();
  const response = await worker.fetch(new Request("https://api.example.test" + path, { method }), env, ctx);
  await ctx.flush();
  return { response, calls };
}

test("health reports read-only mode and storage bindings", async () => {
  const { response } = await call("/v1/health");
  const body = await response.json();
  assert.equal(response.status, 200);
  assert.equal(body.status, "ok");
  assert.equal(body.mode, "free-tier-read-only");
  assert.equal(body.source, "github-public");
  assert.equal(body.r2, "disabled");
});

test("latest catalog proxies the GitHub pointer and schedules KV/D1 persistence", async () => {
  const pointer = {
    updated_at_utc: "2026-12-10T00:00:00Z",
    active_catalog: {
      game_data_version: "19.32.2",
      source_apk_build_version: "19.32.4",
      source_apk_sha256: "abc123",
      coverage_status: "partial",
    },
  };
  let requestedUrl = "";
  globalThis.fetch = async (url) => {
    requestedUrl = String(url);
    return new Response(JSON.stringify(pointer), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  };

  const { response, calls } = await call("/v1/catalog/latest");
  assert.equal(response.status, 200);
  assert.equal(response.headers.get("X-COC-ID-Cache"), "MISS");
  assert.equal(requestedUrl, "https://raw.githubusercontent.com/HUY-HOA/Clash-of-Clans-ID/main/data/latest.json");
  assert.equal((await response.json()).active_catalog.game_data_version, "19.32.2");
  assert.equal(calls.kvPuts.length, 1);
  assert.equal(calls.kvPuts[0].key, "gh:/data/latest.json");
  assert.match(calls.sql.join("\n"), /INSERT INTO catalog_versions/);
  assert.deepEqual(calls.bindings[0].slice(0, 5), [
    "19.32.2", "19.32.4", "abc123", "2026-12-10T00:00:00Z", "partial",
  ]);
});

test("latest catalog serves a cached JSON pointer without fetching GitHub", async () => {
  const cached = JSON.stringify({ active_catalog: { game_data_version: "19.32.2" } });
  globalThis.fetch = async () => {
    throw new Error("GitHub should not be called on a cache hit");
  };
  const { response } = await call("/v1/catalog/latest", { envOptions: { cachedValue: cached } });
  assert.equal(response.status, 200);
  assert.equal(response.headers.get("X-COC-ID-Cache"), "HIT");
  assert.equal((await response.json()).active_catalog.game_data_version, "19.32.2");
});

test("manifest version must use a three-part numeric version", async () => {
  const { response } = await call("/v1/catalog/manifest?version=latest");
  assert.equal(response.status, 400);
  assert.deepEqual(await response.json(), { error: "Invalid version" });
});

test("catalog manifest resolves the exact versioned GitHub path", async () => {
  let requestedUrl = "";
  globalThis.fetch = async (url) => {
    requestedUrl = String(url);
    return new Response('{"schema_version":1}', { status: 200 });
  };
  const { response } = await call("/v1/catalog/manifest?version=19.32.2");
  assert.equal(response.status, 200);
  assert.equal(requestedUrl, "https://raw.githubusercontent.com/HUY-HOA/Clash-of-Clans-ID/main/data/generated/19.32.2/asset-map/manifest.json");
});

test("write methods are rejected by the read-only API", async () => {
  const { response } = await call("/v1/health", { method: "POST" });
  assert.equal(response.status, 405);
  assert.equal(response.headers.get("Allow"), "GET, HEAD, OPTIONS");
});

test("catalog versions are read from D1", async () => {
  const rows = [{ game_data_version: "19.32.2", coverage_status: "partial" }];
  const { response, calls } = await call("/v1/catalog/versions", { envOptions: { versionRows: rows } });
  assert.equal(response.status, 200);
  assert.deepEqual((await response.json()).versions, rows);
  assert.match(calls.sql.join("\n"), /FROM catalog_versions/);
});

test("archive path traversal and unsupported paths are rejected", async () => {
  const { response } = await call("/data/generated/19.32.2/%252e%252e/README.md");
  assert.equal(response.status, 400);
  assert.deepEqual(await response.json(), { error: "Path not allowed" });
});

test("unknown endpoints return 404 and preflight returns 204", async () => {
  const unknown = await call("/v1/does-not-exist");
  assert.equal(unknown.response.status, 404);
  const preflight = await call("/v1/health", { method: "OPTIONS" });
  assert.equal(preflight.response.status, 204);
  assert.equal(preflight.response.headers.get("Access-Control-Allow-Origin"), "*");
});


function jsonResponseForFixture(value) {
  return new Response(JSON.stringify(value), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
}

function createLookupFixtures() {
  const assetKey = "uuid:11111111-2222-3333-4444-555555555555";
  const asset = {
    asset_key: assetKey,
    uuid: "11111111-2222-3333-4444-555555555555",
    short_id: "777",
    asset_filename: "sc/buildings.sc",
    stored_in_repository: true,
    storage_path: "attachment-assets/files/sc/buildings.sc",
    sha256: "f".repeat(64),
  };
  const manifest = {
    source_apk_build_version: "19.32.4",
    source_apk_sha256: "a".repeat(64),
    chunks: {
      by_global_id: [
        { path: "by-global-id/part-0001.json", record_count: 1 },
        { path: "by-global-id/part-0002.json", record_count: 0 },
      ],
      by_short_id: [{ path: "by-short-id/part-0001.json", record_count: 1 }],
      by_uuid: [{ path: "by-uuid/part-0001.json", record_count: 1 }],
      by_path: [{ path: "by-path/part-0001.json", record_count: 1 }],
    },
    asset_key_index_path: "asset-key-index.json",
  };
  const fixtures = new Map([
    ["/data/generated/19.32.2/asset-map/manifest.json", manifest],
    ["/data/generated/19.32.2/asset-map/by-global-id/part-0001.json", {
      items: [{
        global_id: "1000008",
        entities: [{
          global_id: "1000008",
          table: "logic/buildings",
          source_file: "logic/buildings.csv",
          source_row_index: 295,
          name: "Cannon",
          asset_references: [
            { field: "SWF", value: "sc/buildings.sc", status: "matched", asset_keys: [assetKey] },
            { field: "MissingExport", value: "unknown_export", status: "unresolved", asset_keys: [] },
          ],
        }],
      }],
    }],
    ["/data/generated/19.32.2/asset-map/by-global-id/part-0002.json", { items: [] }],
    ["/data/generated/19.32.2/asset-map/by-short-id/part-0001.json", {
      items: [{ short_id: "777", asset_keys: [assetKey], asset_filenames: ["sc/buildings.sc"] }],
    }],
    ["/data/generated/19.32.2/asset-map/by-uuid/part-0001.json", {
      items: [{ uuid: asset.uuid, asset_keys: [assetKey] }],
    }],
    ["/data/generated/19.32.2/asset-map/by-path/part-0001.json", {
      items: [{ path: "sc/buildings.sc", asset_keys: [assetKey] }],
    }],
    ["/data/generated/19.32.2/asset-map/asset-key-index.json", {
      items: { [assetKey]: { chunk_path: "assets/part-0001.json", record_index: 0 } },
    }],
    ["/data/generated/19.32.2/asset-map/assets/part-0001.json", { assets: [asset] }],
  ]);
  return { assetKey, asset, fixtures };
}

function fixturePath(url) {
  return new URL(String(url)).pathname.replace("/HUY-HOA/Clash-of-Clans-ID/main", "");
}

test("exact GlobalID lookup returns source references and the exact located asset record", async () => {
  const { asset, fixtures } = createLookupFixtures();
  const requested = [];
  globalThis.fetch = async (url) => {
    const path = fixturePath(url);
    requested.push(path);
    if (!fixtures.has(path)) return new Response("not found", { status: 404 });
    return jsonResponseForFixture(fixtures.get(path));
  };

  const { response } = await call("/v1/lookup/asset?type=global_id&value=1000008&version=19.32.2");
  const body = await response.json();
  assert.equal(response.status, 200);
  assert.equal(body.exact_match_only, true);
  assert.equal(body.query.type, "global_id");
  assert.equal(body.matched_index_records, 1);
  assert.equal(body.references.length, 2);
  assert.equal(body.references[0].status, "matched");
  assert.equal(body.references[1].status, "unresolved");
  assert.equal(body.asset_records_found, 1);
  assert.equal(body.assets[0].asset_key, asset.asset_key);
  assert.ok(requested.includes("/data/generated/19.32.2/asset-map/by-global-id/part-0002.json"));
  assert.ok(requested.includes("/data/generated/19.32.2/asset-map/asset-key-index.json"));
});

test("ShortID, UUID and path lookups use their own exact namespace indexes", async () => {
  const { fixtures, asset } = createLookupFixtures();
  globalThis.fetch = async (url) => {
    const path = fixturePath(url);
    if (!fixtures.has(path)) return new Response("not found", { status: 404 });
    return jsonResponseForFixture(fixtures.get(path));
  };

  for (const query of [
    "type=short_id&value=777",
    "type=uuid&value=" + asset.uuid.toUpperCase(),
    "type=path&value=%2Fassets%2Fsc%2Fbuildings.sc",
  ]) {
    const { response } = await call("/v1/lookup/asset?" + query + "&version=19.32.2");
    const body = await response.json();
    assert.equal(response.status, 200, query);
    assert.equal(body.asset_records_found, 1, query);
    assert.equal(body.assets[0].asset_key, asset.asset_key, query);
  }
});

test("lookup validates namespace, key format and version before fetching", async () => {
  globalThis.fetch = async () => {
    throw new Error("Invalid requests must not fetch the archive");
  };
  const invalidType = await call("/v1/lookup/asset?type=tid&value=TID_BUILDING_CANNON&version=19.32.2");
  assert.equal(invalidType.response.status, 400);
  const invalidGlobalId = await call("/v1/lookup/asset?type=global_id&value=../1000008&version=19.32.2");
  assert.equal(invalidGlobalId.response.status, 400);
  const invalidVersion = await call("/v1/lookup/asset?type=uuid&value=11111111-2222-3333-4444-555555555555&version=latest");
  assert.equal(invalidVersion.response.status, 400);
});

test("lookup returns a clear not-found response for an absent exact key", async () => {
  const { fixtures } = createLookupFixtures();
  globalThis.fetch = async (url) => {
    const path = fixturePath(url);
    if (path.endsWith("by-short-id/part-0001.json")) {
      return jsonResponseForFixture({ items: [] });
    }
    if (!fixtures.has(path)) return new Response("not found", { status: 404 });
    return jsonResponseForFixture(fixtures.get(path));
  };
  const { response } = await call("/v1/lookup/asset?type=short_id&value=999&version=19.32.2");
  assert.equal(response.status, 404);
  assert.equal((await response.json()).matched_index_records, 0);
});
