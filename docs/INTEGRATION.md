# Android and COC-LIO integration guide

This document describes the static JSON and file contract for consuming the archive from COC-LIO or another Android application.

## 1. Resolve the active version

Read data/latest.json.

The file points to:
- active_catalog.game_data_version
- active_catalog.paths.asset_map_manifest
- active_catalog.paths.2d_manifest
- active_catalog.paths.3d_manifest
- attachment, media, registry and support-assets manifests
- the original game fingerprint and fingerprint summary
- the selected APK resource bundle at apk-resource-assets/manifest.json
- summary counts and coverage status

Build the version root as:

    data/generated/<game_data_version>/

Do not hard-code 19.32.2 in the app. When a new APK is processed, the workflow publishes a new version and updates data/latest.json.

## 2. Resolve GlobalID to a physical file

Use asset-map/manifest.json as the chunk index. It lists chunk paths relative to the asset-map/ directory.

Resolution algorithm:

1. Load chunks under chunks.by_global_id.
2. Find the exact items[].global_id string.
3. Read entities[] for that ID.
4. Read each entity's asset_references[]; keep only status == "matched".
5. Collect exact asset_keys[].
6. Load asset-key-index.json and use its exact asset_key entry to locate chunk_path and record_index; fetch only those asset chunk(s) and verify the asset_key at that record offset.
7. If stored_in_repository == true, use storage_path and verify the downloaded file against sha256.
8. If the reference contains container_reference and export_name, keep both values for the SC container loader.

Never use a GlobalID as a ShortID. Never substitute a UUID for either one.

## 3. Data contract example

A GlobalID index item has this conceptual shape:

    {
      "global_id": "123456",
      "entities": [
        {
          "table": "logic/buildings",
          "source_row_index": 42,
          "asset_references": [
            {
              "field": "Icon",
              "status": "matched",
              "asset_keys": ["uuid:..."]
            }
          ]
        }
      ]
    }

An asset record retains fields such as:

    {
      "asset_key": "uuid:...",
      "source": "assets.scdb",
      "asset_path": "sc/example",
      "asset_filename": "sc/example.sctx",
      "asset_type": 0,
      "short_id": "123",
      "uuid": "...",
      "present_in_apk": true,
      "stored_in_repository": true,
      "storage_path": "3d-assets/sc3d/example.glb",
      "sha256": "..."
    }

These are schema illustrations, not guaranteed values. Read the real manifests and records for the active game version.

## 4. Local lookup command

After cloning the repository and generating/downloaded catalog files, the included query tool can resolve IDs without writing a custom JSON reader:

    python3 scripts/query-assets.py --global-id 123456
    python3 scripts/query-assets.py --short-id 123
    python3 scripts/query-assets.py --uuid <asset-uuid>
    python3 scripts/query-assets.py --path sc/example.sctx

By default it reads data/latest.json. To query an older catalog, pass --version-root data/generated/19.32.2. The command returns source references, match status, exact asset keys, storage paths and available metadata. It performs exact matching only.

## 4. Public GitHub delivery

The original game APK is kept as a source artifact in a GitHub Release and is processed only by the manual GitHub Actions workflow. The CoC ID LIO website does not accept APK uploads or distribute APK/AAB/APKS/XAPK/OBB packages. After a successful catalog build, GitHub Actions publishes the versioned catalog and updates `data/latest.json` on `main`; Cloudflare Workers then serve only the published catalog and its individual assets. The API rejects Android package file extensions on its `/data/*` route. The web app is pinned to the repository's `main` branch and does not allow a URL query to select an unfinished branch.

For the current public repository, raw file URLs follow this pattern:

    https://raw.githubusercontent.com/HUY-HOA/Clash-of-Clans-ID/main/data/generated/<version>/<storage_path>

The application should:
- cache manifests and index chunks locally;
- use SHA-256 to validate cached/downloaded payloads;
- store cache by game-data version and asset key;
- use an explicit fallback when a resource is unresolved or not stored;
- avoid downloading a large 3D model or container repeatedly.

The current catalog publishes asset-key-index.json with one location entry per asset record, so mobile clients do not need to scan all 10 asset chunks to resolve a short list of references.

The canonical archive remains versioned static JSON and binary files in GitHub. A live read-only Cloudflare API serves the catalog with KV caching and D1 version history: `https://coc-id-lio-api.coc-id-lio.workers.dev/`. The community browser is served at `https://coc-id-lio-community.coc-id-lio.workers.dev/community/`.

