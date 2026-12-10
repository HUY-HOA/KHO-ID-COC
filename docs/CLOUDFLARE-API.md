# COC-ID-LIO Cloudflare API — current deployment record

Snapshot: 10 December 2026 (Asia/Ho_Chi_Minh).

## Purpose and boundary

The archive remains the canonical source of game data and binaries in the public GitHub repository HUY-HOA/Clash-of-Clans-ID. A separate read-only Cloudflare Worker proxies selected files from GitHub and uses Free-tier KV/D1 resources for caching and version metadata.

The Worker is an optional delivery layer. It does not replace the GitHub archive, does not ingest the complete catalog into D1, and does not store asset binaries in Cloudflare R2.

## Deployment record

- Cloudflare account: COC-ID-LIO (separate from COC-LIO, AUTU-LIO and BOT-COC-LIO).
- Worker: coc-id-lio-api.
- workers.dev URL: https://coc-id-lio-api.coc-id-lio.workers.dev/
- Active deployment: 4959524a-4351-4735-873e-f992ed74bb5e.
- Active version: 52dd8a46-e1e8-4df3-b55a-dac08ae0f8ce (100% traffic in the deployment record).
- KV namespace: COC-ID-LIO-CACHE.
- D1 database: coc_id_lio_catalog.
- R2: disabled; no bucket is configured.
- Billing: setup used Free-tier Workers/KV/D1 only; no R2 enablement or paid-plan upgrade was performed.

The Cloudflare API confirms the Worker deployment and its resource bindings. A direct public HTTP smoke test could not be completed in the current execution environment, so the live response at the workers.dev URL is not marked as externally verified here.

## Existing routes

| Method | Route | Behavior |
|---|---|---|
| GET, HEAD | / | Small API landing page. |
| GET | /v1/health | Checks whether D1 and KV bindings respond; reports read-only mode and that R2 is disabled. |
| GET, HEAD | /v1/catalog/latest | Proxies data/latest.json from the public GitHub archive. A cache miss also schedules a catalog_versions upsert in D1. |
| GET, HEAD | /v1/catalog/versions | Reads up to 50 version metadata rows from D1. |
| GET, HEAD | /v1/catalog/manifest?version=19.32.2 | Proxies the selected version's asset-map/manifest.json. The version must be three numeric components. |
| GET, HEAD | /data/... | Proxies allowed JSON files or files under data/generated/. This includes binary asset payloads in the generated version tree. |
| OPTIONS | any path | CORS preflight. |

## Feature branch: exact asset lookup (not deployed)

The source mirror on feat/versioned-cloudflare-api-source now contains a read-only exact lookup route:

```text
GET /v1/lookup/asset?type=global_id&value=1000008
GET /v1/lookup/asset?type=short_id&value=3788967
GET /v1/lookup/asset?type=uuid&value=<asset-uuid>
GET /v1/lookup/asset?type=path&value=sc/buildings.sc
```

An optional version=19.32.2 selects a fixed catalog version; otherwise the route resolves data/latest.json. The resolver reads only the relevant asset-map namespace chunks, follows asset-key-index.json, and verifies each located record against the exact asset_key. It returns source references, match status, asset metadata, storage path and SHA-256. GlobalID lookup keeps unresolved references in the response and only resolves asset keys on references whose status is exactly matched.

The lookup is exact-only: GlobalID, ShortID, UUID and path are separate namespaces; there is no fuzzy matching. The route has bounds for index-chunk count, JSON size, asset-key count and asset-chunk count. This implementation is present only in the feature branch and has not been deployed to the Cloudflare Worker. The public deployed Worker still has only the routes in the table above.

Write methods return HTTP 405. Path traversal and unsupported paths under /data are rejected. CORS currently permits all origins because the API only returns public archive content.

## Storage behavior

- GitHub remains the origin for every catalog file and binary payload.
- KV caches JSON objects under a path-based key. The latest pointer is cached for 60 seconds; other JSON cache entries are written with a 600-second KV TTL. Response cache headers are 60 seconds for latest JSON, 300 seconds for other JSON and 3,600 seconds for non-JSON payloads.
- Binary files are streamed from GitHub; the Worker does not persist them to KV or D1.
- D1 stores only version-level metadata in catalog_versions. It is updated asynchronously when /v1/catalog/latest fetches a fresh latest pointer. It is not a populated SQL mirror of the ID index or the full asset catalog.
- lookup_cache and api_daily_stats tables currently exist but are not used by the deployed Worker code.

## API limitations and next development work

The currently deployed Worker is still a delivery proxy, not yet a complete query API. The feature branch adds an exact /v1/lookup/asset route for GlobalID, ShortID, UUID and path, but that route is not live until a separately authorized deployment. TID/InfoTID/localization text, Name/InternalName/ExportName arbitrary lookup and full-text search are not implemented in the Worker. Clients can continue reading the published indexes/chunks or use the repository's Python CLI tools.

The next safe stages are:
1. Keep the deployed source mirrored in GitHub and run repeatable contract tests.
2. Specify exact read-only lookup contracts against the current catalog index/chunk schemas.
3. Add tests for exact GlobalID, UUID, ShortID, TID, path and ExportName lookups before deciding whether lookup results should be computed from GitHub JSON chunks or preloaded into D1.
4. Add request quotas/size bounds and explicit error responses before exposing higher-volume query routes.
5. Integrate COC-LIO only after the API contract and client cache behavior have been tested.

Do not solve missing mappings by fuzzy matching. The API must preserve namespace distinctions and return unresolved/metadata-only states accurately.

## Public/private repository transition

This Worker currently fetches from the unauthenticated raw.githubusercontent.com URL for the public repository. If the archive becomes private, these requests will no longer be authorized. Do not embed a GitHub PAT in an APK or put a long-lived token in a public Worker variable. A later private transition requires a separately designed authenticated origin/backend or approved private object-storage delivery.

No formal GitHub-to-Cloudflare account integration is currently required: the deployed code reads public raw GitHub URLs directly. Changes in GitHub are served after cache expiry, but there is no webhook, GitHub Actions deploy, or automatic Worker source deployment configured.

## Source control and deployment safety

The source mirror lives in cloudflare/coc-id-lio-api/ in the feature branch feat/versioned-cloudflare-api-source. It includes the exact asset lookup module and contract tests. The Wrangler config references the existing KV and D1 resource IDs and does not provision or alter them. No source change is deployed automatically.

A local or GitHub Actions test pass validates the source contract with mocked bindings; it does not prove that the live public endpoint is reachable and does not deploy code. Production deployment remains a separate operation and must not be run as part of ordinary archive work.
