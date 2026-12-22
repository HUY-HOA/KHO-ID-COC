#!/usr/bin/env python3
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts" / "preview-unreferenced-info-sc6.py"
SPEC = importlib.util.spec_from_file_location("preview_unreferenced_info_sc6", SOURCE)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class TargetSelectionTests(unittest.TestCase):
    def test_selects_exactly_the_four_canonical_sc_targets(self):
        assets = [{"storagePath": path} for path in MODULE.TARGETS]
        assets.extend([
            {"storagePath": "attachment-assets/files/sc/info_barbarian.sc"},
            {"storagePath": "attachment-assets/files/sc/nested/info_elprimo.sc"},
            {"storagePath": "attachment-assets/files/sc/info_rocketeer.sctx"},
        ])
        selected = MODULE.select_target_assets(assets)
        self.assertEqual(
            {item["storagePath"] for item in selected},
            set(MODULE.TARGETS),
        )
        self.assertEqual(len(selected), 4)

    def test_missing_target_fails_closed(self):
        assets = [{"storagePath": path} for path in list(MODULE.TARGETS)[:-1]]
        with self.assertRaises(RuntimeError):
            MODULE.select_target_assets(assets)

    def test_duplicate_target_fails_closed(self):
        assets = [{"storagePath": path} for path in MODULE.TARGETS]
        assets.append({"storagePath": next(iter(MODULE.TARGETS))})
        with self.assertRaises(RuntimeError):
            MODULE.select_target_assets(assets)

    def test_export_filename_is_safe_and_nonempty(self):
        self.assertEqual(MODULE.safe_export_filename("../temp dummy"), "temp_dummy")
        self.assertEqual(MODULE.safe_export_filename("***"), "unnamed_export")


if __name__ == "__main__":
    unittest.main(verbosity=2)