## 5. Private repository delivery

If the repository is changed to private, anonymous raw URLs stop being a suitable app delivery mechanism. Never place a personal GitHub PAT or other long-lived secret inside an APK; an APK can be inspected and its embedded secret extracted.

For private use, choose one of:
- an authenticated backend that verifies the user and retrieves the files on the server side;
- Cloudflare R2 with a Worker that issues short-lived, access-controlled downloads;
- a manual import/sync path that copies the archive to the user's device.

The read-only API Worker and community Worker are deployed in the COC-ID-LIO account. R2 remains disabled and is not required for current public delivery. Do not assume an R2 bucket exists.

## 6. Android format handlers

| Extension | Handling |
|---|---|
| PNG | Android Bitmap/ImageDecoder or image library |
| GLB | glTF renderer; Filament is one option |
| SCTX | Supercell texture decoder/runtime; do not treat as PNG |
| SC | SC container parser and exact named export |
| SI | Compatible icon/vector parser |
| JSON/CSV | Metadata/data parser |
| OGG/MP3 | Android media playback |
| MP4 | Media3/ExoPlayer or platform video player |
| TTF/OTF | Android Typeface/font loader |
| FNT | Compatible bitmap-font atlas parser |
| SHADER | Compatible GPU shader pipeline; not a standard Android image |

A GLB file may not be useful by itself if required textures, material data, rig or animation references are in companion resources. The app should follow the model's exact dependency records where present, rather than guessing from similar filenames.

## 7. Recommended cache model

Use a cache key based on:

    <game_data_version>/<asset_key>/<sha256>

This prevents a model or icon from one game version overwriting another. Keep metadata and binary cache separate:
- metadata cache: latest pointer, asset map, entity index, manifests;
- binary cache: downloaded payloads verified by SHA-256;
- render cache: decoded textures, thumbnails and parsed GLB scenes.

When the active version changes, refresh metadata first. Do not delete older binary caches until no open screen or saved village view depends on them.

## 8. Integration status

Currently available in the repository:
- versioned source data and indexes;
- direct 2D and 3D file directories;
- attachment and media extraction scripts;
- font, shader and game fingerprint extraction;
- 1,093 selected Flutter, Android, game-logic, CSV and localization resources;
- a GlobalID/ShortID/UUID mapping generator;
- validation and latest-pointer generators.

Deployed:
- read-only API Worker and `/data/*` file proxy;
- KV JSON cache and D1 catalog-version history on the API Worker;
- community browser/PWA on the community Worker.

Not yet deployed:
- R2 object storage (not currently required for public delivery);
- a complete Android renderer for proprietary SC/SCTX/SI and GLB formats.

These are separate implementation tasks; the presence of a binary file does not mean Android can render it without the appropriate decoder.


## 9. Querying logic entities to exact exports and 2D/3D asset files

The active catalog may include `logic-asset-links/manifest.json`, an additional crosswalk generated from logic tables. It complements (does not replace) the GlobalID asset map and assetdata export crosswalk.

Example commands:
```bash
python3 scripts/query-logic-assets.py --global-id 1000001
python3 scripts/query-logic-assets.py --global-id 1000001 --include-continuation-candidates
python3 scripts/query-logic-assets.py --export-name town_hall_lvl1
python3 scripts/query-logic-assets.py --path sc/buildings.sc
python3 scripts/query-logic-assets.py --uuid 4b18244b-4080-fcdd-00cb-8a4990dfdfd8
python3 scripts/query-logic-assets.py --storage-path attachment-assets/files/sc/buildings.sc
```

The output contains the original logic table/source row, raw GlobalID/Name/TID/InfoTID fields, source field/path, exact asset-map record, movie-clip ExportName and bundle reference. A continuation row with no direct GlobalID can be included only via `--include-continuation-candidates`; it remains explicitly marked as a candidate derived from the contiguous table group, and must not be treated as a direct entity identifier.

The link is a low-level resource resolution. The application must still apply independent artwork Base, role and level validation, confirm that the corresponding binary is stored, decode SC/SCTX where required, and show a placeholder rather than a wrong asset when any step is unresolved.

## 10. Ready-to-copy community and Android integrations

