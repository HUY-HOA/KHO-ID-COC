import test from "node:test";
import assert from "node:assert/strict";
import { GitHubStaticArchiveClient } from "../integrations/javascript/coc-id-archive.mjs";

const VERSION = "19.32.2";
const key = "uuid:11111111-2222-3333-4444-555555555555";

function jsonResponse(value) {
  return new Response(JSON.stringify(value), {
    status: 200,
    headers: { "content-type": "application/json" },
  });
}

function fixtureFetch(ref = "main") {
  const base = `https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/${ref}/`;
  const calls = [];
  const payloads = new Map([
    [base + "data/latest.json", {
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
    [base + `data/generated/${VERSION}/global-id-index/manifest.json`, {
      unique_global_id_count: 1,
      chunks: [{ path: "global-id-index/part-0001.json", id_count: 1 }],
    }],
    [base + `data/generated/${VERSION}/global-id-index/part-0001.json`, {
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
    [base + `data/generated/${VERSION}/asset-map/manifest.json`, {
      asset_key_index_path: "asset-key-index.json",
      chunks: {
        by_global_id: [{ path: "by-global-id/part-0001.json", record_count: 1 }],
        by_short_id: [{ path: "by-short-id/part-0001.json", record_count: 1 }],
        by_uuid: [{ path: "by-uuid/part-0001.json", record_count: 1 }],
        by_path: [{ path: "by-path/part-0001.json", record_count: 1 }],
      },
    }],
    [base + `data/generated/${VERSION}/asset-map/by-global-id/part-0001.json`, {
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
    [base + `data/generated/${VERSION}/asset-map/asset-key-index.json`, {
      record_count: 1,
      items: { [key]: { chunk_path: "assets/part-0001.json", record_index: 0 } },
    }],
    [base + `data/generated/${VERSION}/asset-map/assets/part-0001.json`, {
      assets: [{
        asset_key: key,
        stored_in_repository: true,
        storage_path: "attachment-assets/files/sc/buildings.sc",
        sha256: "b".repeat(64),
        asset_filename: "sc/buildings.sc",
      }],
    }],
    [base + `data/generated/${VERSION}/tables/localization/vi.json`, {
      table: "localization/vi",
      source_file: "localization/vi.csv",
      headers: ["TID", "VI"],
      rows: [
        { _row_index: 18, TID: "TID_BUILDING_CANNON", VI: "Đại bác" },
      ],
    }],
    [base + `data/generated/${VERSION}/3d-assets/logic-3d-asset-links.json`, {
      catalog: { gameDataVersion: VERSION, sourceApkBuildVersion: "19.32.4" },
      references: [
        {
          identityStatus: "DIRECT_GLOBAL_ID",
          globalId: "1000001",
          entityName: "Town Hall",
          sourceTable: "logic/skins",
          sourceFile: "logic/skins.csv",
          sourceRowIndex: 3,
          sourceField: "Geometry",
          sourceValue: "sc3d/townhall.glb",
          assetUuid: "11111111-2222-3333-4444-555555555555",
          assetType: "SCW",
          assetFilename: "townhall.glb",
          storagePath: "3d-assets/sc3d/townhall.glb",
          manifestSha256: "c".repeat(64),
          manifestSizeBytes: 1024,
          binaryStatus: "STORED_SIZE_SHA256_VERIFIED",
          linkStatus: "EXACT_APK_LINK_AND_BINARY_VERIFIED",
        },
        {
          identityStatus: "DIRECT_GLOBAL_ID",
          globalId: "1000001",
          entityName: "Town Hall",
          sourceField: "NormalMap",
          sourceValue: "sc3d/townhall.sctx",
          binaryStatus: "EXACT_METADATA_ONLY",
          linkStatus: "EXACT_APK_METADATA_LINK",
        },
        {
          identityStatus: "CONTEXT_ONLY",
          globalId: "1000002",
          sourceField: "Geometry",
        },
      ],
    }],
    [base + `data/generated/${VERSION}/asset-map/by-uuid/part-0001.json`, {
      items: [{ uuid: "11111111-2222-3333-4444-555555555555", asset_keys: [key] }],
    }],
    [base + `data/generated/${VERSION}/asset-map/by-path/part-0001.json`, {
      items: [{ path: "sc/buildings.sc", asset_keys: [key] }],
    }],
    [base + `data/generated/${VERSION}/app-entity-index/manifest.json`, {
      categories: {
        buildings: {
          chunks: [{ path: "app-entity-index/buildings/part-0001.json", count: 1 }],
        },
      },
    }],
    [base + `data/generated/${VERSION}/app-entity-index/buildings/part-0001.json`, {
      items: [{
        category: "buildings",
        name: "Town Hall",
        global_id: "1000001",
        tid: "TID_BUILDING_TOWN_HALL",
      }],
    }],
    [base + `data/generated/${VERSION}/asset-map/by-short-id/part-0001.json`, {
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

test("retries transient GitHub Raw 503 responses before accepting the catalog", async () => {
  const underlyingFetch = fixtureFetch();
  let transientFailures = 0;
  const fetchImpl = async (url, options) => {
    if (String(url).endsWith("/data/latest.json") && transientFailures < 2) {
      transientFailures += 1;
      return new Response("temporary upstream unavailable", { status: 503 });
    }
    return underlyingFetch(url, options);
  };
  const client = new GitHubStaticArchiveClient({
    fetchImpl,
    maxRetries: 2,
    retryBaseDelayMs: 1,
  });

  const catalog = await client.getCatalogInfo();

  assert.equal(transientFailures, 2);
  assert.equal(catalog.gameDataVersion, VERSION);
});

test("pins raw GitHub requests to the requested immutable commit ref", async () => {
  const ref = "0123456789abcdef0123456789abcdef01234567";
  const fetchImpl = fixtureFetch(ref);
  const client = new GitHubStaticArchiveClient({ ref, fetchImpl });

  const catalog = await client.getCatalogInfo();

  assert.equal(catalog.gameDataVersion, VERSION);
  assert.equal(fetchImpl.calls.length, 1);
  assert.equal(
    fetchImpl.calls[0],
    `https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/${ref}/data/latest.json`
  );
});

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

test("returns exact APK localization without fallback", async () => {
  const client = new GitHubStaticArchiveClient({ fetchImpl: fixtureFetch() });
  const result = await client.lookupLocalization("TID_BUILDING_CANNON", "vi");

  assert.equal(result.found, true);
  assert.equal(result.translations.length, 1);
  assert.equal(result.translations[0].text, "Đại bác");
  assert.equal(result.translations[0].source_row_index, 18);
  assert.equal(result.translations[0].source_file, "localization/vi.csv");
});

test("returns only direct GlobalID 3D references and preserves metadata-only status", async () => {
  const client = new GitHubStaticArchiveClient({ fetchImpl: fixtureFetch() });
  const result = await client.lookup3dAssets("1000001");

  assert.equal(result.total_references, 2);
  assert.equal(result.stored_reference_count, 1);
  assert.equal(result.metadata_only_count, 1);
  assert.equal(result.references[0].downloadable, true);
  assert.match(result.references[0].download_url, /data\/generated\/.*3d-assets\/sc3d/);
  assert.equal(result.references[1].downloadable, false);
  assert.equal(result.references[1].download_url, null);
});

test("uses a separate ShortID namespace for asset reverse lookup", async () => {
  const client = new GitHubStaticArchiveClient({ fetchImpl: fixtureFetch() });
  const result = await client.lookupAssetIdentifier("short_id", "3788967");

  assert.equal(result.found, true);
  assert.equal(result.matches[0].short_id, "3788967");
  assert.equal(result.assets[0].asset_key, key);
});

test("uses exact independent UUID and asset-path indexes", async () => {
  const client = new GitHubStaticArchiveClient({ fetchImpl: fixtureFetch() });
  const uuid = await client.lookupAssetIdentifier("uuid", "11111111-2222-3333-4444-555555555555");
  const path = await client.lookupAssetIdentifier("path", "sc/buildings.sc");

  assert.equal(uuid.found, true);
  assert.equal(uuid.matches[0].uuid, "11111111-2222-3333-4444-555555555555");
  assert.equal(path.found, true);
  assert.equal(path.matches[0].path, "sc/buildings.sc");
});

test("rejects unsafe paths and invalid identifier namespaces", async () => {
  const client = new GitHubStaticArchiveClient({ fetchImpl: fixtureFetch() });
  await assert.rejects(() => client.readCatalogJson("../secrets.json"), /Unsafe relative catalog path/);
  await assert.rejects(() => client.lookupAssetIdentifier("global_id", "1000001"), /namespace must be/);
  await assert.rejects(() => client.lookupGlobalId("town-hall"), /decimal digits only/);
});
