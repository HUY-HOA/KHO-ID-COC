import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build-global-id-provenance-report.py"


class GlobalIdProvenanceReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "19.32.2"
        index_root = self.root / "global-id-index"
        index_root.mkdir(parents=True)

        self.ids_part_1 = [
            {
                "global_id": "100",
                "references": [
                    {
                        "source_type": "csv",
                        "source_file": "logic/buildings.csv",
                        "table": "logic/buildings",
                        "row_index": 3,
                        "name": "Cannon",
                        "text_id": "TID_BUILDING_CANNON",
                    },
                    {
                        "source_type": "scindex",
                        "source_file": "csv/particle_emitters_logic.scindex",
                        "row_index": 2,
                        "source_index": 9,
                        "name": "cannon_muzzle_flash",
                    },
                ],
            },
            {
                "global_id": "200",
                "references": [
                    {
                        "source_type": "csv",
                        "source_file": "csv/assets.csv",
                        "table": "csv/assets",
                        "row_index": 4,
                        "name": "sc/ui.sc",
                    }
                ],
            },
        ]
        self.ids_part_2 = [
            {
                "global_id": "300",
                "references": [
                    {
                        "source_type": "scindex",
                        "source_file": "csv/effects_logic.scindex",
                        "row_index": 10,
                        "source_index": 12,
                        "name": "e_test_effect",
                    }
                ],
            }
        ]
        (index_root / "part-0001.json").write_text(
            json.dumps({
                "first_id_index": 0,
                "id_count": len(self.ids_part_1),
                "ids": self.ids_part_1,
            }),
            encoding="utf-8",
        )
        (index_root / "part-0002.json").write_text(
            json.dumps({
                "first_id_index": 2,
                "id_count": len(self.ids_part_2),
                "ids": self.ids_part_2,
            }),
            encoding="utf-8",
        )
        self.manifest = {
            "game_version": "19.32.2",
            "unique_global_id_count": 3,
            "reference_count": 4,
            "csv_global_id_reference_count": 2,
            "scindex_global_id_reference_count": 2,
            "chunks": [
                {"path": "global-id-index/part-0001.json", "id_count": 2},
                {"path": "global-id-index/part-0002.json", "id_count": 1},
            ],
        }
        (index_root / "manifest.json").write_text(
            json.dumps(self.manifest), encoding="utf-8"
        )

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--version-root", str(self.root), *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_report_separates_logic_csv_non_logic_csv_and_scindex(self):
        output = self.root / "global-id-provenance-report.json"
        result = self.run_cli("--output", str(output))
        self.assertEqual(result.returncode, 0, result.stderr)

        report = json.loads(output.read_text(encoding="utf-8"))
        summary = report["summary"]
        self.assertEqual(summary["uniqueGlobalIds"], 3)
        self.assertEqual(summary["sourceReferences"], 4)
        self.assertEqual(
            summary["referenceCountsByCategory"],
            {
                "direct_logic_csv": 1,
                "non_logic_csv": 1,
                "scindex": 2,
                "other": 0,
            },
        )
        self.assertEqual(
            summary["uniqueGlobalIdsByCategory"],
            {
                "direct_logic_csv": 1,
                "non_logic_csv": 1,
                "scindex": 2,
                "other": 0,
            },
        )
        self.assertEqual(summary["csvReferencesByTable"], {
            "csv/assets": 1,
            "logic/buildings": 1,
        })
        self.assertEqual(summary["scindexReferencesBySourceFile"], {
            "csv/effects_logic.scindex": 1,
            "csv/particle_emitters_logic.scindex": 1,
        })

        by_id = {item["globalId"]: item for item in report["ids"]}
        self.assertEqual(
            by_id["100"]["sourceCategories"],
            ["direct_logic_csv", "scindex"],
        )
        self.assertEqual(by_id["100"]["referenceCount"], 2)
        self.assertEqual(
            by_id["200"]["sourceCategories"],
            ["non_logic_csv"],
        )
        self.assertEqual(
            by_id["300"]["sourceCategories"],
            ["scindex"],
        )
        self.assertEqual(
            by_id["100"]["references"][0]["table"],
            "logic/buildings",
        )

    def test_summary_only_prints_counts_without_writing_report(self):
        destination = self.root / "should-not-exist.json"
        result = self.run_cli("--summary-only", "--output", str(destination))
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["summary"]["sourceReferences"], 4)
        self.assertFalse(destination.exists())

    def test_fails_when_manifest_reference_total_is_wrong(self):
        self.manifest["reference_count"] = 99
        (self.root / "global-id-index" / "manifest.json").write_text(
            json.dumps(self.manifest), encoding="utf-8"
        )
        result = self.run_cli("--summary-only")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("GlobalID reference total mismatch", result.stderr)

    def test_fails_when_global_id_is_repeated_across_chunks(self):
        duplicate = {
            "global_id": "100",
            "references": [
                {
                    "source_type": "scindex",
                    "source_file": "csv/other.scindex",
                    "row_index": 1,
                    "source_index": 1,
                    "name": "duplicate",
                }
            ],
        }
        path = self.root / "global-id-index" / "part-0002.json"
        path.write_text(json.dumps({
            "first_id_index": 2,
            "id_count": 1,
            "ids": [duplicate],
        }), encoding="utf-8")
        result = self.run_cli("--summary-only")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Duplicate GlobalID across index chunks", result.stderr)


if __name__ == "__main__":
    unittest.main()