The community browser/PWA is deployed at `https://coc-id-lio-community.coc-id-lio.workers.dev/community/`. It calls the same app-facing API as mobile clients: `/v1/search/global-ids` and `/v1/lookup/global-id`. Search and details are loaded on demand; the browser no longer scans the complete asset map on initial page load.

For an existing Android app, copy [ClashArchiveClient.kt](../integrations/android/ClashArchiveClient.kt) into the app and follow [the Android quick-start](../integrations/android/README.md). The client exposes `searchGlobalIds()`, `lookupGlobalId()` and `downloadAsset()`. Search/detail each use one API call; downloads are pinned to the version returned by lookup and verified with SHA-256. Network calls are blocking and must run on `Dispatchers.IO` or another background executor.

The browser and client are transport/lookup layers, not renderers for proprietary SC/SCTX/SI or GLB. Exact asset references do not replace canonical artwork Base/role/level approval.

## 11. Live Cloudflare endpoints

- Community browser/PWA: `https://coc-id-lio-community.coc-id-lio.workers.dev/community/`
- API health: `https://coc-id-lio-api.coc-id-lio.workers.dev/v1/health`
- Latest catalog pointer: `https://coc-id-lio-api.coc-id-lio.workers.dev/v1/catalog/latest`
- Version-specific asset-map manifest: `https://coc-id-lio-api.coc-id-lio.workers.dev/v1/catalog/manifest?version=19.32.2`
- Versioned JSON and files: `https://coc-id-lio-api.coc-id-lio.workers.dev/data/...`

The community Worker serves the browser and forwards `/v1/*` and `/data/*` to the existing API Worker. GitHub `main` remains the source of truth. KV caches JSON metadata and D1 stores version history. R2 has not been enabled and is not required for current public delivery.


## 12. Recommended app-facing API (preferred integration)

For new app integrations, **do not reimplement the raw chunk/index resolution algorithm** above. Use the app-facing read-only API instead. This keeps the app independent of catalog chunk sizes and file layout.

Base URL: `https://coc-id-lio-api.coc-id-lio.workers.dev/`

### Search

```http
GET /v1/search/global-ids?q=Town%20Hall&limit=30
```

Searches exact GlobalID first, then source name, TID, table and source file. `limit` is bounded to 1–80. Response fields: `schema_version`, `catalog`, `query`, `total_matches`, `results[]`.

### One-call detail lookup

```http
GET /v1/lookup/global-id?value=1000001
```

Returns `catalog`, `found`, `global_id_record`, `asset_map_entry`, flattened `references[]`, `unresolved_references[]`, `assets[]` and `counts`. API server resolves the exact asset keys and returns only records reached from the selected GlobalID. No app-side index scanning is needed.

### Binary download

An asset can be downloaded only when `stored_in_repository=true` and `storage_path` is nonempty:

```
GET /data/generated/<catalog.game_data_version>/<asset.storage_path>
```

Stream the response to app cache, calculate SHA-256 and compare with `asset.sha256` before opening it. Keep the version returned by lookup pinned through the download call.

### Minimal JavaScript example

```js
const API = "https://coc-id-lio-api.coc-id-lio.workers.dev";

const search = await fetch(
  API + "/v1/search/global-ids?q=" + encodeURIComponent("Town Hall") + "&limit=30"
).then(response => {
  if (!response.ok) throw new Error("Search failed: " + response.status);
  return response.json();
});

const id = search.results[0]?.global_id;
const detail = id == null ? null : await fetch(
  API + "/v1/lookup/global-id?value=" + encodeURIComponent(id)
).then(response => {
  if (!response.ok) throw new Error("Lookup failed: " + response.status);
  return response.json();
});
```

The Kotlin copy-in client wraps these endpoints in `searchGlobalIds()` and `lookupGlobalId()`; see [Android quick-start](../integrations/android/README.md). The raw JSON/chunk algorithm remains documented above for offline or custom clients.


## 13. Exact lookup by ShortID, UUID or asset path

The API also supports reverse asset-namespace lookup without requiring a GlobalID:

```http
GET /v1/lookup/asset-identifier?namespace=short_id&value=3788967
GET /v1/lookup/asset-identifier?namespace=uuid&value=1a94981f-0244-3a4c-c2af-c19c01806abd
GET /v1/lookup/asset-identifier?namespace=path&value=sc/buildings.sc
```

