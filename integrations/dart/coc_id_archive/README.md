# COC-ID-LIO Dart SDK

A typed client for Flutter and Dart mobile apps. It wraps the public read-only API, preserves catalog provenance and unresolved references, and verifies downloaded binaries before publishing them into the app cache.

## Add to your app

You can use the package directly from this repository:

```yaml
dependencies:
  coc_id_archive:
    git:
      url: https://github.com/HUY-HOA/Clash-of-Clans-ID.git
      path: integrations/dart/coc_id_archive
      ref: main
```

Or use a local path while developing:

```yaml
dependencies:
  coc_id_archive:
    path: ../Clash-of-Clans-ID/integrations/dart/coc_id_archive
```

Run `flutter pub get` or `dart pub get`.

## Initialize

```dart
import 'package:coc_id_archive/coc_id_archive.dart';

final archive = CocIdArchiveClient();
```

The production API URL is configured by default:

`https://coc-id-lio-api.coc-id-lio.workers.dev/`

The client accepts a custom HTTPS base URL and an injected `http.Client` for custom transport, interceptors or tests.

## Search by GlobalID, name or TID

```dart
final search = await archive.searchGlobalIds('Town Hall', limit: 30);

for (final item in search.results) {
  final name = item.references.isEmpty ? 'Unknown' : item.references.first.name;
  print(item.globalId + ': ' + name);
}

print('Catalog: ' + search.catalog.gameDataVersion);
```

Search supports GlobalID, source name, TID, source table and source file. Exact GlobalID matches are returned first. The API caps results at 80.

## One-call detail lookup

```dart
final detail = await archive.lookupGlobalId('1000001');

if (!detail.found) {
  // Show a not-found state.
} else {
  final references = detail.globalIdRecord?.references ?? const [];
  final name = references.isEmpty ? 'Unknown' : references.first.name;

  print(name);
  print('Assets: ' + detail.assets.length.toString());
  print('Unresolved: ' + detail.unresolvedReferences.length.toString());
}
```

The result includes the source row references, exact asset records, unresolved mappings and the catalog version. It does not silently infer missing IDs or artwork.

## Look up ShortID, UUID or asset path

The Dart SDK keeps these namespaces separate:

```dart
final byShortId = await archive.lookupShortId('3788967');
final byUuid = await archive.lookupUuid('1a94981f-0244-3a4c-c2af-c19c01806abd');
final byPath = await archive.lookupAssetPath('sc/buildings.sc');
```

Each lookup returns the exact matched reverse-index record and asset metadata. It does not convert the supplied value into another identifier type.

## Resolve TID / InfoTID localization

```dart
final localized = await archive.lookupLocalization(
  'TID_BUILDING_CANNON',
  language: 'vi', // Defaults to Vietnamese.
);
final text = localized.translations.firstOrNull?.text;

final english = await archive.lookupLocalization(
  'TID_BUILDING_CANNON',
  language: 'en', // Uses localization/texts.csv.
);
```

Each translation includes its TID, language, table, source CSV, row index, text column and exact text value. The server rejects language codes that are not present in the active catalog.

## Download and verify an asset

```dart
final storedAssets = detail.assets.where((asset) => asset.storedInRepository);
if (storedAssets.isNotEmpty) {
  final file = await archive.downloadAsset(
    storedAssets.first,
    gameDataVersion: detail.catalog.gameDataVersion,
    destinationDirectory: Directory(appCacheDirectory),
  );

  // Open the verified file with the renderer for its actual asset type.
}
```

Downloads are streamed to a temporary file. The SDK calculates SHA-256 while writing and only moves the file into the cache when the checksum matches. Existing cache entries are re-hashed before reuse. The lookup's catalog version is required so a catalog update cannot mix metadata and binary files.

## Exact 3D model and texture dependencies

Resolve the exact APK source-field links for a GlobalID. The lookup keeps geometry, texture, normal map, material map and emission map references separate, including metadata-only entries.

