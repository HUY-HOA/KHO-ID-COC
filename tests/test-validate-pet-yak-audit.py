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


if __name__ == "__main__":
    unittest.main(verbosity=2)