The `namespace` parameter must be `short_id`, `uuid` or `path`. The endpoint searches the corresponding exact reverse index, follows the returned asset keys, and returns the matching metadata records and stored-binary status. It never treats a GlobalID as a ShortID or UUID. Binary downloads still require `stored_in_repository=true`, the exact `storage_path`, the matching `game_data_version` and SHA-256 verification.

The Dart SDK exposes `lookupShortId()`, `lookupUuid()` and `lookupAssetPath()` for this operation.


## 14. Resolve a TID/InfoTID to localized text

Use the localization endpoint to retrieve the exact APK-derived translation without downloading every locale table:

```http
GET /v1/lookup/localization?tid=TID_BUILDING_CANNON&language=vi
GET /v1/lookup/localization?tid=TID_BUILDING_CANNON&language=en
```

Language defaults to `vi`. `en` resolves the base `localization/texts.csv` table; other supported language codes correspond to exact `localization/<language>.csv` tables present in the catalog manifest. The result preserves TID, language, table, source file, row index, text column and text value. Unsupported languages are rejected rather than silently falling back to a different language.


## 15. Game entity search and profiles

The versioned entity index groups APK source rows under their base object and keeps rows that do not represent levels without mislabelling them.

```http
GET /v1/search/game-entities?q=Barbarian&category=troops
GET /v1/lookup/game-entity?value=4000000&category=troops
GET /v1/lookup/game-entity?value=TID_BUILDING_CANNON&category=defenses
```

Search returns summaries. Lookup returns an entity profile with `levels[]`; each entry includes raw source fields, the original CSV row index, `row_kind` (`level` or `source_row`) and the exact `level_field` when present. `level_count` counts rows with a recognized level value; `source_row_count` counts every retained source row. The index recognizes `BuildingLevel`, `TroopLevel`, `VisualLevel` and `Level` without renaming or recalculating source values.

Supported categories are: `buildings`, `defenses`, `troops`, `heroes`, `spells`, `traps`, `pets`, `hero_equipment`, `guardians`, `squads`, `capital_buildings`, `capital_troops`, `capital_spells`, `capital_traps`, `capital_districts`, `capital_squads`, `obstacles`, `capital_obstacles`, `scenery`, `skins`, `village_objects`, `capital_village_objects`, `apprentices`, `seasonal_defenses`, `seasonal_defense_archetypes` and `mini_levels`.

Both Android/Kotlin and Dart/Flutter clients expose typed search and lookup methods. The Kotlin implementation is blocking and must run on a background thread; Dart methods are asynchronous. Values such as `DPS`, `AttackSpeed`, `Hitpoints`, costs and upgrade times are returned as source strings. The API does not infer seconds, convert game ticks, calculate hidden stats or imply that every source field exists for every entity.

## 16. Exact 3D model and texture dependencies

Use the new endpoint to get the direct APK source-field references for a GlobalID:

```http
GET /v1/lookup/3d-assets?global_id=52000000
```

The result preserves source table, CSV row, source field, original path, asset UUID/type and binary status. It emits `download_url` only for a binary stored in the versioned archive with matching manifest size and SHA-256. An exact metadata-only reference remains visible for traceability but has `downloadable=false` and `download_url=null`. This endpoint does not mean the model is renderer-ready or that its artwork mapping has been approved; clients must still resolve all required material, texture, animation and renderer dependencies.

The standalone CLI provides exact lookups and a normalized report:
```bash
python3 scripts/query-3d-assets.py --summary
python3 scripts/query-3d-assets.py --global-id 52000000
python3 scripts/query-3d-assets.py --global-id 52000000 --field Geometry --stored-only
```

The Android/Kotlin client exposes blocking lookup3dAssets(globalId) and download3dAsset(reference, gameDataVersion) methods plus an Executor wrapper. The Dart SDK provides asynchronous equivalents with Directory-based cache output. Both clients preserve metadata-only references but refuse to download them, pin the download to the lookup's catalog version and reuse the existing SHA-256 validation. The community browser renders the 3D dependency section in the GlobalID detail panel; it creates a binary link only when downloadable=true and the API returns a same-origin archive path.

Current coverage is limited to the exact logic/skins source references. An absent GlobalID match must not be interpreted as proof that the game entity has no model or texture elsewhere in the APK.