```dart
final dependencies = await archive.lookup3dAssets('52000000');

print('Entity: ${dependencies.entityName}');
print('Stored binaries: ${dependencies.storedReferenceCount}');
print('Metadata-only: ${dependencies.metadataOnlyCount}');

Map<String, dynamic>? geometry;
for (final reference in dependencies.references) {
  if (reference['source_field'] == 'Geometry' &&
      reference['downloadable'] == true) {
    geometry = reference;
    break;
  }
}

if (geometry != null) {
  final model = await archive.download3dAsset(
    geometry,
    gameDataVersion: dependencies.catalog.gameDataVersion,
    destinationDirectory: Directory(appCacheDirectory),
  );
  // Pass the checksum-verified raw GLB to a compatible renderer.
}
```

Only references with `downloadable=true` are accepted by `download3dAsset()`. The SDK pins the binary download to the lookup's catalog version and verifies SHA-256 before exposing the file. Metadata-only references remain queryable but are not downloadable. This transport layer does not decode the proprietary Odin/GLB material pipeline or render SC/SCTX/SI assets.

The endpoint is `GET /v1/lookup/3d-assets?global_id=52000000`. Source rows currently cover the exact `logic/skins` 3D references; absence of a result does not mean the game has no 3D assets for an entity.

## Flutter repository example

```dart
class ArchiveRepository {
  ArchiveRepository(this.client);

  final CocIdArchiveClient client;

  Future<List<GlobalIdRecord>> search(String query) async {
    final result = await client.searchGlobalIds(query);
    return result.results;
  }

  Future<GlobalIdLookupResult> details(String globalId) {
    return client.lookupGlobalId(globalId);
  }
}
```

Call the client from your repository/ViewModel and publish results with Provider, Riverpod, Bloc or your existing state manager. All network methods are asynchronous.

## Error handling and lifecycle

- `CocIdApiException`: HTTP, network, timeout or invalid JSON errors.
- `ArgumentError`: invalid search query, GlobalID, limit or base URL.
- `StateError`: metadata-only asset, unsafe path, missing checksum or checksum mismatch.
- Call `archive.close()` when finished if the SDK created the HTTP transport. An injected `http.Client` remains owned by its caller.

## Scope

This package covers transport, typed search/detail results and verified binary downloads. It does not decode proprietary SC/SCTX/SI formats or render GLB scenes; those handlers belong in the host app. The catalog's partial coverage and unresolved mapping states are preserved as returned by the API.


## Search and load complete game entity profiles

Search by category or across the main entity views:

```dart
final matches = await archive.searchGameEntities(
  'Barbarian',
  category: 'troops',
  limit: 20,
);

for (final item in matches.results) {
  print('${item.name}: ${item.globalId} · ${item.levelCount} levels');
}
```

Load a complete source-backed profile by GlobalID, TID or exact name:

```dart
final result = await archive.lookupGameEntity(
  '4000000',
  category: 'troops',
);

if (result.found && result.entity != null) {
  final barbarian = result.entity!;
  for (final level in barbarian.levels) {
    final hp = level.fields['Hitpoints'];
    final dps = level.fields['DPS'];
    final attackSpeedValue = level.fields['AttackSpeed'];
    print('Level ${level.level}: HP=$hp DPS=$dps AttackSpeed=$attackSpeedValue');
  }
}
```

Supported categories (26 views): `buildings`, `defenses`, `troops`, `heroes`, `spells`, `traps`, `pets`, `hero_equipment`, `guardians`, `squads`, `capital_buildings`, `capital_troops`, `capital_spells`, `capital_traps`, `capital_districts`, `capital_squads`, `obstacles`, `capital_obstacles`, `scenery`, `skins`, `village_objects`, `capital_village_objects`, `apprentices`, `seasonal_defenses`, `seasonal_defense_archetypes`, `mini_levels`. The response includes exact source table, CSV file and source row for every level. Original field values are returned as strings. The SDK does not assign a time unit to `AttackSpeed` or convert it; interpret that field only after independently verifying the game mechanic and source schema. When a name is ambiguous, inspect `result.matches`; `result.entity` is populated only for one unique exact match.
