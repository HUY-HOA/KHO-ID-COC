import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit-global-id-reference-coverage.py"


class AuditGlobalIdReferenceCoverageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "19.32.2"
        index_root = self.root / "global-id-index"
        index_root.mkdir(parents=True)
        logic_root = self.root / "tables" / "logic"
        logic_root.mkdir(parents=True)
        (logic_root / "buildings.json").write_text(json.dumps({
            "headers": ["Name", "GlobalID"],
            "rows": [
                {"_row_index": 1, "Name": "Cannon", "GlobalID": "1001"},
            ],
        }), encoding="utf-8")
        csv_root = self.root / "tables" / "csv"
        csv_root.mkdir(parents=True)
        (csv_root / "deeplinks.json").write_text(json.dumps({
            "headers": ["Name", "GlobalID"],
            "rows": [
                {"_row_index": 4, "Name": "OpenShop", "GlobalID": "1002"},
            ],
        }), encoding="utf-8")
        (csv_root / "particle_effects_3d.json").write_text(json.dumps({
            "headers": ["Name", "GlobalID"],
            "rows": [
                {"_row_index": 9, "Name": "particle_spark", "GlobalID": "1004"},
            ],
        }), encoding="utf-8")

        self.ids = [
            {"global_id": "1001", "references": [
                {"source_type": "csv", "source_file": "logic/buildings.csv",
                 "table": "logic/buildings", "row_index": 1, "name": "Cannon"}
            ]},
            {"global_id": "1002", "references": [
                {"source_type": "csv", "source_file": "csv/deeplinks.csv",
                 "table": "csv/deeplinks", "row_index": 4, "name": "OpenShop"}
            ]},
            {"global_id": "1003", "references": [
                {"source_type": "scindex", "source_file": "csv/particle_emitters_logic.scindex",
                 "row_index": 7, "source_index": 11, "name": "fx_sparks"}
            ]},
            {"global_id": "1004", "references": [
                {"source_type": "csv", "source_file": "csv/particle_effects_3d.csv",
                 "table": "csv/particle_effects_3d", "row_index": 9, "name": "particle_spark"},
                {"source_type": "scindex", "source_file": "csv/particle_emitters_logic.scindex",
                 "row_index": 8, "source_index": 12, "name": "particle_spark"}
            ]},
        ]
        (index_root / "part-0001.json").write_text(json.dumps({
            "first_id_index": 0,
            "id_count": len(self.ids),
            "ids": self.ids,
        }), encoding="utf-8")
        self.manifest_path = index_root / "manifest.json"
        self.write_manifest()

    def write_manifest(self):
        (self.root / "global-id-index" / "manifest.json").write_text(json.dumps({
            "game_version": "19.32.2",
            "unique_global_id_count": 4,
            "reference_count": 5,
            "csv_global_id_reference_count": 3,
            "scindex_global_id_reference_count": 2,
            "scindex_distinct_global_id_count": 2,
            "chunks": [{"path": "global-id-index/part-0001.json", "id_count": 4}],
        }), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--version-root", str(self.root), *args],
            check=False, capture_output=True, text=True,
        )

    def test_classifies_every_id_without_collapsing_namespaces(self):
        result = self.run_cli("--summary-only")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        counts = report["counts"]
        self.assertEqual(counts["uniqueGlobalIds"], 4)
        self.assertEqual(counts["references"], 5)
        self.assertEqual(counts["sourceTypeReferences"], {"csv": 3, "scindex": 2})
        self.assertEqual(counts["directLogicCsvReferences"], 1)
        self.assertEqual(counts["uniqueIdsWithDirectLogicCsv"], 1)
        self.assertEqual(counts["otherCsvReferences"], 2)
        self.assertEqual(counts["uniqueIdsWithOtherCsv"], 2)
        self.assertEqual(counts["scindexReferences"], 2)
        self.assertEqual(counts["uniqueIdsWithScindex"], 2)
        self.assertEqual(counts["classificationCounts"], {
            "logic_csv_entity_candidate": 1,
            "mixed_source_identifier": 1,
            "other_csv_identifier": 1,
            "scindex_reference_identifier": 1,
        })

    def test_writes_non_logic_csv_rows_and_scindex_source_breakdown(self):
        output = self.root / "audit.json"
        result = self.run_cli("--output", str(output))
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(len(report["nonLogicCsvReferences"]), 2)
        self.assertEqual(len(report["scindexSources"]), 1)
        self.assertEqual(report["scindexSources"][0]["references"], 2)
        self.assertEqual(report["scindexSources"][0]["uniqueGlobalIds"], 2)
        self.assertTrue(all(row["sourceRowVerified"] for row in report["nonLogicCsvReferences"]))

    def test_fails_when_logic_raw_row_does_not_match_global_id(self):
        path = self.root / "tables" / "logic" / "buildings.json"
        path.write_text(json.dumps({
            "rows": [{"_row_index": 1, "Name": "Cannon", "GlobalID": "WRONG"}]
        }), encoding="utf-8")
        result = self.run_cli("--summary-only")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("raw source row mismatch", result.stderr)

    def test_fails_when_non_logic_csv_raw_row_does_not_match_global_id(self):
        path = self.root / "tables" / "csv" / "particle_effects_3d.json"
        path.write_text(json.dumps({
            "rows": [{"_row_index": 9, "Name": "particle_spark", "GlobalID": "WRONG"}]
        }), encoding="utf-8")
        result = self.run_cli("--summary-only")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("raw source row mismatch", result.stderr)

    def test_fails_when_manifest_reference_count_does_not_match(self):
        self.write_manifest()
        payload = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        payload["reference_count"] = 999
        self.manifest_path.write_text(json.dumps(payload), encoding="utf-8")
        result = self.run_cli("--summary-only")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("reference total mismatch", result.stderr)


if __name__ == "__main__":
    unittest.main()
