from __future__ import annotations

import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build-logic-3d-asset-links.py"
SPEC = importlib.util.spec_from_file_location("build_logic_3d_asset_links", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class BuildLogic3DAssetLinksTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.game_version = self.root.name
        self.apk_build = "26.12.29"
        self.apk_sha = "b" * 64
        apk_assets = self.root / "apk-assets"
        apk_assets.mkdir()
        (apk_assets / "manifest.json").write_text(json.dumps({
            "game_version": self.game_version,
            "apk_build_version": self.apk_build,
            "source": {"apk_sha256": self.apk_sha, "version_name": self.apk_build},
        }), encoding="utf-8")
        self.logic_root = self.root / "logic-asset-links"
        self.chunk_root = self.logic_root / "tables"
        self.chunk_root.mkdir(parents=True)
        self.three_d_root = self.root / "3d-assets" / "sc3d"
        self.three_d_root.mkdir(parents=True)

        self.model = b"test GLB binary"
        (self.three_d_root / "skin_geo.glb").write_bytes(self.model)
        self.model_sha = hashlib.sha256(self.model).hexdigest()
        (self.root / "3d-assets" / "manifest.json").write_text(
            json.dumps({
                "game_data_version": self.game_version,
                "source_apk_build_version": self.apk_build,
                "source_apk_sha256": self.apk_sha,
                "assets": [{
                    "stored_path": "sc3d/skin_geo.glb",
                    "asset_path": "sc3d/skin_geo.glb",
                    "archive_path": "assets/sc3d/skin_geo.glb",
                    "extension": ".glb",
                    "size_bytes": len(self.model),
                    "sha256": self.model_sha,
                }],
            }),
            encoding="utf-8",
        )

        direct = {
            "source_table": "logic/skins",
            "source_file": "logic/skins.csv",
            "source_row_index": 3,
            "identity_context": {
                "status": "direct_global_id",
                "anchor": {"global_id": "52000000", "name": "BarbarianKingDefault", "tid": "TID_BARBARIAN_KING"},
            },
            "raw_entity_fields": {"GlobalID": "52000000", "Name": "BarbarianKingDefault", "TID": "TID_BARBARIAN_KING"},
            "asset_references": [
                {
                    "source_field": "Geometry",
                    "source_value": "sc3d/skin_geo.glb",
                    "reference_origin": "direct_source_field",
                    "asset_path_resolution": {
                        "mapping_status": "matched_exact",
                        "assets_scdb": {"uuid": "uuid-1", "asset_filename": "sc3d/skin_geo.glb", "asset_type": "SCW"},
                        "asset_map": {
                            "uuid": "uuid-1",
                            "asset_filename": "sc3d/skin_geo.glb",
                            "asset_type": "SCW",
                            "stored_in_repository": True,
                            "storage_path": "3d-assets/sc3d/skin_geo.glb",
                        },
                    },
                },
                {
                    "source_field": "Texture",
                    "source_value": "sc3d/skin_missing.sctx",
                    "reference_origin": "direct_source_field",
                    "asset_path_resolution": {
                        "mapping_status": "matched_exact",
                        "assets_scdb": {"uuid": "uuid-2", "asset_filename": "sc3d/skin_missing.sctx"},
                        "asset_map": {
                            "uuid": "uuid-2",
                            "asset_filename": "sc3d/skin_missing.sctx",
                            "stored_in_repository": False,
                            "storage_path": None,
                        },
                    },
                },
                {
                    "source_field": "NormalMap",
                    "source_value": "sc3d/not-indexed.sctx",
                    "reference_origin": "direct_source_field",
                    "asset_path_resolution": {
                        "mapping_status": "not_found_exact",
                        "assets_scdb": None,
                        "asset_map": None,
                    },
                },
                {
                    "source_field": "Icon",
                    "source_value": "image/icon.sctx",
                    "reference_origin": "direct_source_field",
                    "asset_path_resolution": {"mapping_status": "matched_exact"},
                },
            ],
        }
        continuation = {
            "source_table": "logic/skins",
            "source_file": "logic/skins.csv",
            "source_row_index": 4,
            "identity_context": {"status": "continuation_row", "anchor": {"global_id": "52000000", "name": "BarbarianKingDefault"}},
            "raw_entity_fields": {"GlobalID": "", "Name": ""},
            "asset_references": [{
                "source_field": "Geometry",
                "source_value": "sc3d/skin_geo.glb",
                "reference_origin": "continuation_row_path_candidate",
                "asset_path_resolution": {
                    "mapping_status": "matched_exact",
                    "asset_map": {
                        "uuid": "uuid-1",
                        "asset_filename": "sc3d/skin_geo.glb",
                        "stored_in_repository": True,
                        "storage_path": "3d-assets/sc3d/skin_geo.glb",
                    },
                },
            }],
        }
        self.chunk_path = self.logic_root / "tables" / "logic_skins" / "part-0001.json"
        self.chunk_path.parent.mkdir(parents=True)
        self.chunk_path.write_text(
            json.dumps({"records": [direct, continuation]}),
            encoding="utf-8",
        )
        (self.logic_root / "manifest.json").write_text(
            json.dumps({
                "game_data_version": MODULE.GAME_DATA_VERSION,
                "source": {"source_apk_sha256": MODULE.SOURCE_APK_SHA256},
                "tables": [{
                    "table": "logic/skins",
                    "chunks": [{
                        "path": "tables/logic_skins/part-0001.json",
                        "record_count": 2,
                    }],
                }],
            }),
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_uses_dynamic_fingerprint_and_source_provenance(self):
        report = MODULE.build_report(self.root, self.logic_root)
        self.assertEqual(report["catalog"]["gameDataVersion"], self.game_version)
        self.assertEqual(report["catalog"]["sourceApkBuildVersion"], self.apk_build)
        self.assertEqual(report["catalog"]["sourceApkSha256"], self.apk_sha)

    def test_links_exact_geometry_and_texture_references_to_binary_inventory(self):
        report = MODULE.build_report(self.root, self.logic_root)
        summary = report["summary"]
        self.assertEqual(summary["sourceRowsScanned"], 2)
        self.assertEqual(summary["sc3dReferenceCount"], 4)
        self.assertEqual(summary["uniqueDirectGlobalIds"], 1)
        self.assertEqual(summary["rowsWithSc3dReferences"], 2)
        self.assertEqual(summary["uniqueStoredBinaryPaths"], 1)
        geometry = next(
            item for item in report["references"]
            if item["sourceField"] == "Geometry" and item["identityStatus"] == "DIRECT_GLOBAL_ID"
        )
        self.assertEqual(geometry["globalId"], "52000000")
        self.assertEqual(geometry["linkStatus"], "EXACT_APK_LINK_AND_BINARY_VERIFIED")
        self.assertEqual(geometry["manifestSha256"], self.model_sha)

    def test_does_not_inherit_global_id_for_continuation_row(self):
        report = MODULE.build_report(self.root, self.logic_root)
        candidate = next(
            item for item in report["references"]
            if item["identityStatus"] == "NO_DIRECT_GLOBAL_ID"
        )
        self.assertIsNone(candidate["globalId"])
        self.assertEqual(candidate["linkStatus"], "EXACT_APK_LINK_AND_BINARY_VERIFIED")

    def test_exact_metadata_link_without_file_is_not_claimed_stored(self):
        report = MODULE.build_report(self.root, self.logic_root)
        missing = next(
            item for item in report["references"]
            if item["sourceField"] == "Texture"
        )
        self.assertEqual(missing["linkStatus"], "EXACT_APK_METADATA_LINK")
        self.assertEqual(missing["binaryStatus"], "EXACT_METADATA_ONLY")
        self.assertIsNone(missing["storagePath"])

    def test_unresolved_path_is_preserved_as_unresolved(self):
        report = MODULE.build_report(self.root, self.logic_root)
        unresolved = next(
            item for item in report["references"]
            if item["sourceField"] == "NormalMap"
        )
        self.assertEqual(unresolved["linkStatus"], "UNRESOLVED")
        self.assertIsNone(unresolved["assetUuid"])

    def test_rejects_asset_filename_mismatch_in_exact_join(self):
        chunk = json.loads(self.chunk_path.read_text(encoding="utf-8"))
        chunk["records"][0]["asset_references"][0]["asset_path_resolution"]["asset_map"]["asset_filename"] = "sc3d/other.glb"
        self.chunk_path.write_text(json.dumps(chunk), encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, "does not equal raw source value"):
            MODULE.build_report(self.root, self.logic_root)

    def test_rejects_stored_binary_hash_mismatch(self):
        (self.three_d_root / "skin_geo.glb").write_bytes(b"wrong")
        with self.assertRaisesRegex(SystemExit, "integrity mismatch"):
            MODULE.build_report(self.root, self.logic_root)


if __name__ == "__main__":
    unittest.main()
