#!/usr/bin/env python3
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build-identifier-lookup-index.py"
SPEC = importlib.util.spec_from_file_location("identifier_lookup_builder", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class IdentifierLookupIndexTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "19.32.2"
        (self.root / "id-index" / "logic" / "buildings").mkdir(parents=True)
        (self.root / "id-index" / "localization" / "texts").mkdir(parents=True)
        manifest = {
            "game_version": "19.32.2",
            "entry_count": 5,
            "tables": [
                {
                    "table": "logic/buildings",
                    "source_file": "logic/buildings.csv",
                    "category": "buildings",
                    "chunks": [{"path": "id-index/logic/buildings/part-0001.json", "count": 4}],
                },
                {
                    "table": "localization/texts",
                    "source_file": "localization/texts.csv",
                    "category": "localization",
                    "chunks": [{"path": "id-index/localization/texts/part-0001.json", "count": 1}],
                },
            ],
        }
        (self.root / "id-index" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (self.root / "id-index" / "logic" / "buildings" / "part-0001.json").write_text(
            json.dumps({"table": "logic/buildings", "entries": [
                ["1000008", "GlobalID", 295, "Cannon", "TID_BUILDING_CANNON"],
                ["TID_BUILDING_CANNON", "TID", 295, "Cannon", "TID_BUILDING_CANNON"],
                ["TID_CANNON_INFO", "InfoTID", 295, "Cannon", "TID_BUILDING_CANNON"],
                ["Cannon", "Name", 295, "Cannon", "TID_BUILDING_CANNON"],
            ]}),
            encoding="utf-8",
        )
        (self.root / "id-index" / "localization" / "texts" / "part-0001.json").write_text(
            json.dumps({"table": "localization/texts", "entries": [["TID_BUILDING_CANNON", "TID", 4, None, None]]}),
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_builds_hash_shards_with_source_provenance(self):
        report = MODULE.build_index(self.root, chunk_size=100)
        self.assertEqual(report["source_entry_count"], 5)
        self.assertEqual(report["indexed_entry_count"], 5)
        self.assertGreater(report["bucket_count"], 0)
        manifest = json.loads((self.root / "identifier-lookup-index" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["game_data_version"], "19.32.2")
        self.assertEqual(manifest["indexed_entry_count"], 5)
        prefix = MODULE.bucket_for("TID_BUILDING_CANNON")
        shard_info = manifest["buckets"][prefix][0]
        shard = json.loads((self.root / "identifier-lookup-index" / shard_info["path"]).read_text(encoding="utf-8"))
        tid = [row for row in shard["items"] if row["value"] == "TID_BUILDING_CANNON" and row["table"] == "logic/buildings"][0]
        self.assertEqual(tid["normalized_field"], "tid")
        self.assertEqual(tid["table"], "logic/buildings")
        self.assertEqual(tid["source_row_index"], 295)
        self.assertEqual(tid["internal_name"], "Cannon")
        self.assertEqual(tid["text_id"], "TID_BUILDING_CANNON")
        self.assertIn("first_value", shard_info)
        self.assertIn("last_value", shard_info)

    def test_validation_detects_tampered_shard_bytes(self):
        MODULE.build_index(self.root, chunk_size=100)
        manifest = json.loads((self.root / "identifier-lookup-index" / "manifest.json").read_text(encoding="utf-8"))
        prefix = next(iter(manifest["buckets"]))
        shard_path = self.root / "identifier-lookup-index" / manifest["buckets"][prefix][0]["path"]
        shard_path.write_text("{}\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            MODULE.validate_generated_index(self.root / "identifier-lookup-index")

    def test_chunk_size_bounds_are_enforced(self):
        with self.assertRaisesRegex(ValueError, "between 100 and 10000"):
            MODULE.build_index(self.root, chunk_size=10)

    def test_manifest_path_traversal_is_rejected(self):
        manifest_path = self.root / "id-index" / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["tables"][0]["chunks"][0]["path"] = "../../outside.json"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Unsafe relative catalog path"):
            MODULE.build_index(self.root, chunk_size=100)


if __name__ == "__main__":
    unittest.main(verbosity=2)
