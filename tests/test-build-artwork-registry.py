import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build-artwork-registry.py"


class BuildArtworkRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "19.32.2"
        self.registry_dir = self.root / "artwork-registry"
        self.registry_dir.mkdir(parents=True)
        self.candidate_path = self.registry_dir / "item-inventory.candidates.json"
        self.candidate = {
            "schemaVersion": 1,
            "inventoryType": "direct-apk-csv-global-id-artwork-item-candidates",
            "catalog": {
                "gameDataVersion": "19.32.2",
                "sourceApkBuildVersion": "19.32.4",
                "sourceApkSha256": "a" * 64,
            },
            "items": [{
                "dataId": "1000001",
                "name": "Cannon",
                "sourceNames": ["Cannon"],
                "base": "UNKNOWN",
                "category": "buildings",
                "sourceTables": ["logic/buildings"],
                "catalogFingerprint": "19.32.2",
                "coverageStatus": "UNKNOWN",
                "reviewStatus": "NOT_REVIEWED",
                "tids": ["TID_BUILDING_CANNON"],
                "infoTids": [],
                "sourceReferences": [{
                    "sourceType": "csv",
                    "sourceFile": "logic/buildings.csv",
                    "table": "logic/buildings",
                    "sourceRowIndex": 3,
                    "globalIdField": "GlobalID",
                    "globalIdValue": "1000001",
                    "nameField": "Name",
                    "nameValue": "Cannon",
                    "tid": "TID_BUILDING_CANNON",
                    "infoTid": None,
                    "identityStatus": "direct_source_global_id",
                    "baseEvidence": [],
                }],
            }],
        }
        self.write_candidate()

    def tearDown(self):
        self.temp.cleanup()

    def write_candidate(self):
        self.candidate_path.write_text(json.dumps(self.candidate), encoding="utf-8")

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--catalog-root", str(self.root),
             "--candidates", str(self.candidate_path), *args],
            check=False, capture_output=True, text=True,
        )

    def test_seeds_items_without_fabricating_assets_or_mappings(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        output_path = self.registry_dir / "registry.json"
        registry = json.loads(output_path.read_text(encoding="utf-8"))
        self.assertEqual(len(registry["items"]), 1)
        self.assertEqual(registry["assets"], [])
        self.assertEqual(registry["mappings"], [])
        self.assertEqual(registry["items"][0]["base"], "UNKNOWN")
        self.assertEqual(registry["items"][0]["coverageStatus"], "UNKNOWN")
        self.assertEqual(
            registry["sourceInventory"]["sha256"],
            hashlib.sha256(self.candidate_path.read_bytes()).hexdigest(),
        )

    def test_preserves_existing_asset_candidates_and_mappings(self):
        registry_path = self.registry_dir / "registry.json"
        assets = [{
            "assetId": "apk:19.32.2:2d-assets/files/icon.png",
            "assetVerificationStatus": "NEEDS_REVIEW",
            "storagePath": "2d-assets/files/icon.png",
            "sha256": "b" * 64,
        }]
        mappings = [{
            "dataId": "1000001",
            "assetId": assets[0]["assetId"],
            "mappingStatus": "NEEDS_REVIEW",
        }]
        registry_path.write_text(json.dumps({
            "schemaVersion": 1,
            "catalog": self.candidate["catalog"],
            "sourceInventory": {},
            "items": [],
            "assets": assets,
            "mappings": mappings,
        }), encoding="utf-8")

        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        self.assertEqual(registry["assets"], assets)
        self.assertEqual(registry["mappings"], mappings)
        self.assertEqual(len(registry["items"]), 1)

    def test_rejects_inherited_or_scindex_item_rows(self):
        self.candidate["items"][0]["sourceReferences"][0]["identityStatus"] = "continuation_row_candidate"
        self.write_candidate()
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("only direct source CSV GlobalID rows", result.stderr)

    def test_rejects_candidate_id_mismatch(self):
        self.candidate["items"][0]["sourceReferences"][0]["globalIdValue"] = "9999999"
        self.write_candidate()
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not match item dataId", result.stderr)

    def test_rejects_missing_source_apk_hash(self):
        self.candidate["catalog"]["sourceApkSha256"] = None
        self.write_candidate()
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("64-character source APK SHA-256", result.stderr)


if __name__ == "__main__":
    unittest.main()
