import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "query-logic-assets.py"


class QueryLogicAssetsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        records = [
            {
                "source_table": "logic/buildings",
                "source_row_index": 3,
                "identity_context": {
                    "status": "direct_global_id",
                    "anchor": {"global_id": "1000010", "name": "Cannon", "source_row_index": 3},
                },
                "raw_entity_fields": {"Name": "Cannon", "GlobalID": "1000010", "TID": "TID_CANNON", "BuildingLevel": "1"},
                "asset_references": [{
                    "source_field": "SWF",
                    "source_value": "sc/buildings.sc",
                    "asset_path_resolution": {"mapping_status": "matched_exact", "asset_map": {
                        "uuid": "11111111-1111-1111-1111-111111111111",
                        "asset_filename": "sc/buildings.sc",
                        "storage_path": "attachment-assets/files/sc/buildings.sc",
                    }},
                    "movie_clip_exports": [{
                        "export_field": "ExportName",
                        "mapping_status": "matched_exact",
                        "export_name": "cannon_level_1",
                        "swf_path": "sc/buildings.sc",
                        "bundle_asset": {
                            "uuid": "11111111-1111-1111-1111-111111111111",
                            "storage_path": "attachment-assets/files/sc/buildings.sc",
                        },
                    }],
                }],
            },
            {
                "source_table": "logic/buildings",
                "source_row_index": 4,
                "identity_context": {
                    "status": "continuation_row_candidate",
                    "anchor": {"global_id": "1000010", "name": "Cannon", "source_row_index": 3},
                },
                "raw_entity_fields": {"Name": "", "GlobalID": "", "BuildingLevel": "2"},
                "asset_references": [{
                    "source_field": "SWF",
                    "source_value": "sc/buildings.sc",
                    "reference_origin": "continuation_row_path_candidate",
                    "movie_clip_exports": [{
                        "export_field": "ExportName",
                        "mapping_status": "matched_exact",
                        "export_name": "cannon_level_2",
                        "swf_path": "sc/buildings.sc",
                    }],
                }],
            },
        ]
        table_root = self.root / "logic-asset-links"
        rel = "tables/logic_buildings/part-0001.json"
        out = table_root / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"records": records}), encoding="utf-8")
        manifest = {
            "logic_table_count": 1,
            "logic_tables_with_rows_files": 1,
            "logic_tables_missing_rows_files": 0,
            "source_rows_scanned": 2,
            "rows_with_asset_references": 2,
            "asset_reference_count": 2,
            "reference_status_counts": {"swf_export_matched_exact": 2},
            "inventory_status_counts": {"matched_exact": 2},
            "tables": [{
                "table": "logic/buildings",
                "source_row_count": 2,
                "chunks": [{"path": rel, "record_count": 2}],
            }],
        }
        (table_root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def query(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--version-root", str(self.root), *args],
            check=False, capture_output=True, text=True,
        )

    def test_direct_global_id_excludes_continuation_by_default(self):
        result = self.query("--global-id", "1000010")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["matched_records"], 1)

    def test_global_id_can_include_explicitly_labeled_continuations(self):
        result = self.query("--global-id", "1000010", "--include-continuation-candidates")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["matched_records"], 2)
        self.assertEqual(payload["returned_records"][1]["identity_context"]["status"], "continuation_row_candidate")

    def test_exact_export_and_path_queries(self):
        result = self.query("--export-name", "cannon_level_2")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["matched_records"], 1)
        result = self.query("--path", "sc/buildings.sc")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["matched_records"], 2)

    def test_uuid_storage_and_status_queries(self):
        result = self.query("--uuid", "11111111-1111-1111-1111-111111111111")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["matched_records"], 1)
        result = self.query("--storage-path", "attachment-assets/files/sc/buildings.sc")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["matched_records"], 1)
        result = self.query("--status", "matched_exact")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["matched_records"], 2)

    def test_summary_and_table_list(self):
        result = self.query("--summary")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["source_rows_scanned"], 2)
        result = self.query("--table-list")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["tables"][0]["table"], "logic/buildings")


if __name__ == "__main__":
    unittest.main()
