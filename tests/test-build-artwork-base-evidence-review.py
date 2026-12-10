import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build-artwork-base-evidence-review.py"


class BuildArtworkBaseEvidenceReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "19.32.2"
        registry_dir = self.root / "artwork-registry"
        registry_dir.mkdir(parents=True)
        logic_dir = self.root / "tables" / "logic"
        logic_dir.mkdir(parents=True)

        self.rows = [
            {"_row_index": 3, "GlobalID": "1000001", "Name": "Town Hall", "VillageType": "1"},
            {"_row_index": 4, "GlobalID": "1000034", "Name": "BB Builder Hall", "VillageType": "1"},
        ]
        (logic_dir / "buildings.json").write_text(
            json.dumps({"rows": self.rows}), encoding="utf-8"
        )
        (logic_dir / "village_backgrounds.json").write_text(
            json.dumps({"rows": [
                {"_row_index": 3, "GlobalID": "2000001", "Name": "Builder Background", "HomeType": "BB"},
                {"_row_index": 4, "GlobalID": "2000002", "Name": "Home Background", "HomeType": "HOME"},
            ]}),
            encoding="utf-8",
        )
        self.inventory_path = registry_dir / "item-inventory.candidates.json"
        self.inventory = {
            "schemaVersion": 1,
            "catalog": {
                "gameDataVersion": "19.32.2",
                "sourceApkBuildVersion": "19.32.4",
                "sourceApkSha256": "a" * 64,
            },
            "items": [
                self.item("1000001", "Town Hall", "logic/buildings", 3),
                self.item("1000034", "BB Builder Hall", "logic/buildings", 4),
                self.item("2000001", "Builder Background", "logic/village_backgrounds", 3),
                self.item("2000002", "Home Background", "logic/village_backgrounds", 4),
            ],
        }
        self.inventory_path.write_text(
            json.dumps(self.inventory), encoding="utf-8"
        )
        self.registry_path = registry_dir / "registry.json"
        self.registry_path.write_text('{"sentinel":"unchanged"}', encoding="utf-8")

    def item(self, data_id, name, table, row_index):
        return {
            "dataId": data_id,
            "name": name,
            "base": "UNKNOWN",
            "category": "buildings",
            "sourceReferences": [{
                "sourceType": "csv",
                "sourceFile": table + ".csv",
                "table": table,
                "sourceRowIndex": row_index,
            }],
        }

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, output):
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--catalog-root",
                str(self.root),
                "--inventory",
                str(self.inventory_path),
                "--output",
                str(output),
            ],
            check=False,
            capture_output=True,
            text=True,
        )

    def test_numeric_village_type_is_not_decoded_or_assigned(self):
        output = self.root / "base-review.json"
        result = self.run_cli(output)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(output.read_text(encoding="utf-8"))
        items = {item["dataId"]: item for item in report["items"]}
        self.assertEqual(items["1000001"]["reviewStatus"], "NUMERIC_ENUM_REQUIRES_DEFINITION")
        self.assertIsNone(items["1000001"]["candidateBase"])
        self.assertEqual(items["1000001"]["rawBaseEvidence"][0]["rawValue"], "1")

    def test_name_hint_does_not_override_numeric_enum_uncertainty(self):
        output = self.root / "base-review.json"
        result = self.run_cli(output)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(output.read_text(encoding="utf-8"))
        item = next(item for item in report["items"] if item["dataId"] == "1000034")
        self.assertIn("NAME_PREFIX_BB", item["nameHints"])
        self.assertEqual(item["reviewStatus"], "NUMERIC_ENUM_REQUIRES_DEFINITION")
        self.assertIsNone(item["candidateBase"])

    def test_literal_home_type_values_are_reported_as_candidates(self):
        output = self.root / "base-review.json"
        result = self.run_cli(output)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(output.read_text(encoding="utf-8"))
        items = {item["dataId"]: item for item in report["items"]}
        self.assertEqual(items["2000001"]["candidateBase"], "BUILDER")
        self.assertEqual(items["2000002"]["candidateBase"], "HOME")
        self.assertEqual(items["2000001"]["reviewStatus"], "LITERAL_BASE_CANDIDATE")

    def test_fails_when_raw_global_id_does_not_match_item(self):
        path = self.root / "tables" / "logic" / "buildings.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["rows"][0]["GlobalID"] = "9999999"
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = self.run_cli(self.root / "base-review.json")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("GlobalID mismatch", result.stderr)

    def test_canonical_registry_is_not_modified(self):
        original = self.registry_path.read_text(encoding="utf-8")
        output = self.root / "base-review.json"
        result = self.run_cli(output)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.registry_path.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
