# Community archive and Android integration

## Recommended shape

Keep the archive as the canonical, versioned data source. Offer two thin consumers:

1. **Community browser:** a static web page under `docs/community/`. It loads the active pointer and catalog JSON from this repository. No server, database, API key or third-party JavaScript is required.
2. **Android copy-in client:** `integrations/android/ClashArchiveClient.kt`. An existing Android app can copy in one file and call `lookupGlobalId()` / `downloadAsset()`.

This is intentionally the simplest public-repository setup. It avoids deploying Cloudflare before the archive data contract has been accepted. The catalog remains useful to other apps as well as COC-LIO.

## Publish the community browser

After this branch is merged and GitHub Pages is enabled for the repository:

1. Open repository **Settings → Pages**.
2. Under **Build and deployment**, choose **Deploy from a branch**.
3. Choose branch `main` and folder `/docs`.
4. Save. The browser will be served from `/community/` on the repository's GitHub Pages site.

Until Pages is enabled, the web app can be previewed locally by serving the `docs` directory with any static HTTP server. Opening the HTML file directly via `file://` is not supported because the browser blocks cross-origin fetches.

The page accepts an optional `?ref=branch-name` parameter for previewing a repository branch. The normal published page reads `main`.

## Browser data flow

- `data/latest.json` selects the active game-data fingerprint.
- `global-id-index/manifest.json` and its chunks supply all distinct GlobalID values and source references.
- `asset-map/manifest.json` supplies the chunks for the smaller direct entity-to-asset index.
- Exact `asset_key` values are resolved through `asset-key-index.json` to only the relevant asset chunks.
- A file is linked only when `stored_in_repository=true` and `storage_path` is present.

The browser does not claim that every resource has a binary. It also does not treat asset-map matching as canonical artwork approval. Base, item, role, level and form validation remain separate.

## Android integration

See [integrations/android/README.md](../integrations/android/README.md). The client uses HTTPS raw GitHub files and Android's built-in JSON/network APIs. It resolves versioned metadata and streams binary downloads to cache while verifying SHA-256. Use a worker thread or `Dispatchers.IO`; do not run network calls on the Android main thread.

## Contract and security

- The GlobalID, TID, ShortID, UUID, ExportName and path namespaces remain separate.
- The active version must always be resolved through `data/latest.json`.
- All manifest paths are treated as relative paths; path traversal is rejected in the Android client.
- Only exact matched references are used to locate asset records. Unresolved entries remain visible to callers.
- The SDK verifies SHA-256 before returning downloaded binary content.
- No personal access token, account password or other long-lived secret belongs in an APK.
- For a private repository or high-volume delivery, replace anonymous raw GitHub URLs with an authenticated backend or Cloudflare R2/Worker. That delivery infrastructure is not deployed by this change.

## Current limitations

The browser and Kotlin client are usable data lookup/transport layers, not full renderers. SC/SCTX/SI formats and GLB rendering require dedicated handlers. Binary absence in the source APK and unreviewed artwork mappings remain explicit coverage gaps; these clients do not invent replacements.
