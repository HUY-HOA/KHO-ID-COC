import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:crypto/crypto.dart';
import 'package:http/http.dart' as http;

/// One typed reference from the APK-derived GlobalID index.
class GlobalIdReference {
  const GlobalIdReference(this.raw);

  final Map<String, dynamic> raw;
  String get name => raw['name']?.toString() ?? '';
  String get table => raw['table']?.toString() ?? '';
  String get textId => raw['text_id']?.toString() ?? '';
  String get sourceFile => raw['source_file']?.toString() ?? '';
}

/// One search result.
class GlobalIdRecord {
  const GlobalIdRecord(this.raw);

  final Map<String, dynamic> raw;
  String get globalId => raw['global_id']?.toString() ?? '';
  List<GlobalIdReference> get references {
    final rows = raw['references'];
    if (rows is! List) return const [];
    return rows.whereType<Map>().map((row) {
      return GlobalIdReference(Map<String, dynamic>.from(row));
    }).toList(growable: false);
  }
}

/// Provenance of the catalog used by a search or lookup.
class CatalogProvenance {
  const CatalogProvenance(this.raw);

  final Map<String, dynamic> raw;
  String get gameDataVersion => raw['game_data_version']?.toString() ?? '';
  String get sourceApkBuildVersion =>
      raw['source_apk_build_version']?.toString() ?? 'unknown';
  String get sourceApkSha256 => raw['source_apk_sha256']?.toString() ?? '';
  String get coverageStatus => raw['coverage_status']?.toString() ?? 'unknown';
}

class GlobalIdSearchResult {
  const GlobalIdSearchResult({
    required this.catalog,
    required this.query,
    required this.totalMatches,
    required this.results,
  });

  final CatalogProvenance catalog;
  final String query;
  final int totalMatches;
  final List<GlobalIdRecord> results;
}

/// An exact asset-map record. Binary download is allowed only when
/// storedInRepository is true and the SHA-256 is present.
class ArchiveAsset {
  const ArchiveAsset(this.raw);

  final Map<String, dynamic> raw;
  String get assetKey => raw['asset_key']?.toString() ?? '';
  String get assetFilename => raw['asset_filename']?.toString() ?? '';
  String get storagePath => raw['storage_path']?.toString() ?? '';
  String get sha256 => raw['sha256']?.toString().toLowerCase() ?? '';
  bool get storedInRepository => raw['stored_in_repository'] == true;
  String get assetType => raw['asset_type']?.toString() ?? 'unknown';
}

class GlobalIdLookupResult {
  const GlobalIdLookupResult({
    required this.catalog,
    required this.globalId,
    required this.found,
    required this.globalIdRecord,
    required this.references,
    required this.unresolvedReferences,
    required this.assets,
    required this.raw,
  });

  final CatalogProvenance catalog;
  final String globalId;
  final bool found;
  final GlobalIdRecord? globalIdRecord;
  final List<Map<String, dynamic>> references;
  final List<Map<String, dynamic>> unresolvedReferences;
  final List<ArchiveAsset> assets;
  final Map<String, dynamic> raw;
}

/// Exact APK-authored GLB/SCTX dependencies for one direct GlobalID.
class ThreeDAssetLookupResult {
  const ThreeDAssetLookupResult({
    required this.catalog,
    required this.globalId,
    required this.found,
    required this.entityName,
    required this.tid,
    required this.totalReferences,
    required this.storedReferenceCount,
    required this.uniqueStoredBinaryCount,
    required this.metadataOnlyCount,
    required this.references,
    required this.raw,
  });

  final CatalogProvenance catalog;
  final String globalId;
  final bool found;
  final String? entityName;
  final String? tid;
  final int totalReferences;
  final int storedReferenceCount;
  final int uniqueStoredBinaryCount;
  final int metadataOnlyCount;
  /// Direct source-field rows; metadata-only references are kept for traceability.
  final List<Map<String, dynamic>> references;
  final Map<String, dynamic> raw;
}

class AssetIdentifierLookupResult {
  const AssetIdentifierLookupResult({
    required this.catalog,
    required this.namespace,
    required this.value,
    required this.found,
    required this.matchedIndexRecord,
    required this.assets,
    required this.counts,
    required this.raw,
  });

  final CatalogProvenance catalog;
  final String namespace;
  final String value;
  final bool found;
  final Map<String, dynamic>? matchedIndexRecord;
  final List<ArchiveAsset> assets;
  final Map<String, dynamic> counts;
  final Map<String, dynamic> raw;
}
class LocalizationEntry {
  const LocalizationEntry({
    required this.tid,
    required this.language,
    required this.table,
    required this.sourceFile,
    required this.sourceRowIndex,
    required this.textField,
    required this.text,
  });

  final String tid;
  final String language;
  final String table;
  final String sourceFile;
  final int? sourceRowIndex;
  final String? textField;
  final String? text;

  factory LocalizationEntry.fromJson(Map<String, dynamic> json) {
    return LocalizationEntry(
      tid: json['tid']?.toString() ?? '',
      language: json['language']?.toString() ?? '',
      table: json['table']?.toString() ?? '',
      sourceFile: json['source_file']?.toString() ?? '',
      sourceRowIndex: json['source_row_index'] is num
          ? (json['source_row_index'] as num).toInt()
          : null,
      textField: json['text_field']?.toString(),
      text: json['text']?.toString(),
    );
  }
}

