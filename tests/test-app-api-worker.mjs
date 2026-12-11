import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const WORKER_PATH = path.join(ROOT, "cloudflare", "workers", "coc-id-lio-api", "src", "index.js");
const SOURCE_PREFIX = "/HUY-HOA/Clash-of-Clans-ID/main/";

async function createRuntime() {
  let source = await readFile(WORKER_PATH, "utf8");
  assert.match(source, /export default\s*\{/);
  source = source.replace("export default {", "globalThis.__worker = {");

  const kv = new Map();
  const d1Rows = new Map();
  const fetches = [];
  const waitUntilTasks = [];

  const env = {
    COC_ID_CACHE: {
      async get(key) {
        return kv.has(key) ? kv.get(key) : null;
      },
      async put(key, value) {
        kv.set(key, String(value));
      }
    },
    DB: {
      prepare(sql) {
        return {
          bind(...values) {
            return {
              async run() {
                if (sql.includes("INSERT INTO catalog_versions")) {
                  d1Rows.set(String(values[0]), {
                    game_data_version: String(values[0]),
                    source_apk_build_version: String(values[1]),
                    source_apk_sha256: String(values[2]),
                    updated_at_utc: String(values[3]),
                    coverage_status: String(values[4])
                  });
                  return { success: true };
                }
                return { success: true };
              }
            };
          },
          async first() {
            return { ok: 1 };
          },
          async all() {
            return { results: Array.from(d1Rows.values()) };
          }
        };
      }
    }
  };

  async function mockFetch(input, init = {}) {
    const url = new URL(typeof input === "string" ? input : input.url);
    fetches.push(url.href);
    if (!url.pathname.startsWith(SOURCE_PREFIX)) {
      return new Response("Unknown mock origin", { status: 502 });
    }
    const relative = decodeURIComponent(url.pathname.slice(SOURCE_PREFIX.length));
    const filePath = path.resolve(ROOT, relative);
    if (!filePath.startsWith(ROOT + path.sep)) {
      return new Response("Path rejected by test fixture", { status: 400 });
    }
    try {
      const bytes = await readFile(filePath);
      const type = relative.endsWith(".json") ? "application/json; charset=utf-8" : "application/octet-stream";
      return new Response(bytes, {
        status: 200,
        headers: { "Content-Type": type }
      });
    } catch {
      return new Response("Fixture not found: " + relative, { status: 404 });
    }
  }

  const context = {
    fetch: mockFetch,
    URL,
    Request,
    Response,
    Headers,
    console,
    crypto: globalThis.crypto
  };
  vm.runInNewContext(source, context, { filename: WORKER_PATH });
  const worker = context.__worker;
  assert.ok(worker && typeof worker.fetch === "function", "Worker fetch handler was not loaded");

  async function dispatch(pathname, init = {}) {
    const ctx = {
      waitUntil(promise) {
        waitUntilTasks.push(Promise.resolve(promise));
      }
    };
    const response = await worker.fetch(
      new Request("https://coc-id-lio-api.test" + pathname, init),
      env,
      ctx
    );
    const pending = waitUntilTasks.splice(0);
    if (pending.length) await Promise.allSettled(pending);
    return response;
  }

  return { dispatch, fetches, kv, d1Rows };
}

test("health endpoint reports available KV and D1", async () => {
  const runtime = await createRuntime();
  const response = await runtime.dispatch("/v1/health");
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.status, "ok");
  assert.equal(body.kv, "ok");
  assert.equal(body.d1, "ok");
  assert.ok(body.capabilities.includes("asset-identifier-lookup"));
  assert.ok(body.capabilities.includes("tid-localization-lookup"));
});

test("search finds Town Hall using the real versioned GlobalID catalog", async () => {
  const runtime = await createRuntime();
  const response = await runtime.dispatch("/v1/search/global-ids?q=Town%20Hall&limit=80");
  assert.equal(response.status, 200);
  assert.equal(response.headers.get("Access-Control-Allow-Origin"), "*");
  const body = await response.json();
  assert.equal(body.catalog.game_data_version, "19.32.2");
  assert.ok(body.total_matches > 0);
  assert.ok(body.results.some(record =>
    String(record.global_id) === "1000001" &&
    (record.references || []).some(ref => ref.name === "Town Hall")
  ));
});

test("one-call GlobalID lookup returns source provenance and preserves catalog version", async () => {
  const runtime = await createRuntime();
  const response = await runtime.dispatch("/v1/lookup/global-id?value=1000001");
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.catalog.game_data_version, "19.32.2");
  assert.equal(body.found, true);
  assert.equal(body.query.value, "1000001");
  assert.ok(body.global_id_record.references.some(ref => ref.name === "Town Hall"));
  assert.ok(Array.isArray(body.references));
  assert.ok(Array.isArray(body.unresolved_references));
  assert.ok(Array.isArray(body.assets));
  assert.equal(body.counts.asset_records, body.assets.length);
});

test("search responses are cached and do not re-read the raw ID chunks", async () => {
  const runtime = await createRuntime();
  const first = await runtime.dispatch("/v1/search/global-ids?q=Town%20Hall&limit=10");
  assert.equal(first.status, 200);
  const firstFetchCount = runtime.fetches.length;
  const second = await runtime.dispatch("/v1/search/global-ids?q=Town%20Hall&limit=10");
  assert.equal(second.status, 200);
  assert.equal(runtime.fetches.length, firstFetchCount);
  assert.ok(runtime.kv.has("search:v1:19.32.2:town%20hall:10"));
});

