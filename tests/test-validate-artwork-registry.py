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
        self.candidate_path = self.root / "artwork-registry" / "item-inventory.candidates.json"
        self.candidate_path.write_text(json.dumps({"schemaVersion": 1, "items": []}), encoding="utf-8")
        self.binary_path = self.root / "artwork" / "cannon-level-1.png"
        self.binary_path.parent.mkdir(parents=True)
        self.binary = b"test-png-binary"
        self.binary_path.write_bytes(self.binary)
        source_table_path = self.root / "tables" / "logic" / "buildings.json"
        source_table_path.parent.mkdir(parents=True)
        source_table_path.write_text(json.dumps({
            "headers": ["Name", "GlobalID", "TID", "InfoTID", "Base"],
            "rows": [{
                "_row_index": 3,
                "Name": "Cannon",
                "GlobalID": "1000001",
                "TID": "TID_BUILDING_CANNON",
                "InfoTID": "TID_BUILDING_CANNON_INFO",
                "Base": "HOME",
            }],
        }), encoding="utf-8")
        self.registry = {
            "schemaVersion": 1,
            "sourceInventory": {
                "path": "artwork-registry/item-inventory.candidates.json",
                "sha256": hashlib.sha256(self.candidate_path.read_bytes()).hexdigest(),
            },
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
                "sourceNames": ["Cannon"],
                "sourceTables": ["logic/buildings"],
                "tids": ["TID_BUILDING_CANNON"],
                "infoTids": ["TID_BUILDING_CANNON_INFO"],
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
                    "infoTid": "TID_BUILDING_CANNON_INFO",
                    "identityStatus": "direct_source_global_id",
                    "baseEvidence": [{"field": "Base", "sourceValue": "HOME"}],
                }],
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

    def test_rejects_candidate_inventory_hash_mismatch(self):
        self.candidate_path.write_text(json.dumps({"schemaVersion": 1, "items": ["changed"]}), encoding="utf-8")
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("candidate inventory hash mismatch", result.stdout)

    def test_rejects_inherited_global_id_source_row(self):
        self.registry["items"][0]["sourceReferences"][0]["identityStatus"] = "continuation_row_candidate"
        self.write_registry()
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("inherited/candidate rows are not direct item identities", result.stdout)

    def test_rejects_source_row_mismatch(self):
        self.registry["items"][0]["sourceReferences"][0]["sourceRowIndex"] = 999
        self.write_registry()
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("exact raw source row not found", result.stdout)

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

    def test_accepts_village_type_only_when_exact_apk_deeplink_evidence_matches(self):
        deeplink_text = (
            '"Name","ParameterType","ParameterName","Description","Public"\n'
            '"String","String","String","String","boolean"\n'
            '"OpenShop","int","village","Open the shop. village is optional 0==Home, 1==BuilderBase","TRUE"\n'
            '"OpenLayoutEditor","int","village","Open layout editor, optional village parameter 0==Home, 1==BuilderBase","TRUE"\n'
        )
        decoded_root = self.root / "sig-csv-decoded"
        (decoded_root / "csv").mkdir(parents=True)
        decoded_path = decoded_root / "csv" / "deeplinks.csv"
        decoded_path.write_text(deeplink_text, encoding="utf-8")
        decoded_sha = hashlib.sha256(decoded_path.read_bytes()).hexdigest()
        (decoded_root / "report.json").write_text(json.dumps({
            "catalog": {"sourceApkSha256": "a" * 64},
            "resources": [{
                "sourceApkPath": "assets/csv/deeplinks.csv",
                "decodedOutputPath": "csv/deeplinks.csv",
                "decodedSha256": decoded_sha,
            }],
        }), encoding="utf-8")

        table_path = self.root / "tables" / "logic" / "buildings.json"
        table = json.loads(table_path.read_text(encoding="utf-8"))
        table["rows"][0].pop("Base", None)
        table["rows"][0]["VillageType"] = "1"
        table_path.write_text(json.dumps(table), encoding="utf-8")

        evidence = {
            "field": "VillageType",
            "sourceValue": "1",
            "evidenceType": "apk_deeplink_numeric_village_selector",
            "interpretedBase": "BUILDER",
            "enumSourceFile": "sig-csv-decoded/csv/deeplinks.csv",
            "enumSourceApkPath": "assets/csv/deeplinks.csv",
            "enumSourceApkSha256": "a" * 64,
            "enumSourceDecodedSha256": decoded_sha,
            "enumSourceActions": [
                {
                    "action": "OpenShop",
                    "parameterType": "int",
                    "parameterName": "village",
                    "description": "Open the shop. village is optional 0==Home, 1==BuilderBase",
                    "sourceLine": 3,
                },
                {
                    "action": "OpenLayoutEditor",
                    "parameterType": "int",
                    "parameterName": "village",
                    "description": "Open layout editor, optional village parameter 0==Home, 1==BuilderBase",
                    "sourceLine": 4,
                },
            ],
        }
        self.registry["items"][0]["base"] = "BUILDER"
        self.registry["items"][0]["sourceReferences"][0]["baseEvidence"] = [evidence]
        self.registry["assets"][0]["declaredBase"] = "BUILDER"
        self.registry["assets"][0]["verifiedBase"] = "BUILDER"
        self.registry["mappings"][0]["base"] = "BUILDER"
        self.write_registry()

        result = self.run_cli("--check-files")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertTrue(report["valid"], report["errors"])

    def test_rejects_village_type_evidence_from_different_deeplink_hash(self):
        deeplink_text = (
            '"Name","ParameterType","ParameterName","Description","Public"\n'
            '"String","String","String","String","boolean"\n'
            '"OpenShop","int","village","Open the shop. village is optional 0==Home, 1==BuilderBase","TRUE"\n'
            '"OpenLayoutEditor","int","village","Open layout editor, optional village parameter 0==Home, 1==BuilderBase","TRUE"\n'
        )
        decoded_root = self.root / "sig-csv-decoded"
        (decoded_root / "csv").mkdir(parents=True)
        decoded_path = decoded_root / "csv" / "deeplinks.csv"
        decoded_path.write_text(deeplink_text, encoding="utf-8")
        decoded_sha = hashlib.sha256(decoded_path.read_bytes()).hexdigest()
        (decoded_root / "report.json").write_text(json.dumps({
            "catalog": {"sourceApkSha256": "a" * 64},
            "resources": [{
                "sourceApkPath": "assets/csv/deeplinks.csv",
                "decodedOutputPath": "csv/deeplinks.csv",
                "decodedSha256": decoded_sha,
            }],
        }), encoding="utf-8")

        table_path = self.root / "tables" / "logic" / "buildings.json"
        table = json.loads(table_path.read_text(encoding="utf-8"))
        table["rows"][0].pop("Base", None)
        table["rows"][0]["VillageType"] = "1"
        table_path.write_text(json.dumps(table), encoding="utf-8")

        evidence = {
            "field": "VillageType",
            "sourceValue": "1",
            "evidenceType": "apk_deeplink_numeric_village_selector",
            "interpretedBase": "BUILDER",
            "enumSourceFile": "sig-csv-decoded/csv/deeplinks.csv",
            "enumSourceApkPath": "assets/csv/deeplinks.csv",
            "enumSourceApkSha256": "b" * 64,
            "enumSourceDecodedSha256": decoded_sha,
            "enumSourceActions": [
                {
                    "action": "OpenShop",
                    "parameterType": "int",
                    "parameterName": "village",
                    "description": "Open the shop. village is optional 0==Home, 1==BuilderBase",
                    "sourceLine": 3,
                },
                {
                    "action": "OpenLayoutEditor",
                    "parameterType": "int",
                    "parameterName": "village",
                    "description": "Open layout editor, optional village parameter 0==Home, 1==BuilderBase",
                    "sourceLine": 4,
                },
            ],
        }
        self.registry["items"][0]["base"] = "BUILDER"
        self.registry["items"][0]["sourceReferences"][0]["baseEvidence"] = [evidence]
        self.registry["assets"][0]["declaredBase"] = "BUILDER"
        self.registry["assets"][0]["verifiedBase"] = "BUILDER"
        self.registry["mappings"][0]["base"] = "BUILDER"
        self.write_registry()

        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("numeric VillageType evidence is not backed", result.stdout)

    def test_rejects_unknown_fields(self):
        self.registry["items"][0]["legacyImage"] = "wrong.png"
        self.write_registry()
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unsupported field 'legacyImage'", result.stdout)

    def test_shared_asset_across_levels_requires_alias_group(self):
        second = dict(self.registry["mappings"][0])
        second.update({
            "mappingId": "map-cannon-level-2",
            "level": 2,
            "evidence": [{"type": "apk_container_export", "reference": "fixture;level=2"}],
        })
        self.registry["mappings"].append(second)
        self.write_registry()
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires one shared aliasGroup", result.stdout)

    def test_global_asset_for_home_requires_explicit_shared_exception(self):
        self.registry["assets"][0]["declaredBase"] = "GLOBAL"
        self.registry["assets"][0]["verifiedBase"] = "GLOBAL"
        self.write_registry()
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires an approved sharedAssetException", result.stdout)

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
