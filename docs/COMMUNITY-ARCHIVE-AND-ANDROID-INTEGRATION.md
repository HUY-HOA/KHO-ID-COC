# Community archive and Android integration

## Live endpoints

- Community browser/PWA: `https://coc-id-lio-community.coc-id-lio.workers.dev/community/`
- Read-only API health: `https://coc-id-lio-api.coc-id-lio.workers.dev/v1/health`
- Latest catalog pointer: `https://coc-id-lio-api.coc-id-lio.workers.dev/v1/catalog/latest`
- Version-specific asset map: `https://coc-id-lio-api.coc-id-lio.workers.dev/v1/catalog/manifest?version=19.32.2`
- Versioned files: `https://coc-id-lio-api.coc-id-lio.workers.dev/data/...`

GitHub `main` remains the canonical source of truth. The community Worker serves the web app and proxies `/data/*` and `/v1/*`; the existing API Worker uses KV for JSON caching and D1 for catalog-version history. R2 is not enabled and is not required for this public delivery path.

## Recommended shape

Keep the archive as the canonical, versioned data source. It has three thin consumers:

1. **Community browser/PWA:** `docs/community/`, deployed on Cloudflare Workers. On Android Chrome, use the browser menu and choose Install app or Add to Home screen when offered. The service worker caches the app shell; catalog data is fetched online.
2. **Read-only API:** a Worker proxy for the versioned GitHub catalog. It is read-only and caches JSON metadata through the existing KV binding.
3. **Android copy-in client:** `integrations/android/ClashArchiveClient.kt`. An existing Android app can copy in one Kotlin file and call `searchGlobalIds()`, `lookupGlobalId()` and `downloadAsset()`. Search and detail resolution are one API request each; asset download is version-pinned and SHA-256 verified.

## Browser data flow

- `data/latest.json` selects the active game-data fingerprint.
- `global-id-index/manifest.json` and its chunks supply all distinct GlobalID values and source references.
- `asset-map/manifest.json` supplies the direct entity-to-asset index.
- Exact `asset_key` values are resolved through `asset-key-index.json` to only the relevant asset chunks.
- A file is linked only when `stored_in_repository=true` and `storage_path` is present.

The browser does not claim that every resource has a binary. It does not treat asset-map matching as canonical artwork approval. Base, item, role, level and form validation remain separate.

## Android integration

See [integrations/android/README.md](../integrations/android/README.md). The client uses the live HTTPS API Worker and Android's built-in JSON/network APIs. It uses the app-facing search/lookup endpoints and streams version-pinned binary downloads to app cache while verifying SHA-256. Use a worker thread or `Dispatchers.IO`; do not run network calls on the Android main thread.

## Contract and security

- GlobalID, TID, ShortID, UUID, ExportName and path namespaces remain separate.
- The active version is always resolved through `data/latest.json`.
- Manifest paths are treated as relative paths; path traversal is rejected in the Android client.
- Only exact matched references locate asset records. Unresolved entries remain visible to callers.
- The Android client verifies SHA-256 before returning downloaded binary content.
- No personal access token, account password or other long-lived secret belongs in an APK.
- Both Workers are read-only. R2 remains disabled; current public delivery proxies files from GitHub and uses the existing API Worker cache.

## Current limitations

The browser and Kotlin client are lookup/transport layers, not complete game renderers. PNG can be handled by Android; GLB needs a glTF renderer; SC/SCTX/SI need compatible parsers. Binary absence in the APK and unreviewed artwork mappings remain explicit coverage gaps.
