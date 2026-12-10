import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit-unresolved-export-candidates.py"


class AuditUnresolvedExportCandidatesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "19.32.2"
        asset_root = self.root / "asset-map"
        (asset_root / "references").mkdir(parents=True)
        movie_root = self.root / "assetdata-links" / "tables" / "movie-clip"
        movie_root.mkdir(parents=True)
        logic_root = self.root / "tables" / "logic"
        logic_root.mkdir(parents=True)

        self.source_rows = [
            {"_row_index": 1, "Name": "Exact", "OverrideSWF": "sc/buildings.sc",
             "OverrideExportName": "exact_export"},
            {"_row_index": 2, "Name": "", "OverrideSWF": "",
             "OverrideExportName": "continuation_export"},
            {"_row_index": 3, "Name": "Unique", "OverrideSWF": "",
             "OverrideExportName": "unique_export"},
            {"_row_index": 4, "Name": "Ambiguous", "OverrideSWF": "",
             "OverrideExportName": "ambiguous_export"},
            {"_row_index": 5, "Name": "Missing", "OverrideSWF": "",
             "OverrideExportName": "missing_export"},
            {"_row_index": 6, "Name": "BaseOnly", "OverrideSWF": "",
             "OverrideExportName": "", "OverrideExportNameBase": "base_export"},
        ]
        (logic_root / "special_abilities.json").write_text(json.dumps({
            "headers": ["Name", "OverrideSWF", "OverrideExportName", "OverrideExportNameBase"],
            "rows": self.source_rows,
        }), encoding="utf-8")

        self.references = []
        for row in self.source_rows:
            for field in ("OverrideExportName", "OverrideExportNameBase"):
                value = str(row.get(field) or "").strip()
                if value:
                    self.references.append({
                        "field": field, "value": value,
                        "relation": "asset_export_or_file_stem", "status": "unresolved",
                        "table": "logic/special_abilities",
                        "source_file": "logic/special_abilities.csv",
                        "source_row_index": row["_row_index"], "global_id": None,
                        "entity_name": row["Name"] or ("Exact" if row["_row_index"] == 2 else None)
                    })
        (asset_root / "manifest.json").write_text(json.dumps({
            "chunks": {"references": [{"path": "references/part-0001.json",
                                       "record_count": len(self.references)}]}
        }), encoding="utf-8")
        (asset_root / "references" / "part-0001.json").write_text(json.dumps({
            "references": self.references
        }), encoding="utf-8")

        def movie(export, path, row):
            return {
                "export_name": export,
                "swf_path": path,
                "source_row_index": row,
                "swf_asset": {"asset_map": {
                    "asset_key": "uuid:" + str(row),
                    "asset_filename": path,
                    "uuid": str(row),
                    "stored_in_repository": True,
                    "storage_path": "attachment-assets/files/" + path,
                    "sha256": "a" * 64,
                }},
            }

        records = [
            movie("exact_export", "sc/buildings.sc", 1),
            movie("continuation_export", "sc/buildings.sc", 2),
            movie("unique_export", "sc/ui.sc", 3),
            movie("ambiguous_export", "sc/ui.sc", 4),
            movie("ambiguous_export", "sc/shop.sc", 5),
            movie("base_export", "sc/building_bases.sc", 6),
        ]
        (movie_root / "part-0001.json").write_text(json.dumps({
            "record_count": len(records), "records": records
        }), encoding="utf-8")
        (self.root / "assetdata-links" / "manifest.json").write_text(json.dumps({
            "tables": [{"table_name": "movie-clip", "record_count": len(records),
                        "chunks": [{"path": "tables/movie-clip/part-0001.json",
                                    "record_count": len(records)}]}]
        }), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--version-root", str(self.root), *args],
            check=False, capture_output=True, text=True,
        )

    def test_classifies_exact_unique_ambiguous_and_missing_exports(self):
        output = self.root / "candidate-report.json"
        result = self.run_cli("--output", str(output))
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(output.read_text(encoding="utf-8"))
        by_name = {item["exportName"]: item for item in report["candidates"]}
        self.assertEqual(by_name["exact_export"]["candidateStatus"], "EXACT_SOURCE_PAIR_MATCH")
        self.assertEqual(by_name["continuation_export"]["candidateStatus"],
                         "EXACT_SOURCE_PAIR_MATCH")
        self.assertEqual(by_name["continuation_export"]["sourceContainerEvidence"],
                         "inherited_continuation_context")
        self.assertEqual(by_name["unique_export"]["candidateStatus"],
                         "UNIQUE_EXPORT_CANDIDATE_NO_SOURCE_CONTAINER")
        self.assertEqual(by_name["ambiguous_export"]["candidateStatus"],
                         "AMBIGUOUS_EXPORT_NAME_ACROSS_CONTAINERS")
        self.assertEqual(by_name["missing_export"]["candidateStatus"],
                         "NO_EXACT_MOVIE_CLIP_CANDIDATE")
        self.assertEqual(by_name["base_export"]["candidateStatus"],
                         "UNIQUE_EXPORT_CANDIDATE_NO_SOURCE_CONTAINER")
        self.assertEqual(by_name["exact_export"]["candidateContainerPaths"], ["sc/buildings.sc"])
        self.assertEqual(set(by_name["ambiguous_export"]["candidateContainerPaths"]),
                         {"sc/ui.sc", "sc/shop.sc"})
        self.assertFalse(report["policy"]["canonicalAssetMapModified"])

    def test_does_not_change_original_unresolved_reference_statuses(self):
        before = json.loads((self.root / "asset-map" / "references" / "part-0001.json")
                            .read_text(encoding="utf-8"))
        result = self.run_cli("--summary-only")
        self.assertEqual(result.returncode, 0, result.stderr)
        after = json.loads((self.root / "asset-map" / "references" / "part-0001.json")
                           .read_text(encoding="utf-8"))
        self.assertEqual(before, after)
        self.assertTrue(all(ref["status"] == "unresolved" for ref in after["references"]))

    def test_fails_when_unresolved_value_disagrees_with_raw_source_row(self):
        rows_path = self.root / "tables" / "logic" / "special_abilities.json"
        payload = json.loads(rows_path.read_text(encoding="utf-8"))
        payload["rows"][0]["OverrideExportName"] = "wrong_value"
        rows_path.write_text(json.dumps(payload), encoding="utf-8")
        result = self.run_cli("--summary-only")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("source value mismatch", result.stderr)


if __name__ == "__main__":
    unittest.main()
