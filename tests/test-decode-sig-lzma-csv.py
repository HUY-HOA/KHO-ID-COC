from __future__ import annotations

import csv
import importlib.util
import io
import lzma
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "decode-sig-lzma-csv.py"
SPEC = importlib.util.spec_from_file_location("decode_sig_lzma_csv", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def make_supercell_sig_resource(payload: bytes) -> bytes:
    filters = [{
        "id": lzma.FILTER_LZMA1,
        "dict_size": 256 * 1024,
        "lc": 3,
        "lp": 0,
        "pb": 2,
        "mode": lzma.MODE_NORMAL,
    }]
    packed = lzma.compress(payload, format=lzma.FORMAT_ALONE, filters=filters)
    # The resource representation omits four zero bytes from the 64-bit
    # uncompressed-size field. The production decoder reinserts these.
    packed = bytearray(packed)
    packed[5:13] = len(payload).to_bytes(8, "little")
    assert packed[8] == 0
    resource_payload = bytes(packed[:9] + packed[13:])
    return b"Sig:APK_TEST_SIGNATURE:" + resource_payload


class DecodeSigLzmaCsvTests(unittest.TestCase):
    def test_decodes_sig_prefixed_lzma_csv(self):
        expected = (
            b"Name,Value,Description\r\n"
            b"VillageType,0,Example\r\n"
            b"VillageType,1,Another example\r\n"
        )
        raw = make_supercell_sig_resource(expected)
        decoded, offset = MODULE.decode_sig_lzma(raw)
        self.assertEqual(decoded, expected)
        self.assertGreater(offset, 0)
        report = MODULE.inspect_csv(decoded, "fixture.csv")
        self.assertEqual(report["columnCount"], 3)
        self.assertEqual(report["dataRowCount"], 2)
        self.assertEqual(report["header"], ["Name", "Value", "Description"])

    def test_decodes_raw_lzma_stream_without_sig_prefix(self):
        expected = b"Name,Type\\nVillageType,Builder\\n"
        wrapped = make_supercell_sig_resource(expected)
        prefix = b"Sig:APK_TEST_SIGNATURE:"
        self.assertTrue(wrapped.startswith(prefix))
        raw_lzma = wrapped[len(prefix):]
        decoded, offset = MODULE.decode_sig_lzma(raw_lzma)
        self.assertEqual(decoded, expected)
        self.assertEqual(offset, 0)

    def test_rejects_missing_sig_prefix(self):
        with self.assertRaisesRegex(ValueError, "trim marker"):
            MODULE.decode_sig_lzma(b"not a supercell resource")

    def test_rejects_missing_trim_marker(self):
        with self.assertRaisesRegex(ValueError, "trim marker"):
            MODULE.decode_sig_lzma(b"Sig:" + b"A" * 200)

    def test_rejects_bad_lzma_payload(self):
        raw = b"Sig:APK_TEST:" + MODULE.TRIM_MARKER + b"\x00" * 40
        with self.assertRaisesRegex(ValueError, "LZMA decompression failed|trailing bytes|EOF"):
            MODULE.decode_sig_lzma(raw)

    def test_rejects_decoded_non_csv_bytes(self):
        with self.assertRaisesRegex(ValueError, "not valid UTF-8|NUL bytes"):
            MODULE.inspect_csv(b"\x00\xff\x00\xff", "bad.csv")

    def test_output_size_limit_is_enforced(self):
        payload = b"A,B\n" + b"x,y\n" * 100
        raw = make_supercell_sig_resource(payload)
        with self.assertRaisesRegex(ValueError, "safety limit"):
            MODULE.decode_sig_lzma(raw, max_output_bytes=16)


if __name__ == "__main__":
    unittest.main()
