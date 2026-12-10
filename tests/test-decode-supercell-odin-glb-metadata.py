from __future__ import annotations

import hashlib
import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "decode-supercell-odin-glb-metadata.py"
SPEC = importlib.util.spec_from_file_location("decode_odin_metadata", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def make_glb(fla2: bytes, binary: bytes) -> bytes:
    chunks = []
    for name, payload in ((b"FLA2", fla2), (b"BIN\x00", binary)):
        payload += b"\x00" * ((4 - len(payload) % 4) % 4)
        chunks.append(struct.pack("<I", len(payload)) + name + payload)
    body = b"".join(chunks)
    return struct.pack("<4sII", MODULE.GLB_MAGIC, 2, 12 + len(body)) + body


class DecodeOdinMetadataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.model_dir = self.root / "3d-assets" / "sc3d"
        self.model_dir.mkdir(parents=True)
        self.manifest_path = self.root / "3d-assets" / "manifest.json"

    def tearDown(self):
        self.temp.cleanup()

    def document(self):
        return {
            "asset": {"version": "2.0", "generator": "test"},
            "scene": 0,
            "scenes": [{"name": "Scene", "nodes": [0]}],
            "nodes": [{"name": "TestNode", "mesh": 0, "extensions": {"SC_odin_format": {"parent": 0}}}],
            "meshes": [{
                "name": "TestMesh",
                "primitives": [{
                    "attributes": {"POSITION": 0, "NORMAL": 1},
                    "indices": 2,
                    "material": 0,
                    "mode": 4,
                    "extensions": {"SC_odin_format": {"meshDataInfoIndex": 0}},
                }],
            }],
            "materials": [{"name": "TestMaterial", "extensions": {"SC_shader": {}}}],
            "images": [{"name": "TestImage", "uri": "textures/test.png", "mimeType": "image/png"}],
            "textures": [{"name": "TestTexture", "sampler": 0, "source": 0}],
            "samplers": [{"name": "Sampler"}],
            "animations": [{"name": "Idle", "channels": [{}], "samplers": [{}]}],
            "skins": [{"name": "Rig", "joints": [0]}],
            "accessors": [{}],
            "buffers": [{"name": "Buffer", "byteLength": 64}],
            "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": 64}],
            "cameras": [],
            "extensionsUsed": ["SC_odin_format", "SC_shader"],
            "extensionsRequired": ["SC_odin_format"],
            "extensions": {
                "SC_odin_format": {
                    "bufferView": 0,
                    "meshDataInfos": [{
                        "vertexDescriptors": [{
                            "offset": 0,
                            "stride": 24,
                            "attributes": [{
                                "name": "a_position",
                                "format": "Float3",
                                "index": 0,
                                "offset": 0,
                            }],
                        }],
                    }],
                    "materials": [{
                        "name": "TestShader",
                        "shader": "character",
                        "blendMode": 4,
                        "constants": [{"name": "diffuse"}],
                        "variables": [{"name": "color"}],
                    }],
                    "animation": {
                        "firstFrame": 0,
                        "lastFrame": 2,
                        "frameRate": 30,
                        "keyframeCount": 3,
                        "packed": {
                            "stride": 16,
                            "nodes": [{"dataSize": 8, "flags": 3, "frameCount": 3, "nodeIndex": 0}],
                        },
                    },
                },
            },
        }

    def write_model(self, binary: bytes):
        path = self.model_dir / "test.glb"
        path.write_bytes(binary)
        return {
            "archive_path": "assets/sc3d/test.glb",
            "stored_path": "sc3d/test.glb",
            "extension": ".glb",
            "size_bytes": len(binary),
            "sha256": hashlib.sha256(binary).hexdigest(),
        }

    def write_manifest(self, entry):
        self.manifest_path.write_text(json.dumps({
            "game_data_version": "test",
            "source_apk_build_version": "test",
            "source_apk_sha256": "a" * 64,
            "stored_directory": "3d-assets/sc3d",
            "assets": [entry],
        }), encoding="utf-8")

    def test_parses_fla2_and_bin_chunks(self):
        data = make_glb(b"FAKE-FLATBUFFER", b"GEOMETRY")
        chunks = MODULE.parse_glb_chunks(data)
        self.assertEqual(chunks["FLA2"], b"FAKE-FLATBUFFER\x00")
        self.assertEqual(chunks["BIN"], b"GEOMETRY")

    def test_rejects_wrong_first_chunk(self):
        data = make_glb(b"FAKE-FLATBUFFER", b"GEOMETRY")
        body = struct.pack("<I", 4) + b"JSON" + b"    " + data[12 + 8 + 16:]
        wrong = struct.pack("<4sII", MODULE.GLB_MAGIC, 2, 12 + len(body)) + body
        with self.assertRaisesRegex(ValueError, "Expected FLA2"):
            MODULE.parse_glb_chunks(wrong)

    def test_collects_scene_mesh_animation_material_texture_metadata(self):
        image_path = self.model_dir / "textures" / "test.png"
        image_path.parent.mkdir(parents=True)
        image_path.write_bytes(b"test image")
        metadata = MODULE.collect_model_metadata(
            self.document(),
            64,
            MODULE.PurePosixPath("3d-assets/sc3d/test.glb"),
            self.root,
        )
        self.assertEqual(metadata["counts"]["meshes"], 1)
        self.assertEqual(metadata["counts"]["primitives"], 1)
        self.assertEqual(metadata["counts"]["animations"], 1)
        self.assertEqual(metadata["counts"]["skins"], 1)
        self.assertEqual(metadata["bufferLayout"]["status"], "VALID")
        self.assertEqual(
            metadata["uriDependencies"][0]["status"],
            "resolved_exact_local_uri",
        )
        self.assertEqual(metadata["materials"][0]["extensionKeys"], ["SC_shader"])
        self.assertEqual(metadata["odin"]["meshDataInfoCount"], 1)
        self.assertEqual(metadata["odin"]["vertexDescriptorCount"], 1)
        self.assertEqual(metadata["odin"]["vertexAttributeCount"], 1)
        self.assertEqual(metadata["odin"]["primitiveMeshDataInfoReferenceCount"], 1)
        self.assertEqual(metadata["odin"]["status"], "VALID")
        self.assertEqual(metadata["primitives"][0]["meshDataInfoReferenceStatus"], "EXACT_MESH_DATA_INFO_INDEX")
        self.assertEqual(metadata["nodes"][0]["odinParent"], 0)
        self.assertEqual(metadata["odin"]["bufferView"]["byteLength"], 64)
        self.assertEqual(metadata["odin"]["meshDataInfos"][0]["vertexDescriptors"][0]["firstVertexRangeStatus"], "FIRST_VERTEX_WITHIN_BUFFER_VIEW")
        self.assertEqual(metadata["odin"]["materialCount"], 1)
        self.assertEqual(metadata["odin"]["materials"][0]["shader"], "character")
        self.assertEqual(metadata["odin"]["materials"][0]["constantCount"], 1)
        self.assertEqual(metadata["odin"]["materials"][0]["variableNames"], ["color"])
        self.assertTrue(metadata["odin"]["animationPresent"])
        self.assertEqual(metadata["odin"]["animationSummary"]["keyframeCount"], 3)
        self.assertEqual(metadata["odin"]["animationSummary"]["packedStride"], 16)
        self.assertEqual(metadata["odin"]["animationSummary"]["packedNodeCount"], 1)
        self.assertEqual(metadata["odin"]["animationSummary"]["packedNodeSamples"][0]["nodeIndex"], 0)
        self.assertEqual(metadata["odin"]["meshDataInfos"][0]["vertexDescriptors"][0]["attributes"][0]["formatName"], "Float3")

    def test_rejects_buffer_view_out_of_bin_bounds(self):
        doc = self.document()
        doc["bufferViews"][0]["byteLength"] = 100
        metadata = MODULE.collect_model_metadata(
            doc, 8, MODULE.PurePosixPath("3d-assets/sc3d/test.glb"), self.root
        )
        self.assertEqual(metadata["bufferLayout"]["status"], "INVALID")
        self.assertTrue(metadata["bufferLayout"]["errors"])
        self.assertEqual(metadata["odin"]["status"], "INVALID")

    def test_reports_missing_uri_exactly_without_fuzzy_matching(self):
        metadata = MODULE.collect_model_metadata(
            self.document(), 8,
            MODULE.PurePosixPath("3d-assets/sc3d/test.glb"), self.root
        )
        dependency = metadata["uriDependencies"][0]
        self.assertEqual(dependency["status"], "missing_exact_local_uri")
        self.assertEqual(dependency["resolvedPath"], "3d-assets/sc3d/textures/test.png")

    def test_build_report_verifies_manifest_and_decodes_with_injected_decoder(self):
        binary = make_glb(b"FAKE-FLATBUFFER", b"G" * 64)
        entry = self.write_model(binary)
        self.write_manifest(entry)
        report = MODULE.build_report(
            self.root,
            self.manifest_path,
            lambda payload: self.document(),
        )
        self.assertEqual(report["summary"]["manifestGlbCount"], 1)
        self.assertEqual(report["summary"]["integrityVerifiedCount"], 1)
        self.assertEqual(report["summary"]["decodedMetadataCount"], 1)
        self.assertEqual(report["summary"]["status"], "DECODED_METADATA")
        self.assertEqual(report["models"][0]["decodeStatus"], "DECODED_METADATA")

    def test_preserves_integrity_failure_as_failure(self):
        binary = make_glb(b"FAKE-FLATBUFFER", b"GEOMETRY")
        entry = self.write_model(binary)
        entry["sha256"] = "0" * 64
        self.write_manifest(entry)
        report = MODULE.build_report(
            self.root,
            self.manifest_path,
            lambda payload: self.document(),
        )
        self.assertEqual(report["summary"]["integrityFailureCount"], 1)
        self.assertEqual(report["models"][0]["decodeStatus"], "NOT_CHECKED")
        self.assertEqual(report["summary"]["status"], "PARTIAL")


if __name__ == "__main__":
    unittest.main()
