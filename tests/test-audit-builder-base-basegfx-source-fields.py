#!/usr/bin/env python3
"""Regression tests for Builder Base BaseGfx source-field audit."""
from __future__ import annotations

import csv
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "audit-builder-base-basegfx-source-fields.py"
SPEC = importlib.util.spec_from_file_location("audit_builder_base_basegfx_source_fields", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def write_csv(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


class BaseGfxAuditTests(unittest.TestCase):
    def fixture(self):
        root = Path(tempfile.mkdtemp())
        buildings = root / "buildings.json"
        primary = root / "primary.csv"
        refs = root / "refs.csv"
        write_json(buildings, {"rows": [
            {"_row_index": 10, "GlobalID": "1000043", "Name": "BB Hidden Tesla",
             "TID": "TID_TESLA", "InfoTID": "TID_TESLA_INFO", "VillageType": "1",
             "BuildingLevel": "1", "BaseGfx": "-1", "ExportNameBase": ""},
            {"_row_index": 11, "GlobalID": "", "Name": "", "TID": "", "InfoTID": "",
             "VillageType": "", "BuildingLevel": "2", "BaseGfx": "", "ExportNameBase": ""},
        ]})
        primary_columns = ["global_id", "source_row_index", "building_level", "level_count"]
        write_csv(primary, primary_columns, [
            {"global_id": "1000043", "source_row_index": "10", "building_level": "1", "level_count": "2"},
            {"global_id": "1000043", "source_row_index": "11", "building_level": "2", "level_count": "2"},
        ])
        ref_columns = ["source_file", "global_id", "field", "status", "container_reference"]
        write_csv(refs, ref_columns, [])
        return buildings, primary, refs

    def test_sentinel_basegfx_is_not_treated_as_export_mapping(self):
        buildings, primary, refs = self.fixture()
        rows, summary = MODULE.build_report(
            buildings, primary, refs, require_baseline=False,
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["basegfx_values"], "-1")
        self.assertEqual(rows[0]["basegfx_source_status"], "SENTINEL_MINUS_ONE")
        self.assertEqual(rows[0]["nonempty_exportnamebase_rows"], 0)
        self.assertEqual(rows[0]["runtime_mapping_status"], "NOT_CREATED")
        self.assertFalse(summary["runtime_mapping_created"])

    def test_exportnamebase_rows_must_match_reference_index_occurrences(self):
        buildings, primary, refs = self.fixture()
        data = json.loads(buildings.read_text(encoding="utf-8"))
        data["rows"][0]["ExportNameBase"] = "some_base"
        write_json(buildings, data)
        write_csv(refs, ["source_file", "global_id", "field", "status", "container_reference"], [])
        with self.assertRaisesRegex(MODULE.AuditError, "source rows and reference-index rows disagree"):
            MODULE.build_report(buildings, primary, refs, require_baseline=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
