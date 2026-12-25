#!/usr/bin/env python3
"""Unit tests for the Pet Yak ui.sc named-resource diagnostic."""

import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit-pet-yak-ui-sc-export.py"
SPEC = importlib.util.spec_from_file_location("audit_pet_yak_ui_sc_export", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Cannot load Pet Yak ui.sc audit script")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class PetYakUiExportTests(unittest.TestCase):
    def test_exact_named_resource_match(self):
        names = {17: ["other", "hero_art_pet_yak"], 18: ["hero_art_pet_yak_extra"]}
        matches = MODULE.find_named_resources(names, "hero_art_pet_yak")
        self.assertEqual(matches, [{"resourceId": "17", "nameIndex": 1}])

    def test_no_fuzzy_name_match(self):
        names = {17: ["hero_art_pet_yak_extra", "hero_art_pet_yak_v2"]}
        self.assertEqual(MODULE.find_named_resources(names, "hero_art_pet_yak"), [])

    def test_raw_binary_offsets_are_all_preserved(self):
        raw = b"hero_art_pet_yak\x00xxhero_art_pet_yak"
        self.assertEqual(MODULE.find_ascii_offsets(raw, "hero_art_pet_yak"), [0, 18])

    def test_missing_binary_string(self):
        self.assertEqual(MODULE.find_ascii_offsets(b"pet_yak", "hero_art_pet_yak"), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
