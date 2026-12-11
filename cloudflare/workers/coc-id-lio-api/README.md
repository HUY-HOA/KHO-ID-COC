# COC-ID-LIO API Worker

This directory contains the source for the deployed read-only API Worker.

## Deploy

From this directory, with Wrangler authenticated to the COC-ID-LIO account:

```sh
npx wrangler deploy
```

The config binds the existing KV namespace `COC_ID_CACHE` and D1 database `DB`. No API token, GitHub token or other application secret is required. Keep the Worker read-only.

## Public base URL

`https://coc-id-lio-api.coc-id-lio.workers.dev/`

## App-first endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/v1/health` | Service, KV and D1 health |
| GET | `/v1/catalog/latest` | Active version pointer |
| GET | `/v1/catalog/versions` | Known catalog version history |
| GET | `/v1/search/global-ids?q=Town%20Hall&limit=30` | Search by GlobalID, source name, TID, table or source file |
| GET | `/v1/lookup/global-id?value=1000001` | One-call GlobalID + exact asset-map lookup |
| GET | `/v1/lookup/asset-identifier?namespace=short_id&value=3788967` | Exact ShortID, UUID or asset-path lookup |
| GET | `/v1/lookup/localization?tid=TID_BUILDING_CANNON&language=vi` | Exact TID/InfoTID localized text with source row |
| GET | `/v1/search/game-entities?q=Barbarian&category=troops` | Search all 26 entity categories, including core village, hero equipment and Clan Capital |
| GET | `/v1/lookup/game-entity?value=4000000&category=troops` | Full object profile with all source levels and stats |
| GET/HEAD | `/data/...` | Versioned JSON and stored binaries |

### Search response

Returns `schema_version`, `catalog`, the normalized `query`, `total_matches`, and a bounded `results` array. Exact GlobalID matches are ordered before partial text matches. The limit is clamped to 1–80.

### Lookup response

Returns `schema_version`, `catalog`, `query`, `found`, `global_id_record`, `asset_map_entry`, flattened `references`, `unresolved_references`, exact `assets`, and counts. An asset is not a downloadable binary unless `stored_in_repository=true` and `storage_path` is present. The app should download through `/data/generated/{game_data_version}/{storage_path}` and verify the returned bytes against `sha256`.

### Asset-identifier lookup

Use `GET /v1/lookup/asset-identifier?namespace=short_id&value=3788967`, where `namespace` is exactly one of `short_id`, `uuid`, or `path`. The service resolves the matching reverse index and exact asset-key records. These namespaces are not interchangeable: do not pass a GlobalID as a ShortID or UUID.

## Design and safety

- GitHub `main` remains the canonical, versioned source.
- KV caches source JSON and the app-facing search/lookup responses; lookup cache keys include the active game-data version.
- D1 stores the catalog version history.
- R2 is not required for this public archive delivery design.
- Only GET, HEAD and OPTIONS are allowed. The Worker has no write endpoints.
- Catalog paths are checked before proxying. Asset binaries are streamed from the public repository.
- Search and lookup preserve source references and unresolved rows; they do not infer missing IDs or asset mappings.
- CORS is enabled for read-only GET access by mobile and web clients. Do not embed a GitHub PAT in any client app.


### Localization lookup

Use `GET /v1/lookup/localization?tid=TID_BUILDING_CANNON&language=vi` to retrieve the exact translation row from the current APK-derived localization table. The default language is `vi`; `en` maps to the base `localization/texts.csv` table. The response includes the translated text, language code, exact localization table, source CSV and row index. Unsupported languages and malformed TID values are rejected.


### Game entity profiles

The versioned app entity index currently covers 26 category views: core village objects, hero equipment, guardians, squads, Clan Capital buildings/troops/spells/traps/districts/squads, obstacles, scenery, skins, village objects, apprentices, seasonal defenses and mini levels. The defense view is a filtered subset of buildings. Search is available through:

```http
GET /v1/search/game-entities?q=Barbarian&category=troops
GET /v1/search/game-entities?q=Cannon&category=defenses
```

Retrieve one exact profile by GlobalID, name, TID or InfoTID:

```http
GET /v1/lookup/game-entity?value=4000000&category=troops
GET /v1/lookup/game-entity?value=TID_BARBARIAN_KING&category=heroes
GET /v1/lookup/game-entity?value=TID_BUILDING_CANNON&category=defenses
```

A profile contains the base identity, source table/file/row index and the ordered `levels` array. Each level retains its original source row index and non-empty source fields. Numeric-looking source values remain strings exactly as stored in the APK-derived table; clients should parse them explicitly where arithmetic is needed. For ambiguous names, the response returns `matches` and sets `ambiguous=true`; it only supplies `entity` when exactly one record matched.

The current 19.32.2 index contains 1,662 grouped view records across 26 categories (including the 41-defense view, which is a subset of buildings). Examples include 109 buildings, 213 troops, 64 hero equipment records, 62 Capital buildings, 449 skins and 142 obstacles. Counts reflect named records in generated source tables, not a claim that all game objects or levels are complete.