class LocalizationLookupResult {
  const LocalizationLookupResult({
    required this.catalog,
    required this.tid,
    required this.language,
    required this.found,
    required this.matchedRecords,
    required this.translations,
    required this.raw,
  });

  final CatalogProvenance catalog;
  final String tid;
  final String language;
  final bool found;
  final int matchedRecords;
  final List<LocalizationEntry> translations;
  final Map<String, dynamic> raw;
}
class GameEntityLevel {
  const GameEntityLevel({
    required this.level,
    required this.sourceRowIndex,
    required this.fields,
    this.levelField,
    this.rowKind = 'level',
  });

  final String? level;
  final String? levelField;
  final String rowKind;
  final int sourceRowIndex;
  final Map<String, dynamic> fields;

  factory GameEntityLevel.fromJson(Map<String, dynamic> json) {
    final fields = json['fields'];
    return GameEntityLevel(
      level: json['level']?.toString(),
      levelField: json['level_field']?.toString(),
      rowKind: json['row_kind']?.toString() ?? 'level',
      sourceRowIndex: (json['source_row_index'] as num?)?.toInt() ?? 0,
      fields: fields is Map
          ? Map<String, dynamic>.unmodifiable(Map<String, dynamic>.from(fields))
          : const {},
    );
  }
}

class GameEntitySummary {
  const GameEntitySummary({
    required this.category,
    required this.name,
    required this.globalId,
    required this.tid,
    required this.infoTid,
    required this.villageType,
    required this.buildingClass,
    required this.productionBuilding,
    required this.sourceTable,
    required this.sourceFile,
    required this.sourceRowIndex,
    required this.levelCount,
    required this.sourceRowCount,
  });

  final String category;
  final String name;
  final String? globalId;
  final String? tid;
  final String? infoTid;
  final String? villageType;
  final String? buildingClass;
  final String? productionBuilding;
  final String sourceTable;
  final String sourceFile;
  final int sourceRowIndex;
  final int levelCount;
  final int sourceRowCount;

  factory GameEntitySummary.fromJson(Map<String, dynamic> json) {
    String? optionalString(String key) {
      final value = json[key];
      return value == null || value.toString().isEmpty ? null : value.toString();
    }

    return GameEntitySummary(
      category: json['category']?.toString() ?? '',
      name: json['name']?.toString() ?? '',
      globalId: optionalString('global_id'),
      tid: optionalString('tid'),
      infoTid: optionalString('info_tid'),
      villageType: optionalString('village_type'),
      buildingClass: optionalString('building_class'),
      productionBuilding: optionalString('production_building'),
      sourceTable: json['source_table']?.toString() ?? '',
      sourceFile: json['source_file']?.toString() ?? '',
      sourceRowIndex: (json['source_row_index'] as num?)?.toInt() ?? 0,
      levelCount: (json['level_count'] as num?)?.toInt() ?? 0,
      sourceRowCount: (json['source_row_count'] as num?)?.toInt() ??
          (json['level_count'] as num?)?.toInt() ?? 0,
    );
  }
}

class GameEntityProfile {
  const GameEntityProfile({
    required this.summary,
    required this.levels,
    required this.raw,
  });

  final GameEntitySummary summary;
  final List<GameEntityLevel> levels;
  final Map<String, dynamic> raw;

  String get name => summary.name;
  String get category => summary.category;
  String? get globalId => summary.globalId;
  String? get tid => summary.tid;
  String? get infoTid => summary.infoTid;
  String get sourceFile => summary.sourceFile;
  String get sourceTable => summary.sourceTable;
  int get sourceRowIndex => summary.sourceRowIndex;

  factory GameEntityProfile.fromJson(Map<String, dynamic> json) {
    final levelsJson = json['levels'];
    final levels = levelsJson is List
        ? levelsJson.whereType<Map>().map((item) {
            return GameEntityLevel.fromJson(Map<String, dynamic>.from(item));
          }).toList(growable: false)
        : const <GameEntityLevel>[];
    return GameEntityProfile(
      summary: GameEntitySummary.fromJson(json),
      levels: levels,
      raw: Map<String, dynamic>.unmodifiable(json),
    );
  }
}

class GameEntitySearchResult {
  const GameEntitySearchResult({
    required this.catalog,
    required this.query,
    required this.category,
    required this.totalMatches,
    required this.results,
    required this.raw,
  });

  final CatalogProvenance catalog;
  final String query;
  final String? category;
  final int totalMatches;
  final List<GameEntitySummary> results;
  final Map<String, dynamic> raw;
}

class GameEntityLookupResult {
  const GameEntityLookupResult({
    required this.catalog,
    required this.value,
    required this.category,
    required this.found,
    required this.ambiguous,
    required this.matchCount,
    required this.matches,
    required this.entity,
    required this.raw,
  });

  final CatalogProvenance catalog;
  final String value;
  final String? category;
  final bool found;
  final bool ambiguous;
  final int matchCount;
  final List<GameEntitySummary> matches;
  final GameEntityProfile? entity;
  final Map<String, dynamic> raw;
}

