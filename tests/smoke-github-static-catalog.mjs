import assert from "node:assert/strict";
import { GitHubStaticArchiveClient } from "../integrations/javascript/coc-id-archive.mjs";

const catalogRef = process.env.COC_CATALOG_REF || "main";
assert.ok(
  catalogRef === "main" || /^[a-f0-9]{40}$/i.test(catalogRef),
  "COC_CATALOG_REF must be main or an immutable 40-character commit SHA"
);
const origin = `https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/${catalogRef}/`;
const shaPattern = /^[a-f0-9]{64}$/i;

async function fetchJson(path) {
  const url = origin + path.split("/").map(encodeURIComponent).join("/");
  let response = null;
  let lastError = null;

  for (let attempt = 0; attempt < 4; attempt += 1) {
    try {
      response = await fetch(url, { headers: { Accept: "application/json" } });
      if (
        response.ok ||
        ![408, 425, 429, 500, 502, 503, 504].includes(response.status) ||
        attempt === 3
      ) {
        break;
      }
    } catch (error) {
      lastError = error;
      if (attempt === 3) throw error;
    }
    await new Promise((resolve) => setTimeout(resolve, 250 * (2 ** attempt)));
  }

  if (!response) throw lastError || new Error("GitHub Raw request failed for " + path);
  assert.equal(response.status, 200, "GitHub raw request failed for " + path);
  const allowOrigin = response.headers.get("access-control-allow-origin");
  assert.ok(
    allowOrigin === "*" || allowOrigin === "https://example.com",
    "GitHub raw response did not allow cross-origin browser reads for " + path
  );
  return response.json();
}

const latest = await fetchJson("data/latest.json");
const active = latest.active_catalog;
assert.ok(active, "latest pointer must contain active_catalog");
assert.match(active.game_data_version, /^[0-9]+\.[0-9]+\.[0-9]+$/);

const root = "data/generated/" + active.game_data_version + "/";
const [globalManifest, assetMap] = await Promise.all([
  fetchJson(root + "global-id-index/manifest.json"),
  fetchJson(root + "asset-map/manifest.json"),
]);

assert.equal(globalManifest.game_version, active.game_data_version);
assert.equal(assetMap.game_data_version, active.game_data_version);
assert.ok(globalManifest.unique_global_id_count > 0);
assert.ok(assetMap.asset_key_index_path);
assert.ok(assetMap.chunks.by_global_id.length > 0);
assert.equal(
  assetMap.game_asset_reference_matched_count +
    assetMap.game_asset_reference_unresolved_count,
  assetMap.game_asset_reference_count
);

const client = new GitHubStaticArchiveClient({ ref: catalogRef });
const catalog = await client.getCatalogInfo();
assert.equal(catalog.gameDataVersion, active.game_data_version);

const namedSearch = await client.searchGlobalIds("Town Hall", { limit: 10 });
assert.ok(namedSearch.results.some((item) => item.references.some((reference) => /town hall/i.test(reference.name || ""))));
const entitySearch = await client.searchCategory("buildings", "Town Hall", { limit: 10 });
assert.ok(entitySearch.results.length > 0);
const search = await client.searchGlobalIds("1000001", { limit: 5 });
assert.ok(search.results.some((item) => item.globalId === "1000001"));

const shortIdLookup = await client.lookupAssetIdentifier("short_id", "3788967");
assert.equal(shortIdLookup.found, true);
const uuidLookup = await client.lookupAssetIdentifier("uuid", "1a94981f-0244-3a4c-c2af-c19c01806abd");
assert.equal(uuidLookup.found, true);
const pathLookup = await client.lookupAssetIdentifier("path", "sc/buildings.sc");
assert.equal(pathLookup.found, true);

const detail = await client.lookupGlobalId("1000001");
assert.equal(detail.found, true);
assert.equal(detail.globalId, "1000001");
assert.ok(detail.globalIdRecord.references.length > 0);

assert.ok(detail.assets.length > 0, "Town Hall lookup should resolve its real asset-map records");
const localization = await client.lookupLocalization("TID_BUILDING_CANNON", "vi");
assert.equal(localization.found, true);
assert.equal(localization.translations[0]?.text, "Đại bác");
const threeD = await client.lookup3dAssets("52000000");
assert.ok(threeD.total_references > 0, "3D report should contain exact direct refs for GlobalID 52000000");
assert.ok(threeD.references.every((reference) => reference.global_id === "52000000"));
const stored = detail.assets.filter((asset) => asset.stored_in_repository === true);
assert.ok(stored.length > 0, "Town Hall bundle should resolve to at least one stored, hash-verified asset record");
for (const asset of stored) {
  assert.match(String(asset.sha256 ?? "").toLowerCase(), shaPattern);
  assert.ok(typeof asset.storage_path === "string" && asset.storage_path.length > 0);
}

console.log(JSON.stringify({
  result: "PASS",
  gameDataVersion: catalog.gameDataVersion,
  sourceApkBuildVersion: catalog.sourceApkBuildVersion,
  coverageStatus: catalog.coverageStatus,
  uniqueGlobalIds: globalManifest.unique_global_id_count,
  assetReferences: assetMap.game_asset_reference_count,
  matchedReferences: assetMap.game_asset_reference_matched_count,
  unresolvedReferences: assetMap.game_asset_reference_unresolved_count,
  cors: "PASS",
  liveGlobalIdSearch: "PASS",
  liveNameSearch: "PASS",
  liveEntityProfileSearch: "PASS",
  liveGlobalIdLookup: "PASS",
  liveShortIdLookup: "PASS",
  liveUuidLookup: "PASS",
  liveAssetPathLookup: "PASS",
  liveLocalizationLookup: "PASS",
  live3dLookup: "PASS",
  storedAssetsWithSha256: stored.length
}, null, 2));
