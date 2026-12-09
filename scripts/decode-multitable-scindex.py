#!/usr/bin/env python3
"""Decode the multi-table SCINDEX layout used by data/assetdata.scindex.

This decoder is additive: it preserves the original binary, writes a versioned
metadata index, and records the legacy single-table decoder result instead of
discarding it. Unknown 16-byte keys remain opaque values; they are not guessed
to be GlobalID, UUID, or another namespace.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Any


CHUNK_SIZE = 1000
VALUE_CHUNK_SIZE = 5000
EXPECTED_SOURCE = "data/assetdata.scindex"


class DecodeError(ValueError):
    pass


class Reader:
    def __init__(self, data: bytes, label: str):
        self.data = data
        self.label = label
        self.position = 0

    def take(self, size: int) -> tuple[bytes, int]:
        start = self.position
        if size < 0 or start + size > len(self.data):
            raise DecodeError(
                f"{self.label}: expected {size} bytes at offset {start}; "
                f"input size is {len(self.data)}"
            )
        self.position += size
        return self.data[start:self.position], start

    def u8(self) -> int:
        raw, _ = self.take(1)
        return raw[0]

    def u16(self) -> int:
        raw, _ = self.take(2)
        return struct.unpack("<H", raw)[0]

    def u32(self) -> int:
        raw, _ = self.take(4)
        return struct.unpack("<I", raw)[0]

    def u64(self) -> int:
        raw, _ = self.take(8)
        return struct.unpack("<Q", raw)[0]

    def sized_bytes(self) -> tuple[bytes, int]:
        size = self.u32()
        return self.take(size)

    def sized_text(self) -> tuple[str, int, int]:
        raw, offset = self.sized_bytes()
        try:
            return raw.decode("utf-8"), offset, len(raw)
        except UnicodeDecodeError as error:
            raise DecodeError(
                f"{self.label}: invalid UTF-8 at offset {offset}"
            ) from error

    def finish(self) -> None:
        if self.position != len(self.data):
            raise DecodeError(
                f"{self.label}: {len(self.data) - self.position} trailing bytes "
                f"at offset {self.position}"
            )


@dataclass(frozen=True)
class ValueEntry:
    index: int
    raw: bytes
    path: str | None


@dataclass(frozen=True)
class Block:
    index: int
    offset: int
    size: int
    padding_size: int


@dataclass(frozen=True)
class Row:
    table_name: str
    row_index: int
    key_index: int
    checksum: int
    payload_offset: int
    payload_size: int
    payload_sha256: str
    blocks: tuple[Block, ...]
    decoded_metadata: dict[str, Any] | None


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def split_row_blocks(payload: bytes, absolute_offset: int, context: str) -> tuple[Block, ...]:
    if not payload:
        raise DecodeError(f"{context}: empty row payload")
    padding_size = payload[0]
    position = 1
    if position + padding_size > len(payload):
        raise DecodeError(f"{context}: row padding exceeds payload")
    padding = payload[position:position + padding_size]
    if any(padding):
        raise DecodeError(f"{context}: row padding contains non-zero bytes")
    position += padding_size

    result: list[Block] = []
    while position < len(payload):
        if position + 4 > len(payload):
            raise DecodeError(f"{context}: truncated block header at {position}")
        header = struct.unpack_from("<I", payload, position)[0]
        position += 4
        size = header & 0x00FFFFFF
        flags = header & 0x0F000000
        block_padding = header >> 28
        if flags:
            raise DecodeError(
                f"{context}: unsupported block header flags {header:#010x}"
            )
        if position + block_padding + size > len(payload):
            raise DecodeError(
                f"{context}: block at {position} exceeds row payload "
                f"(size={size}, padding={block_padding})"
            )
        pad = payload[position:position + block_padding]
        if any(pad):
            raise DecodeError(f"{context}: block padding contains non-zero bytes")
        position += block_padding
        result.append(
            Block(
                index=len(result),
                offset=absolute_offset + position,
                size=size,
                padding_size=block_padding,
            )
        )
        position += size

    if not result:
        raise DecodeError(f"{context}: row has no data blocks")
    return tuple(result)


class FlatBufferView:
    """Small bounds-checked FlatBuffer reader for known movie-clip fields only."""

    def __init__(self, data: bytes, context: str):
        self.data = data
        self.context = context
        if len(data) < 8:
            raise DecodeError(f"{context}: FlatBuffer block is too short")
        self.root = self._u32_at(0)
        if self.root + 4 > len(data):
            raise DecodeError(f"{context}: root table offset is out of bounds")
        distance = self._i32_at(self.root)
        if distance <= 0 or distance > self.root:
            raise DecodeError(f"{context}: invalid vtable distance")
        self.vtable = self.root - distance
        self.vtable_size = self._u16_at(self.vtable)
        self.object_size = self._u16_at(self.vtable + 2)
        if self.vtable_size < 4 or self.vtable + self.vtable_size > len(data):
            raise DecodeError(f"{context}: invalid vtable size")
        if self.object_size < 4 or self.root + self.object_size > len(data):
            raise DecodeError(f"{context}: invalid object size")

    def _require(self, offset: int, size: int) -> None:
        if offset < 0 or offset + size > len(self.data):
            raise DecodeError(f"{self.context}: expected {size} bytes at {offset}")

    def _u16_at(self, offset: int) -> int:
        self._require(offset, 2)
        return struct.unpack_from("<H", self.data, offset)[0]

    def _u32_at(self, offset: int) -> int:
        self._require(offset, 4)
        return struct.unpack_from("<I", self.data, offset)[0]

    def _i32_at(self, offset: int) -> int:
        self._require(offset, 4)
        return struct.unpack_from("<i", self.data, offset)[0]

    def field_address(self, slot: int) -> int | None:
        entry = self.vtable + 4 + slot * 2
        if entry + 2 > self.vtable + self.vtable_size:
            return None
        relative = self._u16_at(entry)
        if relative == 0:
            return None
        if relative >= self.object_size:
            raise DecodeError(f"{self.context}: field {slot} is outside object")
        return self.root + relative

    def uint32(self, slot: int, default: int = 0xFFFFFFFF) -> int:
        address = self.field_address(slot)
        return default if address is None else self._u32_at(address)

    def string(self, slot: int) -> str | None:
        address = self.field_address(slot)
        if address is None:
            return None
        target = address + self._u32_at(address)
        length = self._u32_at(target)
        self._require(target + 4, length)
        try:
            return self.data[target + 4:target + 4 + length].decode("utf-8")
        except UnicodeDecodeError as error:
            raise DecodeError(f"{self.context}: field {slot} is not UTF-8") from error


def parse_scindex(data: bytes, label: str) -> tuple[dict[str, Any], list[ValueEntry], list[dict[str, Any]]]:
    reader = Reader(data, label)
    version = reader.u32()
    if version != 1:
        raise DecodeError(f"{label}: unsupported SCINDEX version {version}")
    fingerprint, _ = reader.take(16)
    declared_row_count = reader.u32()
    value_count = reader.u32()

    values_raw: list[bytes] = []
    for _ in range(value_count):
        raw, _ = reader.take(16)
        values_raw.append(raw)

    values: list[ValueEntry] = []
    for index, raw in enumerate(values_raw):
        flag = reader.u8()
        if flag not in (0, 1):
            raise DecodeError(f"{label}: invalid path flag {flag} at value {index}")
        path = reader.sized_text()[0] if flag else None
        values.append(ValueEntry(index=index, raw=raw, path=path))

    table_count = reader.u32()
    tables: list[dict[str, Any]] = []
    total_rows = 0
    for _ in range(table_count):
        table_name = reader.sized_text()[0]
        row_count = reader.u32()
        total_rows += row_count
        rows: list[Row] = []
        for row_index in range(row_count):
            key_index = reader.u32()
            checksum = reader.u64()
            payload_size = reader.u32()
            payload, payload_offset = reader.take(payload_size)
            if key_index >= value_count:
                raise DecodeError(
                    f"{label}: {table_name} row {row_index} key index "
                    f"{key_index} is outside {value_count} values"
                )
            blocks = split_row_blocks(
                payload, payload_offset, f"{label}:{table_name}:{row_index}"
            )
            metadata: dict[str, Any] | None = None
            if table_name == "movie-clip":
                if len(blocks) != 1:
                    metadata = {
                        "decode_status": "preserved_unparsed",
                        "decode_error": f"expected 1 data block, found {len(blocks)}",
                    }
                else:
                    try:
                        block = blocks[0]
                        block_data = data[block.offset:block.offset + block.size]
                        view = FlatBufferView(block_data, f"{label}:movie-clip:{row_index}")
                        swf_index = view.uint32(0)
                        export_name = view.string(1)
                        metadata = {
                            "decode_status": "decoded_fields",
                            "swf_value_index": swf_index,
                            "swf_path": (
                                values[swf_index].path
                                if swf_index != 0xFFFFFFFF and swf_index < len(values)
                                else None
                            ),
                            "export_name": export_name,
                        }
                    except DecodeError as error:
                        metadata = {
                            "decode_status": "preserved_unparsed",
                            "decode_error": str(error),
                        }
            rows.append(
                Row(
                    table_name=table_name,
                    row_index=row_index,
                    key_index=key_index,
                    checksum=checksum,
                    payload_offset=payload_offset,
                    payload_size=payload_size,
                    payload_sha256=sha256(payload),
                    blocks=blocks,
                    decoded_metadata=metadata,
                )
            )
        tables.append({"table_name": table_name, "row_count": row_count, "rows": rows})

    reader.finish()
    if total_rows != declared_row_count:
        raise DecodeError(
            f"{label}: header declares {declared_row_count} rows, "
            f"but tables contain {total_rows}"
        )
    header = {
        "format": "SCINDEX-v1-multitable",
        "version": version,
        "fingerprint_hex": fingerprint.hex(),
        "declared_row_count": declared_row_count,
        "value_count": value_count,
        "table_count": table_count,
        "parsed_row_count": total_rows,
        "binary_bytes": len(data),
        "binary_sha256": sha256(data),
    }
    return header, values, tables


def safe_name(name: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9_.-]+", "_", name).strip("._")
    return clean or "unnamed"


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def write_chunks(output_root: Path, values: list[ValueEntry], tables: list[dict[str, Any]]) -> dict[str, Any]:
    values_dir = output_root / "values"
    value_chunks = []
    for offset in range(0, len(values), VALUE_CHUNK_SIZE):
        part = values[offset:offset + VALUE_CHUNK_SIZE]
        number = offset // VALUE_CHUNK_SIZE + 1
        path = f"values/part-{number:04d}.json"
        write_json(
            output_root / path,
            {
                "first_value_index": offset,
                "value_count": len(part),
                "values": [
                    {
                        "value_index": item.index,
                        "value_hex": item.raw.hex(),
                        "value_type": "opaque_128_bit_key",
                        "path": item.path,
                        "path_status": "present" if item.path else "not_declared",
                    }
                    for item in part
                ],
            },
        )
        value_chunks.append({"path": path, "value_count": len(part)})

    table_manifests = []
    total_movie_clip_dependencies = 0
    for table in tables:
        table_name = table["table_name"]
        table_dir_name = safe_name(table_name)
        rows: list[Row] = table["rows"]
        chunks = []
        for offset in range(0, len(rows), CHUNK_SIZE):
            part = rows[offset:offset + CHUNK_SIZE]
            number = offset // CHUNK_SIZE + 1
            relative_path = f"tables/{table_dir_name}/part-{number:04d}.json"
            records = []
            for row in part:
                metadata = row.decoded_metadata
                records.append(
                    {
                        "table_name": row.table_name,
                        "table_row_index": row.row_index,
                        "key_index": row.key_index,
                        "key_type": "opaque_128_bit_key",
                        "key_hex": VALUES_CACHE[row.key_index].raw.hex(),
                        "path": VALUES_CACHE[row.key_index].path,
                        "checksum_u64": str(row.checksum),
                        "payload_offset": row.payload_offset,
                        "payload_size": row.payload_size,
                        "payload_sha256": row.payload_sha256,
                        "blocks": [
                            {
                                "block_index": block.index,
                                "offset": block.offset,
                                "size": block.size,
                                "padding_size": block.padding_size,
                            }
                            for block in row.blocks
                        ],
                        "decoded_metadata": metadata,
                    }
                )
                if metadata is not None:
                    total_movie_clip_dependencies += 1
            write_json(
                output_root / relative_path,
                {
                    "table_name": table_name,
                    "first_table_row_index": part[0].row_index,
                    "row_count": len(records),
                    "rows": records,
                },
            )
            chunks.append({"path": relative_path, "row_count": len(records)})

        table_manifests.append(
            {
                "table_name": table_name,
                "row_count": table["row_count"],
                "chunk_count": len(chunks),
                "chunks": chunks,
            }
        )

    return {
        "value_chunk_size": VALUE_CHUNK_SIZE,
        "value_chunks": value_chunks,
        "tables": table_manifests,
        "movie_clip_metadata_records": total_movie_clip_dependencies,
    }


def update_parent_manifests(version_root: Path, output_key: str, header: dict[str, Any], table_manifests: list[dict[str, Any]]) -> None:
    scindex_manifest_path = version_root / "scindex-catalog" / "manifest.json"
    binary_manifest_path = version_root / "binary-indexes.json"
    coverage_path = version_root / "coverage.json"

    scindex_manifest = json.loads(scindex_manifest_path.read_text(encoding="utf-8"))
    source = EXPECTED_SOURCE
    outcome = next(
        (item for item in scindex_manifest.get("outcomes", []) if item.get("source_file") == source),
        None,
    )
    if outcome is None:
        raise DecodeError(f"{scindex_manifest_path}: missing outcome for {source}")
    legacy_status = outcome.get("status")
    legacy_error = outcome.get("error")
    outcome["legacy_parser_status"] = legacy_status
    if legacy_error:
        outcome["legacy_parser_error"] = legacy_error
    outcome["status"] = "decoded_multitable"
    outcome["decoder"] = "scripts/decode-multitable-scindex.py"
    outcome["output_key"] = output_key
    outcome["row_count"] = header["parsed_row_count"]
    outcome["table_count"] = header["table_count"]
    outcome["table_names"] = [item["table_name"] for item in table_manifests]
    scindex_manifest["decoded_indexes"] = int(scindex_manifest.get("decoded_indexes", 0)) + 1
    scindex_manifest["failed_indexes"] = max(0, int(scindex_manifest.get("failed_indexes", 0)) - 1)
    scindex_manifest["parsed_row_count"] = int(scindex_manifest.get("parsed_row_count", 0)) + header["parsed_row_count"]
    scindex_manifest["rows_without_global_id"] = int(scindex_manifest.get("rows_without_global_id", 0)) + header["parsed_row_count"]
    scindex_manifest["multitable_decoded_count"] = int(scindex_manifest.get("multitable_decoded_count", 0)) + 1
    scindex_manifest["multitable_row_count"] = int(scindex_manifest.get("multitable_row_count", 0)) + header["parsed_row_count"]
    scindex_manifest["multitable_tables"] = [
        {"source_file": source, "table_name": item["table_name"], "row_count": item["row_count"]}
        for item in table_manifests
    ]
    scindex_manifest.setdefault("parser_history", []).append(
        {
            "source_file": source,
            "legacy_decoder": "Enjoyop2/SC_INDEX_TOOL@90718b8d8461d9617fc1e37dd0b6232bb9631f61",
            "legacy_status": legacy_status,
            "legacy_error": legacy_error,
            "resolved_by": "scripts/decode-multitable-scindex.py",
            "resolved_status": "decoded_multitable",
            "binary_sha256": header["binary_sha256"],
        }
    )
    write_json(scindex_manifest_path, scindex_manifest)

    binary_manifest = json.loads(binary_manifest_path.read_text(encoding="utf-8"))
    binary_item = next(
        (item for item in binary_manifest.get("indexes", []) if item.get("source_file") == source),
        None,
    )
    if binary_item is None:
        raise DecodeError(f"{binary_manifest_path}: missing binary index for {source}")
    binary_item["legacy_decoder_status"] = binary_item.get("status")
    if binary_item.get("error"):
        binary_item["legacy_decoder_error"] = binary_item["error"]
    binary_item["status"] = "decoded_multitable"
    binary_item["parsed_output"] = output_key
    binary_item["table_count"] = header["table_count"]
    binary_item["parsed_row_count"] = header["parsed_row_count"]
    binary_item["decoder"] = "scripts/decode-multitable-scindex.py"
    write_json(binary_manifest_path, binary_manifest)

    coverage = json.loads(coverage_path.read_text(encoding="utf-8"))
    previous_failed = int(coverage.get("scindex_failed_count", 0))
    coverage["scindex_failed_count"] = max(0, previous_failed - 1)
    coverage["scindex_decoded_count"] = int(coverage.get("scindex_decoded_count", 0)) + 1
    coverage["scindex_parsed_row_count"] = int(coverage.get("scindex_parsed_row_count", 0)) + header["parsed_row_count"]
    coverage["scindex_rows_without_global_id"] = int(coverage.get("scindex_rows_without_global_id", 0)) + header["parsed_row_count"]
    coverage["scindex_multitable_decoded_count"] = int(coverage.get("scindex_multitable_decoded_count", 0)) + 1
    coverage["scindex_multitable_row_count"] = int(coverage.get("scindex_multitable_row_count", 0)) + header["parsed_row_count"]
    coverage["scindex_multitable_tables"] = [
        {"source_file": source, "table_name": item["table_name"], "row_count": item["row_count"]}
        for item in table_manifests
    ]

    legacy_failed_sources = list(coverage.get("binary_index_failed_sources", []))
    if source in legacy_failed_sources:
        coverage.setdefault("binary_index_legacy_parser_failed_sources", [])
        if source not in coverage["binary_index_legacy_parser_failed_sources"]:
            coverage["binary_index_legacy_parser_failed_sources"].append(source)
    current_failed = [item for item in legacy_failed_sources if item != source]
    coverage["binary_index_current_failed_sources"] = current_failed
    coverage["binary_index_failed_sources"] = current_failed
    coverage["binary_index_failed_count"] = len(current_failed)
    coverage["binary_index_decoded_count"] = int(coverage.get("binary_index_decoded_count", 0)) + 1
    coverage["binary_index_resolved_multitable_sources"] = [source]
    coverage["binary_index_legacy_failed_count"] = len(legacy_failed_sources)
    coverage["binary_index_legacy_failed_sources"] = legacy_failed_sources
    coverage["status"] = "partial"
    write_json(coverage_path, coverage)


VALUES_CACHE: list[ValueEntry] = []


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Decode multi-table SCINDEX binary and append its structured index to a versioned catalog."
    )
    parser.add_argument("binary_file", type=Path, help="Decompressed SCINDEX binary from binary-indexes/.")
    parser.add_argument("version_root", type=Path, help="Existing generated game-data version directory.")
    parser.add_argument(
        "--source",
        default=EXPECTED_SOURCE,
        help="Original APK-relative source path recorded in manifests.",
    )
    args = parser.parse_args()

    binary_file = args.binary_file.resolve()
    version_root = args.version_root.resolve()
    if not binary_file.is_file():
        raise SystemExit(f"SCINDEX binary not found: {binary_file}")
    if args.source != EXPECTED_SOURCE:
        raise SystemExit(f"This decoder currently handles only {EXPECTED_SOURCE}")

    raw = binary_file.read_bytes()
    header, values, tables = parse_scindex(raw, str(binary_file))
    global VALUES_CACHE
    VALUES_CACHE = values

    output_key = "scindex-catalog/data__assetdata.multitable"
    output_root = version_root / output_key
    chunk_info = write_chunks(output_root, values, tables)
    table_manifests = chunk_info["tables"]

    source_manifest = {
        "source_file": args.source,
        "binary_source": str(binary_file.relative_to(version_root)),
        "binary_bytes": len(raw),
        "binary_sha256": header["binary_sha256"],
        "format": header["format"],
        "version": header["version"],
        "fingerprint_hex": header["fingerprint_hex"],
        "declared_row_count": header["declared_row_count"],
        "parsed_row_count": header["parsed_row_count"],
        "value_count": header["value_count"],
        "path_count": sum(1 for value in values if value.path is not None),
        "table_count": header["table_count"],
        "tables": table_manifests,
        "value_chunk_size": chunk_info["value_chunk_size"],
        "value_chunks": chunk_info["value_chunks"],
        "movie_clip_metadata_records": chunk_info["movie_clip_metadata_records"],
        "movie_clip_metadata_unparsed_count": sum(
            1 for table in tables if table["table_name"] == "movie-clip"
            for row in table["rows"]
            if row.decoded_metadata and row.decoded_metadata.get("decode_status") == "preserved_unparsed"
        ),
        "key_policy": "All 16-byte values remain opaque_128_bit_key. They are not relabeled as GlobalID or UUID without independent source evidence.",
        "payload_policy": "Raw payload bytes remain in the immutable binary_source; row and block offsets/sizes plus SHA-256 permit exact retrieval and verification.",
        "decoder": "scripts/decode-multitable-scindex.py",
        "decoder_role": "format parser only; no community ID or asset records are imported",
    }
    write_json(output_root / "manifest.json", source_manifest)
    update_parent_manifests(version_root, output_key, header, table_manifests)

    print(json.dumps(
        {
            "status": "decoded_multitable",
            "source_file": args.source,
            "binary_bytes": len(raw),
            "binary_sha256": header["binary_sha256"],
            "value_count": header["value_count"],
            "path_count": source_manifest["path_count"],
            "table_count": header["table_count"],
            "parsed_row_count": header["parsed_row_count"],
            "tables": [
                {"table_name": item["table_name"], "row_count": item["row_count"]}
                for item in table_manifests
            ],
            "output": str(output_root),
        },
        ensure_ascii=False,
        indent=2,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
