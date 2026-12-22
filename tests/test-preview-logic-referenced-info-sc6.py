#!/usr/bin/env python3
import importlib.util
import sys
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "scripts" / "preview-logic-referenced-info-sc6.py"
SPEC = importlib.util.spec_from_file_location("preview_logic_referenced_info_sc6", SOURCE)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class SelectLogicReferencedAssetsTests(unittest.TestCase):
    def test_selects_only_assets_with_logic_evidence(self):
        assets = [
            {"storagePath": "a.sc"},
            {"storagePath": "b.sc"},
            {"storagePath": "c.sc"},
        ]
        refs = {"a.sc": [{"sourceTable": "logic/pets"}], "b.sc": []}
        selected = MODULE.select_logic_referenced_assets(assets, refs)
        self.assertEqual([x["storagePath"] for x in selected], ["a.sc"])

    def test_empty_or_missing_references_are_not_selected(self):
        assets = [{"storagePath": "a.sc"}, {"storagePath": "b.sc"}]
        refs = {"a.sc": [], "b.sc": []}
        self.assertEqual(MODULE.select_logic_referenced_assets(assets, refs), [])

    def test_duplicate_asset_rows_are_not_silently_deduplicated(self):
        assets = [{"storagePath": "a.sc"}, {"storagePath": "a.sc"}]
        refs = {"a.sc": [{"sourceTable": "logic/pets"}]}
        self.assertEqual(len(MODULE.select_logic_referenced_assets(assets, refs)), 2)

    def test_export_name_is_sanitized(self):
        self.assertEqual(MODULE.safe_export_name("../pet export"), "pet_export")
        self.assertEqual(MODULE.safe_export_name("***"), "unnamed_export")


if __name__ == "__main__":
    unittest.main(verbosity=2)
