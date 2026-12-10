import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build-artwork-item-inventory.py"


class BuildArtworkItemInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "data" / "generated" / "19.32.2"
        index_root = self.root / "global-id-index"
        index_root.mkdir(parents=True)
        table_root = self.root / "tables" / "logic"
        table_root.mkdir(parents=True)
        (table_root / "buildings.json").write_text(json.dumps({
            "headers": ["Name", "GlobalID", "TID", "InfoTID", "VillageType"],
            "rows": [
                {"_row_index": 3, "Name": "Town Hall", "GlobalID": "1000001",
                 "TID": "TID_BUILDING_TOWN_HALL", "InfoTID": "TID_TOWN_HALL_INFO", "VillageType": "1"},
                {"_row_index": 4, "Name": "", "GlobalID": "", "TID": "", "InfoTID": "", "VillageType": "1"},
            ],
        }), encoding="utf-8")
        (table_root / "village_backgrounds.json").write_text(json.dumps({
            "headers": ["Name", "GlobalID", "HomeType"],
            "rows": [
                {"_row_index": 3, "Name": "HomeDefault", "GlobalID": "2000001", "HomeType": "HOME"},
                {"_row_index": 4, "Name": "BBDefault", "GlobalID": "2000002", "HomeType": "BB"},
            ],
        }), encoding="utf-8")
        self.ids = [
            {"global_id": "1000001", "references": [
                {"source_type": "csv", "source_file": "logic/buildings.csv", "table": "logic/buildings",
                 "row_index": 3, "name": "Town Hall", "text_id": "TID_BUILDING_TOWN_HALL"}
            ]},
            {"global_id": "1000002", "references": [
                {"source_type": "scindex", "source_file": "logic/effects_logic.scindex",
                 "table": "logic/effects_logic", "row_index": 7, "name": "SomeEffect"}
            ]},
            {"global_id": "2000001", "references": [
                {"source_type": "csv", "source_file": "logic/village_backgrounds.csv",
                 "table": "logic/village_backgrounds", "row_index": 3, "name": "HomeDefault"}
            ]},
            {"global_id": "2000002", "references": [
                {"source_type": "csv", "source_file": "logic/village_backgrounds.csv",
                 "table": "logic/village_backgrounds", "row_index": 4, "name": "BBDefault"}
            ]},
        ]
        (index_root / "part-0001.json").write_text(json.dumps({
            "first_id_index": 0, "id_count": len(self.ids), "ids": self.ids,
        }), encoding="utf-8")
        manifest = {
            "game_version": "19.32.2",
            "unique_global_id_count": len(self.ids),
            "chunks": [{"path": "global-id-index/part-0001.json", "id_count": len(self.ids)}],
        }
        (index_root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        latest = {
            "active_catalog": {
                "game_data_version": "19.32.2",
                "source_apk_build_version": "19.32.4",
                "source_apk_sha256": "a" * 64,
                "source_apk_name": "clash-of-clans-19.32.4.apk",
                "source_apk_bytes": 123456,
            }
        }
        (self.root.parent.parent / "latest.json").write_text(
            json.dumps(latest), encoding="utf-8"
        )

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--version-root", str(self.root), *args],
            check=False, capture_output=True, text=True,
        )

    def test_only_exact_csv_logic_rows_are_included(self):
        result = self.run_cli("--summary-only")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        counts = report["counts"]
        self.assertEqual(counts["globalIdIndexIds"], 4)
        self.assertEqual(counts["directCsvLogicGlobalIdReferences"], 3)
        self.assertEqual(counts["scindexGlobalIdReferencesExcluded"], 1)
        self.assertEqual(counts["uniqueDirectCsvLogicGlobalIds"], 3)
        self.assertEqual(counts["itemsWithUnknownBase"], 1)

    def test_numeric_village_type_stays_unknown_and_literal_home_type_is_used(self):
        output = self.root / "candidates.json"
        result = self.run_cli("--output", str(output))
        self.assertEqual(result.returncode, 0, result.stderr)
        inventory = json.loads(output.read_text(encoding="utf-8"))
        by_id = {item["dataId"]: item for item in inventory["items"]}
        self.assertEqual(by_id["1000001"]["base"], "UNKNOWN")
        self.assertEqual(by_id["2000001"]["base"], "HOME")
        self.assertEqual(by_id["2000002"]["base"], "BUILDER")
        self.assertEqual(by_id["1000001"]["sourceReferences"][0]["sourceRowIndex"], 3)

    def test_catalog_apk_provenance_is_read_from_active_catalog_pointer(self):
        result = self.run_cli("--output", str(self.root / "candidates.json"))
        self.assertEqual(result.returncode, 0, result.stderr)
        inventory = json.loads((self.root / "candidates.json").read_text(encoding="utf-8"))
        self.assertEqual(inventory["catalog"]["sourceApkBuildVersion"], "19.32.4")
        self.assertEqual(inventory["catalog"]["sourceApkSha256"], "a" * 64)
        self.assertEqual(inventory["catalog"]["sourceApkName"], "clash-of-clans-19.32.4.apk")
        self.assertEqual(inventory["catalog"]["sourceApkBytes"], 123456)

    def test_fails_if_index_source_row_global_id_does_not_match(self):
        path = self.root / "tables" / "logic" / "buildings.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["rows"][0]["GlobalID"] = "9999999"
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = self.run_cli("--summary-only")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("source row GlobalID mismatch", result.stderr)

    def test_fails_if_index_source_row_name_does_not_match(self):
        path = self.root / "tables" / "logic" / "buildings.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["rows"][0]["Name"] = "Different name"
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = self.run_cli("--summary-only")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("source row Name mismatch", result.stderr)


if __name__ == "__main__":
    unittest.main()
