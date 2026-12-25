#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import importlib.util
import sys
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "audit-swf-texture-payload-fields.py"
SPEC = importlib.util.spec_from_file_location("audit_swf_texture_payload_fields", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def uuid_text(hex_value: str) -> str:
    value = MODULE.normalize_hex(hex_value)
    return "-".join([value[0:8], value[8:12], value[12:16], value[16:20], value[20:32]])


def make_fixture():
    prefix = bytes(range(32))
    tail_a = bytes.fromhex("00112233445566778899aabbccddeeff")
    tail_b = bytes.fromhex("ffeeddccbbaa99887766554433221100")
    records = []
    chunks = []
    value_rows = []
    for index, (outer_key, tail) in enumerate((("a" * 32, tail_a), ("b" * 32, tail_b))):
        block = prefix + tail
        padding = b"\x00\x00\x00\x00\x00"
        payload = padding + block
        payload_offset = sum(len(x) for x in chunks)
        block_offset = payload_offset + len(padding)
        chunks.append(payload)
        records.append({
            "table_row_index": index,
            "key_index": index,
            "key_hex": outer_key,
            "path": None,
            "checksum_u64": str(index + 1),
            "payload_offset": payload_offset,
            "payload_size": len(payload),
            "payload_sha256": hashlib.sha256(payload).hexdigest(),
            "blocks": [{"block_index": 0, "offset": block_offset, "size": len(block), "padding_size": 4}],
        })
        value_rows.append({
            "value_index": index,
            "value_hex": outer_key,
            "value_type": "opaque_128_bit_key",
            "path": None,
        })
    return b"".join(chunks), records, value_rows, tail_a.hex(), tail_b.hex()


def append_swf_record(binary: bytes, row_index: int, key_index: int, checksum: str, block_data: bytes):
    payload_prefix = b"\x00\x00\x00\x00\x00"
    payload = payload_prefix + block_data
    payload_offset = len(binary)
    block_offset = payload_offset + len(payload_prefix)
    combined = binary + payload
    row = {
        "table_row_index": row_index,
        "key_index": key_index,
        "key_hex": f"{row_index + 100:032x}",
        "path": f"sc/test_{row_index}.sc",
        "checksum_u64": checksum,
        "payload_offset": payload_offset,
        "payload_size": len(payload),
        "payload_sha256": hashlib.sha256(payload).hexdigest(),
        "blocks": [{"block_index": 0, "offset": block_offset, "size": len(block_data), "padding_size": 4}],
    }
    return combined, row


class SwfTexturePayloadAuditTests(unittest.TestCase):
    def test_verifies_binary_provenance_and_common_payload_layout(self):
        binary, rows, values, tail_a, tail_b = make_fixture()
        audited, summary = MODULE.audit_records(
            binary,
            rows,
            values,
            [],
            expected_row_count=2,
        )
        self.assertEqual(summary["swf_texture_rows"], 2)
        self.assertEqual(summary["payloads_sha256_verified"], 2)
        self.assertEqual(summary["block_bounds_verified"], 2)
        self.assertEqual(summary["rows_with_exact_value_index_key"], 2)
        self.assertEqual(summary["rows_with_no_declared_path"], 2)
        self.assertEqual(summary["unique_prefix32_count"], 1)
        self.assertEqual(summary["unique_trailing16_fields"], 2)
        self.assertEqual(summary["trailing16_scdb_uuid_raw_matches"], 0)
        self.assertEqual(summary["trailing16_assetdata_value_matches"], 0)
        self.assertEqual([row["block0_trailing16_hex"] for row in audited], [tail_a, tail_b])
        self.assertTrue(all(row["mapping_status"] == "opaque_unmapped" for row in audited))

    def test_detects_raw_and_little_endian_uuid_shaped_candidates_without_mapping(self):
        binary, rows, values, tail_a, tail_b = make_fixture()
        le_uuid = MODULE.uuid_bytes_le_hex(tail_b)
        meta_rows = [
            {"uuid": uuid_text(tail_a)},
            {"uuid": uuid_text(le_uuid)},
        ]
        audited, summary = MODULE.audit_records(
            binary,
            rows,
            values,
            meta_rows,
            expected_row_count=2,
        )
        self.assertTrue(audited[0]["trailing16_scdb_uuid_raw_match"])
        self.assertTrue(audited[1]["trailing16_scdb_uuid_bytes_le_match"])
        self.assertEqual(summary["trailing16_scdb_uuid_raw_matches"], 1)
        self.assertEqual(summary["trailing16_scdb_uuid_bytes_le_matches"], 1)
        self.assertEqual(summary["mapping_status"], "opaque_unmapped")
        self.assertFalse(summary["runtime_mapping_created"])

    def test_detects_tail16_equal_to_an_unreferenced_assetdata_value(self):
        binary, rows, values, tail_a, _tail_b = make_fixture()
        values.append({
            "value_index": 99,
            "value_hex": tail_a,
            "value_type": "opaque_128_bit_key",
            "path": None,
        })
        audited, summary = MODULE.audit_records(
            binary,
            rows,
            values,
            [],
            expected_row_count=2,
        )
        self.assertTrue(audited[0]["trailing16_assetdata_value_match"])
        self.assertEqual(summary["trailing16_assetdata_value_matches"], 1)
        self.assertEqual(summary["mapping_status"], "opaque_unmapped")


    def test_cross_checks_swftable_without_any_candidate_links(self):
        binary, texture_rows, values, _tail_a, _tail_b = make_fixture()
        audited, summary = MODULE.audit_records(
            binary, texture_rows, values, [], expected_row_count=2
        )
        swf_block = b"Z" * 80
        binary, swf = append_swf_record(binary, 0, 100, "999", swf_block)
        cross_rows, cross_summary = MODULE.audit_swf_table_crosslinks(
            binary, [swf], texture_rows, audited, expected_swf_row_count=1
        )
        self.assertEqual(cross_summary["swf_table_rows"], 1)
        self.assertEqual(cross_summary["swf_payloads_sha256_verified"], 1)
        self.assertEqual(cross_summary["swf_texture_shared_key_index_pairs"], 0)
        self.assertEqual(cross_summary["swf_texture_shared_checksum_pairs"], 0)
        self.assertEqual(cross_summary["swf_payload_outer_key_match_pairs"], 0)
        self.assertEqual(cross_summary["swf_payload_trailing16_match_pairs"], 0)
        self.assertEqual(cross_rows[0]["swf_payload_outer_key_match_count"], 0)

    def test_detects_exact_texture_tokens_inside_swf_block(self):
        binary, texture_rows, values, tail_a, tail_b = make_fixture()
        audited, _ = MODULE.audit_records(
            binary, texture_rows, values, [], expected_row_count=2
        )
        token_payload = (
            b"START-"
            + bytes.fromhex(texture_rows[0]["key_hex"])
            + b"MIDDLE-"
            + bytes.fromhex(tail_b)
            + b"-END"
        )
        binary, swf = append_swf_record(binary, 0, 100, "999", token_payload)
        cross_rows, cross_summary = MODULE.audit_swf_table_crosslinks(
            binary, [swf], texture_rows, audited, expected_swf_row_count=1
        )
        self.assertEqual(cross_summary["swf_payload_outer_key_match_pairs"], 1)
        self.assertEqual(cross_summary["swf_payload_trailing16_match_pairs"], 1)
        self.assertEqual(cross_rows[0]["swf_payload_outer_key_match_count"], 1)
        self.assertEqual(cross_rows[0]["swf_payload_trailing16_match_count"], 0)
        self.assertEqual(cross_rows[1]["swf_payload_trailing16_match_count"], 1)

    def test_detects_exact_key_index_and_checksum_cross_table_pairs(self):
        binary, texture_rows, values, _tail_a, _tail_b = make_fixture()
        audited, _ = MODULE.audit_records(
            binary, texture_rows, values, [], expected_row_count=2
        )
        binary, swf = append_swf_record(binary, 0, texture_rows[1]["key_index"],
                                        texture_rows[1]["checksum_u64"], b"K" * 48)
        cross_rows, cross_summary = MODULE.audit_swf_table_crosslinks(
            binary, [swf], texture_rows, audited, expected_swf_row_count=1
        )
        self.assertEqual(cross_summary["swf_texture_shared_key_index_pairs"], 1)
        self.assertEqual(cross_summary["swf_texture_shared_checksum_pairs"], 1)
        self.assertEqual(cross_rows[1]["swf_key_index_match_count"], 1)
        self.assertEqual(cross_rows[1]["swf_checksum_exact_match_count"], 1)

    def test_rejects_index_key_mismatch(self):
        binary, rows, values, _tail_a, _tail_b = make_fixture()
        values[1]["value_hex"] = "c" * 32
        with self.assertRaises(MODULE.AuditError):
            MODULE.audit_records(binary, rows, values, [], expected_row_count=2)

    def test_rejects_block_outside_payload(self):
        binary, rows, values, _tail_a, _tail_b = make_fixture()
        rows[1]["blocks"][0]["offset"] = len(binary) + 1
        with self.assertRaises(MODULE.AuditError):
            MODULE.audit_records(binary, rows, values, [], expected_row_count=2)

    def test_rejects_payload_hash_mismatch(self):
        binary, rows, values, _tail_a, _tail_b = make_fixture()
        rows[0]["payload_sha256"] = "0" * 64
        with self.assertRaises(MODULE.AuditError):
            MODULE.audit_records(binary, rows, values, [], expected_row_count=2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
