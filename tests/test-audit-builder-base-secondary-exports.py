#!/usr/bin/env python3
"""Regression tests for the Builder Base exact secondary-export SCINDEX audit."""
from __future__ import annotations

import csv
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "audit-builder-base-secondary-exports.py"
SPEC = importlib.util.spec_from_file_location("audit_builder_base_secondary_exports", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
import sys
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def write_csv(path: Path, rows: list[dict[str, str]], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


class SecondaryExportAuditTests(unittest.TestCase):
    def fixture(self):
        root = Path(tempfile.mkdtemp())
        exports = root / "exports"
        version = root / "version"
        primary_columns = [
            "global_id", "entity_name", "base", "category", "tid", "info_tid",
            "village_type", "building_level", "level_count", "source_file",
            "source_row_index", "source_row_kind", "global_id_field_present_on_level_row",
            "identity_basis", "stored_container_path", "stored_container_sha256",
        ]
        primary_rows = [
            {
                "global_id": "1000044", "entity_name": "BB Cannon", "base": "BUILDER",
                "category": "buildings", "tid": "TID_BUILDING_CANNON2", "info_tid": "TID_CANNON2_INFO",
                "village_type": "1", "building_level": "1", "level_count": "10",
                "source_file": "logic/buildings.csv", "source_row_index": "656",
                "source_row_kind": "level", "global_id_field_present_on_level_row": "true",
                "identity_basis": "app-entity-index anchor", "stored_container_path": "attachment-assets/files/sc/buildings.sc",
                "stored_container_sha256": "a" * 64,
            },
            {
                "global_id": "1000044", "entity_name": "BB Cannon", "base": "BUILDER",
                "category": "buildings", "tid": "TID_BUILDING_CANNON2", "info_tid": "TID_CANNON2_INFO",
                "village_type": "1", "building_level": "2", "level_count": "10",
                "source_file": "logic/buildings.csv", "source_row_index": "657",
                "source_row_kind": "level", "global_id_field_present_on_level_row": "false",
                "identity_basis": "app-entity-index continuation membership", "stored_container_path": "attachment-assets/files/sc/buildings.sc",
                "stored_container_sha256": "a" * 64,
            },
        ]
        write_csv(exports / "builder-base-level-export-crosswalk.csv", primary_rows, primary_columns)
        ref_columns = [
            "table", "source_file", "source_row_index", "global_id", "entity_name", "text_id",
            "field", "value", "relation", "match_method", "asset_keys",
            "matched_asset_filenames", "container_reference", "export_name", "status",
        ]
        ref_rows = [
            {
                "table": "logic/buildings", "source_file": "logic/buildings.csv",
                "source_row_index": "656", "global_id": "1000044", "entity_name": "BB Cannon",
                "text_id": "TID_BUILDING_CANNON2", "field": "ExportNameConstruction",
                "value": "cannon_const", "relation": "export_inside_asset_container",
                "match_method": "paired_container_path", "asset_keys": "uuid:test",
                "matched_asset_filenames": "sc/buildings.sc", "container_reference": "sc/buildings.sc",
                "export_name": "cannon_const", "status": "matched",
            },
            {
                "table": "logic/buildings", "source_file": "logic/buildings.csv",
                "source_row_index": "657", "global_id": "1000044", "entity_name": "BB Cannon",
                "text_id": "TID_BUILDING_CANNON2", "field": "ExportNameBase",
                "value": "cannon_base", "relation": "export_inside_asset_container",
                "match_method": "paired_container_path", "asset_keys": "uuid:test",
                "matched_asset_filenames": "sc/buildings.sc", "container_reference": "sc/buildings.sc",
                "export_name": "cannon_base", "status": "matched",
            },
        ]
        ref_rows.extend([
            {
                "table": "logic/buildings", "source_file": "logic/buildings.csv",
                "source_row_index": "777", "global_id": "1001234", "entity_name": "Other Test Building",
                "text_id": "TID_OTHER_TEST", "field": "ExportNameBase",
                "value": "cannon_base", "relation": "export_inside_asset_container",
                "match_method": "paired_container_path", "asset_keys": "uuid:other",
                "matched_asset_filenames": "sc/other.sc", "container_reference": "sc/other.sc",
                "export_name": "cannon_base", "status": "matched",
            },
            {
                "table": "logic/buildings", "source_file": "logic/buildings.csv",
                "source_row_index": "777", "global_id": "1001234", "entity_name": "Other Test Building",
                "text_id": "TID_OTHER_TEST", "field": "SWF",
                "value": "sc/other.sc", "relation": "asset_file_or_container",
                "match_method": "exact_asset_filename_or_path", "asset_keys": "uuid:other",
                "matched_asset_filenames": "sc/other.sc", "container_reference": "",
                "export_name": "", "status": "matched",
            },
        ])
        write_csv(exports / "asset-reference-index.csv", ref_rows, ref_columns)
        matched_record = {
            "source_table": "movie-clip", "source_row_index": 12, "source_key_index": 19,
            "source_key_hex": "11" * 16, "checksum_u64": "1234",
            "export_name": "cannon_const", "swf_path": "sc/buildings.sc",
            "path_evidence": {"paths_match": True},
            "swf_asset": {"mapping_status": "matched_exact", "asset_map": {
                "storage_path": "attachment-assets/files/sc/buildings.sc", "sha256": "a" * 64
            }},
            "payload_reference": {"payload_offset": 777, "payload_size": 64, "payload_sha256": "b" * 64},
        }
        other_record = {
            "source_table": "movie-clip", "source_row_index": 13, "source_key_index": 20,
            "source_key_hex": "22" * 16, "checksum_u64": "2345",
            "export_name": "cannon_base", "swf_path": "sc/other.sc",
            "path_evidence": {"paths_match": True},
            "swf_asset": {"mapping_status": "matched_exact", "asset_map": {
                "storage_path": "attachment-assets/files/sc/other.sc", "sha256": "d" * 64
            }},
            "payload_reference": {"payload_offset": 888, "payload_size": 32, "payload_sha256": "c" * 64},
        }
        write_json(version / "assetdata-links" / "manifest.json", {
            "game_data_version": "19.32.2",
            "tables": [{
                "table_name": "movie-clip", "record_count": 2,
                "chunks": [{"path": "tables/movie-clip/part-0001.json", "record_count": 2}],
            }],
        })
        write_json(version / "assetdata-links" / "tables" / "movie-clip" / "part-0001.json", {
            "records": [matched_record, other_record],
        })
        return exports, version

    def test_exact_pair_join_keeps_unmatched_ref_and_null_globalid_continuation(self):
        exports, version = self.fixture()
        rows, summary = MODULE.build_crosswalk(
            exports, version,
            expectations=MODULE.Expectations(
                reference_rows=2, unique_pairs=2, matched_pairs=1,
                missing_pairs=1, movie_clip_rows=2, entity_count=1,
            ),
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual(summary["exact_scindex_pairs"], 1)
        self.assertEqual(summary["missing_exact_scindex_pairs"], 1)
        exact = next(row for row in rows if row["scindex_exact_pair_status"] == "MATCHED_EXACT")
        missing = next(row for row in rows if row["scindex_exact_pair_status"] == "NO_EXACT_SCINDEX_PAIR")
        self.assertEqual(exact["scindex_source_row_index"], 12)
        self.assertEqual(exact["scindex_payload_sha256"], "b" * 64)
        self.assertEqual(missing["global_id"], "1000044")
        self.assertEqual(missing["global_id_field_present_on_level_row"], "false")
        self.assertEqual(missing["scindex_key_hex"], "")
        candidate = next(item for item in summary["missing_pair_name_only_candidates"]
                         if item["export_name"] == "cannon_base")
        self.assertEqual(candidate["candidate_status"], "FOUND_OTHER_PATH")
        self.assertEqual(candidate["other_path_matches"][0]["swf_path"], "sc/other.sc")
        self.assertEqual(summary["missing_pairs_with_same_export_name_in_other_path"], 1)
        self.assertEqual(summary["missing_pairs_with_no_movie_clip_name_match_anywhere"], 0)
        candidate_rows = MODULE.build_name_only_candidate_rows(summary)
        self.assertEqual(len(candidate_rows), 1)
        candidate_row = candidate_rows[0]
        self.assertEqual(candidate_row["source_container_path"], "sc/buildings.sc")
        self.assertEqual(candidate_row["candidate_swf_path"], "sc/other.sc")
        self.assertEqual(candidate_row["candidate_scindex_source_row_index"], 13)
        self.assertEqual(candidate_row["source_reference_row_count"], 1)
        self.assertEqual(candidate_row["source_export_fields"], "ExportNameBase")
        self.assertEqual(candidate_row["exact_pair_status"], "NO_EXACT_PAIR")
        self.assertEqual(candidate_row["decision_status"], "UNREVIEWED_DO_NOT_MAP")
        _, all_refs = MODULE.read_csv(exports / "asset-reference-index.csv")
        usage_rows, usage_summary = MODULE.build_candidate_usage_evidence(candidate_rows, all_refs)
        self.assertEqual(len(usage_rows), 1)
        self.assertEqual(usage_rows[0]["same_path_exact_source_reference_row_count"], 1)
        self.assertEqual(usage_rows[0]["same_path_exact_source_reference_global_ids"], "1001234")
        self.assertEqual(usage_rows[0]["same_path_other_global_ids"], "1001234")
        self.assertEqual(usage_rows[0]["candidate_container_direct_swf_reference_count"], 1)
        self.assertEqual(usage_rows[0]["candidate_container_direct_swf_reference_sources"], "logic/buildings:777:1001234:Other Test Building")
        self.assertEqual(usage_rows[0]["exact_pair_status"], "NO_EXACT_PAIR")
        self.assertEqual(usage_rows[0]["decision_status"], "UNREVIEWED_DO_NOT_MAP")
        self.assertEqual(usage_summary["candidate_rows_with_same_path_exact_source_use"], 1)
        self.assertEqual(usage_summary["candidate_rows_used_by_other_global_ids"], 1)
        self.assertEqual(usage_summary["direct_swf_reference_counts_by_container"]["sc/other.sc"], 1)
        self.assertEqual(missing["runtime_mapping_status"], "NOT_CREATED")

    def test_duplicate_exact_scindex_pair_fails_closed(self):
        exports, version = self.fixture()
        chunk_path = version / "assetdata-links" / "tables" / "movie-clip" / "part-0001.json"
        data = json.loads(chunk_path.read_text(encoding="utf-8"))
        data["records"].append(data["records"][0])
        write_json(chunk_path, data)
        manifest_path = version / "assetdata-links" / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["tables"][0]["record_count"] = 3
        manifest["tables"][0]["chunks"][0]["record_count"] = 3
        write_json(manifest_path, manifest)
        with self.assertRaisesRegex(MODULE.AuditError, "Ambiguous exact movie-clip pair"):
            MODULE.build_crosswalk(exports, version, expectations=None)

    def test_unsafe_manifest_chunk_path_is_rejected(self):
        exports, version = self.fixture()
        manifest_path = version / "assetdata-links" / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["tables"][0]["chunks"][0]["path"] = "../../outside.json"
        write_json(manifest_path, manifest)
        with self.assertRaisesRegex(MODULE.AuditError, "unsafe relative path"):
            MODULE.build_crosswalk(exports, version, expectations=None)


if __name__ == "__main__":
    unittest.main(verbosity=2)
