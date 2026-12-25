#!/usr/bin/env python3
"""Audit the opaque SWF-texture SCINDEX payload block layout without guessing its schema."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ASSETDATA_RELATIVE = Path("scindex-catalog") / "data__assetdata.multitable"
BINARY_RELATIVE = Path("binary-indexes") / "data__assetdata.scindex.bin"
OUTPUT_COLUMNS = [
    "table_row_index",
    "key_index",
    "outer_key_hex",
    "source_path",
    "checksum_u64",
    "payload_offset",
    "payload_size",
    "payload_sha256",
    "block_count",
    "block0_offset",
    "block0_size",
    "block0_sha256",
    "block0_prefix32_hex",
    "block0_trailing16_hex",
    "value_key_exact",
    "value_path_exact",
    "outer_key_scdb_uuid_raw_match",
    "outer_key_scdb_uuid_bytes_le_match",
    "outer_key_assetdata_value_match",
    "trailing16_scdb_uuid_raw_match",
    "trailing16_scdb_uuid_bytes_le_match",
    "trailing16_assetdata_value_match",
    "trailing16_outer_key_match",
    "swf_key_index_match_count",
    "swf_checksum_exact_match_count",
    "swf_payload_outer_key_match_count",
    "swf_payload_trailing16_match_count",
    "mapping_status",
]


class AuditError(RuntimeError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AuditError(message)


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise AuditError(f"Cannot read JSON {path}: {error}") from error
    require(isinstance(value, dict), f"Expected JSON object: {path}")
    return value


def read_chunks(root: Path, specs: list[dict[str, Any]], list_key: str) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for spec in specs:
        relative = str(spec.get("path") or "")
        require(bool(relative), f"Chunk manifest entry has no path: {spec}")
        path = (root / relative).resolve()
        try:
            path.relative_to(root.resolve())
        except ValueError as error:
            raise AuditError(f"Chunk path escapes data root: {relative}") from error
        payload = read_json(path)
        records = payload.get(list_key)
        require(isinstance(records, list), f"{relative} has no {list_key} list")
        result.extend(records)
    return result


def normalize_hex(value: str) -> str:
    return str(value or "").strip().lower().replace("-", "").replace("{", "").replace("}", "")


def uuid_bytes_le_hex(value: str) -> str:
    """Convert a 16-byte hex token as if it were UUID.bytes_le into canonical UUID hex."""
    raw = normalize_hex(value)
    if len(raw) != 32:
        return ""
    return raw[6:8] + raw[4:6] + raw[0:4] + raw[8:]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()



def audit_swf_table_crosslinks(
    binary: bytes,
    swf_rows: list[dict[str, Any]],
    texture_rows: list[dict[str, Any]],
    texture_audit_rows: list[dict[str, Any]],
    *,
    expected_swf_row_count: int | None = 803,
) -> tuple[dict[int, dict[str, int]], dict[str, Any]]:
    """Check exact key-index/checksum and embedded 16-byte token references in SWF blocks."""
    if expected_swf_row_count is not None:
        require(len(swf_rows) == expected_swf_row_count,
                f"Expected {expected_swf_row_count} SWF rows, found {len(swf_rows)}")
    require(len(texture_rows) == len(texture_audit_rows),
            "Texture source/audit row counts differ")

    texture_by_key_index: dict[int, set[int]] = {}
    texture_by_checksum: dict[str, set[int]] = {}
    token_index: dict[bytes, list[tuple[int, str]]] = {}
    for source, audited in zip(texture_rows, texture_audit_rows):
        texture_row_index = int(source["table_row_index"])
        key_index = int(source["key_index"])
        texture_by_key_index.setdefault(key_index, set()).add(texture_row_index)
        checksum = str(source.get("checksum_u64") or "")
        texture_by_checksum.setdefault(checksum, set()).add(texture_row_index)
        outer = bytes.fromhex(normalize_hex(source["key_hex"]))
        trailing = bytes.fromhex(normalize_hex(audited["block0_trailing16_hex"]))
        require(len(outer) == 16 and len(trailing) == 16,
                f"Texture row {texture_row_index}: expected 16-byte candidate tokens")
        token_index.setdefault(outer, []).append((texture_row_index, "outer"))
        token_index.setdefault(trailing, []).append((texture_row_index, "trailing16"))

    output = {
        int(row["table_row_index"]): {
            "swf_key_index_match_count": 0,
            "swf_checksum_exact_match_count": 0,
            "swf_payload_outer_key_match_count": 0,
            "swf_payload_trailing16_match_count": 0,
        }
        for row in texture_rows
    }
    swf_key_indices: set[int] = set()
    swf_checksums: set[str] = set()
    swf_row_indices: set[int] = set()
    swf_paths_present = 0
    swf_payload_hashes_verified = 0
    swf_block_bounds_verified = 0
    swf_records_with_outer: set[int] = set()
    swf_records_with_trailing: set[int] = set()
    swf_records_with_any: set[int] = set()

    for row in swf_rows:
        context = f"SWF row {row.get('table_row_index')}"
        try:
            row_index = int(row["table_row_index"])
            key_index = int(row["key_index"])
            payload_offset = int(row["payload_offset"])
            payload_size = int(row["payload_size"])
        except (KeyError, TypeError, ValueError) as error:
            raise AuditError(f"{context}: missing/invalid numeric fields") from error
        require(row_index not in swf_row_indices, f"{context}: duplicate row index")
        swf_row_indices.add(row_index)
        require(key_index not in swf_key_indices, f"{context}: duplicate key index")
        swf_key_indices.add(key_index)
        checksum = str(row.get("checksum_u64") or "")
        require(bool(checksum) and checksum not in swf_checksums,
                f"{context}: empty or duplicate checksum")
        swf_checksums.add(checksum)
        if row.get("path"):
            swf_paths_present += 1

        require(payload_offset >= 0 and payload_size > 0
                and payload_offset + payload_size <= len(binary),
                f"{context}: invalid payload bounds")
        payload = binary[payload_offset:payload_offset + payload_size]
        require(sha256(payload) == str(row.get("payload_sha256") or "").lower(),
                f"{context}: payload SHA-256 mismatch")
        swf_payload_hashes_verified += 1

        blocks = row.get("blocks")
        require(isinstance(blocks, list) and bool(blocks),
                f"{context}: missing data block list")
        matched_tokens: set[tuple[int, str]] = set()
        for block in blocks:
            try:
                block_offset = int(block["offset"])
                block_size = int(block["size"])
            except (KeyError, TypeError, ValueError) as error:
                raise AuditError(f"{context}: invalid block coordinates") from error
            require(payload_offset <= block_offset
                    and block_offset + block_size <= payload_offset + payload_size,
                    f"{context}: block lies outside row payload")
            block_data = binary[block_offset:block_offset + block_size]
            require(len(block_data) == block_size, f"{context}: truncated block")
            swf_block_bounds_verified += 1
            for offset in range(max(0, len(block_data) - 15)):
                token_matches = token_index.get(block_data[offset:offset + 16])
                if token_matches:
                    matched_tokens.update(token_matches)

        for texture_row_index in texture_by_key_index.get(key_index, set()):
            output[texture_row_index]["swf_key_index_match_count"] += 1
        for texture_row_index in texture_by_checksum.get(checksum, set()):
            output[texture_row_index]["swf_checksum_exact_match_count"] += 1
        for texture_row_index, token_type in matched_tokens:
            field = (
                "swf_payload_outer_key_match_count"
                if token_type == "outer"
                else "swf_payload_trailing16_match_count"
            )
            output[texture_row_index][field] += 1
            swf_records_with_any.add(row_index)
            if token_type == "outer":
                swf_records_with_outer.add(row_index)
            else:
                swf_records_with_trailing.add(row_index)

    shared_key_pairs = sum(x["swf_key_index_match_count"] for x in output.values())
    shared_checksum_pairs = sum(x["swf_checksum_exact_match_count"] for x in output.values())
    outer_payload_pairs = sum(x["swf_payload_outer_key_match_count"] for x in output.values())
    trailing_payload_pairs = sum(x["swf_payload_trailing16_match_count"] for x in output.values())
    summary = {
        "swf_table_rows": len(swf_rows),
        "swf_paths_present": swf_paths_present,
        "swf_unique_key_indices": len(swf_key_indices),
        "swf_unique_checksums": len(swf_checksums),
        "swf_payloads_sha256_verified": swf_payload_hashes_verified,
        "swf_block_bounds_verified": swf_block_bounds_verified,
        "swf_texture_shared_key_index_pairs": shared_key_pairs,
        "swf_texture_shared_checksum_pairs": shared_checksum_pairs,
        "swf_payload_outer_key_match_pairs": outer_payload_pairs,
        "swf_payload_trailing16_match_pairs": trailing_payload_pairs,
        "swf_records_containing_texture_outer_keys": len(swf_records_with_outer),
        "swf_records_containing_texture_trailing16_fields": len(swf_records_with_trailing),
        "swf_records_containing_any_texture_candidate_token": len(swf_records_with_any),
    }
    return output, summary

def audit_records(
    binary: bytes,
    rows: list[dict[str, Any]],
    values: list[dict[str, Any]],
    meta_rows: list[dict[str, Any]],
    *,
    expected_row_count: int | None = 781,
    swf_rows: list[dict[str, Any]] | None = None,
    expected_swf_row_count: int | None = 803,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if expected_row_count is not None:
        require(len(rows) == expected_row_count,
                f"Expected {expected_row_count} SWF-texture rows, found {len(rows)}")

    values_by_index: dict[int, dict[str, Any]] = {}
    all_value_hex: set[str] = set()
    for value in values:
        try:
            index = int(value["value_index"])
        except (KeyError, TypeError, ValueError) as error:
            raise AuditError(f"Invalid SCINDEX value index: {value}") from error
        require(index not in values_by_index, f"Duplicate SCINDEX value index {index}")
        values_by_index[index] = value
        key_hex = normalize_hex(value.get("value_hex"))
        if key_hex:
            all_value_hex.add(key_hex)

    scdb_uuid_hex = {
        normalize_hex(meta.get("uuid"))
        for meta in meta_rows
        if normalize_hex(meta.get("uuid"))
    }
    scdb_uuid_bytes_le_hex = {uuid_bytes_le_hex(value) for value in scdb_uuid_hex}
    scdb_uuid_bytes_le_hex.discard("")

    outer_keys = [normalize_hex(row.get("key_hex")) for row in rows]
    require(all(len(key) == 32 for key in outer_keys),
            "Every SWF-texture outer key must be exactly 16 bytes")
    require(len(set(outer_keys)) == len(outer_keys),
            "Duplicate SWF-texture outer keys found")

    output: list[dict[str, Any]] = []
    prefix_counts: Counter[str] = Counter()
    payload_sizes: Counter[str] = Counter()
    block_counts: Counter[str] = Counter()
    block_sizes: Counter[str] = Counter()
    payload_hashes: set[str] = set()
    checksums: set[str] = set()
    key_indices: set[int] = set()
    trailing_values: list[str] = []
    path_null_rows = 0
    value_key_exact_count = 0
    value_path_exact_count = 0
    payload_verified_count = 0
    block_bounds_verified_count = 0

    for row in rows:
        context = f"swf-texture row {row.get('table_row_index')}"
        try:
            row_index = int(row["table_row_index"])
            key_index = int(row["key_index"])
            payload_offset = int(row["payload_offset"])
            payload_size = int(row["payload_size"])
        except (KeyError, TypeError, ValueError) as error:
            raise AuditError(f"{context}: missing/invalid numeric fields") from error

        require(key_index in values_by_index, f"{context}: key index {key_index} has no value row")
        value = values_by_index[key_index]
        outer_key = normalize_hex(row.get("key_hex"))
        value_key = normalize_hex(value.get("value_hex"))
        value_key_exact = bool(outer_key and outer_key == value_key)
        require(value_key_exact, f"{context}: outer key does not match its indexed 16-byte value")
        value_key_exact_count += 1

        source_path = row.get("path")
        value_path = value.get("path")
        value_path_exact = source_path == value_path
        require(value_path_exact, f"{context}: row path and indexed value path disagree")
        if source_path is None:
            path_null_rows += 1
        value_path_exact_count += int(value_path_exact)

        require(payload_offset >= 0 and payload_size > 0,
                f"{context}: invalid payload offset/size")
        payload_end = payload_offset + payload_size
        require(payload_end <= len(binary),
                f"{context}: payload extends past SCINDEX binary")
        payload = binary[payload_offset:payload_end]
        payload_hash = sha256(payload)
        require(payload_hash == str(row.get("payload_sha256") or "").lower(),
                f"{context}: payload SHA-256 mismatch")
        payload_verified_count += 1

        blocks = row.get("blocks")
        require(isinstance(blocks, list) and len(blocks) == 1,
                f"{context}: expected exactly one data block, found {len(blocks) if isinstance(blocks, list) else 'invalid'}")
        block = blocks[0]
        try:
            block_offset = int(block["offset"])
            block_size = int(block["size"])
        except (KeyError, TypeError, ValueError) as error:
            raise AuditError(f"{context}: invalid first block coordinates") from error
        require(payload_offset <= block_offset and block_offset + block_size <= payload_end,
                f"{context}: data block is outside its row payload")
        block_data = binary[block_offset:block_offset + block_size]
        require(len(block_data) == block_size and block_size >= 16,
                f"{context}: incomplete block or block too short")
        block_bounds_verified_count += 1

        prefix32 = block_data[:-16]
        trailing16 = block_data[-16:]
        prefix_hex = prefix32.hex()
        trailing_hex = trailing16.hex()
        prefix_counts[prefix_hex] += 1
        payload_sizes[str(payload_size)] += 1
        block_counts[str(len(blocks))] += 1
        block_sizes[str(block_size)] += 1
        payload_hashes.add(payload_hash)
        checksum = str(row.get("checksum_u64") or "")
        checksums.add(checksum)
        key_indices.add(key_index)
        trailing_values.append(trailing_hex)

        outer_uuid_raw = outer_key in scdb_uuid_hex
        outer_uuid_le = uuid_bytes_le_hex(outer_key) in scdb_uuid_hex
        trailing_uuid_raw = trailing_hex in scdb_uuid_hex
        trailing_uuid_le = uuid_bytes_le_hex(trailing_hex) in scdb_uuid_hex
        outer_value_match = outer_key in all_value_hex
        trailing_value_match = trailing_hex in all_value_hex
        trailing_outer_match = trailing_hex in set(outer_keys)

        output.append({
            "table_row_index": row_index,
            "key_index": key_index,
            "outer_key_hex": outer_key,
            "source_path": "" if source_path is None else str(source_path),
            "checksum_u64": checksum,
            "payload_offset": payload_offset,
            "payload_size": payload_size,
            "payload_sha256": payload_hash,
            "block_count": len(blocks),
            "block0_offset": block_offset,
            "block0_size": block_size,
            "block0_sha256": sha256(block_data),
            "block0_prefix32_hex": prefix_hex,
            "block0_trailing16_hex": trailing_hex,
            "value_key_exact": value_key_exact,
            "value_path_exact": value_path_exact,
            "outer_key_scdb_uuid_raw_match": outer_uuid_raw,
            "outer_key_scdb_uuid_bytes_le_match": outer_uuid_le,
            "outer_key_assetdata_value_match": outer_value_match,
            "trailing16_scdb_uuid_raw_match": trailing_uuid_raw,
            "trailing16_scdb_uuid_bytes_le_match": trailing_uuid_le,
            "trailing16_assetdata_value_match": trailing_value_match,
            "trailing16_outer_key_match": trailing_outer_match,
            "mapping_status": "opaque_unmapped",
        })

    trailing_set = set(trailing_values)
    swf_crosslink_rows: dict[int, dict[str, int]] = {}
    swf_crosslink_summary: dict[str, Any] = {}
    if swf_rows is not None:
        swf_crosslink_rows, swf_crosslink_summary = audit_swf_table_crosslinks(
            binary, swf_rows, rows, output,
            expected_swf_row_count=expected_swf_row_count,
        )
        for audited in output:
            audited.update(swf_crosslink_rows[int(audited["table_row_index"])])
    summary = {
        "source_binary": BINARY_RELATIVE.as_posix(),
        "source_binary_bytes": len(binary),
        "source_binary_sha256": sha256(binary),
        "swf_texture_rows": len(rows),
        "scindex_value_rows": len(values),
        "assets_scdb_meta_rows": len(meta_rows),
        "assets_scdb_unique_uuids": len(scdb_uuid_hex),
        "unique_outer_keys": len(set(outer_keys)),
        "unique_key_indices": len(key_indices),
        "unique_payload_sha256": len(payload_hashes),
        "unique_checksum_u64": len(checksums),
        "payloads_sha256_verified": payload_verified_count,
        "block_bounds_verified": block_bounds_verified_count,
        "rows_with_exact_value_index_key": value_key_exact_count,
        "rows_with_exact_value_index_path": value_path_exact_count,
        "rows_with_no_declared_path": path_null_rows,
        "block_count_distribution": dict(sorted(block_counts.items())),
        "block_size_distribution": dict(sorted(block_sizes.items())),
        "payload_size_distribution": dict(sorted(payload_sizes.items())),
        "unique_prefix32_count": len(prefix_counts),
        "prefix32_row_counts": dict(sorted(prefix_counts.items())),
        "unique_trailing16_fields": len(trailing_set),
        "outer_key_scdb_uuid_raw_matches": sum(r["outer_key_scdb_uuid_raw_match"] for r in output),
        "outer_key_scdb_uuid_bytes_le_matches": sum(r["outer_key_scdb_uuid_bytes_le_match"] for r in output),
        "outer_key_assetdata_value_matches": sum(r["outer_key_assetdata_value_match"] for r in output),
        "trailing16_scdb_uuid_raw_matches": sum(r["trailing16_scdb_uuid_raw_match"] for r in output),
        "trailing16_scdb_uuid_bytes_le_matches": sum(r["trailing16_scdb_uuid_bytes_le_match"] for r in output),
        "trailing16_assetdata_value_matches": sum(r["trailing16_assetdata_value_match"] for r in output),
        "trailing16_outer_key_matches": sum(r["trailing16_outer_key_match"] for r in output),
        "mapping_status": "opaque_unmapped",
        "runtime_mapping_created": False,
        "source_binary_modified": False,
        **swf_crosslink_summary,
    }
    return output, summary


def load_catalog(version_root: Path) -> tuple[bytes, list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    data_root = version_root / ASSETDATA_RELATIVE
    manifest = read_json(data_root / "manifest.json")
    binary_path = version_root / BINARY_RELATIVE
    try:
        binary = binary_path.read_bytes()
    except OSError as error:
        raise AuditError(f"Cannot read SCINDEX source binary {binary_path}: {error}") from error
    require(len(binary) == int(manifest.get("binary_bytes", -1)),
            "SCINDEX source binary size differs from its manifest")
    require(sha256(binary) == str(manifest.get("binary_sha256") or "").lower(),
            "SCINDEX source binary SHA-256 differs from its manifest")

    texture_spec = next(
        (table for table in manifest.get("tables", []) if table.get("table_name") == "swf-texture"),
        None,
    )
    require(texture_spec is not None, "SCINDEX multitable manifest has no swf-texture table")
    rows = read_chunks(data_root, texture_spec.get("chunks", []), "rows")
    require(len(rows) == int(texture_spec.get("row_count", -1)),
            "SWF-texture decoded rows differ from their manifest count")
    values = read_chunks(data_root, manifest.get("value_chunks", []), "values")
    require(len(values) == int(manifest.get("value_count", -1)),
            "SCINDEX decoded value rows differ from their manifest count")
    swf_spec = next(
        (table for table in manifest.get("tables", []) if table.get("table_name") == "swf"),
        None,
    )
    require(swf_spec is not None, "SCINDEX multitable manifest has no swf table")
    swf_rows = read_chunks(data_root, swf_spec.get("chunks", []), "rows")
    require(len(swf_rows) == int(swf_spec.get("row_count", -1)),
            "SWF decoded rows differ from their manifest count")

    meta_manifest = read_json(version_root / "assets-scdb" / "tables-manifest.json")
    meta_spec = next(
        (table for table in meta_manifest.get("tables", []) if table.get("name") == "meta"),
        None,
    )
    require(meta_spec is not None, "assets.scdb manifest has no meta table")
    meta_rows = read_chunks(version_root, meta_spec.get("row_chunks", []), "rows")
    require(len(meta_rows) == int(meta_spec.get("row_count", -1)),
            "assets.scdb meta rows differ from their manifest count")
    return binary, rows, swf_rows, values, meta_rows, manifest


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=OUTPUT_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version-root", type=Path, required=True)
    parser.add_argument("--output-csv", type=Path, required=True)
    parser.add_argument("--summary-json", type=Path, required=True)
    parser.add_argument("--expected-rows", type=int, default=781)
    args = parser.parse_args()
    try:
        binary, rows, swf_rows, values, meta_rows, manifest = load_catalog(args.version_root)
        audited, summary = audit_records(
            binary, rows, values, meta_rows, expected_row_count=args.expected_rows,
            swf_rows=swf_rows,
        )
        summary["catalog_fingerprint_hex"] = manifest.get("fingerprint_hex")
        summary["source_manifest_sha256"] = sha256(
            (args.version_root / ASSETDATA_RELATIVE / "manifest.json").read_bytes()
        )
        write_csv(args.output_csv, audited)
        args.summary_json.parent.mkdir(parents=True, exist_ok=True)
        args.summary_json.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except (AuditError, OSError, ValueError, KeyError) as error:
        print(f"SWF-TEXTURE PAYLOAD FIELD AUDIT FAILED: {error}", file=sys.stderr)
        return 1
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
