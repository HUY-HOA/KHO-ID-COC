#!/usr/bin/env python3
"""Unit tests for the ID-to-visual crosswalk validator."""
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.validate_id_visual_crosswalk import CrosswalkError, validate_effect_dependencies, validate_payload, validate_projectile_export_dependencies, validate_particle_emitter_dependencies


def fixture():
    direct_link = {
        "class": "2D",
        "relationType": "DIRECT_ASSET_PATH",
        "source": {"table": "logic/skins", "file": "logic/skins.csv", "row": 3,
                   "field": "Icon", "value": "image/skin_icons/hero.sctx", "levelFields": {}},
        "relation": {"exportName": None, "containerPath": None, "assetKey": "uuid:test", "assetType": "sctx"},
        "asset": {"assetId": "apk:test", "path": "2d-assets/files/image/skin_icons/hero.sctx",
                  "sha256": "a" * 64, "sizeBytes": 128,
                  "binaryStatus": "HASH_MATCHED_BY_CANDIDATE_GENERATOR"},
        "candidateStatus": "EXACT_DIRECT_ARTWORK_BINARY_CANDIDATE",
        "semanticReviewStatus": "NEEDS_VISUAL_REVIEW",
        "mappingStatus": "NOT_VERIFIED",
    }
    extra_link = copy.deepcopy(direct_link)
    extra_link.update({
        "class": "3D",
        "relationType": "CSV_3D_ASSET",
        "source": {"table": "csv/3d", "file": "3d.csv", "row": 2,
                   "field": "Geometry", "value": "sc3d/model.glb", "levelFields": {}},
        "asset": {"assetId": "3d-assets/sc3d/model.glb", "path": "3d-assets/sc3d/model.glb",
                  "sha256": "b" * 64, "sizeBytes": 256,
                  "binaryStatus": "EXACT_PATH_AND_STORED_BINARY"},
        "candidateStatus": "EXACT_3D_TABLE_PATH_MATCH",
    })
    rows = [
        {"globalId": "52000000", "identityType": "CANONICAL_LOGIC_ITEM",
         "name": "Test Hero", "category": "skins", "base": "UNKNOWN",
         "sourceTables": ["logic/skins"], "tids": [], "infoTids": [],
         "sourceIdentityRefs": 1, "twoDReferenceCount": 1, "threeDReferenceCount": 0,
         "otherVisualReferenceCount": 0, "coverageStatus": "HAS_2D_CANDIDATE_ONLY",
         "candidateLinks": [direct_link]},
        {"globalId": "69000000", "identityType": "DIRECT_CSV_3D_ENTITY_NOT_IN_CANONICAL_ITEM_REGISTRY",
         "name": "Test Effect", "category": None, "base": "UNKNOWN",
         "sourceTables": ["csv/3d"], "tids": [], "infoTids": [],
         "sourceIdentityRefs": 1, "twoDReferenceCount": 0, "threeDReferenceCount": 1,
         "otherVisualReferenceCount": 0, "coverageStatus": "HAS_3D_CANDIDATE_ONLY",
         "candidateLinks": [extra_link]},
    ]
    manifest = {
        "schemaVersion": 1, "reportType": "canonical-item-id-visual-crosswalk",
        "catalog": {"gameDataVersion": "19.32.2", "sourceApkBuildVersion": "19.32.4",
                    "sourceApkSha256": "c" * 64, "coverageStatus": "partial"},
        "chunks": [{"path": "part-0001.json", "recordCount": 2,
                    "firstGlobalId": "52000000", "lastGlobalId": "69000000"}],
        "summary": {
            "canonicalItems": 1, "idsWithAnyVisualCandidates": 1,
            "idsWith2dCandidates": 1, "idsWith3dCandidates": 0,
            "idsWithBoth2dAnd3D": 0, "idsWithBoth2dAnd3dCandidates": 0,
            "idsWithoutDirectVisualCandidates": 0, "directCandidateLinks": 1,
            "linksClassified2d": 1, "linksClassified3d": 0,
            "hashMatchedCandidateLinks": 1, "metadataOnlyCandidateLinks": 0,
            "supplementalCsv3dEntities": 1, "supplementalCsv3dReferences": 1,
            "noGlobalIdSceneryReferences": 0,
            "supplementalScindexEntities": 0, "supplementalScindexLinks": 0,
            "scindexAssetContainerIds": 0, "scindexAssetContainerLinks": 0,
            "scindex2dAtlasIds": 0, "scindex2dAtlasLinks": 0,
            "environmentGlobalIds": 0, "environmentTextureReferences": 0,
            "environmentUniqueTextureAssets": 0, "exactPathAndStoredBinaryLinks": 1,
            "verifiedItemArtworkMappings": 0, "runtimeApprovedMappings": 0,
        }
    }
    unbound = {"recordCount": 0, "records": []}
    return manifest, [{"part": 1, "recordCount": 2, "items": rows}], unbound


