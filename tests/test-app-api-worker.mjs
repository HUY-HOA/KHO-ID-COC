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
  assert.ok(body.capabilities.includes("game-entity-search"));
  assert.ok(body.capabilities.includes("game-entity-lookup"));
  assert.ok(body.capabilities.includes("game-3d-asset-lookup"));
  assert.deepEqual(body.entity_categories, [
    "buildings", "defenses", "troops", "heroes", "spells", "traps", "pets",
    "hero_equipment", "guardians", "squads",
    "capital_buildings", "capital_troops", "capital_spells", "capital_traps",
    "capital_districts", "capital_squads", "obstacles", "capital_obstacles",
    "scenery", "skins", "village_objects", "capital_village_objects",
    "apprentices", "seasonal_defenses", "seasonal_defense_archetypes", "mini_levels"
  ]);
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

test("game entity search finds troop records by name and source identifiers", async () => {
  const runtime = await createRuntime();
  const response = await runtime.dispatch(
    "/v1/search/game-entities?q=Barbarian&category=troops&limit=10"
  );
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.catalog.game_data_version, "19.32.2");
  assert.equal(body.query.category, "troops");
  assert.ok(body.total_matches > 0);
  assert.equal(body.results[0].name, "Barbarian");
  assert.equal(body.results[0].global_id, "4000000");
  assert.equal(body.results[0].tid, "TID_BARBARIAN");
  assert.equal(body.results[0].level_count, 14);
});

test("game entity lookup returns every source level and exact combat statistics", async () => {
  const runtime = await createRuntime();
  const response = await runtime.dispatch(
    "/v1/lookup/game-entity?value=4000000&category=troops"
  );
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.found, true);
  assert.equal(body.ambiguous, false);
  assert.equal(body.entity.name, "Barbarian");
  assert.equal(body.entity.source_file, "logic/characters.csv");
  assert.equal(body.entity.source_row_index, 3);
  assert.equal(body.entity.level_count, 14);
  const level1 = body.entity.levels.find(level => level.level === "1");
  assert.equal(level1.source_row_index, 3);
  assert.equal(level1.fields.Hitpoints, "45");
  assert.equal(level1.fields.DPS, "9");
  assert.equal(level1.fields.AttackSpeed, "1000");
  assert.equal(level1.fields.AttackRange, "40");
  assert.equal(typeof level1.fields.AttackSpeed, "string");
});

test("game entity lookup resolves hero and spell profiles by exact TID", async () => {
  const runtime = await createRuntime();
  const heroResponse = await runtime.dispatch(
    "/v1/lookup/game-entity?value=TID_BARBARIAN_KING&category=heroes"
  );
  assert.equal(heroResponse.status, 200);
  const heroBody = await heroResponse.json();
  assert.equal(heroBody.found, true, JSON.stringify(heroBody));
  assert.equal(heroBody.match_count, 1, JSON.stringify(heroBody.matches));
  assert.equal(heroBody.matches[0].name, "Barbarian King");
  assert.equal(heroBody.entity.name, "Barbarian King");
  assert.ok(heroBody.entity.level_count > 1);
  assert.equal(heroBody.entity.levels[0].fields.TID, "TID_BARBARIAN_KING");

  const spellResponse = await runtime.dispatch(
    "/v1/lookup/game-entity?value=26000000&category=spells"
  );
  assert.equal(spellResponse.status, 200);
  const spellBody = await spellResponse.json();
  assert.equal(spellBody.entity.name, "Lightning");
  assert.equal(spellBody.entity.levels[0].fields.Damage, "150");
});

test("Hero Equipment profiles preserve source levels and reused TIDs stay explicitly ambiguous", async () => {
  const runtime = await createRuntime();
  const ambiguousResponse = await runtime.dispatch(
    "/v1/lookup/game-entity?value=TID_GEAR_TITLE_BARBARIAN_CROWN&category=hero_equipment"
  );
  assert.equal(ambiguousResponse.status, 200);
  const ambiguousBody = await ambiguousResponse.json();
  assert.equal(ambiguousBody.found, true);
  assert.equal(ambiguousBody.ambiguous, true);
  assert.ok(ambiguousBody.match_count > 1);
  assert.equal(ambiguousBody.entity, null);

  const response = await runtime.dispatch(
    "/v1/lookup/game-entity?value=Barbarian%20Puppet&category=hero_equipment"
  );
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.found, true);
  assert.equal(body.ambiguous, false);
  assert.equal(body.entity.name, "Barbarian Puppet");
  assert.equal(body.entity.source_table, "logic/character_items");
  assert.equal(body.entity.source_file, "logic/character_items.csv");
  assert.equal(body.entity.levels[0].level, "1");
  assert.equal(body.entity.levels[0].level_field, "Level");
  assert.equal(body.entity.levels[0].row_kind, "level");
  assert.equal(body.entity.levels[0].fields.HitPoints, "309");
  assert.equal(body.entity.level_count, body.entity.source_row_count);
});

