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


def fnv1a_64(data: bytes) -> int:
    value = 0xCBF29CE484222325
    for byte in data:
        value ^= byte
        value = (value * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return value


def make_flatbuffer_root_table(
    field_count: int,
    field_offsets: dict[int, int],
    field_values: dict[int, tuple[str, int]],
    identifier: bytes | None = None,
    object_length: int = 24,
) -> bytearray:
    prefix = 8 if identifier is not None else 4
    vtable_length = 4 + field_count * 2
    table_pos = (prefix + vtable_length + 3) & ~3
    result = bytearray(table_pos + object_length)
    struct.pack_into("<I", result, 0, table_pos)
    if identifier is not None:
        result[4:8] = identifier
    vtable_pos = prefix
    struct.pack_into("<HH", result, vtable_pos, vtable_length, object_length)
    for index in range(field_count):
        struct.pack_into(
            "<H", result, vtable_pos + 4 + index * 2,
            field_offsets.get(index, 0),
        )
    struct.pack_into("<i", result, table_pos, table_pos - vtable_pos)
    for index, (fmt, value) in field_values.items():
        field_pos = table_pos + field_offsets[index]
        struct.pack_into(fmt, result, field_pos, value)
    return result


def make_flatbuffer_sctx(payload: bytes, corrupt_hash: bool = False) -> bytes:
    texture_chunk = make_flatbuffer_root_table(
        field_count=11,
        field_offsets={1: 4, 2: 10, 3: 12, 4: 15, 6: 16, 7: 20},
        field_values={
            1: ("<i", 208),
            2: ("<H", 12),
            3: ("<H", 12),
            4: ("<B", 1),
            6: ("<I", 0),
            7: ("<I", len(payload)),
        },
        identifier=b"SCTX",
        object_length=24,
    )

    hash_value = fnv1a_64(payload)
    hash_bytes = hash_value.to_bytes(8, "little")
    if corrupt_hash:
        hash_bytes = bytes([hash_bytes[0] ^ 0xFF]) + hash_bytes[1:]

    mipmap = make_flatbuffer_root_table(
        field_count=4,
        field_offsets={0: 4, 1: 6, 2: 8, 3: 12},
        field_values={
            0: ("<H", 12),
            1: ("<H", 12),
            2: ("<i", 0),
        },
        object_length=16,
    )
    table_pos, = struct.unpack_from("<I", mipmap, 0)
    hash_field_pos = table_pos + 12
    hash_vector_pos = len(mipmap)
    struct.pack_into("<I", mipmap, hash_field_pos, hash_vector_pos - hash_field_pos)
    mipmap.extend(struct.pack("<I", len(hash_bytes)) + hash_bytes)

    mipmap_chunk = struct.pack("<I", len(mipmap)) + mipmap
    return (
        struct.pack("<I", len(texture_chunk))
        + texture_chunk
        + struct.pack("<I", len(mipmap_chunk))
        + mipmap_chunk
        + payload
    )



class AuditSctxAssetsTests(unittest.TestCase):
    def test_parses_flatbuffer_sctx_and_validates_mipmap_fnv_hash(self):
        payload = b"A" * 64
        result = MODULE.parse_sctx(make_flatbuffer_sctx(payload))
        self.assertEqual(result["containerFormat"], "FLATBUFFERS_SCTX")
        self.assertEqual(result["texture"]["pixelFormatName"], "ASTC_RGBA8_6x6")
        self.assertEqual(result["texture"]["width"], 12)
        self.assertEqual(result["texture"]["height"], 12)
        self.assertEqual(result["texture"]["mipmapLevelCount"], 1)
        self.assertEqual(result["texture"]["declaredDataLength"], 64)
        self.assertEqual(result["mainMetadata"]["mipmaps"][0]["hashStatus"], "MATCH")
        self.assertEqual(result["mainMetadata"]["mipmaps"][0]["sizeStatus"], "MATCH")
        self.assertEqual(result["texturePayload"]["status"], "RAW_SIZE_MATCH")

    def test_flatbuffer_sctx_rejects_mipmap_hash_mismatch(self):
        result = MODULE.parse_sctx(make_flatbuffer_sctx(b"B" * 64, corrupt_hash=True))
        self.assertEqual(result["mainMetadata"]["mipmaps"][0]["hashStatus"], "MISMATCH")
        self.assertEqual(result["mainMetadata"]["mipmaps"][0]["payloadStatus"], "MISMATCH")
        self.assertEqual(result["texturePayload"]["status"], "MIPMAP_PAYLOAD_MISMATCH")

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
