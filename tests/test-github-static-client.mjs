import test from "node:test";
import assert from "node:assert/strict";
import { GitHubStaticArchiveClient } from "../integrations/javascript/coc-id-archive.mjs";

const VERSION = "19.32.2";
const BASE = "https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main/";
const key = "uuid:11111111-2222-3333-4444-555555555555";

function jsonResponse(value) {
  return new Response(JSON.stringify(value), {
    status: 200,
    headers: { "content-type": "application/json" },
  });
}

function fixtureFetch() {
  const calls = [];
  const payloads = new Map([
    [BASE + "data/latest.json", {
      schema_version: 1,
      updated_at_utc: "2026-12-23T00:00:00Z",
      active_catalog: {
        game_data_version: VERSION,
        source_apk_build_version: "19.32.4",
        source_apk_sha256: "a".repeat(64),
        coverage_status: "partial",
        counts: { game_asset_references: 14170 },
      },
    }],
    [BASE + `data/generated/${VERSION}/global-id-index/manifest.json`, {
      unique_global_id_count: 1,
      chunks: [{ path: "global-id-index/part-0001.json", id_count: 1 }],
    }],
    [BASE + `data/generated/${VERSION}/global-id-index/part-0001.json`, {
      ids: [{
        global_id: "1000001",
        references: [{
          source_type: "csv",
          source_file: "logic/buildings.csv",
          table: "logic/buildings",
          row_index: 3,
          name: "Town Hall",
          text_id: "TID_BUILDING_TOWN_HALL",
        }],
      }],
    }],
    [BASE + `data/generated/${VERSION}/asset-map/manifest.json`, {
      asset_key_index_path: "asset-key-index.json",
      chunks: {
        by_global_id: [{ path: "by-global-id/part-0001.json", record_count: 1 }],
        by_short_id: [{ path: "by-short-id/part-0001.json", record_count: 1 }],
      },
    }],
    [BASE + `data/generated/${VERSION}/asset-map/by-global-id/part-0001.json`, {
      items: [{
        global_id: "1000001",
        entities: [{
          table: "logic/buildings",
          name: "Town Hall",
          source_row_index: 3,
          asset_references: [
            { field: "SWF", value: "sc/buildings.sc", status: "matched", asset_keys: [key] },
            { field: "ExportNameBase", value: "townhall_base", status: "unresolved", asset_keys: [] },
          ],
        }],
      }],
    }],
    [BASE + `data/generated/${VERSION}/asset-map/asset-key-index.json`, {
      record_count: 1,
      items: { [key]: { chunk_path: "assets/part-0001.json", record_index: 0 } },
    }],
    [BASE + `data/generated/${VERSION}/asset-map/assets/part-0001.json`, {
      assets: [{
        asset_key: key,
        stored_in_repository: true,
        storage_path: "attachment-assets/files/sc/buildings.sc",
        sha256: "b".repeat(64),
        asset_filename: "sc/buildings.sc",
      }],
    }],
    [BASE + `data/generated/${VERSION}/app-entity-index/manifest.json`, {
      categories: {
        buildings: {
          chunks: [{ path: "app-entity-index/buildings/part-0001.json", count: 1 }],
        },
      },
    }],
    [BASE + `data/generated/${VERSION}/app-entity-index/buildings/part-0001.json`, {
      items: [{
        category: "buildings",
        name: "Town Hall",
        global_id: "1000001",
        tid: "TID_BUILDING_TOWN_HALL",
      }],
    }],
    [BASE + `data/generated/${VERSION}/asset-map/by-short-id/part-0001.json`, {
      items: [{
        short_id: "3788967",
        asset_keys: [key],
      }],
    }],
  ]);

  const fetchImpl = async (url) => {
    calls.push(String(url));
    if (!payloads.has(String(url))) return new Response("not found", { status: 404 });
    return jsonResponse(payloads.get(String(url)));
  };
  fetchImpl.calls = calls;
  return fetchImpl;
}

test("resolves latest catalog pointer from GitHub", async () => {
  const fetchImpl = fixtureFetch();
  const client = new GitHubStaticArchiveClient({ fetchImpl });
  const catalog = await client.getCatalogInfo();

  assert.equal(catalog.gameDataVersion, VERSION);
  assert.equal(catalog.sourceApkBuildVersion, "19.32.4");
  assert.equal(catalog.coverageStatus, "partial");
});

test("searches the APK-derived GlobalID index by ID, name and TID", async () => {
  const client = new GitHubStaticArchiveClient({ fetchImpl: fixtureFetch() });

  const byId = await client.searchGlobalIds("1000001");
  assert.equal(byId.totalMatches, 1);
  assert.equal(byId.results[0].globalId, "1000001");
  assert.equal(byId.results[0].exactGlobalId, true);

  const byName = await client.searchGlobalIds("town hall");
  assert.equal(byName.results[0].references[0].name, "Town Hall");

  const byTid = await client.searchGlobalIds("TID_BUILDING_TOWN_HALL");
  assert.equal(byTid.results[0].globalId, "1000001");
});

test("resolves an exact GlobalID and retains unresolved asset references", async () => {
  const fetchImpl = fixtureFetch();
  const client = new GitHubStaticArchiveClient({ fetchImpl });
  const result = await client.lookupGlobalId("1000001");

  assert.equal(result.found, true);
  assert.equal(result.globalIdRecord.references[0].name, "Town Hall");
  assert.equal(result.references.length, 2);
  assert.equal(result.unresolvedReferences.length, 1);
  assert.equal(result.assets.length, 1);
  assert.equal(result.assets[0].asset_key, key);
  assert.equal(result.assets[0].stored_in_repository, true);
  assert.ok(fetchImpl.calls.every((url) => !url.includes("workers.dev")));
});

test("searches one app entity category without loading other categories", async () => {
  const client = new GitHubStaticArchiveClient({ fetchImpl: fixtureFetch() });
  const results = await client.searchCategory("buildings", "Town Hall");
  assert.equal(results.totalMatches, 1);
  assert.equal(results.results[0].global_id, "1000001");
  assert.equal(results.results[0].name, "Town Hall");
});

test("uses a separate ShortID namespace for asset reverse lookup", async () => {
  const client = new GitHubStaticArchiveClient({ fetchImpl: fixtureFetch() });
  const result = await client.lookupAssetIdentifier("short_id", "3788967");

  assert.equal(result.found, true);
  assert.equal(result.matches[0].short_id, "3788967");
  assert.equal(result.assets[0].asset_key, key);
});

test("rejects unsafe paths and invalid identifier namespaces", async () => {
  const client = new GitHubStaticArchiveClient({ fetchImpl: fixtureFetch() });
  await assert.rejects(() => client.readCatalogJson("../secrets.json"), /Unsafe relative catalog path/);
  await assert.rejects(() => client.lookupAssetIdentifier("global_id", "1000001"), /namespace must be/);
  await assert.rejects(() => client.lookupGlobalId("town-hall"), /decimal digits only/);
});
