from __future__ import annotations

import hashlib
import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit-sctx-assets.py"
SPEC = importlib.util.spec_from_file_location("audit_sctx_assets", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def make_sctx(payload: bytes, width: int = 12, height: int = 12,
              pixel_format: int = 208, declared_length: int = 64) -> bytes:
    header_length = 32
    header = bytearray(header_length)
    header[:4] = b"SCTX"
    pixel_info = (
        struct.pack("<IHHII", pixel_format, width, height, 0, declared_length)
        + b"\x00" * 4
    )
    stream = struct.pack("<I", header_length) + bytes(header) + pixel_info
    assert len(stream) == 56
    metadata = (
        b"\x00" * 24
        + struct.pack("<HHII", width, height, 0, 4)
        + b"HASH"
        + b"\x00" * 4
    )
    assert len(metadata) == 44
    return (
        struct.pack("<I", len(stream))
        + stream
        + struct.pack("<I", len(metadata))
        + metadata
        + payload
    )


class AuditSctxAssetsTests(unittest.TestCase):
    def test_parses_astc_metadata_and_raw_payload(self):
        data = make_sctx(b"A" * 64 + b"TAIL")
        result = MODULE.parse_sctx(data)
        self.assertEqual(result["containerStatus"], "STRUCTURE_VALID")
        self.assertEqual(result["texture"]["pixelFormatName"], "ASTC_RGBA8_6x6")
        self.assertEqual(result["texture"]["width"], 12)
        self.assertEqual(result["texture"]["height"], 12)
        self.assertEqual(result["texture"]["expectedDataLength"], 64)
        self.assertEqual(result["texturePayload"]["status"], "RAW_SIZE_MATCH_WITH_TRAILING_BYTES")
        self.assertEqual(result["texturePayload"]["trailingBytesAfterExpectedPayload"], 4)
        self.assertTrue(result["mainMetadata"]["dimensionsMatchStreamingHeader"])

    def test_decompresses_zstd_payload(self):
        import zstandard

        expected = b"B" * 64
        compressed = zstandard.ZstdCompressor().compress(expected)
        result = MODULE.parse_sctx(make_sctx(compressed))
        self.assertEqual(result["texturePayload"]["compression"], "ZSTD")
        self.assertEqual(result["texturePayload"]["status"], "ZSTD_DECOMPRESSED_SIZE_MATCH")
        self.assertEqual(result["texturePayload"]["decodedSha256"], hashlib.sha256(expected).hexdigest())

    def test_detects_declared_size_mismatch(self):
        result = MODULE.parse_sctx(make_sctx(b"C" * 64, declared_length=65))
        self.assertEqual(result["texture"]["declaredSizeStatus"], "DECLARED_SIZE_MISMATCH")

    def test_rejects_wrong_magic(self):
        data = bytearray(make_sctx(b"D" * 64))
        data[8:12] = b"NOPE"
        with self.assertRaisesRegex(ValueError, "SCTX magic"):
            MODULE.parse_sctx(bytes(data))

    def test_rejects_truncated_streaming_section(self):
        data = bytearray(make_sctx(b"E" * 64))
        data[:4] = struct.pack("<I", 0x7FFFFFFF)
        with self.assertRaisesRegex(ValueError, "Streaming section length"):
            MODULE.parse_sctx(bytes(data))

    def test_expected_size_calculation(self):
        self.assertEqual(MODULE.expected_texture_size(208, 74, 78), 2704)
        self.assertEqual(MODULE.expected_texture_size(180, 8, 8), 32)
        self.assertEqual(MODULE.expected_texture_size(298, 4, 4), 64)
        self.assertIsNone(MODULE.expected_texture_size(9999, 4, 4))

    def test_storage_root_handles_direct_asset_manifests(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            storage = root / "3d-assets"
            target = storage / "sc3d" / "model.sctx"
            target.parent.mkdir(parents=True)
            binary = make_sctx(b"G" * 64)
            target.write_bytes(binary)
            manifest = root / "3d-assets" / "manifest.json"
            manifest.write_text(json.dumps({
                "game_data_version": "19.32.2",
                "assets": [{
                    "stored_path": "sc3d/model.sctx",
                    "archive_path": "assets/sc3d/model.sctx",
                    "extension": ".sctx",
                    "size_bytes": len(binary),
                    "sha256": hashlib.sha256(binary).hexdigest(),
                }],
            }), encoding="utf-8")
            report = MODULE.build_report(root, manifest, storage_root=storage)
            self.assertEqual(report["storageRoot"], "3d-assets")
            self.assertEqual(report["summary"]["integrityVerifiedCount"], 1)
            self.assertEqual(report["summary"]["payloadLengthAndHashVerifiedCount"], 1)

    def test_manifest_report_verifies_stored_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "attachment-assets" / "files" / "ui" / "icon.sctx"
            target.parent.mkdir(parents=True)
            binary = make_sctx(b"F" * 64)
            target.write_bytes(binary)
            manifest = root / "attachment-assets" / "manifest.json"
            manifest.parent.mkdir(parents=True, exist_ok=True)
            manifest.write_text(json.dumps({
                "game_data_version": "19.32.2",
                "assets": [{
                    "stored_path": "attachment-assets/files/ui/icon.sctx",
                    "archive_path": "assets/base-attachments/test.scattachment",
                    "extension": ".sctx",
                    "size_bytes": len(binary),
                    "sha256": hashlib.sha256(binary).hexdigest(),
                }],
            }), encoding="utf-8")
            report = MODULE.build_report(root, manifest)
            self.assertEqual(report["summary"]["integrityVerifiedCount"], 1)
            self.assertEqual(report["summary"]["structureParsedCount"], 1)
            self.assertEqual(report["summary"]["status"], "SCTX_STRUCTURAL_AUDIT_PASSED")


if __name__ == "__main__":
    unittest.main()
