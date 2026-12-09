import importlib.util
import struct
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "decode-multitable-scindex.py"
SPEC = importlib.util.spec_from_file_location("decode_multitable_scindex", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
import sys
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def sized(raw: bytes) -> bytes:
    return struct.pack("<I", len(raw)) + raw


def make_block(data: bytes, padding: int = 0) -> bytes:
    # SCINDEX block header: low 24 bits = body size, high nibble = padding bytes.
    return bytes([0]) + struct.pack("<I", len(data) | (padding << 28)) + (b"\0" * padding) + data


def make_flatbuffer_movie_clip(swf_index: int, export_name: str) -> bytes:
    encoded = export_name.encode("utf-8")
    root = 12
    target = 24
    data = bytearray(target + 4 + len(encoded))
    struct.pack_into("<I", data, 0, root)
    struct.pack_into("<HHHH", data, 4, 8, 12, 4, 8)
    struct.pack_into("<i", data, root, 8)
    struct.pack_into("<I", data, root + 4, swf_index)
    struct.pack_into("<I", data, root + 8, target - (root + 8))
    struct.pack_into("<I", data, target, len(encoded))
    data[target + 4:] = encoded
    return bytes(data)


def build_scindex(*, declared_rows=2, trailing=b"", table_name="sound"):
    values = [bytes(range(16)), bytes(range(16, 32))]
    data = bytearray()
    data += struct.pack("<I", 1)
    data += b"F" * 16
    data += struct.pack("<II", declared_rows, len(values))
    for value in values:
        data += value
    data += b"\x01" + sized(b"sc/example.sc")
    data += b"\x00"
    data += struct.pack("<I", 1)
    data += sized(table_name.encode("utf-8"))
    data += struct.pack("<I", 2)
    payload1 = make_block(b"abc")
    payload2 = make_block(b"xyz", padding=1)
    data += struct.pack("<IQI", 0, 123, len(payload1)) + payload1
    data += struct.pack("<IQI", 1, 456, len(payload2)) + payload2
    data += trailing
    return bytes(data)


class MultiTableScindexTests(unittest.TestCase):
    def test_parses_values_paths_tables_and_payload_offsets(self):
        data = build_scindex()
        header, values, tables = MODULE.parse_scindex(data, "fixture.scindex")

        self.assertEqual(header["format"], "SCINDEX-v1-multitable")
        self.assertEqual(header["declared_row_count"], 2)
        self.assertEqual(header["parsed_row_count"], 2)
        self.assertEqual(values[0].path, "sc/example.sc")
        self.assertIsNone(values[1].path)
        self.assertEqual(tables[0]["table_name"], "sound")
        self.assertEqual(tables[0]["row_count"], 2)

        first, second = tables[0]["rows"]
        self.assertEqual(first.key_index, 0)
        self.assertEqual(first.checksum, 123)
        self.assertEqual(first.payload_size, 8)
        self.assertEqual(first.blocks[0].size, 3)
        self.assertEqual(data[first.blocks[0].offset:first.blocks[0].offset + 3], b"abc")
        self.assertEqual(second.blocks[0].padding_size, 1)
        self.assertEqual(data[second.blocks[0].offset:second.blocks[0].offset + 3], b"xyz")

    def test_rejects_trailing_bytes(self):
        with self.assertRaisesRegex(MODULE.DecodeError, "trailing bytes"):
            MODULE.parse_scindex(build_scindex(trailing=b"EXTRA"), "fixture.scindex")

    def test_checks_declared_row_count(self):
        with self.assertRaisesRegex(MODULE.DecodeError, "header declares 3 rows"):
            MODULE.parse_scindex(build_scindex(declared_rows=3), "fixture.scindex")

    def test_decodes_known_movie_clip_fields_without_guessing_other_fields(self):
        clip = make_flatbuffer_movie_clip(0, "cannon_level_1")
        data = bytearray()
        values = [bytes(range(16))]
        data += struct.pack("<I", 1) + b"G" * 16
        data += struct.pack("<II", 1, 1)
        data += values[0]
        data += b"\x01" + sized(b"sc/buildings.sc")
        data += struct.pack("<I", 1)
        data += sized(b"movie-clip") + struct.pack("<I", 1)
        payload = make_block(clip)
        data += struct.pack("<IQI", 0, 789, len(payload)) + payload

        header, parsed_values, tables = MODULE.parse_scindex(bytes(data), "movie-clip.scindex")
        metadata = tables[0]["rows"][0].decoded_metadata
        self.assertEqual(metadata["decode_status"], "decoded_fields")
        self.assertEqual(metadata["swf_value_index"], 0)
        self.assertEqual(metadata["swf_path"], "sc/buildings.sc")
        self.assertEqual(metadata["export_name"], "cannon_level_1")
        self.assertEqual(parsed_values[0].path, "sc/buildings.sc")
        self.assertEqual(header["parsed_row_count"], 1)

    def test_rejects_invalid_path_flag(self):
        data = bytearray()
        data += struct.pack("<I", 1) + b"H" * 16
        data += struct.pack("<II", 0, 1)
        data += bytes(range(16))
        data += b"\x02"
        with self.assertRaisesRegex(MODULE.DecodeError, "invalid path flag"):
            MODULE.parse_scindex(bytes(data), "bad-flag.scindex")


if __name__ == "__main__":
    unittest.main()
