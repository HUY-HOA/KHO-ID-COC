from __future__ import annotations

import hashlib
import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit-gltf-dependencies.py"
SPEC = importlib.util.spec_from_file_location("audit_gltf_dependencies", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def make_glb(document: dict, bin_payload: bytes = b"") -> bytes:
    json_payload = json.dumps(document, separators=(",", ":")).encode("utf-8")
    json_payload += b" " * ((4 - len(json_payload) % 4) % 4)
    chunks = [struct.pack("<II", len(json_payload), MODULE.GLB_JSON_CHUNK) + json_payload]
    if bin_payload:
        padded_bin = bin_payload + b"\x00" * ((4 - len(bin_payload) % 4) % 4)
        chunks.append(struct.pack("<II", len(padded_bin), MODULE.GLB_BIN_CHUNK) + padded_bin)
    body = b"".join(chunks)
    return struct.pack("<4sII", MODULE.GLB_MAGIC, 2, 12 + len(body)) + body


class GltfDependencyAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.asset_dir = self.root / "3d-assets" / "sc3d"
        self.asset_dir.mkdir(parents=True)
        self.manifest_path = self.root / "3d-assets" / "manifest.json"

    def tearDown(self):
        self.temp.cleanup()

    def write_model(self, relative: str, binary: bytes) -> dict:
        target = self.asset_dir / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(binary)
        return {
            "archive_path": f"assets/sc3d/{relative}",
            "asset_path": f"sc3d/{relative}",
            "stored_path": f"sc3d/{relative}",
            "extension": ".glb",
            "size_bytes": len(binary),
            "sha256": hashlib.sha256(binary).hexdigest(),
        }

    def write_manifest(self, assets: list[dict]) -> None:
        self.manifest_path.write_text(
            json.dumps({
                "game_data_version": "test",
                "source_apk_build_version": "test",
                "source_apk_sha256": "a" * 64,
                "stored_directory": "3d-assets/sc3d",
                "assets": assets,
            }),
            encoding="utf-8",
        )

    def test_parses_self_contained_glb_and_verifies_hash(self):
        binary = make_glb({
            "asset": {"version": "2.0"},
            "nodes": [{}],
            "meshes": [{}],
            "materials": [{}],
            "textures": [{}],
            "images": [{"bufferView": 0, "mimeType": "image/png"}],
            "bufferViews": [{"buffer": 0}],
            "buffers": [{"byteLength": 4}],
            "animations": [{}],
            "skins": [],
            "scenes": [{}],
        }, b"DATA")
        entry = self.write_model("unit.glb", binary)
        self.write_manifest([entry])

        report = MODULE.audit_catalog(self.root, self.manifest_path)
        model = report["models"][0]
        self.assertEqual(report["summary"]["status"], "STRUCTURAL_AUDIT_PASSED")
        self.assertEqual(report["summary"]["integrityVerifiedCount"], 1)
        self.assertEqual(report["summary"]["standardGltfJsonParsedCount"], 1)
        self.assertEqual(model["structure"]["meshes"], 1)
        self.assertEqual(model["structure"]["animations"], 1)
        self.assertEqual(model["dependencies"][0]["status"], "embedded_glb_bin_chunk")
        self.assertEqual(model["dependencies"][1]["status"], "embedded_buffer_view")

    def test_recognizes_supercell_odin_fla2_chunk_without_claiming_decode(self):
        fla2_payload = b"FLAT" * 8
        bin_payload = b"GEOM" * 16
        chunks = [
            struct.pack("<II", len(fla2_payload), int.from_bytes(b"FLA2", "little")) + fla2_payload,
            struct.pack("<II", len(bin_payload), int.from_bytes(bytes([66, 73, 78, 0]), "little")) + bin_payload,
        ]
        body = b"".join(chunks)
        binary = struct.pack("<4sII", MODULE.GLB_MAGIC, 2, 12 + len(body)) + body
        entry = self.write_model("odin.glb", binary)
        self.write_manifest([entry])

        report = MODULE.audit_catalog(self.root, self.manifest_path)
        model = report["models"][0]
        self.assertEqual(model["integrity_status"], "VERIFIED")
        self.assertEqual(model["parse_status"], "PRESERVED_UNPARSED")
        self.assertEqual(model["preservation_status"], "preserved_unparsed")
        self.assertEqual(model["container_format"], "supercell_odin_fla2")
        self.assertEqual([chunk["type"] for chunk in model["chunks"]], ["FLA2", "BIN"])
        self.assertEqual(
            report["summary"]["supercellOdinFla2PreservedCount"],
            1,
        )
        self.assertEqual(report["summary"]["status"], "STRUCTURAL_AUDIT_PASSED")

    def test_resolves_exact_relative_image_uri(self):
        image = b"PNG-like test bytes"
        image_path = self.asset_dir / "textures" / "skin.png"
        image_path.parent.mkdir(parents=True)
        image_path.write_bytes(image)
        binary = make_glb({
            "asset": {"version": "2.0"},
            "images": [{"uri": "textures/skin.png"}],
        })
        entry = self.write_model("unit.glb", binary)
        self.write_manifest([entry])

        report = MODULE.audit_catalog(self.root, self.manifest_path)
        dependency = report["models"][0]["dependencies"][0]
        self.assertEqual(dependency["status"], "resolved_local_dependency")
        self.assertEqual(dependency["resolved_path"], "3d-assets/sc3d/textures/skin.png")
        self.assertEqual(dependency["sha256"], hashlib.sha256(image).hexdigest())

    def test_reports_missing_exact_dependency_without_guessing(self):
        binary = make_glb({
            "asset": {"version": "2.0"},
            "images": [{"uri": "textures/not-present.png"}],
        })
        entry = self.write_model("unit.glb", binary)
        self.write_manifest([entry])

        report = MODULE.audit_catalog(self.root, self.manifest_path)
        dependency = report["models"][0]["dependencies"][0]
        self.assertEqual(dependency["status"], "missing_local_dependency")
        self.assertEqual(report["summary"]["missingLocalDependencyCount"], 1)
        self.assertEqual(report["summary"]["status"], "STRUCTURAL_AUDIT_PASSED")

    def test_rejects_path_traversal_in_external_uri(self):
        binary = make_glb({
            "asset": {"version": "2.0"},
            "images": [{"uri": "../../../../outside.png"}],
        })
        entry = self.write_model("unit.glb", binary)
        self.write_manifest([entry])

        report = MODULE.audit_catalog(self.root, self.manifest_path)
        self.assertEqual(
            report["models"][0]["dependencies"][0]["status"],
            "unsafe_uri_path",
        )
        self.assertEqual(report["summary"]["nonLocalOrInvalidDependencyCount"], 1)

    def test_reports_hash_mismatch_without_marking_binary_verified(self):
        binary = make_glb({"asset": {"version": "2.0"}})
        entry = self.write_model("unit.glb", binary)
        entry["sha256"] = "0" * 64
        self.write_manifest([entry])

        report = MODULE.audit_catalog(self.root, self.manifest_path)
        self.assertEqual(
            report["models"][0]["integrity_status"],
            "SIZE_OR_HASH_MISMATCH",
        )
        self.assertEqual(report["summary"]["integrityFailureCount"], 1)
        self.assertEqual(report["summary"]["status"], "PARTIAL")

    def test_reports_malformed_glb(self):
        binary = b"not a GLB"
        entry = self.write_model("broken.glb", binary)
        self.write_manifest([entry])

        report = MODULE.audit_catalog(self.root, self.manifest_path)
        self.assertEqual(report["models"][0]["parse_status"], "FAILED")
        self.assertEqual(report["summary"]["parseFailureCount"], 1)

    def test_rejects_unsafe_manifest_storage_path(self):
        entry = {
            "stored_path": "../../outside.glb",
            "extension": ".glb",
            "size_bytes": 0,
            "sha256": "0" * 64,
        }
        self.write_manifest([entry])
        report = MODULE.audit_catalog(self.root, self.manifest_path)
        self.assertEqual(
            report["models"][0]["integrity_status"],
            "UNSAFE_MANIFEST_PATH",
        )
        self.assertEqual(report["summary"]["integrityFailureCount"], 1)


if __name__ == "__main__":
    unittest.main()
