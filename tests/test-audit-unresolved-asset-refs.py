import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit-unresolved-asset-refs.py"


class AuditUnresolvedAssetRefsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        asset_map = self.root / "asset-map"
        refs_dir = asset_map / "references"
        refs_dir.mkdir(parents=True)
        refs = [
            {
                "field": "SWF",
                "value": "sc/buildings.sc",
                "relation": "asset_file_or_container",
                "status": "matched",
                "table": "logic/buildings",
                "source_file": "logic/buildings.csv",
                "source_row_index": 3,
            },
            {
                "field": "ExportName",
                "value": "missing_export",
                "relation": "asset_export_or_file_stem",
                "status": "unresolved",
                "table": "logic/buildings",
                "source_file": "logic/buildings.csv",
                "source_row_index": 4,
            },
            {
                "field": "ExportName",
                "value": "missing_export",
                "relation": "asset_export_or_file_stem",
                "status": "unresolved",
                "table": "logic/buildings",
                "source_file": "logic/buildings.csv",
                "source_row_index": 5,
            },
            {
                "field": "BannerSWF",
                "value": "badge_lvl1",
                "relation": "asset_file_or_container",
                "status": "unresolved",
                "table": "logic/alliance_levels",
                "source_file": "logic/alliance_levels.csv",
                "source_row_index": 3,
            },
        ]
        (refs_dir / "part-0001.json").write_text(
            json.dumps({"references": refs}), encoding="utf-8"
        )
        manifest = {
            "game_data_version": "test",
            "source_apk_build_version": "1.0",
            "source_apk_sha256": "a" * 64,
            "game_asset_reference_count": 4,
            "game_asset_reference_matched_count": 1,
            "game_asset_reference_unresolved_count": 3,
            "chunks": {"references": [{"path": "references/part-0001.json", "record_count": 4}]},
        }
        (asset_map / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--version-root", str(self.root), *args],
            check=False, capture_output=True, text=True,
        )

    def test_groups_unresolved_without_changing_status(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["counts"]["references"], 4)
        self.assertEqual(report["counts"]["matched"], 1)
        self.assertEqual(report["counts"]["unresolved"], 3)
        self.assertEqual(report["counts"]["unresolved_groups"], 2)
        export_group = next(x for x in report["groups"] if x["field"] == "ExportName")
        self.assertEqual(export_group["reference_count"], 2)
        self.assertEqual(export_group["unique_value_count"], 1)
        self.assertEqual(export_group["status"], "unresolved")
        self.assertEqual(
            export_group["audit_bucket"],
            "export_reference_missing_exact_container_join",
        )

    def test_summary_only_omits_reference_rows(self):
        result = self.run_cli("--summary-only")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertNotIn("groups", report)
        self.assertEqual(report["counts"]["unresolved"], 3)

    def test_markdown_output(self):
        result = self.run_cli("--format", "markdown")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("| Source table | Field | Relation | Count |", result.stdout)
        self.assertIn("badge_lvl1", result.stdout)

    def test_manifest_count_mismatch_fails_closed(self):
        manifest_path = self.root / "asset-map" / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["game_asset_reference_unresolved_count"] = 99
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unresolved total mismatch", result.stderr)


if __name__ == "__main__":
    unittest.main()