test("capital troop profiles recognize TroopLevel and resolve their exact source TID", async () => {
  const runtime = await createRuntime();
  const ambiguousResponse = await runtime.dispatch(
    "/v1/lookup/game-entity?value=TID_SUPER_BARBARIANS&category=capital_troops"
  );
  assert.equal(ambiguousResponse.status, 200);
  const ambiguousBody = await ambiguousResponse.json();
  assert.equal(ambiguousBody.found, true);
  assert.equal(ambiguousBody.ambiguous, false);
  assert.equal(ambiguousBody.entity.name, "Super Barbarian Squad");
  assert.equal(ambiguousBody.entity.levels[0].level_field, "TroopLevel");

  const response = await runtime.dispatch(
    "/v1/lookup/game-entity?value=Super%20Barbarian&category=capital_troops"
  );
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.found, true);
  assert.equal(body.ambiguous, false);
  assert.equal(body.entity.source_table, "logic/capital_characters");
  assert.equal(body.entity.levels[0].level, "1");
  assert.equal(body.entity.levels[0].level_field, "TroopLevel");
  assert.equal(body.entity.levels[0].row_kind, "level");
});

test("skin and obstacle profiles remain distinct from levelled combat entities", async () => {
  const runtime = await createRuntime();
  const skinResponse = await runtime.dispatch(
    "/v1/lookup/game-entity?value=52000000&category=skins"
  );
  assert.equal(skinResponse.status, 200);
  const skinBody = await skinResponse.json();
  assert.equal(skinBody.entity.name, "BarbarianKingDefault");
  assert.equal(skinBody.entity.level_count, 0);
  assert.equal(skinBody.entity.source_row_count, 1);
  assert.equal(skinBody.entity.levels[0].row_kind, "source_row");
  assert.equal(skinBody.entity.levels[0].level_field, null);

  const obstacleResponse = await runtime.dispatch(
    "/v1/lookup/game-entity?value=8000000&category=obstacles"
  );
  assert.equal(obstacleResponse.status, 200);
  const obstacleBody = await obstacleResponse.json();
  assert.equal(obstacleBody.entity.name, "Pine Tree");
  assert.equal(obstacleBody.entity.source_table, "logic/obstacles");
});

test("defense entity lookup returns defense class and all cannon levels", async () => {
  const runtime = await createRuntime();
  const response = await runtime.dispatch(
    "/v1/lookup/game-entity?value=1000008&category=defenses"
  );
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.entity.name, "Cannon");
  assert.equal(body.entity.global_id, "1000008");
  assert.equal(body.entity.building_class, "Defense");
  assert.equal(body.entity.level_count, 21);
  assert.equal(body.entity.levels[0].fields.BuildingClass, "Defense");
  assert.equal(body.entity.levels[0].fields.DPS, "7");
  assert.equal(body.entity.levels[0].fields.AttackSpeed, "800");
});

test("duplicate defense TID is explicitly ambiguous and never selects an unused row", async () => {
  const runtime = await createRuntime();
  const response = await runtime.dispatch(
    "/v1/lookup/game-entity?value=TID_BUILDING_CANNON&category=defenses"
  );
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.found, true);
  assert.equal(body.ambiguous, true);
  assert.ok(body.match_count > 1);
  assert.equal(body.entity, null);
  assert.ok(body.matches.some(item => item.global_id === "1000008" && item.name === "Cannon"));
});

test("reused Lightning TID is explicitly ambiguous across source spell rows", async () => {
  const runtime = await createRuntime();
  const response = await runtime.dispatch(
    "/v1/lookup/game-entity?value=TID_LIGHTNING_STORM&category=spells"
  );
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.found, true);
  assert.equal(body.ambiguous, true);
  assert.ok(body.match_count > 1);
  assert.equal(body.entity, null);
  assert.ok(body.matches.some(item => item.global_id === "26000000" && item.name === "Lightning"));
});

