#!/usr/bin/env python3
"""Regression tests for the all-game ExportNameBase SCINDEX audit."""
from __future__ import annotations

import csv
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "audit-global-exportnamebase-scindex-coverage.py"
SPEC = importlib.util.spec_from_file_location("audit_global_exportnamebase_scindex_coverage", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def write_csv(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


class GlobalExportNameBaseTests(unittest.TestCase):
    def fixture(self):
        root = Path(tempfile.mkdtemp())
        exports = root / "exports"
        version = root / "version"
        columns = [
            "table", "source_file", "source_row_index", "global_id", "entity_name",
            "text_id", "field", "value", "relation", "match_method", "asset_keys",
            "matched_asset_filenames", "container_reference", "export_name", "status",
        ]
        rows = [
            {
                "table": "logic/buildings", "source_file": "logic/buildings.csv",
                "source_row_index": "10", "global_id": "1001", "entity_name": "One",
                "text_id": "TID_ONE", "field": "ExportNameBase", "value": "shared_base",
                "relation": "export_inside_asset_container", "match_method": "paired_container_path",
                "asset_keys": "uuid:a", "matched_asset_filenames": "sc/buildings.sc",
                "container_reference": "sc/buildings.sc", "export_name": "shared_base", "status": "matched",
            },
            {
                "table": "logic/buildings", "source_file": "logic/buildings.csv",
                "source_row_index": "20", "global_id": "1002", "entity_name": "Two",
                "text_id": "TID_TWO", "field": "ExportNameBase", "value": "other_base",
                "relation": "export_inside_asset_container", "match_method": "paired_container_path",
                "asset_keys": "uuid:b", "matched_asset_filenames": "sc/buildings2.sc",
                "container_reference": "sc/buildings2.sc", "export_name": "other_base", "status": "matched",
            },
        ]
        write_csv(exports / "asset-reference-index.csv", columns, rows)
        exact = {
            "source_row_index": 10, "source_key_index": 12, "source_key_hex": "11" * 16,
            "checksum_u64": "123", "export_name": "shared_base", "swf_path": "sc/buildings.sc",
            "path_evidence": {"paths_match": True},
            "swf_asset": {"mapping_status": "matched_exact", "asset_map": {
                "storage_path": "attachment-assets/files/sc/buildings.sc", "sha256": "a" * 64
            }},
            "payload_reference": {"payload_offset": 11, "payload_size": 64, "payload_sha256": "b" * 64},
        }
        alternate = {
            "source_row_index": 50, "source_key_index": 13, "source_key_hex": "22" * 16,
            "checksum_u64": "124", "export_name": "other_base", "swf_path": "sc/buildings.sc",
            "path_evidence": {"paths_match": True},
            "swf_asset": {"mapping_status": "matched_exact", "asset_map": {
                "storage_path": "attachment-assets/files/sc/buildings.sc", "sha256": "a" * 64
            }},
            "payload_reference": {"payload_offset": 12, "payload_size": 64, "payload_sha256": "c" * 64},
        }
        building_base_candidate = {
            "source_row_index": 51, "source_key_index": 14, "source_key_hex": "33" * 16,
            "checksum_u64": "125", "export_name": "other_base", "swf_path": "sc/building_bases.sc",
            "path_evidence": {"paths_match": True},
            "swf_asset": {"mapping_status": "matched_exact", "asset_map": {
                "storage_path": "attachment-assets/files/sc/building_bases.sc", "sha256": "d" * 64
            }},
            "payload_reference": {"payload_offset": 13, "payload_size": 64, "payload_sha256": "e" * 64},
        }
        write_json(version / "assetdata-links" / "manifest.json", {
            "game_data_version": "19.32.2",
            "tables": [{
                "table_name": "movie-clip", "record_count": 3,
                "chunks": [{"path": "tables/movie-clip/part-0001.json", "record_count": 3}],
            }],
        })
        write_json(version / "assetdata-links" / "tables" / "movie-clip" / "part-0001.json", {
            "records": [exact, alternate, building_base_candidate],
        })
        return exports, version

    def test_exact_pair_and_other_path_are_separated(self):
        exports, version = self.fixture()
        rows, building_bases_candidates, summary = MODULE.build_audit(
            exports, version, expected_source_rows=2,
            expected_unique_pairs=2, expected_movie_clip_rows=3,
        )
        self.assertEqual(summary["exact_scindex_pairs"], 1)
        self.assertEqual(summary["missing_exact_pairs"], 1)
        self.assertEqual(summary["missing_pairs_with_same_name_elsewhere"], 1)
        exact = next(r for r in rows if r["scindex_exact_pair_status"] == "MATCHED_EXACT")
        missing = next(r for r in rows if r["scindex_exact_pair_status"] == "NO_EXACT_PAIR")
        self.assertEqual(exact["scindex_source_row_index"], 10)
        self.assertEqual(missing["candidate_decision_status"], "UNREVIEWED_DO_NOT_MAP")
        self.assertEqual(missing["same_export_name_other_paths"], "sc/building_bases.sc;sc/buildings.sc")
        self.assertEqual(len(building_bases_candidates), 1)
        candidate = building_bases_candidates[0]
        self.assertEqual(candidate["source_container_path"], "sc/buildings2.sc")
        self.assertEqual(candidate["candidate_swf_path"], "sc/building_bases.sc")
        self.assertEqual(candidate["candidate_scindex_source_row_index"], 51)
        self.assertEqual(candidate["source_path_exact_pair_status"], "NO_EXACT_PAIR")
        self.assertEqual(candidate["decision_status"], "UNREVIEWED_DO_NOT_MAP")
        self.assertEqual(summary["missing_pairs_with_building_bases_candidate"], 1)
        self.assertEqual(missing["runtime_mapping_status"], "NOT_CREATED")

    def test_duplicate_exact_pair_fails_closed(self):
        exports, version = self.fixture()
        path = version / "assetdata-links" / "tables" / "movie-clip" / "part-0001.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["records"].append(payload["records"][0])
        write_json(path, payload)
        manifest_path = version / "assetdata-links" / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["tables"][0]["record_count"] = 3
        manifest["tables"][0]["chunks"][0]["record_count"] = 3
        write_json(manifest_path, manifest)
        with self.assertRaisesRegex(MODULE.AuditError, "Duplicate exact movie-clip pair"):
            MODULE.build_audit(exports, version)


if __name__ == "__main__":
    unittest.main(verbosity=2)
