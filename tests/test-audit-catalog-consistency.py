#!/usr/bin/env python3
"""Regression tests for archive-wide manifest consistency checks."""
from __future__ import annotations
import hashlib, importlib.util, json, tempfile, unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "audit-catalog-consistency.py"
SPEC = importlib.util.spec_from_file_location("audit_catalog_consistency", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)
AuditError, audit_catalog = MODULE.AuditError, MODULE.audit_catalog

def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")

class CatalogConsistencyTests(unittest.TestCase):
    def fixture(self) -> Path:
        root = Path(tempfile.mkdtemp()); v = "1.2.3"; c = root / "data/generated" / v
        write_json(root / "data/latest.json", {"active_catalog": {
            "game_data_version": v, "source_apk_build_version": "1.2.4", "source_apk_sha256": "a" * 64}})
        write_json(c / "coverage.json", {"game_version": v, "source_csv_file_count": 1,
            "decoded_csv_file_count": 1, "failed_csv_file_count": 0, "global_id_unique_count": 2,
            "global_id_reference_count": 3, "csv_global_id_reference_count": 2,
            "scindex_source_file_count": 1, "scindex_decoded_count": 1, "scindex_failed_count": 0,
            "scindex_global_id_entry_count": 1})
        write_json(c / "global-id-index/manifest.json", {"game_version": v, "unique_global_id_count": 2,
            "reference_count": 3, "csv_global_id_reference_count": 2, "scindex_global_id_reference_count": 1,
            "assets_scdb_global_id_reference_count": 0, "chunks": [{"path": "part.json", "id_count": 2}]})
        write_json(c / "id-index/manifest.json", {"game_version": v, "entry_count": 3,
            "tables": [{"table": "logic/items", "record_count": 3, "chunk_count": 1,
                        "chunks": [{"path": "part.json", "count": 3}]}]})
        write_json(c / "scindex-catalog/manifest.json", {"game_version": v, "source_binary_indexes": 1,
            "prepared_inputs": 1, "decoded_indexes": 1, "failed_indexes": 0, "parsed_row_count": 2,
            "global_id_entry_count": 1, "outcomes": [{"source_file": "items.scindex",
            "status": "decoded", "row_count": 2}], "parser_history": []})
        write_json(c / "asset-map/manifest.json", {"game_data_version": v, "asset_records": 1,
            "asset_records_stored_in_repository": 1, "game_asset_reference_count": 2,
            "game_asset_reference_matched_count": 1, "game_asset_reference_unresolved_count": 1,
            "chunks": {"assets": [{"path": "assets.json", "record_count": 1}],
                       "references": [{"path": "refs.json", "record_count": 2}]}})
        inventory = {"items": [{"dataId": "10"}]}; ip = c / "artwork-registry/item-inventory.candidates.json"
        write_json(ip, inventory); sha = hashlib.sha256(ip.read_bytes()).hexdigest()
        write_json(c / "artwork-registry/registry.json", {"catalog": {"gameDataVersion": v,
            "sourceApkBuildVersion": "1.2.4", "sourceApkSha256": "a" * 64},
            "sourceInventory": {"path": "artwork-registry/item-inventory.candidates.json", "sha256": sha},
            "items": [{"dataId": "10", "catalogFingerprint": v, "base": "UNKNOWN"}],
            "assets": [{"assetVerificationStatus": "NEEDS_REVIEW"}], "mappings": []})
        return root

    def test_consistent_catalog_passes_and_reports_open_gaps(self):
        r = audit_catalog(self.fixture())
        self.assertEqual(r["internalConsistency"], "PASS")
        self.assertEqual(r["knownGaps"]["unresolvedAssetReferences"], 1)
        self.assertEqual(r["knownGaps"]["artworkItemsWithUnknownBase"], 1)
        self.assertEqual(r["knownGaps"]["artworkItemsWithoutMappings"], 1)
        self.assertEqual(r["counts"]["unmappedArtworkItems"], 1)

    def test_reference_count_mismatch_fails(self):
        root = self.fixture(); p = root / "data/generated/1.2.3/asset-map/manifest.json"
        v = json.loads(p.read_text()); v["game_asset_reference_unresolved_count"] = 0; write_json(p, v)
        with self.assertRaisesRegex(AuditError, "Matched \\+ unresolved"):
            audit_catalog(root)

    def test_inventory_hash_mismatch_fails(self):
        root = self.fixture(); p = root / "data/generated/1.2.3/artwork-registry/registry.json"
        v = json.loads(p.read_text()); v["sourceInventory"]["sha256"] = "0" * 64; write_json(p, v)
        with self.assertRaisesRegex(AuditError, "SHA-256"):
            audit_catalog(root)

    def test_current_failure_fails_but_historical_parser_failure_does_not(self):
        root = self.fixture(); p = root / "data/generated/1.2.3/scindex-catalog/manifest.json"
        v = json.loads(p.read_text()); v["parser_history"] = [{"legacy_status": "failed"}]; write_json(p, v)
        self.assertEqual(audit_catalog(root)["internalConsistency"], "PASS")
        v["failed_indexes"] = 1; write_json(p, v)
        with self.assertRaisesRegex(AuditError, "current decoder failures"):
            audit_catalog(root)

if __name__ == "__main__":
    unittest.main(verbosity=2)