test("extended profiles resolve hero equipment, Capital Hall and mini-level records", async () => {
  const runtime = await createRuntime();

  const ambiguousEquipmentResponse = await runtime.dispatch(
    "/v1/lookup/game-entity?value=TID_GEAR_TITLE_BARBARIAN_CROWN&category=hero_equipment"
  );
  assert.equal(ambiguousEquipmentResponse.status, 200);
  const ambiguousEquipmentBody = await ambiguousEquipmentResponse.json();
  assert.equal(ambiguousEquipmentBody.found, true);
  assert.equal(ambiguousEquipmentBody.ambiguous, true);
  assert.ok(ambiguousEquipmentBody.match_count > 1);
  assert.equal(ambiguousEquipmentBody.entity, null);

  const equipmentResponse = await runtime.dispatch(
    "/v1/lookup/game-entity?value=Barbarian%20Puppet&category=hero_equipment"
  );
  assert.equal(equipmentResponse.status, 200);
  const equipmentBody = await equipmentResponse.json();
  assert.equal(equipmentBody.found, true, JSON.stringify(equipmentBody.matches));
  assert.equal(equipmentBody.ambiguous, false);
  assert.equal(equipmentBody.entity.name, "Barbarian Puppet");
  assert.equal(equipmentBody.entity.level_count, 18);
  assert.equal(equipmentBody.entity.levels[0].fields.UpgradeCosts, "120");
  assert.equal(equipmentBody.entity.levels[0].fields.UpgradeResources, "CommonOre");
  assert.equal(equipmentBody.entity.source_table, "logic/character_items");

  const capitalResponse = await runtime.dispatch(
    "/v1/lookup/game-entity?value=TID_CAPBUILD_CAPHQ&category=capital_buildings"
  );
  assert.equal(capitalResponse.status, 200);
  const capitalBody = await capitalResponse.json();
  assert.equal(capitalBody.found, true, JSON.stringify(capitalBody.matches));
  assert.equal(capitalBody.entity.name, "Capital Hall");
  assert.equal(capitalBody.entity.level_count, 10);
  assert.equal(capitalBody.entity.levels[0].fields.BuildResource, "CapitalResource");
  assert.equal(capitalBody.entity.levels[0].fields.Hitpoints, "10000");

  const miniResponse = await runtime.dispatch(
    "/v1/lookup/game-entity?value=Elixir%20Collector%20Mini%20Levels&category=mini_levels"
  );
  assert.equal(miniResponse.status, 200);
  const miniBody = await miniResponse.json();
  assert.equal(miniBody.found, true, JSON.stringify(miniBody.matches));
  assert.equal(miniBody.entity.level_count, 3);
  assert.equal(miniBody.entity.levels[0].fields.TargetBuilding, "Elixir Collector");
  assert.equal(miniBody.entity.levels[0].fields.ResourceMax, "16500");
});

test("seasonal defense entries preserve source rows without inventing levels", async () => {
  const runtime = await createRuntime();
  const response = await runtime.dispatch(
    "/v1/lookup/game-entity?value=Season1&category=seasonal_defenses"
  );
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.found, true, JSON.stringify(body.matches));
  assert.equal(body.entity.name, "Season1");
  assert.equal(body.entity.level_count, 0);
  assert.equal(body.entity.source_row_count, 3);
  assert.equal(body.entity.levels.length, 3);
  assert.equal(body.entity.levels[0].level, null);
  assert.equal(body.entity.levels[0].row_kind, "source_row");
  assert.equal(body.entity.levels[0].fields.Archetypes, "HookTower");
});

test("game entity endpoints validate category and report missing entities", async () => {
  const runtime = await createRuntime();
  const invalid = await runtime.dispatch(
    "/v1/search/game-entities?q=Barbarian&category=unknown"
  );
  assert.equal(invalid.status, 400);

  const missing = await runtime.dispatch(
    "/v1/lookup/game-entity?value=TID_DOES_NOT_EXIST&category=troops"
  );
  assert.equal(missing.status, 200);
  const body = await missing.json();
  assert.equal(body.found, false);
  assert.equal(body.entity, null);
  assert.equal(body.match_count, 0);
});

test("3D dependency lookup returns exact verified model and texture files for a GlobalID", async () => {
  const runtime = await createRuntime();
  const response = await runtime.dispatch("/v1/lookup/3d-assets?global_id=52000000");
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.found, true);
  assert.equal(body.entity_name, "BarbarianKingDefault");
  assert.equal(body.tid, "TID_BARBARIAN_KING");
  assert.equal(body.total_references, 4);
  assert.equal(body.stored_reference_count, 4);
  assert.equal(body.unique_stored_binary_count, 4);
  assert.equal(body.metadata_only_count, 0);
  assert.ok(body.references.some(item =>
    item.source_field === "Geometry" &&
    item.extension === ".glb" &&
    item.downloadable === true &&
    item.download_url === "/data/generated/19.32.2/3d-assets/sc3d/barbking_default_geo.glb" &&
    /^[0-9a-f]{64}$/.test(item.sha256)
  ));
  assert.ok(body.references.some(item => item.source_field === "NormalMap" && item.extension === ".sctx"));
});

test("3D dependency lookup keeps exact metadata-only links non-downloadable", async () => {
  const runtime = await createRuntime();
  const response = await runtime.dispatch("/v1/lookup/3d-assets?global_id=52000001");
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.found, true);
  assert.equal(body.entity_name, "BarbarianKingGladiator");
  assert.equal(body.metadata_only_count, 3);
  assert.equal(body.stored_reference_count, 0);
  assert.ok(body.references.every(item =>
    item.binary_status === "EXACT_METADATA_ONLY" &&
    item.downloadable === false &&
    item.download_url === null
  ));
});

test("3D dependency lookup validates numeric GlobalID input", async () => {
  const runtime = await createRuntime();
  const response = await runtime.dispatch("/v1/lookup/3d-assets?global_id=52000000x");
  assert.equal(response.status, 400);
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
