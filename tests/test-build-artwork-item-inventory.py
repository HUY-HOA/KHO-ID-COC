import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build-artwork-item-inventory.py"


class BuildArtworkItemInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "data" / "generated" / "26.12.30"
        index_root = self.root / "global-id-index"
        index_root.mkdir(parents=True)
        table_root = self.root / "tables" / "logic"
        table_root.mkdir(parents=True)
        (table_root / "buildings.json").write_text(json.dumps({
            "headers": ["Name", "GlobalID", "TID", "InfoTID", "VillageType"],
            "rows": [
                {"_row_index": 3, "Name": "BB Cannon", "GlobalID": "1000001",
                 "TID": "TID_BB_CANNON", "InfoTID": "TID_BB_CANNON_INFO", "VillageType": "1"},
                {"_row_index": 4, "Name": "", "GlobalID": "", "TID": "", "InfoTID": "", "VillageType": "1"},
                {"_row_index": 5, "Name": "Cannon", "GlobalID": "1000010",
                 "TID": "TID_BUILDING_CANNON", "InfoTID": "TID_BASIC_TURRET_INFO", "VillageType": "0"},
                {"_row_index": 6, "Name": "Unmapped Village Type", "GlobalID": "1000011",
                 "TID": "TID_UNKNOWN", "InfoTID": "TID_UNKNOWN_INFO", "VillageType": "-1"},
            ],
        }), encoding="utf-8")
        (table_root / "village_backgrounds.json").write_text(json.dumps({
            "headers": ["Name", "GlobalID", "HomeType"],
            "rows": [
                {"_row_index": 3, "Name": "HomeDefault", "GlobalID": "2000001", "HomeType": "HOME"},
                {"_row_index": 4, "Name": "BBDefault", "GlobalID": "2000002", "HomeType": "BB"},
            ],
        }), encoding="utf-8")
        deeplink_text = (
            '"Name","ParameterType","ParameterName","Description","Public"\n'
            '"String","String","String","String","boolean"\n'
            '"OpenShop","int","village","Open the shop. village is optional 0==Home, 1==BuilderBase","TRUE"\n'
            '"OpenLayoutEditor","int","village","Open layout editor, optional village parameter 0==Home, 1==BuilderBase","TRUE"\n'
        )
        decoded_root = self.root / "sig-csv-decoded"
        (decoded_root / "csv").mkdir(parents=True)
        (decoded_root / "csv" / "deeplinks.csv").write_text(deeplink_text, encoding="utf-8")
        decoded_sha = hashlib.sha256(deeplink_text.encode("utf-8")).hexdigest()
        (decoded_root / "report.json").write_text(json.dumps({
            "catalog": {"sourceApkSha256": "a" * 64},
            "resources": [{
                "sourceApkPath": "assets/csv/deeplinks.csv",
                "decodedOutputPath": "csv/deeplinks.csv",
                "decodedSha256": decoded_sha,
            }],
        }), encoding="utf-8")
        self.ids = [
            {"global_id": "1000001", "references": [
                {"source_type": "csv", "source_file": "logic/buildings.csv", "table": "logic/buildings",
                 "row_index": 3, "name": "BB Cannon", "text_id": "TID_BB_CANNON"}
            ]},
            {"global_id": "1000010", "references": [
                {"source_type": "csv", "source_file": "logic/buildings.csv", "table": "logic/buildings",
                 "row_index": 5, "name": "Cannon", "text_id": "TID_BUILDING_CANNON"}
            ]},
            {"global_id": "1000011", "references": [
                {"source_type": "csv", "source_file": "logic/buildings.csv", "table": "logic/buildings",
                 "row_index": 6, "name": "Unmapped Village Type", "text_id": "TID_UNKNOWN"}
            ]},
            {"global_id": "1000002", "references": [
                {"source_type": "scindex", "source_file": "logic/effects_logic.scindex",
                 "table": "logic/effects_logic", "row_index": 7, "name": "SomeEffect"}
            ]},
            {"global_id": "2000001", "references": [
                {"source_type": "csv", "source_file": "logic/village_backgrounds.csv",
                 "table": "logic/village_backgrounds", "row_index": 3, "name": "HomeDefault"}
            ]},
            {"global_id": "2000002", "references": [
                {"source_type": "csv", "source_file": "logic/village_backgrounds.csv",
                 "table": "logic/village_backgrounds", "row_index": 4, "name": "BBDefault"}
            ]},
        ]
        (index_root / "part-0001.json").write_text(json.dumps({
            "first_id_index": 0, "id_count": len(self.ids), "ids": self.ids,
        }), encoding="utf-8")
        manifest = {
            "game_version": "26.12.30",
            "unique_global_id_count": len(self.ids),
            "chunks": [{"path": "global-id-index/part-0001.json", "id_count": len(self.ids)}],
        }
        (index_root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        apk_assets = self.root / "apk-assets"
        apk_assets.mkdir()
        (apk_assets / "manifest.json").write_text(json.dumps({
            "game_version": "26.12.30",
            "apk_build_version": "26.12.29",
            "source": {
                "apk_name": "verified-source.apk",
                "apk_sha256": "a" * 64,
                "apk_size_bytes": 123456,
                "version_name": "26.12.29",
            },
        }), encoding="utf-8")
        latest = {
            "active_catalog": {
                "game_data_version": "OLD",
                "source_apk_build_version": "OLD",
                "source_apk_sha256": "c" * 64,
                "source_apk_name": "stale.apk",
                "source_apk_bytes": 1,
            }
        }
        (self.root.parent.parent / "latest.json").write_text(
            json.dumps(latest), encoding="utf-8"
        )

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--version-root", str(self.root), *args],
            check=False, capture_output=True, text=True,
        )

    def test_only_exact_csv_logic_rows_are_included(self):
        result = self.run_cli("--summary-only")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        counts = report["counts"]
        self.assertEqual(counts["globalIdIndexIds"], 6)
        self.assertEqual(counts["directCsvLogicGlobalIdReferences"], 5)
        self.assertEqual(counts["scindexGlobalIdReferencesExcluded"], 1)
        self.assertEqual(counts["uniqueDirectCsvLogicGlobalIds"], 5)
        self.assertEqual(counts["itemsWithUnknownBase"], 1)
        self.assertEqual(counts["itemsWithKnownBaseFromExactVillageTypeEnum"], 2)
        self.assertEqual(counts["itemsWithKnownBaseFromExactSourceEvidence"], 4)

    def test_numeric_village_type_uses_two_apk_deeplink_enum_references(self):
        output = self.root / "candidates.json"
        result = self.run_cli("--output", str(output))
        self.assertEqual(result.returncode, 0, result.stderr)
        inventory = json.loads(output.read_text(encoding="utf-8"))
        by_id = {item["dataId"]: item for item in inventory["items"]}
        self.assertEqual(by_id["1000001"]["base"], "BUILDER")
        self.assertEqual(by_id["1000010"]["base"], "HOME")
        self.assertEqual(by_id["1000011"]["base"], "UNKNOWN")
        self.assertEqual(by_id["2000001"]["base"], "HOME")
        self.assertEqual(by_id["2000002"]["base"], "BUILDER")
        evidence = by_id["1000001"]["sourceReferences"][0]["baseEvidence"][0]
        self.assertEqual(evidence["evidenceType"], "apk_deeplink_numeric_village_selector")
        self.assertEqual(evidence["interpretedBase"], "BUILDER")
        self.assertEqual(
            {item["action"] for item in evidence["enumSourceActions"]},
            {"OpenShop", "OpenLayoutEditor"},
        )
        self.assertEqual(by_id["1000001"]["sourceReferences"][0]["sourceRowIndex"], 3)

    def test_numeric_village_type_stays_unknown_without_enum_evidence(self):
        (self.root / "sig-csv-decoded" / "csv" / "deeplinks.csv").unlink()
        (self.root / "sig-csv-decoded" / "report.json").unlink()
        output = self.root / "candidates-no-enum.json"
        result = self.run_cli("--output", str(output))
        self.assertEqual(result.returncode, 0, result.stderr)
        inventory = json.loads(output.read_text(encoding="utf-8"))
        by_id = {item["dataId"]: item for item in inventory["items"]}
        self.assertEqual(by_id["1000001"]["base"], "UNKNOWN")
        self.assertEqual(by_id["1000010"]["base"], "UNKNOWN")
        self.assertEqual(by_id["1000011"]["base"], "UNKNOWN")

    def test_fails_if_deeplink_enum_decoded_hash_does_not_match_report(self):
        path = self.root / "sig-csv-decoded" / "csv" / "deeplinks.csv"
        path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        result = self.run_cli("--summary-only")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SHA-256 differs", result.stderr)

    def test_catalog_apk_provenance_is_read_from_staged_versioned_manifest_not_latest_pointer(self):
        result = self.run_cli("--output", str(self.root / "candidates.json"))
        self.assertEqual(result.returncode, 0, result.stderr)
        inventory = json.loads((self.root / "candidates.json").read_text(encoding="utf-8"))
        self.assertEqual(inventory["catalog"]["sourceApkBuildVersion"], "26.12.29")
        self.assertEqual(inventory["catalog"]["sourceApkSha256"], "a" * 64)
        self.assertEqual(inventory["catalog"]["sourceApkName"], "clash-of-clans-26.12.29.apk")
        self.assertEqual(inventory["catalog"]["sourceApkBytes"], 123456)

    def test_fails_if_index_source_row_global_id_does_not_match(self):
        path = self.root / "tables" / "logic" / "buildings.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["rows"][0]["GlobalID"] = "9999999"
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = self.run_cli("--summary-only")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("source row GlobalID mismatch", result.stderr)

    def test_fails_if_index_source_row_name_does_not_match(self):
        path = self.root / "tables" / "logic" / "buildings.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["rows"][0]["Name"] = "Different name"
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = self.run_cli("--summary-only")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("source row Name mismatch", result.stderr)


if __name__ == "__main__":
    unittest.main()
