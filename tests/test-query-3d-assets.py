import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "query-3d-assets.py"


class Query3DAssetsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        report_root = self.root / "3d-assets"
        report_root.mkdir(parents=True)
        self.records = [
            {
                "sourceTable": "logic/skins",
                "sourceFile": "logic/skins.csv",
                "sourceRowIndex": 3,
                "identityStatus": "DIRECT_GLOBAL_ID",
                "globalId": "52000000",
                "entityName": "BarbarianKingDefault",
                "tid": "TID_BARBARIAN_KING",
                "sourceField": "Geometry",
                "sourceValue": "sc3d/barbking_default_geo.glb",
                "assetUuid": "uuid-model",
                "assetFilename": "sc3d/barbking_default_geo.glb",
                "storagePath": "3d-assets/sc3d/barbking_default_geo.glb",
                "manifestSha256": "a" * 64,
                "manifestSizeBytes": 1234,
                "binaryStatus": "STORED_SIZE_SHA256_VERIFIED",
                "linkStatus": "EXACT_APK_LINK_AND_BINARY_VERIFIED",
            },
            {
                "sourceTable": "logic/skins",
                "sourceFile": "logic/skins.csv",
                "sourceRowIndex": 3,
                "identityStatus": "DIRECT_GLOBAL_ID",
                "globalId": "52000000",
                "entityName": "BarbarianKingDefault",
                "tid": "TID_BARBARIAN_KING",
                "sourceField": "Texture",
                "sourceValue": "sc3d/barbking_default2_01.sctx",
                "assetUuid": "uuid-texture",
                "assetFilename": "sc3d/barbking_default2_01.sctx",
                "storagePath": "3d-assets/sc3d/barbking_default2_01.sctx",
                "manifestSha256": "b" * 64,
                "manifestSizeBytes": 2345,
                "binaryStatus": "STORED_SIZE_SHA256_VERIFIED",
                "linkStatus": "EXACT_APK_LINK_AND_BINARY_VERIFIED",
            },
            {
                "sourceTable": "logic/skins",
                "sourceFile": "logic/skins.csv",
                "sourceRowIndex": 4,
                "identityStatus": "DIRECT_GLOBAL_ID",
                "globalId": "52000001",
                "entityName": "BarbarianKingGladiator",
                "tid": "TID_BARBARIAN_KING_GLADIATOR",
                "sourceField": "Geometry",
                "sourceValue": "sc3d/barbking_gladiator_geo_dl_opt.glb",
                "assetUuid": "uuid-metadata",
                "assetFilename": "sc3d/barbking_gladiator_geo_dl_opt.glb",
                "storagePath": None,
                "manifestSha256": None,
                "manifestSizeBytes": None,
                "binaryStatus": "EXACT_METADATA_ONLY",
                "linkStatus": "EXACT_APK_METADATA_LINK",
            },
        ]
        (report_root / "logic-3d-asset-links.json").write_text(
            json.dumps({
                "schemaVersion": 1,
                "catalog": {
                    "gameDataVersion": "19.32.2",
                    "sourceApkBuildVersion": "19.32.4",
                },
                "scope": "Exact direct APK source paths only.",
                "summary": {"sc3dReferenceCount": len(self.records)},
                "references": self.records,
            }),
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def query(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--version-root", str(self.root), *args],
            check=False,
            capture_output=True,
            text=True,
        )

    def test_exact_global_id_returns_model_and_texture_references(self):
        result = self.query("--global-id", "52000000")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["matched_references"], 2)
        self.assertEqual(
            {row["sourceField"] for row in payload["references"]},
            {"Geometry", "Texture"},
        )
        self.assertEqual(payload["catalog"]["gameDataVersion"], "19.32.2")

    def test_metadata_only_is_visible_by_default_but_not_stored_only(self):
        result = self.query("--global-id", "52000001")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(result.stdout)["references"][0]["binaryStatus"],
            "EXACT_METADATA_ONLY",
        )

        stored = self.query("--global-id", "52000001", "--stored-only")
        self.assertEqual(stored.returncode, 1)
        self.assertEqual(json.loads(stored.stdout)["matched_references"], 0)

    def test_combined_exact_path_and_field_filters(self):
        result = self.query(
            "--global-id", "52000000",
            "--field", "Geometry",
            "--path", "sc3d/barbking_default_geo.glb",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["matched_references"], 1)
        self.assertEqual(payload["references"][0]["assetUuid"], "uuid-model")

    def test_stored_only_counts_only_hash_verified_files(self):
        result = self.query("--stored-only", "--search", "barbarianking")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["matched_references"], 2)
        self.assertEqual(payload["summary"]["stored_size_sha256_verified"], 2)

    def test_summary_reports_status_and_field_coverage(self):
        result = self.query("--summary")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["summary"]["reference_count"], 3)
        self.assertEqual(payload["summary"]["stored_size_sha256_verified"], 2)
        self.assertEqual(payload["summary"]["exact_metadata_only"], 1)
        self.assertEqual(payload["summary"]["source_field_counts"]["Geometry"], 2)

    def test_no_match_returns_nonzero_with_machine_readable_result(self):
        result = self.query("--global-id", "99999999")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["matched_references"], 0)

    def test_limit_is_bounded(self):
        result = self.query("--global-id", "52000000", "--limit", "501")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--limit must be between 1 and 500", result.stderr)


if __name__ == "__main__":
    unittest.main()
