import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "query-ids.py"


class QueryIdsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "id-index" / "logic" / "buildings").mkdir(parents=True)
        (self.root / "id-index" / "localization" / "vi").mkdir(parents=True)
        (self.root / "tables" / "logic").mkdir(parents=True)
        (self.root / "tables" / "localization").mkdir(parents=True)

        tables = [
            {
                "table": "logic/buildings",
                "source_file": "logic/buildings.csv",
                "record_count": 4,
                "chunks": [{"path": "id-index/logic/buildings/part-0001.json", "count": 4}],
            },
            {
                "table": "localization/vi",
                "source_file": "localization/vi.csv",
                "record_count": 2,
                "chunks": [{"path": "id-index/localization/vi/part-0001.json", "count": 2}],
            },
        ]
        (self.root / "id-index" / "manifest.json").write_text(
            json.dumps({"game_version": "fixture-1", "tables": tables}), encoding="utf-8"
        )
        building_entries = [
            ["Cannon", "Name", 3, "Cannon", "TID_BUILDING_CANNON"],
            ["1000010", "GlobalID", 3, "Cannon", "TID_BUILDING_CANNON"],
            ["TID_BUILDING_CANNON", "TID", 3, "Cannon", "TID_BUILDING_CANNON"],
            ["TID_CANNON_INFO", "InfoTID", 3, "Cannon", "TID_BUILDING_CANNON"],
        ]
        (self.root / "id-index" / "logic" / "buildings" / "part-0001.json").write_text(
            json.dumps({"entries": building_entries}), encoding="utf-8"
        )
        vi_entries = [
            ["TID_BUILDING_CANNON", "TID", 3, None, "TID_BUILDING_CANNON"],
            ["TID_CANNON_INFO", "TID", 4, None, "TID_CANNON_INFO"],
        ]
        (self.root / "id-index" / "localization" / "vi" / "part-0001.json").write_text(
            json.dumps({"entries": vi_entries}), encoding="utf-8"
        )
        (self.root / "tables" / "logic" / "buildings.json").write_text(
            json.dumps({
                "source_file": "logic/buildings.csv",
                "table": "logic/buildings",
                "headers": ["Name", "GlobalID", "TID", "InfoTID"],
                "rows": [{
                    "_row_index": 3,
                    "Name": "Cannon",
                    "GlobalID": "1000010",
                    "TID": "TID_BUILDING_CANNON",
                    "InfoTID": "TID_CANNON_INFO",
                }],
            }), encoding="utf-8"
        )
        (self.root / "tables" / "localization" / "vi.json").write_text(
            json.dumps({
                "source_file": "localization/vi.csv",
                "table": "localization/vi",
                "headers": ["TID", "VI"],
                "rows": [
                    {"_row_index": 3, "TID": "TID_BUILDING_CANNON", "VI": "Đại bác"},
                    {"_row_index": 4, "TID": "TID_CANNON_INFO", "VI": "Thông tin đại bác"},
                ],
            }), encoding="utf-8"
        )

    def tearDown(self):
        self.temp.cleanup()

    def run_query(self, *args):
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--version-root", str(self.root), *args],
            check=False, capture_output=True, text=True,
        )
        return completed

    def test_global_id_preserves_namespace_and_source_row(self):
        result = self.run_query("--global-id", "1000010")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["query"]["type"], "global_id")
        self.assertEqual(payload["returned_records"][0]["field"], "GlobalID")
        self.assertEqual(payload["returned_records"][0]["source_row"]["Name"], "Cannon")

    def test_tid_returns_vi_translation(self):
        result = self.run_query("--tid", "TID_BUILDING_CANNON")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["localizations"][0]["text"], "Đại bác")

    def test_info_tid_is_a_separate_namespace(self):
        result = self.run_query("--info-tid", "TID_CANNON_INFO")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["returned_records"][0]["field"], "InfoTID")
        self.assertEqual(payload["localizations"][0]["text"], "Thông tin đại bác")

    def test_generic_field_lookup(self):
        result = self.run_query("--field", "Name", "--value", "Cannon")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["returned_records"][0]["value"], "Cannon")

    def test_localization_text_search(self):
        result = self.run_query("--text", "đại bác")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["matched_records"], 2)

    def test_list_fields(self):
        result = self.run_query("--list-fields")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        fields = {item["field"] for item in payload["fields"]}
        self.assertTrue({"GlobalID", "TID", "InfoTID", "Name"}.issubset(fields))


if __name__ == "__main__":
    unittest.main()
