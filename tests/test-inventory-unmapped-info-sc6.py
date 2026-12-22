#!/usr/bin/env python3
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts" / "inventory-unmapped-info-sc6.py"
SPEC = importlib.util.spec_from_file_location("inventory_unmapped_info_sc6", SOURCE)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)

class UnmappedInfoSelectionTests(unittest.TestCase):
    def test_only_exact_canonical_info_sc_without_direct_export_selected(self):
        assets = [{"storagePath": f"attachment-assets/files/sc/info_{i}.sc"}
                  for i in range(30)]
        assets += [
            {"storagePath": "attachment-assets/files/sc/nested/info_nested.sc"},
            {"storagePath": "attachment-assets/files/ui/info_ui.sc"},
            {"storagePath": "attachment-assets/files/sc/not_info.sc"},
        ]
        direct = {f"attachment-assets/files/sc/info_{i}.sc" for i in range(8)}
        selected = MODULE.select_unmapped_info_sc_candidates(assets, direct, expected_count=22)
        self.assertEqual(len(selected), 22)
        self.assertTrue(all("/nested/" not in x["storagePath"] for x in selected))
        self.assertTrue(all(x["storagePath"] not in direct for x in selected))

    def test_wrong_selection_size_fails_closed(self):
        with self.assertRaises(RuntimeError):
            MODULE.select_unmapped_info_sc_candidates(
                [{"storagePath": "attachment-assets/files/sc/info_a.sc"}],
                set(), expected_count=22)

    def test_info_path_depth_and_extension_are_exact(self):
        self.assertTrue(MODULE.is_canonical_info_sc(
            {"storagePath": "attachment-assets/files/sc/info_a.sc"}))
        self.assertFalse(MODULE.is_canonical_info_sc(
            {"storagePath": "attachment-assets/files/sc/nested/info_a.sc"}))
        self.assertFalse(MODULE.is_canonical_info_sc(
            {"storagePath": "attachment-assets/files/sc/info_a.sctx"}))

if __name__ == "__main__":
    unittest.main(verbosity=2)