test("latest catalog endpoint records version history in D1", async () => {
  const runtime = await createRuntime();
  const response = await runtime.dispatch("/v1/catalog/latest");
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.active_catalog.game_data_version, "19.32.2");
  assert.ok(runtime.d1Rows.has("19.32.2"));
});

test("invalid IDs and write methods are rejected", async () => {
  const runtime = await createRuntime();
  const invalid = await runtime.dispatch("/v1/lookup/global-id?value=abc");
  assert.equal(invalid.status, 400);
  const post = await runtime.dispatch("/v1/lookup/global-id?value=1000001", { method: "POST" });
  assert.equal(post.status, 405);
  assert.equal(post.headers.get("Allow"), "GET, HEAD, OPTIONS");
});

test("OPTIONS and path traversal behavior follow the read-only contract", async () => {
  const runtime = await createRuntime();
  const options = await runtime.dispatch("/v1/lookup/global-id?value=1000001", { method: "OPTIONS" });
  assert.equal(options.status, 204);
  const invalidPath = await runtime.dispatch("/data/generated/19.32.2/../../README.md");
  assert.equal(invalidPath.status, 400);
});

test("ShortID lookup resolves the exact asset-map record and binary metadata", async () => {
  const runtime = await createRuntime();
  const response = await runtime.dispatch(
    "/v1/lookup/asset-identifier?namespace=short_id&value=3788967"
  );
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.query.namespace, "short_id");
  assert.equal(body.query.value, "3788967");
  assert.equal(body.found, true);
  assert.equal(body.matched_index_record.short_id, "3788967");
  assert.ok(body.assets.length > 0);
  assert.ok(body.assets.every(asset => asset.asset_key));
});

test("UUID lookup resolves only the exact UUID namespace", async () => {
  const runtime = await createRuntime();
  const uuid = "1a94981f-0244-3a4c-c2af-c19c01806abd";
  const response = await runtime.dispatch(
    "/v1/lookup/asset-identifier?namespace=uuid&value=" + uuid
  );
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.query.namespace, "uuid");
  assert.equal(body.query.value, uuid);
  assert.equal(body.found, true);
  assert.equal(body.matched_index_record.uuid, uuid);
  assert.ok(body.assets.some(asset => asset.asset_key === "uuid:" + uuid));
});

test("asset identifier lookup rejects namespace confusion and unsafe paths", async () => {
  const runtime = await createRuntime();
  const wrongNamespace = await runtime.dispatch(
    "/v1/lookup/asset-identifier?namespace=global_id&value=1000001"
  );
  assert.equal(wrongNamespace.status, 400);

  const unsafePath = await runtime.dispatch(
    "/v1/lookup/asset-identifier?namespace=path&value=..%2Fprivate.txt"
  );
  assert.equal(unsafePath.status, 400);

  const invalidShortId = await runtime.dispatch(
    "/v1/lookup/asset-identifier?namespace=short_id&value=not-a-number"
  );
  assert.equal(invalidShortId.status, 400);
});

test("asset path lookup follows the exact by-path index to stored asset records", async () => {
  const runtime = await createRuntime();
  const response = await runtime.dispatch(
    "/v1/lookup/asset-identifier?namespace=path&value=sc%2Fbuildings.sc"
  );
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.query.namespace, "path");
  assert.equal(body.query.value, "sc/buildings.sc");
  assert.equal(body.found, true);
  assert.equal(body.matched_index_record.path, "sc/buildings.sc");
  assert.ok(body.assets.some(asset =>
    asset.asset_key === "uuid:4b18244b-4080-fcdd-00cb-8a4990dfdfd8"
  ));
});

test("UUID asset lookup normalizes hexadecimal letter case", async () => {
  const runtime = await createRuntime();
  const uuid = "1A94981F-0244-3A4C-C2AF-C19C01806ABD";
  const response = await runtime.dispatch(
    "/v1/lookup/asset-identifier?namespace=uuid&value=" + uuid
  );
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.query.value, uuid.toLowerCase());
  assert.equal(body.found, true);
});

test("Vietnamese localization lookup returns the exact TID, text and source row", async () => {
  const runtime = await createRuntime();
  const response = await runtime.dispatch(
    "/v1/lookup/localization?tid=TID_BUILDING_CANNON&language=vi"
  );
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.catalog.game_data_version, "19.32.2");
  assert.equal(body.query.type, "TID");
  assert.equal(body.query.value, "TID_BUILDING_CANNON");
  assert.equal(body.query.language, "vi");
  assert.equal(body.found, true);
  assert.equal(body.translations[0].text, "Đại bác");
  assert.equal(body.translations[0].source_row_index, 18);
  assert.equal(body.translations[0].source_file, "localization/vi.csv");
});

test("English localization lookup maps en to the source texts table", async () => {
  const runtime = await createRuntime();
  const response = await runtime.dispatch(
    "/v1/lookup/localization?tid=TID_BUILDING_CANNON&language=en"
  );
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.found, true);
  assert.equal(body.translations[0].language, "en");
  assert.equal(body.translations[0].table, "localization/texts");
  assert.equal(body.translations[0].text, "Cannon");
});

test("localization lookup rejects invalid TIDs and unsupported languages", async () => {
  const runtime = await createRuntime();
  const badTid = await runtime.dispatch(
    "/v1/lookup/localization?tid=..%2Fprivate&language=vi"
  );
  assert.equal(badTid.status, 400);
  const unsupported = await runtime.dispatch(
    "/v1/lookup/localization?tid=TID_BUILDING_CANNON&language=zz"
  );
  assert.equal(unsupported.status, 400);
  const payload = await unsupported.json();
  assert.ok(payload.available_languages.includes("vi"));
});
