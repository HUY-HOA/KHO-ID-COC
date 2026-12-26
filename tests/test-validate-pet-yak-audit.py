#!/usr/bin/env python3
"""Unit tests for Pet/Skin GlobalID namespace separation."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "validate_pet_yak_audit", ROOT / "scripts/validate-pet-yak-audit.py"
)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Cannot load Pet Yak audit validator")
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)
AuditError = VALIDATOR.AuditError
validate_pet_skin_identity = VALIDATOR.validate_pet_skin_identity
validate_sound_assetdata_join = VALIDATOR.validate_sound_assetdata_join
validate_animation_source_record = VALIDATOR.validate_animation_source_record
validate_geometry_lod_family = VALIDATOR.validate_geometry_lod_family
validate_animation_runtime_evidence = VALIDATOR.validate_animation_runtime_evidence


class PetSkinIdentityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.pet = {
            "name": "Mighty Yak",
            "globalId": None,
            "tid": "TID_PET_WALLBUSTER",
            "defaultSkin": "PetYakDefault",
        }
        self.skin = {
            "name": "PetYakDefault",
            "globalId": "52000082",
        }

    def test_valid_pet_to_skin_relation_does_not_inherit_global_id(self) -> None:
        validate_pet_skin_identity(self.pet, self.skin)

    def test_pet_cannot_inherit_skin_global_id(self) -> None:
        self.pet["globalId"] = self.skin["globalId"]
        with self.assertRaises(AuditError):
            validate_pet_skin_identity(self.pet, self.skin)

    def test_default_skin_must_match_exactly(self) -> None:
        self.pet["defaultSkin"] = "PetYakOther"
        with self.assertRaises(AuditError):
            validate_pet_skin_identity(self.pet, self.skin)

    def test_pet_tid_is_required(self) -> None:
        self.pet["tid"] = ""
        with self.assertRaises(AuditError):
            validate_pet_skin_identity(self.pet, self.skin)


class PetYakAnimationSourceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.row = {
            "Name": "PetYakDefault",
            "GlobalID": 5000452,
            "_x": {
                "idx": 4508,
                "fbraw": "736333642f79616b5f64656661756c745f61747461636b312e676c62",
            },
            "f0": [{"0": state} for state in
                   ("walk", "idle", "attack", "celebrate", "die", "sleep", "menu", "upgrade", "wardrobe")],
        }
        self.saved = {
            "globalId": "5000452",
            "rowIndex": 452,
            "sourceIndex": 4508,
            "stateNames": ["walk", "idle", "attack", "celebrate", "die", "sleep", "menu", "upgrade", "wardrobe"],
            "exactClipPathTokens": ["sc3d/yak_default_attack1.glb"],
        }

    def test_same_record_exact_path_token_is_accepted(self) -> None:
        states = validate_animation_source_record(
            self.row, {"sc3d/yak_default_attack1.glb"}, self.saved
        )
        self.assertIn("attack", states)

    def test_missing_path_token_is_rejected(self) -> None:
        with self.assertRaises(AuditError):
            validate_animation_source_record(self.row, {"sc3d/yak_default_idle1.glb"}, self.saved)

    def test_wrong_animation_global_id_is_rejected(self) -> None:
        wrong = dict(self.row)
        wrong["GlobalID"] = 52000082
        with self.assertRaises(AuditError):
            validate_animation_source_record(
                wrong, {"sc3d/yak_default_attack1.glb"}, self.saved
            )


class PetYakSoundLinkTests(unittest.TestCase):
    def setUp(self) -> None:
        self.audio = {
            "path": "sfx/clash_pet_yak_atk_01.ogg",
            "storagePath": "media-assets/files/sfx/clash_pet_yak_atk_01.ogg",
            "sha256": "a" * 64,
            "assetdataSoundReference": {
                "sourceRowIndex": 853,
                "sourceKeyIndex": 29112,
                "sourceKeyHex": "8eb1d954b6c27c1a81d8ca421043224c",
                "payloadReference": {
                    "binarySource": "binary-indexes/data__assetdata.scindex.bin",
                    "payloadOffset": 3257272,
                    "payloadSize": 104,
                    "payloadSha256": "b" * 64,
                },
            },
        }
        self.row = {
            "source_table": "sound",
            "source_row_index": 853,
            "source_key_index": 29112,
            "source_key_hex": "8eb1d954b6c27c1a81d8ca421043224c",
            "source_path": self.audio["path"],
            "link": {
                "mapping_status": "matched_exact",
                "asset_map": {
                    "asset_key": "apk-path:" + self.audio["path"],
                    "asset_path": self.audio["path"],
                    "storage_path": self.audio["storagePath"],
                    "sha256": self.audio["sha256"],
                },
            },
            "payload_reference": {
                "binary_source": "binary-indexes/data__assetdata.scindex.bin",
                "payload_offset": 3257272,
                "payload_size": 104,
                "payload_sha256": "b" * 64,
            },
        }

    def test_exact_sound_path_assetmap_and_payload_evidence(self) -> None:
        validate_sound_assetdata_join(self.row, self.audio)

    def test_sound_path_must_match_exactly(self) -> None:
        self.row["source_path"] = "sfx/other.ogg"
        with self.assertRaises(AuditError):
            validate_sound_assetdata_join(self.row, self.audio)

    def test_sound_asset_hash_must_match_audio_manifest(self) -> None:
        self.row["link"]["asset_map"]["sha256"] = "c" * 64
        with self.assertRaises(AuditError):
            validate_sound_assetdata_join(self.row, self.audio)

    def test_unverified_sound_mapping_is_rejected(self) -> None:
        self.row["link"]["mapping_status"] = "candidate"
        with self.assertRaises(AuditError):
            validate_sound_assetdata_join(self.row, self.audio)


class PetYakAnimationRuntimeEvidenceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.audit = {
            "threeD": {
                "animationRuntimeEvidence": {
                    "environment": "OFFLINE_BLENDER",
                    "blenderVersion": "5.2.5",
                    "importerCommit": "b72900106865d0dd3b9f55f1cdd3d7cd9e0106c4",
                    "workflowRunId": 51854516080,
                    "workflowJobId": 160314889275,
                    "workflowJobConclusion": "success",
                    "importRetargetStep": "success",
                    "validationStep": "success",
                    "resultSummary": {
                        "clipCount": 7, "retargetedPassCount": 7,
                        "renderedPreviewCount": 7, "clipsWithMeasuredBoneMotion": 7,
                        "clipsWithMeasuredVertexMotion": 7,
                    },
                    "checks": {
                        "exactSourceBinarySizeShaVerified": True,
                        "odinMetadataValidForAllSeven": True,
                        "actionsHaveFCurvesForAllSeven": True,
                        "measurableBoneMovementForAllSeven": True,
                        "measurableVertexMovementForAllSeven": True,
                        "midpointPreviewRenderedForAllSeven": True,
                        "externalNetworkCallsAllowed": False,
                    },
                    "runtimeScope": "BLENDER_OFFLINE_RETARGET_AND_RENDER_VERIFIED",
                    "androidTitanRuntime": "NOT_TESTED",
                    "artifactUpload": {
                        "status": "SUCCESS",
                        "workflowRunId": 51854516080,
                        "artifactId": 17874808026,
                        "artifactName": "pet-yak-odin-animation-retarget-f9e59bffb17277901c336eee68de2217f1e4dbd8",
                        "sizeBytes": 6370907,
                        "sha256": "c67f595140227837232ec99542507c7480e8f0c905ae9565d9f64e77deefc537",
                    },
                }
            }
        }

    def test_seven_offline_retargeted_clips_are_accepted(self) -> None:
        validate_animation_runtime_evidence(self.audit)

    def test_missing_clip_preview_is_rejected(self) -> None:
        self.audit["threeD"]["animationRuntimeEvidence"]["resultSummary"]["renderedPreviewCount"] = 6
        with self.assertRaises(AuditError):
            validate_animation_runtime_evidence(self.audit)

    def test_android_runtime_is_not_claimed(self) -> None:
        self.audit["threeD"]["animationRuntimeEvidence"]["androidTitanRuntime"] = "PASS"
        with self.assertRaises(AuditError):
            validate_animation_runtime_evidence(self.audit)


class PetYakGeometryLodFamilyTests(unittest.TestCase):
    def setUp(self) -> None:
        texture_paths = [
            "sc3d/yak_default_a.sctx",
            "sc3d/yak_default_m.sctx",
            "sc3d/yak_default_n.sctx",
        ]
        self.rows = []
        self.assets = []
        self.models = []
        expected = [
            (6320, "sc3d/yak_default_geo.glb", "ec79f249-5e5d-2633-9ecb-235f5bdadd8e", 0.005),
            (6321, "sc3d/yak_default_geo.loda1.glb", "ec79f249-51c7-61a2-3118-dc3fc50846a8", 0.1),
            (6322, "sc3d/yak_default_geo.loda2.glb", "ec79f249-98c2-619f-1813-dc3fc50546a8", 0.18),
        ]
        import struct
        for index, path, uuid, estimate in expected:
            payload = (
                b"textureDependencies\\0"
                + b"".join(x.encode("utf-8") + b"\\0" for x in texture_paths)
                + b"errorEstimateLOD\\0"
                + struct.pack("<d", estimate)
            )
            self.rows.append({
                "_row_index": index,
                "assetFilename": path,
                "uuid": uuid,
                "assetType": "SCW",
                "data": {"__blob_hex": payload.hex()},
            })
            sha = str(index) * 64
            self.assets.append({"asset_path": path, "size_bytes": 1234, "sha256": sha})
            self.models.append({
                "storedPath": path,
                "actualSizeBytes": 1234,
                "actualSha256": sha,
                "integrityStatus": "VERIFIED",
                "decodeStatus": "DECODED_METADATA",
                "metadata": {"odin": {"status": "VALID"}, "counts": {"meshes": 6, "skins": 1}},
            })
        self.audit = {
            "threeD": {
                "geometryLodFamily": {
                    "relationshipStatus": "SCDB_METADATA_VERIFIED_LOD_FAMILY",
                    "sourcePath": "assets-scdb/tables/meta/part-0007.json",
                    "sharedTextureDependencies": texture_paths,
                    "members": [
                        {
                            "path": path, "uuid": uuid, "scdbRowIndex": index,
                            "errorEstimateLOD": estimate, "sizeBytes": 1234,
                            "sha256": str(index) * 64,
                            "relationshipStatus": "EXACT_SCDB_LOD_FAMILY_METADATA_AND_ASSET_REGISTRY",
                        }
                        for index, path, uuid, estimate in expected[1:]
                    ],
                }
            }
        }

    def test_exact_scdb_lod_family_is_accepted(self) -> None:
        self.assertEqual(validate_geometry_lod_family(self.audit, self.rows, self.assets, self.models), 2)

    def test_missing_lod_texture_dependency_is_rejected(self) -> None:
        self.rows[1]["data"]["__blob_hex"] = "00"
        with self.assertRaises(AuditError):
            validate_geometry_lod_family(self.audit, self.rows, self.assets, self.models)

    def test_wrong_lod_error_estimate_is_rejected(self) -> None:
        self.rows[2]["data"]["__blob_hex"] = self.rows[2]["data"]["__blob_hex"].replace(
            "0ad7a3703d0ac73f", "0000000000000000"
        )
        with self.assertRaises(AuditError):
            validate_geometry_lod_family(self.audit, self.rows, self.assets, self.models)

    def test_wrong_lod_uuid_is_rejected(self) -> None:
        self.rows[1]["uuid"] = "wrong"
        with self.assertRaises(AuditError):
            validate_geometry_lod_family(self.audit, self.rows, self.assets, self.models)




if __name__ == "__main__":
    unittest.main(verbosity=2)