class _DigestCollector implements Sink<Digest> {
  Digest? digest;

  @override
  void add(Digest value) { digest = value; }

  @override
  void close() {}
}

class CocIdApiException implements Exception {
  const CocIdApiException(this.message, {this.statusCode, this.endpoint});

  final String message;
  final int? statusCode;
  final Uri? endpoint;

  @override
  String toString() => 'CocIdApiException: ' + message;
}

/// Dependency-light API client for Flutter/Dart mobile apps.
///
/// Network calls are asynchronous. Inject an http.Client to add custom
/// transport behaviour or tests; injected clients remain owned by the caller.
class CocIdArchiveClient {
  CocIdArchiveClient({
    Uri? baseUri,
    http.Client? httpClient,
    this.timeout = const Duration(seconds: 30),
  })  : baseUri = _validatedBase(baseUri ?? Uri.parse(defaultBaseUrl)),
        _client = httpClient ?? http.Client(),
        _ownsClient = httpClient == null {
    if (timeout <= Duration.zero) {
      throw ArgumentError.value(timeout, 'timeout', 'Must be positive.');
    }
  }

  static const defaultBaseUrl =
      'https://coc-id-lio-api.coc-id-lio.workers.dev/';

  final Uri baseUri;
  final Duration timeout;
  final http.Client _client;
  final bool _ownsClient;
  bool _closed = false;

  static Uri _validatedBase(Uri uri) {
    if (uri.scheme != 'https' ||
        uri.host.isEmpty ||
        uri.userInfo.isNotEmpty ||
        uri.hasQuery ||
        uri.hasFragment) {
      throw ArgumentError.value(uri, 'baseUri', 'A valid HTTPS base URL is required.');
    }
    final path = uri.path.endsWith('/') ? uri.path : uri.path + '/';
    return uri.replace(path: path);
  }

  void _checkOpen() {
    if (_closed) throw StateError('CocIdArchiveClient is closed.');
  }

  Uri _buildUri(String relativePath, [Map<String, String>? query]) {
    _checkOpen();
    if (relativePath.startsWith('/') ||
        relativePath.split('/').any((part) => part == '.' || part == '..')) {
      throw ArgumentError.value(relativePath, 'relativePath', 'Unsafe relative path.');
    }
    final uri = baseUri.resolve(relativePath);
    return query == null ? uri : uri.replace(queryParameters: query);
  }