class CrosswalkValidatorTests(unittest.TestCase):
    def test_accepts_exact_projectile_export_with_stored_binary(self):
        payload = {
            "recordCount": 1,
            "records": [{
                "sourceGlobalId": "52000016", "sourceName": "WarriorQueen",
                "sourceTable": "logic/skins", "sourceFile": "logic/skins.csv",
                "sourceRowIndex": 24, "sourceField": "ProjectileVis",
                "sourceValue": "ArcherQueenCNY arrow",
                "projectileSource": {"table": "csv/skin_projectile_vis",
                                     "file": "skin_projectile_vis.csv",
                                     "rowIndex": 11, "name": "ArcherQueenCNY arrow",
                                     "swfPath": "sc/buildings.sc",
                                     "exportName": "hero_cny_multi_arrow"},
                "movieClipMatchCount": 1,
                "exactMovieClipMatches": [{
                    "sourceTable": "movie-clip", "sourceRowIndex": 2294,
                    "exportName": "hero_cny_multi_arrow", "swfPath": "sc/buildings.sc",
                    "swfAsset": {"mapping_status": "matched_exact",
                                 "asset_map": {"asset_filename": "sc/buildings.sc",
                                               "asset_type": "SWF",
                                               "uuid": "4b18244b-4080-fcdd-00cb-8a4990dfdfd8",
                                               "present_in_apk": True, "stored_in_repository": True,
                                               "storage_path": "attachment-assets/files/sc/buildings.sc",
                                               "sha256": "b" * 64}},
                    "payloadReference": {"binary_source": "binary-indexes/data__assetdata.scindex.bin",
                                         "payload_size": 68, "payload_sha256": "a" * 64}
                }]
            }]
        }
        manifest = {
            "schemaVersion": 1,
            "reportType": "exact-projectile-visual-export-dependencies",
            "catalog": {"gameDataVersion": "19.32.2", "sourceApkBuildVersion": "19.32.4",
                        "sourceApkSha256": "99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0"},
            "matchPolicy": "Exact case-sensitive Name equality in csv/skin_projectile_vis followed by exact case-sensitive (SWF path, ExportName) pair in assetdata.scindex/movie-clip.",
            "summary": {"sourceReferences": 1,
            "uniqueSourceGlobalIds": 1, "uniqueProjectileNames": 1,
            "uniqueMovieClipExportRows": 1, "uniqueMovieClipExports": 1,
            "uniqueSwfContainers": 1, "exactUniqueMovieClipMatches": 1,
            "noExactMovieClipMatches": 0, "ambiguousMovieClipMatches": 0,
            "referencesToStoredSwfBinaries": 1, "referencesToMissingSwfBinaries": 0,
            "uniqueStoredSwfBinaries": 1, "uniqueMissingSwfBinaries": 0
        }};

        result = validate_projectile_export_dependencies(manifest, payload)
        self.assertEqual(result["exactMovieClipExports"], 1)
        self.assertEqual(result["referencesToStoredSwfBinaries"], 1)

    def test_rejects_projectile_export_name_mismatch(self):
        # A separate fixture ensures a wrong export cannot pass as exact.
        payload = {
            "recordCount": 1,
            "records": [{
                "sourceGlobalId": "52000016", "sourceName": "WarriorQueen",
                "sourceTable": "logic/skins", "sourceFile": "logic/skins.csv",
                "sourceRowIndex": 24, "sourceField": "ProjectileVis",
                "sourceValue": "ArcherQueenCNY arrow",
                "projectileSource": {"table": "csv/skin_projectile_vis", "file": "skin_projectile_vis.csv",
                                     "rowIndex": 11, "name": "ArcherQueenCNY arrow",
                                     "swfPath": "sc/buildings.sc", "exportName": "hero_cny_multi_arrow"},
                "movieClipMatchCount": 1,
                "exactMovieClipMatches": [{
                    "sourceTable": "movie-clip", "sourceRowIndex": 2294,
                    "exportName": "wrong_export", "swfPath": "sc/buildings.sc",
                    "swfAsset": {"mapping_status": "matched_exact", "asset_map": {
                        "asset_filename": "sc/buildings.sc", "asset_type": "SWF",
                        "uuid": "4b18244b-4080-fcdd-00cb-8a4990dfdfd8",
                        "present_in_apk": True, "stored_in_repository": True,
                        "storage_path": "attachment-assets/files/sc/buildings.sc", "sha256": "b" * 64}},
                    "payloadReference": {"binary_source": "binary-indexes/data__assetdata.scindex.bin",
                                         "payload_size": 68, "payload_sha256": "a" * 64}
                }]
            }]
        }
        manifest = {
            "schemaVersion": 1,
            "reportType": "exact-projectile-visual-export-dependencies",
            "catalog": {"gameDataVersion": "19.32.2", "sourceApkBuildVersion": "19.32.4",
                        "sourceApkSha256": "99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0"},
            "matchPolicy": "Exact case-sensitive Name equality in csv/skin_projectile_vis followed by exact case-sensitive (SWF path, ExportName) pair in assetdata.scindex/movie-clip.",
            "summary": {"sourceReferences": 1,
            "uniqueSourceGlobalIds": 1, "uniqueProjectileNames": 1,
            "uniqueMovieClipExportRows": 1, "uniqueMovieClipExports": 1,
            "uniqueSwfContainers": 1, "exactUniqueMovieClipMatches": 1,
            "noExactMovieClipMatches": 0, "ambiguousMovieClipMatches": 0,
            "referencesToStoredSwfBinaries": 1, "referencesToMissingSwfBinaries": 0,
            "uniqueStoredSwfBinaries": 1, "uniqueMissingSwfBinaries": 0
        }};

        with self.assertRaisesRegex(CrosswalkError, "exactly match SWF path and ExportName"):
            validate_projectile_export_dependencies(manifest, payload)

    def test_accepts_exact_particle_emitter_globalid_link(self):
        report = {
            "schemaVersion": 1,
            "reportType": "exact-particle-emitter-globalid-dependencies",
            "catalog": {"gameDataVersion": "19.32.2", "sourceApkBuildVersion": "19.32.4",
                        "sourceApkSha256": "99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0"},
            "matchPolicy": "Exact case-sensitive Emitter value to particle_emitters_logic.Name with a direct GlobalID. No fuzzy, normalized, substring or inferred matching.",
            "links": [{
                "sourceGlobalId": "58000496", "sourceName": "ps_bk_Japan25Skin_Attack",
                "sourceTable": "csv/particle_effects_3d", "sourceFile": "particle_effects_3d.csv",
                "sourceRowIndex": 2058, "sourceField": "Emitter", "sourceValue": "e_bk_Japan25Skin_AttackSlash",
                "sourceArrayIndex": 0, "targetTable": "csv/particle_emitters_logic",
                "targetSourceFile": "csv/particle_emitters_logic.scindex", "targetGlobalId": "10002304",
                "targetName": "e_bk_Japan25Skin_AttackSlash", "targetSourceRowIndex": 3613,
                "matchMethod": "EXACT_CASE_SENSITIVE_NAME_TO_GLOBALID", "status": "EXACT_UNIQUE_GLOBALID_LINK"
            }],
            "unresolved": [], "ambiguous": [],
            "summary": {
                "sourceReferences": 1, "uniqueSourceParticleEffectIds": 1, "uniqueEmitterNames": 1,
                "exactUniqueEmitterGlobalIdLinks": 1, "unresolvedEmitterGlobalIdLinks": 0,
                "ambiguousEmitterGlobalIdLinks": 0, "uniqueEmitterTargetGlobalIds": 1,
                "unresolvedByReason": {}
            }
        }
        result = validate_particle_emitter_dependencies(report)
        self.assertEqual(result["exactLinks"], 1)
        self.assertEqual(result["unresolved"], 0)

    def test_rejects_fuzzy_particle_emitter_link(self):
        report = {
            "schemaVersion": 1, "reportType": "exact-particle-emitter-globalid-dependencies",
            "catalog": {"gameDataVersion": "19.32.2", "sourceApkBuildVersion": "19.32.4",
                        "sourceApkSha256": "99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0"},
            "matchPolicy": "Exact case-sensitive Emitter value to particle_emitters_logic.Name with a direct GlobalID. No fuzzy, normalized, substring or inferred matching.",
            "links": [{
                "sourceGlobalId": "58000496", "sourceName": "ps_bk_Japan25Skin_Attack",
                "sourceTable": "csv/particle_effects_3d", "sourceFile": "particle_effects_3d.csv",
                "sourceRowIndex": 2058, "sourceField": "Emitter", "sourceValue": "e_bk_Japan25Skin_AttackSlash",
                "sourceArrayIndex": 0, "targetTable": "csv/particle_emitters_logic",
                "targetSourceFile": "csv/particle_emitters_logic.scindex", "targetGlobalId": "10002304",
                "targetName": "e_bk_Japan25Skin_AttackSlash", "targetSourceRowIndex": 3613,
                "matchMethod": "FUZZY_MATCH", "status": "EXACT_UNIQUE_GLOBALID_LINK"
            }],
            "unresolved": [], "ambiguous": [],
            "summary": {
                "sourceReferences": 1, "uniqueSourceParticleEffectIds": 1, "uniqueEmitterNames": 1,
                "exactUniqueEmitterGlobalIdLinks": 1, "unresolvedEmitterGlobalIdLinks": 0,
                "ambiguousEmitterGlobalIdLinks": 0, "uniqueEmitterTargetGlobalIds": 1,
                "unresolvedByReason": {}
            }
        }
        with self.assertRaisesRegex(CrosswalkError, "exact case-sensitive matching"):
            validate_particle_emitter_dependencies(report)

    def test_accepts_exact_globalid_effect_dependency(self):
        report = {
            "schemaVersion": 1,
            "reportType": "exact-globalid-effect-dependencies",
            "catalog": {"gameDataVersion": "19.32.2", "sourceApkBuildVersion": "19.32.4",
                        "sourceApkSha256": "99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0"},
            "matchPolicy": "Exact case-sensitive Name equality to a row with a direct GlobalID; no normalization, fuzzy matching, substring matching, or guessed IDs.",
            "links": [{
                "sourceGlobalId": "52000000", "sourceName": "BarbarianKingDefault",
                "sourceTable": "logic/skins", "sourceFile": "logic/skins.csv",
                "sourceRowIndex": 3, "sourceField": "DeployEffect",
                "sourceValue": "Barbarian King Deploy", "targetTable": "logic/effects_logic",
                "targetSourceFile": "logic/effects_logic.scindex", "targetGlobalId": "9000230",
                "targetName": "Barbarian King Deploy", "targetSourceRowIndex": 536,
                "matchMethod": "EXACT_CASE_SENSITIVE_NAME_TO_GLOBALID",
                "status": "EXACT_UNIQUE_GLOBALID_LINK", "renderApproval": "NOT_APPROVED"
            }],
            "unresolved": [], "ambiguous": [],
            "summary": {
                "exactUniqueLinks": 1, "uniqueSourceGlobalIds": 1, "uniqueTargetGlobalIds": 1,
                "exactLinksBySourceField": {"DeployEffect": 1},
                "exactLinksBySourceTable": {"logic/skins": 1},
                "exactLinksByTargetTable": {"logic/effects_logic": 1},
                "unresolvedReferences": 0, "unresolvedBySourceTable": {}, "unresolvedBySourceField": {},
                "ambiguousExactMatches": 0,
                "excludedNonReferenceFields": 0, "excludedNonReferenceFieldsByField": {},
                "projectileFieldsResolvedBySeparateExactExportReport": 300
            }
        }
        result = validate_effect_dependencies(report)
        self.assertEqual(result["exactLinks"], 1)
        self.assertEqual(result["uniqueTargetIds"], 1)

    def test_rejects_fuzzy_effect_dependency(self):
        report = {
            "schemaVersion": 1, "reportType": "exact-globalid-effect-dependencies",
            "catalog": {"gameDataVersion": "19.32.2", "sourceApkBuildVersion": "19.32.4",
                        "sourceApkSha256": "99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0"},
            "matchPolicy": "Exact case-sensitive Name equality to a row with a direct GlobalID; no normalization, fuzzy matching, substring matching, or guessed IDs.",
            "links": [{
                "sourceGlobalId": "52000000", "sourceName": "BarbarianKingDefault",
                "sourceTable": "logic/skins", "sourceFile": "logic/skins.csv",
                "sourceRowIndex": 3, "sourceField": "DeployEffect",
                "sourceValue": "Barbarian King Deploy", "targetTable": "logic/effects_logic",
                "targetSourceFile": "logic/effects_logic.scindex", "targetGlobalId": "9000230",
                "targetName": "Barbarian King Deploy", "targetSourceRowIndex": 536,
                "matchMethod": "FUZZY_NAME_MATCH", "status": "EXACT_UNIQUE_GLOBALID_LINK",
                "renderApproval": "NOT_APPROVED"
            }],
            "unresolved": [], "ambiguous": [],
            "summary": {
                "exactUniqueLinks": 1, "uniqueSourceGlobalIds": 1, "uniqueTargetGlobalIds": 1,
                "exactLinksBySourceField": {"DeployEffect": 1},
                "exactLinksBySourceTable": {"logic/skins": 1},
                "exactLinksByTargetTable": {"logic/effects_logic": 1},
                "unresolvedReferences": 0, "unresolvedBySourceTable": {}, "unresolvedBySourceField": {},
                "ambiguousExactMatches": 0,
                "excludedNonReferenceFields": 0, "excludedNonReferenceFieldsByField": {},
                "projectileFieldsResolvedBySeparateExactExportReport": 300
            }
        }
        with self.assertRaisesRegex(CrosswalkError, "exact case-sensitive matching"):
            validate_effect_dependencies(report)

    def test_valid_candidate_crosswalk(self):
        manifest, chunks, unbound = fixture()
        result = validate_payload(manifest, chunks, unbound)
        self.assertEqual(result["records"], 2)
        self.assertEqual(result["candidateLinks"], 2)
        self.assertEqual(result["supplementalEntities"], 1)

    def test_accepts_direct_scindex_asset_container_identity(self):
        manifest, chunks, unbound = fixture()
        item = {
            "globalId": "72000000",
            "identityType": "DIRECT_SCINDEX_ASSET_RESOURCE_NOT_IN_CANONICAL_ITEM_REGISTRY",
            "name": "sc/ui.sc", "category": None, "base": "UNKNOWN",
            "fingerprint": "19.32.2", "sourceTables": ["csv/assets"],
            "tids": [], "infoTids": [], "sourceIdentityRefs": 1,
            "twoDReferenceCount": 0, "threeDReferenceCount": 0,
            "otherVisualReferenceCount": 1,
            "coverageStatus": "HAS_ASSET_CONTAINER_ONLY",
            "candidateLinks": [{
                "class": "ASSET_CONTAINER", "relationType": "SCINDEX_ASSET_PATH",
                "source": {"table": "csv/assets", "file": "csv/assets.csv", "row": 3,
                           "field": "Name", "value": "sc/ui.sc", "levelFields": {}},
                "relation": {"assetKey": "uuid:container", "assetType": "SWF"},
                "asset": {"assetId": "uuid:container", "path": "attachment-assets/files/sc/ui.sc",
                          "sha256": "d" * 64, "sizeBytes": 1024,
                          "binaryStatus": "EXACT_PATH_AND_STORED_BINARY"},
                "candidateStatus": "EXACT_SCINDEX_GLOBALID_ASSET_PATH",
                "semanticReviewStatus": "NEEDS_VISUAL_REVIEW",
                "mappingStatus": "NOT_VERIFIED",
            }],
        }
        chunks[0]["items"].append(item)
        chunks[0]["recordCount"] = 3
        manifest["chunks"][0]["recordCount"] = 3
        manifest["chunks"][0]["lastGlobalId"] = "72000000"
        manifest["summary"].update({
            "supplementalScindexEntities": 1,
            "supplementalScindexLinks": 1,
            "scindexAssetContainerIds": 1,
            "scindexAssetContainerLinks": 1,
            "exactPathAndStoredBinaryLinks": 2,
        })
        result = validate_payload(manifest, chunks, unbound)
        self.assertEqual(result["scindexEntities"], 1)
        self.assertEqual(result["candidateLinks"], 3)
        self.assertEqual(result["exactPathAndStoredBinaryLinks"], 2)

    def test_rejects_verified_scindex_mapping(self):
        manifest, chunks, unbound = fixture()
        item = {
            "globalId": "74000000",
            "identityType": "DIRECT_SCINDEX_ASSET_RESOURCE_NOT_IN_CANONICAL_ITEM_REGISTRY",
            "name": "Default", "category": None, "base": "UNKNOWN",
            "fingerprint": "19.32.2", "sourceTables": ["csv/3d_environment"],
            "tids": [], "infoTids": [], "sourceIdentityRefs": 1,
            "twoDReferenceCount": 0, "threeDReferenceCount": 2,
            "otherVisualReferenceCount": 0, "coverageStatus": "HAS_3D_CANDIDATE_ONLY",
            "candidateLinks": [],
        }
        for field, value, role, row in [
            ("Diffuse", "sc3d/irradiance_game.png", "environment_diffuse_irradiance", 3),
            ("Specular", "sc3d/env_game.png", "environment_specular_reflection", 3),
        ]:
            item["candidateLinks"].append({
                "class": "3D", "relationType": "SCINDEX_ENVIRONMENT_TEXTURE",
                "source": {"table": "csv/3d_environment", "file": "csv/3d_environment.csv",
                           "row": row, "field": field, "value": value, "levelFields": {}},
                "relation": {"semanticRole": role, "multiplier": 2,
                             "matchMethod": "EXACT_CASE_SENSITIVE_ASSET_PATH"},
                "asset": {"assetId": "3d-assets/" + value, "path": "3d-assets/" + value,
                          "sha256": ("e" if field == "Diffuse" else "f") * 64,
                          "sizeBytes": 1200, "binaryStatus": "EXACT_PATH_AND_STORED_BINARY"},
                "candidateStatus": "EXACT_SCINDEX_GLOBALID_ASSET_PATH",
                "semanticReviewStatus": "NEEDS_VISUAL_REVIEW",
                "mappingStatus": "VERIFIED",
            })
        chunks[0]["items"].append(item)
        chunks[0]["recordCount"] = 3
        manifest["chunks"][0]["recordCount"] = 3
        manifest["chunks"][0]["lastGlobalId"] = "74000000"
        manifest["summary"].update({
            "supplementalScindexEntities": 1,
            "supplementalScindexLinks": 2,
            "environmentGlobalIds": 1,
            "environmentTextureReferences": 2,
            "environmentUniqueTextureAssets": 2,
            "exactPathAndStoredBinaryLinks": 3,
        })
        with self.assertRaisesRegex(CrosswalkError, "must not be VERIFIED"):
            validate_payload(manifest, chunks, unbound)
    def test_rejects_unreviewed_verified_mapping(self):
        manifest, chunks, unbound = fixture()
        chunks[0]["items"][0]["candidateLinks"][0]["mappingStatus"] = "VERIFIED"
        with self.assertRaisesRegex(CrosswalkError, "must not be VERIFIED"):
            validate_payload(manifest, chunks, unbound)

    def test_rejects_duplicate_global_id(self):
        manifest, chunks, unbound = fixture()
        chunks[0]["items"][1]["globalId"] = "52000000"
        manifest["chunks"][0]["lastGlobalId"] = "52000000"
        with self.assertRaisesRegex(CrosswalkError, "Duplicate GlobalID"):
            validate_payload(manifest, chunks, unbound)

    def test_rejects_missing_source_row(self):
        manifest, chunks, unbound = fixture()
        chunks[0]["items"][0]["candidateLinks"][0]["source"]["row"] = None
        with self.assertRaisesRegex(CrosswalkError, "invalid source row"):
            validate_payload(manifest, chunks, unbound)

    def test_rejects_invalid_binary_hash(self):
        manifest, chunks, unbound = fixture()
        chunks[0]["items"][0]["candidateLinks"][0]["asset"]["sha256"] = "not-a-hash"
        with self.assertRaisesRegex(CrosswalkError, "invalid SHA-256"):
            validate_payload(manifest, chunks, unbound)


if __name__ == "__main__":
    unittest.main(verbosity=2)
