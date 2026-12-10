import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit-artwork-base-values.py"


class AuditArtworkBaseValuesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "19.32.2"
        table = self.root / "tables" / "logic" / "buildings.json"
        table.parent.mkdir(parents=True)
        table.write_text(json.dumps({
            "rows": [
                {"_row_index": 3, "Name": "Town Hall", "GlobalID": "1000001", "VillageType": "1",
                 "ExportNameBase": "townhall_base"},
                {"_row_index": 4, "Name": "Cannon", "GlobalID": "1000002", "VillageType": "",
                 "ExportNameBase": "basic_cannon_base"},
            ]
        }), encoding="utf-8")
        self.registry = self.root / "artwork-registry" / "registry.json"
        self.registry.parent.mkdir(parents=True)
        self.registry.write_text(json.dumps({
            "catalog": {"gameDataVersion": "19.32.2", "sourceApkBuildVersion": "19.32.4",
                        "sourceApkSha256": "a" * 64},
            "items": [
                {"dataId": "1000001", "name": "Town Hall", "sourceReferences": [
                    {"table": "logic/buildings", "sourceRowIndex": 3, "nameValue": "Town Hall"}]},
                {"dataId": "1000002", "name": "Cannon", "sourceReferences": [
                    {"table": "logic/buildings", "sourceRowIndex": 4, "nameValue": "Cannon"}]},
            ],
        }), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--registry", str(self.registry),
             "--catalog-root", str(self.root), *args],
            check=False, capture_output=True, text=True,
        )

    def test_reports_raw_values_and_does_not_infer_enum(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        fields = {(x["table"], x["field"]): x for x in report["fields"]}
        village = fields[("logic/buildings", "VillageType")]
        self.assertEqual(village["valueCounts"], {"1": 1})
        export_base = fields[("logic/buildings", "ExportNameBase")]
        self.assertEqual(export_base["valueCounts"]["townhall_base"], 1)
        self.assertIn("not assigned to HOME, BUILDER or GLOBAL", report["interpretationPolicy"])

    def test_rejects_wrong_source_global_id(self):
        table = self.root / "tables" / "logic" / "buildings.json"
        payload = json.loads(table.read_text(encoding="utf-8"))
        payload["rows"][0]["GlobalID"] = "9999999"
        table.write_text(json.dumps(payload), encoding="utf-8")
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("GlobalID mismatch", result.stderr)

    def test_markdown_output(self):
        result = self.run_cli("--format", "markdown")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("VillageType", result.stdout)
        self.assertIn("townhall_base", result.stdout)


if __name__ == "__main__":
    unittest.main()
