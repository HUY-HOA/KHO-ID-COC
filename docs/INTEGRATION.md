# Android and COC-LIO integration guide

This document describes the static JSON and file contract for consuming the archive from COC-LIO or another Android application. Current Cloudflare proxy details are documented in docs/CLOUDFLARE-API.md.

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

For the current public repository, raw file URLs follow this pattern:

    https://raw.githubusercontent.com/HUY-HOA/Clash-of-Clans-ID/main/data/generated/<version>/<storage_path>

The application should:
- cache manifests and index chunks locally;
- use SHA-256 to validate cached/downloaded payloads;
- store cache by game-data version and asset key;
- use an explicit fallback when a resource is unresolved or not stored;
- avoid downloading a large 3D model or container repeatedly.

The current catalog publishes asset-key-index.json with one location entry per asset record, so mobile clients do not need to scan all 10 asset chunks to resolve a short list of references.

GitHub remains the canonical static JSON/file origin. A minimal read-only Cloudflare Worker proxy is now deployed; see docs/CLOUDFLARE-API.md for exact routes and limitations. It is not yet a direct ID lookup/search API, does not store binaries in R2, and has not been switched into the COC-LIO Android client. Do not infer that a passing source test proves the public endpoint is reachable.

## 5. Private repository delivery

If the repository is changed to private, anonymous raw URLs stop being a suitable app delivery mechanism. Never place a personal GitHub PAT or other long-lived secret inside an APK; an APK can be inspected and its embedded secret extracted.

For private use, choose one of:
- an authenticated backend that verifies the user and retrieves the files on the server side;
- Cloudflare R2 with a Worker that issues short-lived, access-controlled downloads;
- a manual import/sync path that copies the archive to the user's device.

A public read-only Worker proxy exists, but it only fetches the public raw GitHub origin and has no private GitHub credential. R2 is disabled. If the repository becomes private, the current Worker will lose access to the origin; an authenticated backend or approved private storage design must be implemented before changing repository visibility. Never expose a long-lived token in an APK or public variable.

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

Current delivery/API state:
- A minimal read-only Cloudflare Worker proxy is deployed, but direct GlobalID/UUID/ShortID/TID/path/ExportName lookup and search routes are not implemented.
- Cloudflare R2 is disabled; binaries stream from the public GitHub origin through the Worker when requested.
- The Worker is not yet configured as COC-LIO's API base URL.
- Thumbnails/preview web app and an Android renderer for proprietary SC/SCTX/SI formats remain incomplete.

See docs/CLOUDFLARE-API.md for the live deployment record, tests and limitations.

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
