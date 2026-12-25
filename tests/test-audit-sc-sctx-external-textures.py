#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/audit-sc-sctx-external-textures.py"
SPEC = importlib.util.spec_from_file_location("audit_sc_sctx_external_textures", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


class FakeDocument:
    version = 6

    def __init__(self, textures):
        self.tables = {"Textures": {"textures": textures}}


class ScSctxDependencyTests(unittest.TestCase):
    def test_both_highres_and_lowres_exact_paths_are_linked(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            sc_path = root / "attachment-assets/files/sc/buildings.sc"
            sc_path.parent.mkdir(parents=True)
            sc_path.write_bytes(b"sc-container")
            for name in ("high.sctx", "low.sctx"):
                (sc_path.parent / name).write_bytes(name.encode("ascii"))
            assets = {
                "attachment-assets/files/sc/high.sctx": {
                    "size_bytes": len(b"high.sctx"),
                    "sha256": hashlib.sha256(b"high.sctx").hexdigest(),
                },
                "attachment-assets/files/sc/low.sctx": {
                    "size_bytes": len(b"low.sctx"),
                    "sha256": hashlib.sha256(b"low.sctx").hexdigest(),
                },
            }
            audits = {
                storage: {
                    "integrityStatus": "VERIFIED",
                    "actualSizeBytes": row["size_bytes"],
                    "actualSha256": row["sha256"],
                    "parseStatus": "STRUCTURE_VALID",
                    "metadata": {"texturePayload": {"status": "ZSTD_DECOMPRESSED_SIZE_MATCH"}},
                }
                for storage, row in assets.items()
            }
            rows = [
                {"highres": {"external_texture": "high.sctx"},
                 "lowres": {"external_texture": "low.sctx"}}
            ]
            extracted = MODULE.extract_external_texture_values(rows)
            self.assertEqual(extracted, [(0, "highres", "high.sctx"), (0, "lowres", "low.sctx")])
            for index, quality, external in extracted:
                result = MODULE.exact_external_sctx_reference(
                    catalog_root=root,
                    sc_path=sc_path,
                    source_storage_path="attachment-assets/files/sc/buildings.sc",
                    texture_index=index,
                    quality=quality,
                    external_value=external,
                    sctx_by_storage=assets,
                    sctx_audit_by_storage=audits,
                )
                self.assertEqual(result["resolutionStatus"], "EXACT_SCTX_PATH_AND_INTEGRITY_VERIFIED")

    def test_no_basename_fallback_when_exact_relative_path_is_missing(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            sc_path = root / "attachment-assets/files/sc/buildings.sc"
            sc_path.parent.mkdir(parents=True)
            (sc_path.parent / "different" ).mkdir()
            (sc_path.parent / "different/texture.sctx").write_bytes(b"texture")
            candidate = "attachment-assets/files/sc/different/texture.sctx"
            row = {"size_bytes": 7, "sha256": hashlib.sha256(b"texture").hexdigest()}
            audit = {
                "integrityStatus": "VERIFIED",
                "actualSizeBytes": 7,
                "actualSha256": row["sha256"],
            }
            result = MODULE.exact_external_sctx_reference(
                catalog_root=root,
                sc_path=sc_path,
                source_storage_path="attachment-assets/files/sc/buildings.sc",
                texture_index=0,
                quality="highres",
                external_value="texture.sctx",
                sctx_by_storage={candidate: row},
                sctx_audit_by_storage={candidate: audit},
            )
            self.assertEqual(result["resolutionStatus"], "FILE_MISSING")
            self.assertEqual(result["storagePath"], "attachment-assets/files/sc/texture.sctx")

    def test_parent_directory_traversal_is_not_accepted(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            sc_path = root / "attachment-assets/files/sc/buildings.sc"
            result = MODULE.exact_external_sctx_reference(
                catalog_root=root,
                sc_path=sc_path,
                source_storage_path="attachment-assets/files/sc/buildings.sc",
                texture_index=0,
                quality="highres",
                external_value="../ui/texture.sctx",
                sctx_by_storage={},
                sctx_audit_by_storage={},
            )
            self.assertEqual(result["resolutionStatus"], "UNSAFE_EXTERNAL_PATH")
            self.assertIsNone(result["storagePath"])

    def test_non_sctx_external_file_is_not_promoted_to_sctx(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            sc_path = root / "attachment-assets/files/sc/buildings.sc"
            result = MODULE.exact_external_sctx_reference(
                catalog_root=root,
                sc_path=sc_path,
                source_storage_path="attachment-assets/files/sc/buildings.sc",
                texture_index=0,
                quality="lowres",
                external_value="preview.ktx",
                sctx_by_storage={},
                sctx_audit_by_storage={},
            )
            self.assertEqual(result["resolutionStatus"], "NOT_SCTX_EXTERNAL_TEXTURE")
            self.assertEqual(result["extension"], ".ktx")



    def test_texture_only_scanner_skips_unknown_datastorage_bytes_and_reads_textures(self):
        decoded_calls = []
        chunks = [
            b"exports",
            b"textfields",
            b"shapes",
            b"movieclips",
            b"modifiers",
            b"textures-payload",
        ]
        data_storage = b"opaque-new-datastorage-fields"
        payload = struct.pack("<I", len(data_storage)) + data_storage
        resources_offset = len(payload)
        for chunk in chunks:
            payload += struct.pack("<I", len(chunk)) + chunk

        def fake_decode(data, schema):
            decoded_calls.append(schema)
            self.assertEqual(data, b"textures-payload")
            return {"textures": [{"highres": {"external_texture": "linked.sctx"}}]}

        result = MODULE.extract_textures_table_from_payload(
            payload, resources_offset, fake_decode
        )
        self.assertEqual(decoded_calls, ["Textures"])
        self.assertEqual(len(result["textures"]), 1)
        self.assertEqual(result["textures"][0]["highres"]["external_texture"], "linked.sctx")

    def test_texture_only_scanner_rejects_incorrect_resources_offset(self):
        data_storage = b"opaque"
        payload = struct.pack("<I", len(data_storage)) + data_storage
        with self.assertRaisesRegex(ValueError, "resources_offset"):
            MODULE.extract_textures_table_from_payload(payload, len(payload) + 1, lambda *_: {})

    def test_texture_only_scanner_rejects_truncated_following_chunk(self):
        data_storage = b"opaque"
        payload = struct.pack("<I", len(data_storage)) + data_storage
        resources_offset = len(payload)
        payload += struct.pack("<I", 20) + b"short"
        with self.assertRaisesRegex(ValueError, "extends beyond"):
            MODULE.extract_textures_table_from_payload(payload, resources_offset, lambda *_: {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
