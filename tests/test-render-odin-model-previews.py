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
        root = Path(tempfile.mkdtemp())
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
            "catalog": {"gameDataVersion": "19.32.2"},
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
            "catalog": {"gameDataVersion": "19.32.2"},
            "models": [{
                "storedPath": "sc3d/test_model.glb",
                "archivePath": "assets/sc3d/test_model.glb",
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

    def test_rejects_path_traversal(self):
        root, _odin, _links = self.fixture()
        with self.assertRaisesRegex(MODULE.PreviewError, "Unsafe catalog storage path"):
            MODULE.safe_catalog_path(root, "../outside.glb")

    def test_rejects_geometry_hash_mismatch(self):
        root, odin, links = self.fixture()
        links["references"][0]["manifestSha256"] = "0" * 64
        with self.assertRaisesRegex(MODULE.PreviewError, "SHA-256 mismatch"):
            MODULE.build_candidates(root, odin, links)


if __name__ == "__main__":
    unittest.main(verbosity=2)
