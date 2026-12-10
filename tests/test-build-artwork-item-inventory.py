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
        self.root = Path(self.temp.name) / "19.32.2"
        table_root = self.root / "logic-asset-links" / "tables" / "logic_buildings"
        table_root.mkdir(parents=True)
        records = [
            {
                "source_row_index": 3,
                "identity_context": {
                    "status": "direct_global_id",
                    "anchor": {"global_id": "1000001"},
                },
                "raw_entity_fields": {
                    "Name": "Town Hall", "GlobalID": "1000001", "TID": "TID_BUILDING_TOWN_HALL",
                    "InfoTID": "TID_TOWN_HALL_INFO", "VillageType": "1",
                },
            },
            {
                "source_row_index": 4,
                "identity_context": {
                    "status": "continuation_row_candidate",
                    "anchor": {"global_id": "1000001"},
                },
                "raw_entity_fields": {"Name": "", "GlobalID": "", "BuildingLevel": "2"},
            },
            {
                "source_row_index": 5,
                "identity_context": {
                    "status": "direct_global_id",
                    "anchor": {"global_id": "1000002"},
                },
                "raw_entity_fields": {
                    "Name": "Cannon", "GlobalID": "1000002", "TID": "TID_BUILDING_CANNON",
                    "VillageType": "HOME",
                },
            },
        ]
        chunk = "tables/logic_buildings/part-0001.json"
        (self.root / "logic-asset-links" / chunk).write_text(
            json.dumps({"records": records}), encoding="utf-8"
        )
        manifest = {
            "source_apk_build_version": "19.32.4",
            "source_apk_sha256": "a" * 64,
            "tables": [{
                "table": "logic/buildings",
                "chunks": [{"path": chunk, "record_count": 3}],
            }],
        }
        (self.root / "logic-asset-links" / "manifest.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--version-root", str(self.root), *args],
            check=False, capture_output=True, text=True,
        )

    def test_excludes_inherited_continuation_global_ids(self):
        result = self.run_cli("--summary-only")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["counts"]["uniqueDirectGlobalIds"], 2)
        self.assertEqual(report["counts"]["directGlobalIdRows"], 2)
        self.assertEqual(report["counts"]["continuationRowsExcluded"], 1)

    def test_numeric_village_type_stays_unknown(self):
        output = self.root / "candidates.json"
        result = self.run_cli("--output", str(output))
        self.assertEqual(result.returncode, 0, result.stderr)
        inventory = json.loads(output.read_text(encoding="utf-8"))
        by_id = {item["dataId"]: item for item in inventory["items"]}
        self.assertEqual(by_id["1000001"]["base"], "UNKNOWN")
        self.assertEqual(by_id["1000002"]["base"], "HOME")
        self.assertEqual(by_id["1000001"]["sourceReferences"][0]["sourceRowIndex"], 3)

    def test_fails_if_direct_identity_anchor_differs_from_source_global_id(self):
        path = self.root / "logic-asset-links" / "tables" / "logic_buildings" / "part-0001.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["records"][0]["raw_entity_fields"]["GlobalID"] = "9999999"
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = self.run_cli("--summary-only")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("disagrees with identity anchor", result.stderr)


if __name__ == "__main__":
    unittest.main()