  Future<Map<String, dynamic>> _getJson(
    String path, [
    Map<String, String>? query,
  ]) async {
    final uri = _buildUri(path, query);
    late http.Response response;
    try {
      response = await _client.get(
        uri,
        headers: const {'Accept': 'application/json'},
      ).timeout(timeout);
    } on TimeoutException {
      throw CocIdApiException('API request timed out.', endpoint: uri);
    } on SocketException catch (error) {
      throw CocIdApiException('Network error: ' + error.message, endpoint: uri);
    } on http.ClientException catch (error) {
      throw CocIdApiException('HTTP error: ' + error.message, endpoint: uri);
    }

    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw CocIdApiException(
        _readError(response.body),
        statusCode: response.statusCode,
        endpoint: uri,
      );
    }
    try {
      final decoded = jsonDecode(utf8.decode(response.bodyBytes));
      if (decoded is! Map) throw const FormatException('Expected JSON object.');
      return Map<String, dynamic>.from(decoded);
    } on FormatException catch (error) {
      throw CocIdApiException(
        'Invalid API JSON: ' + error.message,
        statusCode: response.statusCode,
        endpoint: uri,
      );
    }
  }

  String _readError(String body) {
    try {
      final value = jsonDecode(body);
      if (value is Map) {
        final message = value['detail'] ?? value['error'] ?? value['message'];
        if (message != null) return message.toString();
      }
    } on FormatException {
      // Fall through to bounded response text.
    }
    return body.isEmpty ? 'API request failed.' : body.substring(0, body.length.clamp(0, 500).toInt());
  }

  /// Search by GlobalID, source name, TID, source table or source file.
  Future<GlobalIdSearchResult> searchGlobalIds(
    String query, {
    int limit = 30,
  }) async {
    final normalized = query.trim();
    if (normalized.isEmpty || normalized.length > 100) {
      throw ArgumentError.value(query, 'query', 'Expected 1–100 characters.');
    }
    if (limit < 1 || limit > 80) {
      throw ArgumentError.value(limit, 'limit', 'Expected 1–80.');
    }

    final json = await _getJson(
      'v1/search/global-ids',
      {'q': normalized, 'limit': limit.toString()},
    );
    final catalog = json['catalog'];
    final rows = json['results'];
    return GlobalIdSearchResult(
      catalog: CatalogProvenance(
        catalog is Map ? Map<String, dynamic>.from(catalog) : const {},
      ),
      query: json['query']?.toString() ?? normalized,
      totalMatches: (json['total_matches'] as num?)?.toInt() ?? 0,
      results: rows is List
          ? rows.whereType<Map>().map((row) {
              return GlobalIdRecord(Map<String, dynamic>.from(row));
            }).toList(growable: false)
          : const [],
    );
  }

  static const _gameEntityCategories = {
    'buildings', 'defenses', 'troops', 'heroes', 'spells', 'traps', 'pets',
    'hero_equipment', 'guardians', 'squads',
    'capital_buildings', 'capital_troops', 'capital_spells', 'capital_traps',
    'capital_districts', 'capital_squads', 'obstacles', 'capital_obstacles',
    'scenery', 'skins', 'village_objects', 'capital_village_objects',
    'apprentices', 'seasonal_defenses', 'seasonal_defense_archetypes', 'mini_levels'
  };

  void _validateGameEntityCategory(String? category) {
    if (category != null && !_gameEntityCategories.contains(category.trim().toLowerCase())) {
      throw ArgumentError.value(category, 'category', 'Unsupported game entity category.');
    }
  }

  /// Search APK-derived game entities by name, GlobalID, TID or InfoTID.
  ///
  /// Omit [category] to search every category once. The defense view is
  /// excluded from the unfiltered search because defenses are also buildings.
  Future<GameEntitySearchResult> searchGameEntities(
    String query, {
    String? category,
    int limit = 30,
  }) async {
    final normalized = query.trim();
    final normalizedCategory = category?.trim().toLowerCase();
    if (normalized.isEmpty || normalized.length > 100) {
      throw ArgumentError.value(query, 'query', 'Expected 1–100 characters.');
    }
    if (limit < 1 || limit > 80) {
      throw ArgumentError.value(limit, 'limit', 'Expected 1–80.');
    }
    _validateGameEntityCategory(normalizedCategory);

    final params = <String, String>{
      'q': normalized,
      'limit': limit.toString(),
      if (normalizedCategory != null) 'category': normalizedCategory,
    };
    final json = await _getJson('v1/search/game-entities', params);
    Map<String, dynamic> asMap(dynamic value) =>
        value is Map ? Map<String, dynamic>.from(value) : const {};
    final rows = json['results'];
    return GameEntitySearchResult(
      catalog: CatalogProvenance(asMap(json['catalog'])),
      query: json['query'] is Map
          ? asMap(json['query'])['value']?.toString() ?? normalized
          : normalized,
      category: normalizedCategory,
      totalMatches: (json['total_matches'] as num?)?.toInt() ?? 0,
      results: rows is List
          ? rows.whereType<Map>().map((row) {
              return GameEntitySummary.fromJson(Map<String, dynamic>.from(row));
            }).toList(growable: false)
          : const [],
      raw: Map<String, dynamic>.unmodifiable(json),
    );
  }

  /// Resolve an exact GlobalID, name, TID or InfoTID to all source levels.
  ///
  /// When a name is shared by more than one category, [ambiguous] is true and
  /// [matches] lists the choices; [entity] is populated only for one exact hit.
  Future<GameEntityLookupResult> lookupGameEntity(
    String value, {
    String? category,
  }) async {
    final normalized = value.trim();
    final normalizedCategory = category?.trim().toLowerCase();
    if (normalized.isEmpty || normalized.length > 120) {
      throw ArgumentError.value(value, 'value', 'Expected 1–120 characters.');
    }
    _validateGameEntityCategory(normalizedCategory);

    final params = <String, String>{
      'value': normalized,
      if (normalizedCategory != null) 'category': normalizedCategory,
    };
    final json = await _getJson('v1/lookup/game-entity', params);
    Map<String, dynamic> asMap(dynamic value) =>
        value is Map ? Map<String, dynamic>.from(value) : const {};
    final rows = json['matches'];
    final entityJson = json['entity'];
    return GameEntityLookupResult(
      catalog: CatalogProvenance(asMap(json['catalog'])),
      value: normalized,
      category: normalizedCategory,
      found: json['found'] == true,
      ambiguous: json['ambiguous'] == true,
      matchCount: (json['match_count'] as num?)?.toInt() ?? 0,
      matches: rows is List
          ? rows.whereType<Map>().map((row) {
              return GameEntitySummary.fromJson(Map<String, dynamic>.from(row));
            }).toList(growable: false)
          : const [],
      entity: entityJson is Map
          ? GameEntityProfile.fromJson(Map<String, dynamic>.from(entityJson))
          : null,
      raw: Map<String, dynamic>.unmodifiable(json),
    );
  }

  /// Resolve direct APK GLB/SCTX dependencies for one GlobalID.
  ///
  /// Metadata-only references remain visible. Use [download3dAsset] only when
  /// the selected reference has downloadable=true.
  Future<ThreeDAssetLookupResult> lookup3dAssets(String globalId) async {
    _checkOpen();
    final id = globalId.trim();
    if (!RegExp(r'^[0-9]{1,32}  Future<GlobalIdLookupResult> lookupGlobalId(String globalId) async {
    final id = globalId.trim();
    if (!RegExp(r'^[0-9]{1,32}$').hasMatch(id)) {
      throw ArgumentError.value(globalId, 'globalId', 'Expected 1–32 digits.');
    }

    final json = await _getJson('v1/lookup/global-id', {'value': id});
    Map<String, dynamic> asMap(dynamic value) =>
        value is Map ? Map<String, dynamic>.from(value) : const {};
    List<Map<String, dynamic>> asMapList(dynamic value) => value is List
        ? value.whereType<Map>().map((row) => Map<String, dynamic>.from(row)).toList(growable: false)
        : const [];

    final row = json['global_id_record'];
    final assetRows = json['assets'];
    return GlobalIdLookupResult(
      catalog: CatalogProvenance(asMap(json['catalog'])),
      globalId: id,
      found: json['found'] == true,
      globalIdRecord: row is Map
          ? GlobalIdRecord(Map<String, dynamic>.from(row))
          : null,
      references: asMapList(json['references']),
      unresolvedReferences: asMapList(json['unresolved_references']),
      assets: assetRows is List
          ? assetRows.whereType<Map>().map((asset) {
              return ArchiveAsset(Map<String, dynamic>.from(asset));
            }).toList(growable: false)
          : const [],
      raw: Map<String, dynamic>.unmodifiable(json),
    );
  }

  /// Stream a binary to a temporary file. Return it only if its SHA-256
  /// matches the exact versioned catalog record.
  /// Resolve an exact ShortID, UUID or asset path through its own namespace.
  ///
  /// Namespace types are kept separate and exact-matched.
  Future<AssetIdentifierLookupResult> lookupAssetIdentifier(
    String namespace,
    String value,
  ) async {
    final normalizedNamespace = namespace.trim().toLowerCase();
    final normalizedValue = value.trim();
    final valid = switch (normalizedNamespace) {
      'short_id' => RegExp(r'^[0-9]{1,20}$').hasMatch(normalizedValue),
      'uuid' => RegExp(
          r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
          caseSensitive: false,
        ).hasMatch(normalizedValue),
      'path' => _isSafeAssetPath(normalizedValue),
      _ => false,
    };
    if (!valid) {
      throw ArgumentError.value(value, 'value', 'Invalid asset identifier for ' + normalizedNamespace + '.');
    }
    final json = await _getJson('v1/lookup/asset-identifier', {
      'namespace': normalizedNamespace,
      'value': normalizedValue,
    });
    Map<String, dynamic> asMap(dynamic value) =>
        value is Map ? Map<String, dynamic>.from(value) : const {};
    final assetRows = json['assets'];
    return AssetIdentifierLookupResult(
      catalog: CatalogProvenance(asMap(json['catalog'])),
      namespace: normalizedNamespace,
      value: normalizedValue,
      found: json['found'] == true,
      matchedIndexRecord: json['matched_index_record'] is Map
          ? asMap(json['matched_index_record'])
          : null,
      assets: assetRows is List
          ? assetRows.whereType<Map>().map((asset) {
              return ArchiveAsset(Map<String, dynamic>.from(asset));
            }).toList(growable: false)
          : const [],
      counts: asMap(json['counts']),
      raw: Map<String, dynamic>.unmodifiable(json),
    );
  }

  Future<AssetIdentifierLookupResult> lookupShortId(String shortId) =>
      lookupAssetIdentifier('short_id', shortId);

  Future<AssetIdentifierLookupResult> lookupUuid(String uuid) =>
      lookupAssetIdentifier('uuid', uuid);

  Future<AssetIdentifierLookupResult> lookupAssetPath(String assetPath) =>
      lookupAssetIdentifier('path', assetPath);

  bool _isSafeAssetPath(String path) {
    return path.isNotEmpty &&
        path.length <= 180 &&
        !path.startsWith('/') &&
        !path.split('/').any((part) => part.isEmpty || part == '.' || part == '..') &&
        RegExp(r'^[A-Za-z0-9._/-]+$').hasMatch(path);
  }

  Future<File> downloadAsset(
    ArchiveAsset asset, {
    required String gameDataVersion,
    required Directory destinationDirectory,
  }) async {
    _checkOpen();
    if (!asset.storedInRepository) {
      throw StateError('This asset has metadata only; no binary is stored.');
    }
    if (!RegExp(r'^[0-9]+\.[0-9]+\.[0-9]+$').hasMatch(gameDataVersion)) {
      throw ArgumentError.value(gameDataVersion, 'gameDataVersion', 'Invalid version.');
    }
    if (!RegExp(r'^[0-9a-f]{64}$').hasMatch(asset.sha256)) {
      throw StateError('Asset has no valid SHA-256 checksum.');
    }
    final storagePath = _validateStoragePath(asset.storagePath);
    await destinationDirectory.create(recursive: true);

    final filename = storagePath.split('/').last.replaceAll(
          RegExp(r'[^A-Za-z0-9._-]'),
          '_',
        );
    final destination = File(
      destinationDirectory.path +
          Platform.pathSeparator +
          asset.sha256 +
          '_' +
          filename,
    );
    if (await destination.exists()) {
      if (await _sha256File(destination) == asset.sha256) return destination;
      await destination.delete();
    }

    final uri = _buildUri('data/generated/' + gameDataVersion + '/' + storagePath);
    final request = http.Request('GET', uri)
      ..headers['Accept'] = 'application/octet-stream';
    late http.StreamedResponse response;
    try {
      response = await _client.send(request).timeout(timeout);
    } on TimeoutException {
      throw CocIdApiException('Asset download timed out.', endpoint: uri);
    } on SocketException catch (error) {
      throw CocIdApiException('Network error: ' + error.message, endpoint: uri);
    }
    if (response.statusCode < 200 || response.statusCode >= 300) {
      final body = await response.stream.bytesToString();
      throw CocIdApiException(
        _readError(body),
        statusCode: response.statusCode,
        endpoint: uri,
      );
    }

    final tempDirectory = await destinationDirectory.createTemp('.coc-id-');
    final temporary = File(tempDirectory.path + Platform.pathSeparator + 'download.part');
    final output = temporary.openWrite();
    final digestSink = _DigestCollector();
    final hashSink = sha256.startChunkedConversion(digestSink);
    var closed = false;

    try {
      await for (final chunk in response.stream) {
        hashSink.add(chunk);
        output.add(chunk);
      }
      hashSink.close();
      await output.flush();
      await output.close();
      closed = true;

      final actual = digestSink.digest!.toString();
      if (actual != asset.sha256) {
        throw StateError('SHA-256 mismatch. Expected ' + asset.sha256 + ', got ' + actual + '.');
      }
      if (await destination.exists()) await destination.delete();
      return await temporary.rename(destination.path);
    } finally {
      if (!closed) await output.close();
      if (await temporary.exists()) await temporary.delete();
      if (await tempDirectory.exists()) {
        await tempDirectory.delete(recursive: true);
      }
    }
  }

  /// Resolves a TID/InfoTID to the exact text stored in one APK localization table.
  /// Defaults to Vietnamese; pass en for the base English texts table.
  Future<LocalizationLookupResult> lookupLocalization(
    String tid, {
    String language = 'vi',
  }) async {
    final normalizedTid = tid.trim();
    final normalizedLanguage = language.trim().toLowerCase();
    if (!RegExp(r'^[A-Za-z0-9_]{1,120}$').hasMatch(normalizedTid)) {
      throw ArgumentError.value(tid, 'tid', 'Expected 1–120 letters, digits or underscores.');
    }
    if (!RegExp(r'^[a-z]{2,3}$').hasMatch(normalizedLanguage)) {
      throw ArgumentError.value(language, 'language', 'Expected a 2–3 letter language code.');
    }
    final json = await _getJson('v1/lookup/localization', {
      'tid': normalizedTid,
      'language': normalizedLanguage,
    });
    final catalogJson = json['catalog'];
    final translationRows = json['translations'];
    return LocalizationLookupResult(
      catalog: CatalogProvenance(
        catalogJson is Map ? Map<String, dynamic>.from(catalogJson) : const {},
      ),
      tid: normalizedTid,
      language: normalizedLanguage,
      found: json['found'] == true,
      matchedRecords: (json['matched_records'] as num?)?.toInt() ?? 0,
      translations: translationRows is List
          ? translationRows.whereType<Map>().map((row) {
              return LocalizationEntry.fromJson(Map<String, dynamic>.from(row));
            }).toList(growable: false)
          : const [],
      raw: Map<String, dynamic>.unmodifiable(json),
    );
  }

  String _validateStoragePath(String path) {
    final normalized = path.replaceAll('\\', '/');
    if (normalized.isEmpty ||
        normalized.startsWith('/') ||
        normalized.split('/').any((part) => part.isEmpty || part == '.' || part == '..') ||
        !RegExp(r'^[A-Za-z0-9._/-]+$').hasMatch(normalized)) {
      throw StateError('Missing or unsafe asset storage path.');
    }
    return normalized;
  }

  Future<String> _sha256File(File file) async {
    final digestSink = _DigestCollector();
    final hashSink = sha256.startChunkedConversion(digestSink);
    await for (final chunk in file.openRead()) {
      hashSink.add(chunk);
    }
    hashSink.close();
    return digestSink.digest!.toString();
  }

  void close() {
    if (_closed) return;
    _closed = true;
    if (_ownsClient) _client.close();
  }
}
).hasMatch(id)) {
      throw ArgumentError.value(globalId, 'globalId', 'Expected 1–32 digits.');
    }

    final json = await _getJson('v1/lookup/3d-assets', {'global_id': id});
    final catalogJson = json['catalog'];
    final rows = json['references'];
    return ThreeDAssetLookupResult(
      catalog: CatalogProvenance(
        catalogJson is Map ? Map<String, dynamic>.from(catalogJson) : const {},
      ),
      globalId: id,
      found: json['found'] == true,
      entityName: json['entity_name']?.toString(),
      tid: json['tid']?.toString(),
      totalReferences: (json['total_references'] as num?)?.toInt() ?? 0,
      storedReferenceCount: (json['stored_reference_count'] as num?)?.toInt() ?? 0,
      uniqueStoredBinaryCount:
          (json['unique_stored_binary_count'] as num?)?.toInt() ?? 0,
      metadataOnlyCount: (json['metadata_only_count'] as num?)?.toInt() ?? 0,
      references: rows is List
          ? rows.whereType<Map>().map((row) {
              return Map<String, dynamic>.from(row);
            }).toList(growable: false)
          : const [],
      raw: Map<String, dynamic>.unmodifiable(json),
    );
  }

  /// Download a reference returned by lookup3dAssets(), pinned to its lookup version.
  /// Metadata-only and unverified references fail closed before any network request.
  Future<File> download3dAsset(
    Map<String, dynamic> reference, {
    required String gameDataVersion,
    required Directory destinationDirectory,
  }) {
    _checkOpen();
    if (reference['downloadable'] != true) {
      throw StateError('This 3D reference is metadata-only or has not passed binary verification.');
    }
    final asset = ArchiveAsset({
      'stored_in_repository': true,
      'storage_path': reference['storage_path']?.toString() ?? '',
      'sha256': reference['sha256']?.toString().toLowerCase() ?? '',
      'asset_filename': reference['source_value']?.toString() ?? '',
      'asset_type': reference['asset_type']?.toString() ?? 'unknown',
    });
    return downloadAsset(
      asset,
      gameDataVersion: gameDataVersion,
      destinationDirectory: destinationDirectory,
    );
  }

  /// Resolve one GlobalID and all exact asset-map records in one API request.
  Future<GlobalIdLookupResult> lookupGlobalId(String globalId) async {
    final id = globalId.trim();
    if (!RegExp(r'^[0-9]{1,32}$').hasMatch(id)) {
      throw ArgumentError.value(globalId, 'globalId', 'Expected 1–32 digits.');
    }

    final json = await _getJson('v1/lookup/global-id', {'value': id});
    Map<String, dynamic> asMap(dynamic value) =>
        value is Map ? Map<String, dynamic>.from(value) : const {};
    List<Map<String, dynamic>> asMapList(dynamic value) => value is List
        ? value.whereType<Map>().map((row) => Map<String, dynamic>.from(row)).toList(growable: false)
        : const [];

    final row = json['global_id_record'];
    final assetRows = json['assets'];
    return GlobalIdLookupResult(
      catalog: CatalogProvenance(asMap(json['catalog'])),
      globalId: id,
      found: json['found'] == true,
      globalIdRecord: row is Map
          ? GlobalIdRecord(Map<String, dynamic>.from(row))
          : null,
      references: asMapList(json['references']),
      unresolvedReferences: asMapList(json['unresolved_references']),
      assets: assetRows is List
          ? assetRows.whereType<Map>().map((asset) {
              return ArchiveAsset(Map<String, dynamic>.from(asset));
            }).toList(growable: false)
          : const [],
      raw: Map<String, dynamic>.unmodifiable(json),
    );
  }

  /// Stream a binary to a temporary file. Return it only if its SHA-256
  /// matches the exact versioned catalog record.
  /// Resolve an exact ShortID, UUID or asset path through its own namespace.
  ///
  /// Namespace types are kept separate and exact-matched.
  Future<AssetIdentifierLookupResult> lookupAssetIdentifier(
    String namespace,
    String value,
  ) async {
    final normalizedNamespace = namespace.trim().toLowerCase();
    final normalizedValue = value.trim();
    final valid = switch (normalizedNamespace) {
      'short_id' => RegExp(r'^[0-9]{1,20}$').hasMatch(normalizedValue),
      'uuid' => RegExp(
          r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
          caseSensitive: false,
        ).hasMatch(normalizedValue),
      'path' => _isSafeAssetPath(normalizedValue),
      _ => false,
    };
    if (!valid) {
      throw ArgumentError.value(value, 'value', 'Invalid asset identifier for ' + normalizedNamespace + '.');
    }
    final json = await _getJson('v1/lookup/asset-identifier', {
      'namespace': normalizedNamespace,
      'value': normalizedValue,
    });
    Map<String, dynamic> asMap(dynamic value) =>
        value is Map ? Map<String, dynamic>.from(value) : const {};
    final assetRows = json['assets'];
    return AssetIdentifierLookupResult(
      catalog: CatalogProvenance(asMap(json['catalog'])),
      namespace: normalizedNamespace,
      value: normalizedValue,
      found: json['found'] == true,
      matchedIndexRecord: json['matched_index_record'] is Map
          ? asMap(json['matched_index_record'])
          : null,
      assets: assetRows is List
          ? assetRows.whereType<Map>().map((asset) {
              return ArchiveAsset(Map<String, dynamic>.from(asset));
            }).toList(growable: false)
          : const [],
      counts: asMap(json['counts']),
      raw: Map<String, dynamic>.unmodifiable(json),
    );
  }

  Future<AssetIdentifierLookupResult> lookupShortId(String shortId) =>
      lookupAssetIdentifier('short_id', shortId);

  Future<AssetIdentifierLookupResult> lookupUuid(String uuid) =>
      lookupAssetIdentifier('uuid', uuid);

  Future<AssetIdentifierLookupResult> lookupAssetPath(String assetPath) =>
      lookupAssetIdentifier('path', assetPath);

  bool _isSafeAssetPath(String path) {
    return path.isNotEmpty &&
        path.length <= 180 &&
        !path.startsWith('/') &&
        !path.split('/').any((part) => part.isEmpty || part == '.' || part == '..') &&
        RegExp(r'^[A-Za-z0-9._/-]+$').hasMatch(path);
  }

  Future<File> downloadAsset(
    ArchiveAsset asset, {
    required String gameDataVersion,
    required Directory destinationDirectory,
  }) async {
    _checkOpen();
    if (!asset.storedInRepository) {
      throw StateError('This asset has metadata only; no binary is stored.');
    }
    if (!RegExp(r'^[0-9]+\.[0-9]+\.[0-9]+$').hasMatch(gameDataVersion)) {
      throw ArgumentError.value(gameDataVersion, 'gameDataVersion', 'Invalid version.');
    }
    if (!RegExp(r'^[0-9a-f]{64}$').hasMatch(asset.sha256)) {
      throw StateError('Asset has no valid SHA-256 checksum.');
    }
    final storagePath = _validateStoragePath(asset.storagePath);
    await destinationDirectory.create(recursive: true);

    final filename = storagePath.split('/').last.replaceAll(
          RegExp(r'[^A-Za-z0-9._-]'),
          '_',
        );
    final destination = File(
      destinationDirectory.path +
          Platform.pathSeparator +
          asset.sha256 +
          '_' +
          filename,
    );
    if (await destination.exists()) {
      if (await _sha256File(destination) == asset.sha256) return destination;
      await destination.delete();
    }

    final uri = _buildUri('data/generated/' + gameDataVersion + '/' + storagePath);
    final request = http.Request('GET', uri)
      ..headers['Accept'] = 'application/octet-stream';
    late http.StreamedResponse response;
    try {
      response = await _client.send(request).timeout(timeout);
    } on TimeoutException {
      throw CocIdApiException('Asset download timed out.', endpoint: uri);
    } on SocketException catch (error) {
      throw CocIdApiException('Network error: ' + error.message, endpoint: uri);
    }
    if (response.statusCode < 200 || response.statusCode >= 300) {
      final body = await response.stream.bytesToString();
      throw CocIdApiException(
        _readError(body),
        statusCode: response.statusCode,
        endpoint: uri,
      );
    }

    final tempDirectory = await destinationDirectory.createTemp('.coc-id-');
    final temporary = File(tempDirectory.path + Platform.pathSeparator + 'download.part');
    final output = temporary.openWrite();
    final digestSink = _DigestCollector();
    final hashSink = sha256.startChunkedConversion(digestSink);
    var closed = false;

    try {
      await for (final chunk in response.stream) {
        hashSink.add(chunk);
        output.add(chunk);
      }
      hashSink.close();
      await output.flush();
      await output.close();
      closed = true;

      final actual = digestSink.digest!.toString();
      if (actual != asset.sha256) {
        throw StateError('SHA-256 mismatch. Expected ' + asset.sha256 + ', got ' + actual + '.');
      }
      if (await destination.exists()) await destination.delete();
      return await temporary.rename(destination.path);
    } finally {
      if (!closed) await output.close();
      if (await temporary.exists()) await temporary.delete();
      if (await tempDirectory.exists()) {
        await tempDirectory.delete(recursive: true);
      }
    }
  }

  /// Resolves a TID/InfoTID to the exact text stored in one APK localization table.
  /// Defaults to Vietnamese; pass en for the base English texts table.
  Future<LocalizationLookupResult> lookupLocalization(
    String tid, {
    String language = 'vi',
  }) async {
    final normalizedTid = tid.trim();
    final normalizedLanguage = language.trim().toLowerCase();
    if (!RegExp(r'^[A-Za-z0-9_]{1,120}$').hasMatch(normalizedTid)) {
      throw ArgumentError.value(tid, 'tid', 'Expected 1–120 letters, digits or underscores.');
    }
    if (!RegExp(r'^[a-z]{2,3}$').hasMatch(normalizedLanguage)) {
      throw ArgumentError.value(language, 'language', 'Expected a 2–3 letter language code.');
    }
    final json = await _getJson('v1/lookup/localization', {
      'tid': normalizedTid,
      'language': normalizedLanguage,
    });
    final catalogJson = json['catalog'];
    final translationRows = json['translations'];
    return LocalizationLookupResult(
      catalog: CatalogProvenance(
        catalogJson is Map ? Map<String, dynamic>.from(catalogJson) : const {},
      ),
      tid: normalizedTid,
      language: normalizedLanguage,
      found: json['found'] == true,
      matchedRecords: (json['matched_records'] as num?)?.toInt() ?? 0,
      translations: translationRows is List
          ? translationRows.whereType<Map>().map((row) {
              return LocalizationEntry.fromJson(Map<String, dynamic>.from(row));
            }).toList(growable: false)
          : const [],
      raw: Map<String, dynamic>.unmodifiable(json),
    );
  }

  String _validateStoragePath(String path) {
    final normalized = path.replaceAll('\\', '/');
    if (normalized.isEmpty ||
        normalized.startsWith('/') ||
        normalized.split('/').any((part) => part.isEmpty || part == '.' || part == '..') ||
        !RegExp(r'^[A-Za-z0-9._/-]+$').hasMatch(normalized)) {
      throw StateError('Missing or unsafe asset storage path.');
    }
    return normalized;
  }

  Future<String> _sha256File(File file) async {
    final digestSink = _DigestCollector();
    final hashSink = sha256.startChunkedConversion(digestSink);
    await for (final chunk in file.openRead()) {
      hashSink.add(chunk);
    }
    hashSink.close();
    return digestSink.digest!.toString();
  }

  void close() {
    if (_closed) return;
    _closed = true;
    if (_ownsClient) _client.close();
  }
}
