#!/usr/bin/env python3
"""Regression tests for exact APK Odin geometry preview candidate selection."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "render-odin-model-previews.py"
SPEC = importlib.util.spec_from_file_location("render_odin_model_previews", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class OdinPreviewCandidateTests(unittest.TestCase):
    def fixture(self):
        workspace = Path(tempfile.mkdtemp())
        root = workspace / "data/generated/19.32.2"
        (workspace / "data").mkdir(parents=True, exist_ok=True)
        model = root / "3d-assets/sc3d/test_model.glb"
        texture = root / "3d-assets/sc3d/test_texture.sctx"
        material = root / "3d-assets/sc3d/test_material.sctx"
        model.parent.mkdir(parents=True)
        model_bytes = b"verified-odin-glb-fixture"
        texture_bytes = b"verified-texture-fixture"
        material_bytes = b"verified-material-fixture"
        model.write_bytes(model_bytes)
        texture.write_bytes(texture_bytes)
        material.write_bytes(material_bytes)
        (workspace / "data/latest.json").write_text(json.dumps({
            "active_catalog": {
                "game_data_version": "19.32.2",
                "source_apk_build_version": "19.32.4",
                "source_apk_sha256": "a" * 64,
            }
        }), encoding="utf-8")
        (root / "3d-assets/manifest.json").write_text(json.dumps({
            "assets": [{
                "stored_path": "sc3d/test_model.glb",
                "size_bytes": len(model_bytes),
                "sha256": digest(model_bytes),
                "extension": ".glb",
            }]
        }), encoding="utf-8")

        def ref(field, value, path, data, global_id="52000000", row=3):
            return {
                "identityStatus": "DIRECT_GLOBAL_ID",
                "globalId": global_id,
                "entityName": "TestHero",
                "tid": "TID_TEST_HERO",
                "sourceTable": "logic/skins",
                "sourceFile": "logic/skins.csv",
                "sourceRowIndex": row,
                "sourceField": field,
                "sourceValue": value,
                "storagePath": path,
                "assetUuid": "uuid-" + field.lower(),
                "binaryStatus": "STORED_SIZE_SHA256_VERIFIED",
                "manifestSizeBytes": len(data),
                "manifestSha256": digest(data),
            }

        links = {
            "catalog": {
                "gameDataVersion": "19.32.2",
                "sourceApkBuildVersion": "19.32.4",
                "sourceApkSha256": "a" * 64,
            },
            "references": [
                ref("Geometry", "sc3d/test_model.glb", "3d-assets/sc3d/test_model.glb", model_bytes),
                ref("Texture", "sc3d/test_texture.sctx", "3d-assets/sc3d/test_texture.sctx", texture_bytes),
                ref("MaterialMap", "sc3d/test_material.sctx", "3d-assets/sc3d/test_material.sctx", material_bytes),
                ref("NormalMap", "sc3d/missing_normal.sctx", "3d-assets/sc3d/missing_normal.sctx", b"not stored"),
                {
                    "identityStatus": "DIRECT_GLOBAL_ID",
                    "globalId": "52000001",
                    "entityName": "AnotherHero",
                    "sourceRowIndex": 4,
                    "sourceField": "Geometry",
                    "storagePath": "3d-assets/sc3d/metadata_only.glb",
                    "binaryStatus": "EXACT_METADATA_ONLY",
                },
            ],
        }
        odin = {
            "catalog": {"gameDataVersion": None},
            "models": [{
                "storedPath": "sc3d/test_model.glb",
                "archivePath": "assets/sc3d/test_model.glb",
                "manifestSizeBytes": len(model_bytes),
                "manifestSha256": digest(model_bytes),
                "metadata": {
                    "counts": {"primitives": 2},
                    "odin": {"meshDataInfoCount": 1, "materialCount": 1},
                },
            }],
        }
        return root, odin, links

    def test_selects_only_exact_stored_geometry_and_keeps_dependencies(self):
        root, odin, links = self.fixture()
        candidates, summary = MODULE.build_candidates(root, odin, links)

        self.assertEqual(len(candidates), 1)
        candidate = candidates[0]
        self.assertEqual(candidate["storagePath"], "3d-assets/sc3d/test_model.glb")
        self.assertEqual(candidate["globalIds"], ["52000000"])
        self.assertEqual(candidate["odinMeshDataInfoCount"], 1)
        self.assertEqual(candidate["dependencyCounts"]["STORED_SIZE_SHA256_VERIFIED"], 2)
        self.assertEqual(candidate["dependencyCounts"]["MISSING_FILE"], 1)
        self.assertEqual(summary["uniqueStoredGeometryModels"], 1)
        self.assertEqual(summary["geometryMetadataOnly"], 1)

    def test_skips_geometry_without_decoded_mesh_data(self):
        root, odin, links = self.fixture()
        odin["models"][0]["metadata"]["odin"]["meshDataInfoCount"] = 0
        candidates, summary = MODULE.build_candidates(root, odin, links)
        self.assertEqual(candidates, [])
        self.assertEqual(summary["geometryWithoutMeshDataInfo"], 1)

    def test_rejects_fingerprint_mismatch(self):
        root, odin, links = self.fixture()
        links["catalog"]["gameDataVersion"] = "19.31.0"
        with self.assertRaisesRegex(MODULE.PreviewError, "Fingerprint mismatch"):
            MODULE.build_candidates(root, odin, links)


    def test_rejects_active_fingerprint_mismatch(self):
        root, odin, links = self.fixture()
        latest_path = root.parents[2] / "data/latest.json"
        latest = json.loads(latest_path.read_text(encoding="utf-8"))
        latest["active_catalog"]["game_data_version"] = "19.31.0"
        latest_path.write_text(json.dumps(latest), encoding="utf-8")
        with self.assertRaisesRegex(MODULE.PreviewError, "differs from active fingerprint"):
            MODULE.build_candidates(root, odin, links)

    def test_rejects_odin_report_that_does_not_match_3d_manifest(self):
        root, odin, links = self.fixture()
        odin["models"][0]["manifestSha256"] = "0" * 64
        with self.assertRaisesRegex(MODULE.PreviewError, "differs from active 3D manifest"):
            MODULE.build_candidates(root, odin, links)

    def test_rejects_path_traversal(self):
        root, _odin, _links = self.fixture()
        with self.assertRaisesRegex(MODULE.PreviewError, "Unsafe catalog storage path"):
            MODULE.safe_catalog_path(root, "../outside.glb")

    def test_rejects_geometry_hash_mismatch(self):
        root, odin, links = self.fixture()
        links["references"][0]["manifestSha256"] = "0" * 64
        with self.assertRaisesRegex(MODULE.PreviewError, "SHA-256 mismatch"):
            MODULE.build_candidates(root, odin, links)

    def test_builds_app_ready_index_without_approving_mappings(self):
        report = {
            "catalogFingerprint": "19.32.2",
            "sourceApkBuildVersion": "19.32.4",
            "sourceApkSha256": "a" * 64,
            "previewOnly": True,
            "sourceModified": False,
            "artworkMappingsCreated": 0,
            "models": [{
                "storagePath": "3d-assets/sc3d/test_model.glb",
                "renderStatus": "RENDERED",
                "previewRelativePath": "models/0001-test_model.png",
                "previewSha256": "b" * 64,
                "globalIds": ["52000000", "52000001"],
                "textureStatus": "LOCAL_SCTX_TEXTURES_DECODED",
                "meshCount": 2,
                "vertexCount": 120,
                "polygonCount": 64,
                "sourceRows": [
                    {
                        "globalId": "52000000",
                        "entityName": "TestHero",
                        "tid": "TID_TEST_HERO",
                        "sourceTable": "logic/skins",
                        "sourceFile": "logic/skins.csv",
                        "sourceRowIndex": 3,
                    },
                    {
                        "globalId": "52000001",
                        "entityName": "AnotherHero",
                        "tid": "TID_ANOTHER_HERO",
                        "sourceTable": "logic/skins",
                        "sourceFile": "logic/skins.csv",
                        "sourceRowIndex": 4,
                    },
                ],
                "linkedDependencies": [{
                    "sourceField": "Texture",
                    "storagePath": "3d-assets/sc3d/test_texture.sctx",
                    "assetUuid": "uuid-texture",
                    "verificationStatus": "STORED_SIZE_SHA256_VERIFIED",
                    "actualSha256": "c" * 64,
                }],
            }, {
                "storagePath": "3d-assets/sc3d/failed_model.glb",
                "renderStatus": "FAILED",
                "globalIds": ["52000002"],
            }],
        }

        index = MODULE.build_preview_index(report)
        self.assertEqual(index["indexType"], "APK_ODIN_3D_PREVIEW_INDEX")
        self.assertTrue(index["previewOnly"])
        self.assertEqual(index["artworkMappingsCreated"], 0)
        self.assertEqual(index["approvalStatus"], "UNREVIEWED_PREVIEW_CANDIDATES")
        self.assertEqual(index["summary"]["renderedModelCount"], 1)
        self.assertEqual(index["summary"]["globalIdCount"], 2)
        self.assertEqual(
            index["lookupByGlobalId"]["52000000"][0]["previewImage"],
            "models/0001-test_model.png",
        )
        self.assertEqual(
            index["lookupByGlobalId"]["52000001"][0]["approvalStatus"],
            "UNREVIEWED_PREVIEW_CANDIDATE",
        )
        self.assertNotIn("52000002", index["lookupByGlobalId"])

    def test_preview_index_rejects_unsafe_path_or_unapproved_source_report(self):
        report = {
            "catalogFingerprint": "19.32.2",
            "previewOnly": True,
            "sourceModified": False,
            "artworkMappingsCreated": 0,
            "models": [{
                "storagePath": "3d-assets/sc3d/test_model.glb",
                "renderStatus": "RENDERED",
                "previewRelativePath": "../outside.png",
                "previewSha256": "b" * 64,
                "globalIds": ["52000000"],
            }],
        }
        with self.assertRaisesRegex(MODULE.PreviewError, "Unsafe relative preview path"):
            MODULE.build_preview_index(report)

        report["models"][0]["previewRelativePath"] = "models/test.png"
        report["models"][0]["previewSha256"] = "not-a-hash"
        with self.assertRaisesRegex(MODULE.PreviewError, "valid SHA-256"):
            MODULE.build_preview_index(report)

        report["models"][0]["previewSha256"] = "b" * 64
        report["artworkMappingsCreated"] = 1
        with self.assertRaisesRegex(MODULE.PreviewError, "cannot publish newly approved"):
            MODULE.build_preview_index(report)


if __name__ == "__main__":
    unittest.main(verbosity=2)
