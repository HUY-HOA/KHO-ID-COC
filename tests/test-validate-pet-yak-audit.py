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


if __name__ == "__main__":
    unittest.main(verbosity=2)
