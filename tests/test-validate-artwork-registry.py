import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate-artwork-registry.py"


class ValidateArtworkRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.registry_path = self.root / "artwork-registry" / "registry.json"
        self.registry_path.parent.mkdir(parents=True)
        self.binary_path = self.root / "artwork" / "cannon-level-1.png"
        self.binary_path.parent.mkdir(parents=True)
        self.binary = b"test-png-binary"
        self.binary_path.write_bytes(self.binary)
        self.registry = {
            "schemaVersion": 1,
            "catalog": {
                "gameDataVersion": "19.32.2",
                "sourceApkBuildVersion": "19.32.4",
                "sourceApkSha256": "a" * 64,
            },
            "items": [{
                "dataId": "1000001",
                "name": "Cannon",
                "base": "HOME",
                "category": "defense",
                "catalogFingerprint": "19.32.2",
                "coverageStatus": "PARTIAL",
                "reviewStatus": "APPROVED",
            }],
            "assets": [{
                "assetId": "asset-cannon-level-1",
                "sourceProvider": "APK",
                "sourceApkPath": "sc/buildings.sc",
                "assetTitle": "cannon_level_1",
                "declaredBase": "HOME",
                "verifiedBase": "HOME",
                "assetRole": "LEVEL_ARTWORK",
                "mimeType": "image/png",
                "width": 128,
                "height": 128,
                "sizeBytes": len(self.binary),
                "sha256": hashlib.sha256(self.binary).hexdigest(),
                "storagePath": "artwork/cannon-level-1.png",
                "assetVerificationStatus": "VERIFIED",
                "verificationMethod": "apk extraction + SHA-256",
                "reviewedAt": "2026-12-10T00:00:00Z",
            }],
            "mappings": [{
                "mappingId": "map-cannon-level-1",
                "dataId": "1000001",
                "base": "HOME",
                "category": "defense",
                "assetId": "asset-cannon-level-1",
                "role": "LEVEL_ARTWORK",
                "level": 1,
                "progressionType": "NORMAL",
                "mappingStatus": "VERIFIED",
                "evidence": [{
                    "type": "apk_container_export",
                    "reference": "logic/buildings.csv#row=3;SWF=sc/buildings.sc;ExportName=cannon_level_1",
                }],
                "reviewedAt": "2026-12-10T00:00:00Z",
                "approvedBy": "test-reviewer",
            }],
        }
        self.write_registry()

    def tearDown(self):
        self.temp.cleanup()

    def write_registry(self):
        self.registry_path.write_text(json.dumps(self.registry), encoding="utf-8")

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--registry", str(self.registry_path),
             "--catalog-root", str(self.root), *args],
            check=False, capture_output=True, text=True,
        )

    def test_valid_registry_and_binary_hash(self):
        result = self.run_cli("--check-files")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertTrue(report["valid"], report["errors"])
        self.assertEqual(report["mappings"], 1)

    def test_rejects_cross_base_mapping(self):
        self.registry["items"][0]["base"] = "BUILDER"
        self.registry["mappings"][0]["base"] = "BUILDER"
        self.write_registry()
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not match mapping Base", result.stdout)

    def test_rejects_verified_mapping_to_unverified_binary(self):
        self.registry["assets"][0]["assetVerificationStatus"] = "NEEDS_REVIEW"
        self.write_registry()
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires VERIFIED binary asset", result.stdout)

    def test_rejects_level_artwork_without_level(self):
        del self.registry["mappings"][0]["level"]
        self.write_registry()
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires a positive integer level", result.stdout)

    def test_rejects_hash_mismatch(self):
        self.binary_path.write_bytes(b"changed-binary")
        result = self.run_cli("--check-files")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SHA-256 mismatch", result.stdout)

    def test_not_available_does_not_reference_asset(self):
        self.registry["assets"] = []
        self.registry["mappings"][0] = {
            "mappingId": "map-cannon-level-2",
            "dataId": "1000001",
            "base": "HOME",
            "category": "defense",
            "role": "LEVEL_ARTWORK",
            "level": 2,
            "progressionType": "NORMAL",
            "mappingStatus": "NOT_AVAILABLE",
            "evidence": [{"type": "apk_logic_reference", "reference": "logic/buildings.csv#row=4"}],
        }
        self.write_registry()
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
