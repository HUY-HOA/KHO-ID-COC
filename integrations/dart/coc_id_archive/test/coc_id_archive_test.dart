import 'dart:convert';
import 'dart:io';

import 'package:coc_id_archive/coc_id_archive.dart';
import 'package:crypto/crypto.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:test/test.dart';

void main() {
  group('CocIdArchiveClient', () {
    test('search parses typed GlobalID rows and query parameters', () async {
      Uri? requested;
      final client = CocIdArchiveClient(
        httpClient: MockClient((request) async {
          requested = request.url;
          return http.Response(
            jsonEncode({
              'catalog': {
                'game_data_version': '19.32.2',
                'source_apk_build_version': '19.32.4',
                'source_apk_sha256': 'a' * 64,
                'coverage_status': 'partial',
              },
              'query': 'Town Hall',
              'total_matches': 1,
              'results': [
                {
                  'global_id': '1000001',
                  'references': [
                    {
                      'name': 'Town Hall',
                      'table': 'logic/buildings',
                      'text_id': 'TID_BUILDING_TOWN_HALL',
                    }
                  ],
                }
              ],
            }),
            200,
            headers: {'content-type': 'application/json'},
          );
        }),
      );

      final result = await client.searchGlobalIds(' Town Hall ', limit: 20);
      expect(requested!.path, '/v1/search/global-ids');
      expect(requested!.queryParameters, {'q': 'Town Hall', 'limit': '20'});
      expect(result.catalog.gameDataVersion, '19.32.2');
      expect(result.totalMatches, 1);
      expect(result.results.single.globalId, '1000001');
      expect(result.results.single.references.single.name, 'Town Hall');
      client.close();
    });

    test('lookup retains unresolved references and exact stored assets', () async {
      final client = CocIdArchiveClient(
        httpClient: MockClient((request) async {
          expect(request.url.path, '/v1/lookup/global-id');
          expect(request.url.queryParameters['value'], '1000001');
          return http.Response(
            jsonEncode({
              'catalog': {
                'game_data_version': '19.32.2',
                'source_apk_build_version': '19.32.4',
                'source_apk_sha256': 'a' * 64,
                'coverage_status': 'partial',
              },
              'found': true,
              'global_id_record': {
                'global_id': '1000001',
                'references': [
                  {'name': 'Town Hall', 'table': 'logic/buildings'}
                ],
              },
              'references': [
                {'field': 'SWF', 'status': 'matched', 'asset_keys': ['uuid:abc']}
              ],
              'unresolved_references': [
                {'field': 'OverrideExportNameBase', 'status': 'unresolved'}
              ],
              'assets': [
                {
                  'asset_key': 'uuid:abc',
                  'asset_filename': 'sc/buildings.sc',
                  'asset_type': 'SWF',
                  'stored_in_repository': true,
                  'storage_path': 'attachment-assets/files/sc/buildings.sc',
                  'sha256': 'b' * 64,
                }
              ],
              'counts': {'asset_records': 1, 'stored_asset_records': 1},
            }),
            200,
          );
        }),
      );

      final result = await client.lookupGlobalId('1000001');
      expect(result.found, isTrue);
      expect(result.globalIdRecord!.references.single.name, 'Town Hall');
      expect(result.unresolvedReferences.single['field'], 'OverrideExportNameBase');
      expect(result.assets.single.storedInRepository, isTrue);
      expect(result.assets.single.sha256, 'b' * 64);
      client.close();
    });

    test('game entity search parses typed summaries and category filters', () async {
      Uri? requested;
      final client = CocIdArchiveClient(
        httpClient: MockClient((request) async {
          requested = request.url;
          return http.Response(
            jsonEncode({
              'catalog': {'game_data_version': '19.32.2'},
              'query': {'value': 'Barbarian', 'category': 'troops'},
              'total_matches': 1,
              'results': [
                {
                  'category': 'troops',
                  'name': 'Barbarian',
                  'global_id': '4000000',
                  'tid': 'TID_BARBARIAN',
                  'info_tid': 'TID_CHARACTER_INFO_BARBARIAN',
                  'source_table': 'logic/characters',
                  'source_file': 'logic/characters.csv',
                  'source_row_index': 3,
                  'level_count': 14,
                  'source_row_count': 14,
                }
              ],
            }),
            200,
          );
        }),
      );

      final result = await client.searchGameEntities(
        ' Barbarian ',
        category: 'troops',
        limit: 20,
      );
      expect(requested!.path, '/v1/search/game-entities');
      expect(requested!.queryParameters, {
        'q': 'Barbarian',
        'category': 'troops',
        'limit': '20',
      });
      expect(result.catalog.gameDataVersion, '19.32.2');
      expect(result.totalMatches, 1);
      expect(result.results.single.globalId, '4000000');
      expect(result.results.single.levelCount, 14);
      client.close();
    });

    test('game entity lookup parses every level and preserves raw stat values', () async {
      final client = CocIdArchiveClient(
        httpClient: MockClient((request) async {
          expect(request.url.path, '/v1/lookup/game-entity');
          expect(request.url.queryParameters['value'], '4000000');
          expect(request.url.queryParameters['category'], 'troops');
          final summary = {
            'category': 'troops',
            'name': 'Barbarian',
            'global_id': '4000000',
            'tid': 'TID_BARBARIAN',
            'info_tid': 'TID_CHARACTER_INFO_BARBARIAN',
            'source_table': 'logic/characters',
            'source_file': 'logic/characters.csv',
            'source_row_index': 3,
            'level_count': 2,
            'source_row_count': 2,
          };
          return http.Response(
            jsonEncode({
              'catalog': {'game_data_version': '19.32.2'},
              'query': {'value': '4000000', 'category': 'troops'},
              'found': true,
              'ambiguous': false,
              'match_count': 1,
              'matches': [summary],
              'entity': {
                ...summary,
                'levels': [
                  {
                    'level': '1',
                    'level_field': 'Level',
                    'row_kind': 'level',
                    'source_row_index': 3,
                    'fields': {
                      'Hitpoints': '45',
                      'DPS': '9',
                      'AttackSpeed': '1000',
                    },
                  },
                  {
                    'level': '2',
                    'level_field': 'Level',
                    'row_kind': 'level',
                    'source_row_index': 4,
                    'fields': {'Hitpoints': '54', 'DPS': '11'},
                  }
                ],
              },
            }),
            200,
          );
        }),
      );

      final result = await client.lookupGameEntity(
        '4000000',
        category: 'troops',
      );
      expect(result.found, isTrue);
      expect(result.ambiguous, isFalse);
      expect(result.entity!.name, 'Barbarian');
      expect(result.entity!.levels, hasLength(2));
      expect(result.entity!.levels.first.sourceRowIndex, 3);
      expect(result.entity!.levels.first.fields['DPS'], '9');
      expect(result.entity!.levels.first.fields['AttackSpeed'], '1000');
      expect(result.entity!.levels.first.fields['AttackSpeed'], isA<String>());
      expect(result.entity!.levels.first.levelField, 'Level');
      expect(result.entity!.levels.first.rowKind, 'level');
      expect(result.entity!.summary.sourceRowCount, 2);
      client.close();
    });

    test('game entity SDK accepts the APK-backed Hero Equipment category', () async {
      Uri? requested;
      final client = CocIdArchiveClient(
        httpClient: MockClient((request) async {
          requested = request.url;
          return http.Response(
            jsonEncode({
              'catalog': {'game_data_version': '19.32.2'},
              'query': {'value': 'Barbarian Puppet', 'category': 'hero_equipment'},
              'total_matches': 0,
              'results': [],
            }),
            200,
          );
        }),
      );
      final result = await client.searchGameEntities(
        'Barbarian Puppet',
        category: 'hero_equipment',
      );
      expect(requested!.queryParameters['category'], 'hero_equipment');
      expect(result.results, isEmpty);
      client.close();
    });

    test('game entity SDK rejects unsupported categories before network access', () async {
      var requests = 0;
      final client = CocIdArchiveClient(
        httpClient: MockClient((request) async {
          requests++;
          return http.Response('{}', 200);
        }),
      );
      await expectLater(
        client.searchGameEntities('Barbarian', category: 'unknown'),
        throwsArgumentError,
      );
      await expectLater(
        client.lookupGameEntity('4000000', category: 'unknown'),
        throwsArgumentError,
      );
      expect(requests, 0);
      client.close();
    });

    test('asset identifier lookup keeps ShortID and UUID namespaces distinct', () async {
      var requestedNamespace = '';
      final client = CocIdArchiveClient(
        httpClient: MockClient((request) async {
          requestedNamespace = request.url.queryParameters['namespace'] ?? '';
          final value = request.url.queryParameters['value'] ?? '';
          return http.Response(
            jsonEncode({
              'catalog': {
                'game_data_version': '19.32.2',
                'source_apk_build_version': '19.32.4',
                'coverage_status': 'partial',
              },
              'query': {'namespace': requestedNamespace, 'value': value},
              'found': true,
              'matched_index_record': requestedNamespace == 'short_id'
                  ? {'short_id': value, 'asset_keys': ['uuid:test']}
                  : requestedNamespace == 'path'
                      ? {'path': value, 'asset_keys': ['uuid:test']}
                      : {'uuid': value.toLowerCase(), 'asset_keys': ['uuid:test']},
              'assets': [
                {
                  'asset_key': 'uuid:test',
                  'asset_filename': 'test.sctx',
                  'stored_in_repository': true,
                  'storage_path': '2d-assets/files/test.sctx',
                  'sha256': 'b' * 64,
                }
              ],
              'counts': {'asset_records': 1, 'stored_asset_records': 1},
            }),
            200,
          );
        }),
      );

      final shortId = await client.lookupShortId('3788967');
      expect(requestedNamespace, 'short_id');
      expect(shortId.found, isTrue);
      expect(shortId.matchedIndexRecord!['short_id'], '3788967');
      expect(shortId.assets.single.assetKey, 'uuid:test');

      final uuid = '1a94981f-0244-3a4c-c2af-c19c01806abd';
      final uuidResult = await client.lookupUuid(uuid.toUpperCase());
      expect(requestedNamespace, 'uuid');
      expect(uuidResult.matchedIndexRecord!['uuid'], uuid);

      final pathResult = await client.lookupAssetPath('sc/buildings.sc');
      expect(requestedNamespace, 'path');
      expect(pathResult.matchedIndexRecord!['path'], 'sc/buildings.sc');

      await expectLater(client.lookupUuid('not-a-uuid'), throwsArgumentError);
      await expectLater(client.lookupAssetPath('../secret.txt'), throwsArgumentError);
      client.close();
    });

    test('localization lookup returns translated text and source provenance', () async {
      Uri? requested;
      final client = CocIdArchiveClient(
        httpClient: MockClient((request) async {
          requested = request.url;
          return http.Response.bytes(
            utf8.encode(jsonEncode({
              'schema_version': 1,
              'catalog': {
                'game_data_version': '19.32.2',
                'source_apk_build_version': '19.32.4',
                'source_apk_sha256': 'a' * 64,
                'coverage_status': 'partial',
              },
              'query': {
                'type': 'TID',
                'value': 'TID_BUILDING_CANNON',
                'language': 'vi',
              },
              'found': true,
              'matched_records': 1,
              'translations': [
                {
                  'tid': 'TID_BUILDING_CANNON',
                  'language': 'vi',
                  'table': 'localization/vi',
                  'source_file': 'localization/vi.csv',
                  'source_row_index': 18,
                  'text_field': 'VI',
                  'text': 'Đại bác',
                }
              ],
            })),
            200,
            headers: {'content-type': 'application/json; charset=utf-8'},
          );
        }),
      );

      final result = await client.lookupLocalization('TID_BUILDING_CANNON');
      expect(requested!.path, '/v1/lookup/localization');
      expect(requested!.queryParameters, {
        'tid': 'TID_BUILDING_CANNON',
        'language': 'vi',
      });
      expect(result.found, isTrue);
      expect(result.translations.single.text, 'Đại bác');
      expect(result.translations.single.sourceRowIndex, 18);
      expect(result.translations.single.sourceFile, 'localization/vi.csv');
      client.close();
    });

    test('localization lookup accepts English and rejects malformed values', () async {
      var requestedLanguage = '';
      final client = CocIdArchiveClient(
        httpClient: MockClient((request) async {
          requestedLanguage = request.url.queryParameters['language'] ?? '';
          return http.Response(
            jsonEncode({
              'catalog': {'game_data_version': '19.32.2'},
              'query': {
                'type': 'TID',
                'value': 'TID_BUILDING_CANNON',
                'language': requestedLanguage,
              },
              'found': true,
              'matched_records': 1,
              'translations': [
                {
                  'tid': 'TID_BUILDING_CANNON',
                  'language': 'en',
                  'table': 'localization/texts',
                  'source_file': 'localization/texts.csv',
                  'source_row_index': 18,
                  'text_field': 'EN',
                  'text': 'Cannon',
                }
              ],
            }),
            200,
          );
        }),
      );

      final result = await client.lookupLocalization(
        'TID_BUILDING_CANNON',
        language: 'en',
      );
      expect(requestedLanguage, 'en');
      expect(result.translations.single.text, 'Cannon');
      await expectLater(
        client.lookupLocalization('../private'),
        throwsArgumentError,
      );
      await expectLater(
        client.lookupLocalization('TID_BUILDING_CANNON', language: 'eng!'),
        throwsArgumentError,
      );
      client.close();
    });

    test('3D lookup preserves direct dependencies and blocks metadata-only downloads', () async {
      final client = CocIdArchiveClient(
        httpClient: MockClient((request) async {
          expect(request.url.path, '/v1/lookup/3d-assets');
          expect(request.url.queryParameters, {'global_id': '52000000'});
          return http.Response(
            jsonEncode({
              'catalog': {
                'game_data_version': '19.32.2',
                'source_apk_build_version': '19.32.4',
                'source_apk_sha256': 'a' * 64,
                'coverage_status': 'partial',
              },
              'query': {'global_id': '52000000'},
              'found': true,
              'entity_name': 'BarbarianKingDefault',
              'tid': 'TID_BARBARIAN_KING',
              'total_references': 2,
              'stored_reference_count': 1,
              'unique_stored_binary_count': 1,
              'metadata_only_count': 1,
              'references': [
                {
                  'source_field': 'Geometry',
                  'source_value': 'sc3d/barbking_default_geo.glb',
                  'binary_status': 'STORED_SIZE_SHA256_VERIFIED',
                  'downloadable': true,
                  'storage_path': '3d-assets/sc3d/barbking_default_geo.glb',
                  'size_bytes': 1234,
                  'sha256': 'b' * 64,
                },
                {
                  'source_field': 'NormalMap',
                  'source_value': 'sc3d/barbking_default_normal.sctx',
                  'binary_status': 'EXACT_METADATA_ONLY',
                  'downloadable': false,
                  'storage_path': null,
                  'size_bytes': null,
                  'sha256': null,
                },
              ],
            }),
            200,
            headers: {'content-type': 'application/json'},
          );
        }),
      );

      final result = await client.lookup3dAssets(' 52000000 ');
      expect(result.catalog.gameDataVersion, '19.32.2');
      expect(result.globalId, '52000000');
      expect(result.found, isTrue);
      expect(result.entityName, 'BarbarianKingDefault');
      expect(result.totalReferences, 2);
      expect(result.storedReferenceCount, 1);
      expect(result.metadataOnlyCount, 1);
      expect(result.references[0]['source_field'], 'Geometry');
      expect(result.references[0]['downloadable'], isTrue);
      expect(result.references[1]['binary_status'], 'EXACT_METADATA_ONLY');

      await expectLater(
        client.download3dAsset(
          result.references[1],
          gameDataVersion: result.catalog.gameDataVersion,
          destinationDirectory: Directory.systemTemp,
        ),
        throwsStateError,
      );
      client.close();
    });

    test('download streams to cache and verifies SHA-256', () async {
      final bytes = utf8.encode('COC-ID-LIO Dart SDK test asset');
      final checksum = sha256.convert(bytes).toString();
      Uri? requested;
      final client = CocIdArchiveClient(
        httpClient: MockClient((request) async {
          requested = request.url;
          return http.Response.bytes(bytes, 200);
        }),
      );
      final directory = await Directory.systemTemp.createTemp('coc-id-dart-test-');
      addTearDown(() async => directory.delete(recursive: true));
      final asset = ArchiveAsset({
        'asset_key': 'uuid:test',
        'asset_filename': 'example.bin',
        'asset_type': 'test',
        'stored_in_repository': true,
        'storage_path': 'support-assets/files/example.bin',
        'sha256': checksum,
      });

      final file = await client.downloadAsset(
        asset,
        gameDataVersion: '19.32.2',
        destinationDirectory: directory,
      );
      expect(requested!.path,
          '/data/generated/19.32.2/support-assets/files/example.bin');
      expect(await file.readAsBytes(), bytes);

      final cached = await client.downloadAsset(
        asset,
        gameDataVersion: '19.32.2',
        destinationDirectory: directory,
      );
      expect(cached.path, file.path);
      client.close();
    });

    test('rejects metadata-only and unsafe assets before network access', () async {
      var requests = 0;
      final client = CocIdArchiveClient(
        httpClient: MockClient((request) async {
          requests++;
          return http.Response('', 404);
        }),
      );
      final directory = await Directory.systemTemp.createTemp('coc-id-dart-test-');
      addTearDown(() async => directory.delete(recursive: true));

      final metadataOnly = ArchiveAsset({
        'asset_key': 'uuid:metadata',
        'stored_in_repository': false,
      });
      await expectLater(
        client.downloadAsset(
          metadataOnly,
          gameDataVersion: '19.32.2',
          destinationDirectory: directory,
        ),
        throwsStateError,
      );

      final unsafe = ArchiveAsset({
        'asset_key': 'uuid:unsafe',
        'stored_in_repository': true,
        'storage_path': '../private.txt',
        'sha256': 'c' * 64,
      });
      await expectLater(
        client.downloadAsset(
          unsafe,
          gameDataVersion: '19.32.2',
          destinationDirectory: directory,
        ),
        throwsStateError,
      );
      expect(requests, 0);
      client.close();
    });

    test('rejects invalid GlobalIDs and insecure base URLs', () async {
      expect(
        () => CocIdArchiveClient(baseUri: Uri.parse('http://example.com')),
        throwsArgumentError,
      );
      final client = CocIdArchiveClient(
        httpClient: MockClient((request) async => http.Response('{}', 200)),
      );
      await expectLater(client.lookupGlobalId('abc'), throwsArgumentError);
      client.close();
    });

    test('decodes structured API errors', () async {
      final client = CocIdArchiveClient(
        httpClient: MockClient((request) async {
          return http.Response(
            jsonEncode({'error': 'Invalid GlobalID.'}),
            400,
          );
        }),
      );
      await expectLater(
        client.lookupGlobalId('123456'),
        throwsA(
          isA<CocIdApiException>()
              .having((error) => error.statusCode, 'statusCode', 400)
              .having((error) => error.message, 'message', 'Invalid GlobalID.'),
        ),
      );
      client.close();
    });
  });
}
