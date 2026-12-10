#!/usr/bin/env python3
"""Build a compact, hash-sharded exact-value index from the APK-derived ID index."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

DEFAULT_CHUNK_SIZE = 2500
BUCKET_HEX_LENGTH = 2


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError("Missing JSON file: " + str(path)) from error
    except json.JSONDecodeError as error:
        raise ValueError("Invalid JSON file: " + str(path)) from error
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object: " + str(path))
    return value


def safe_path(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise ValueError("Unsafe relative catalog path: " + relative) from error
    return candidate


def lower_value(value: str) -> str:
    # Keep this normalization compatible with JavaScript String.toLowerCase().
    return value.lower()


def normalize_field(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def bucket_for(value: str) -> str:
    digest = hashlib.sha256(lower_value(value).encode("utf-8")).hexdigest()
    return digest[:BUCKET_HEX_LENGTH]


def unpack_entry(raw: Any) -> tuple[str, str, int | None, str | None, str | None] | None:
    if isinstance(raw, list) and len(raw) >= 5:
        value, field, row_index, internal_name, text_id = raw[:5]
    elif isinstance(raw, dict):
        value = raw.get("value")
        field = raw.get("field")
        row_index = raw.get("row_index")
        internal_name = raw.get("internal_name")
        text_id = raw.get("text_id")
    else:
        return None

    if value is None or field is None:
        return None
    try:
        parsed_row = int(row_index) if row_index is not None else None
    except (TypeError, ValueError):
        parsed_row = None
    return (
        str(value),
        str(field),
        parsed_row,
        str(internal_name) if internal_name is not None else None,
        str(text_id) if text_id is not None else None,
    )


def write_json(path: Path, payload: dict[str, Any]) -> tuple[str, int]:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest(), len(raw)


def validate_generated_index(output_dir: Path) -> dict[str, Any]:
    root = output_dir.resolve()
    manifest_path = root / "manifest.json"
    manifest_bytes = manifest_path.read_bytes()
    manifest = read_json(manifest_path)
    indexed_count = 0
    bucket_count = 0

    for prefix, chunks in manifest.get("buckets", {}).items():
        if not re.fullmatch(r"[0-9a-f]{2}", prefix):
            raise ValueError("Invalid bucket prefix: " + str(prefix))
        if not isinstance(chunks, list):
            raise ValueError("Bucket chunks must be a list: " + prefix)
        for chunk in chunks:
            relative = str(chunk.get("path", ""))
            if not relative.startswith("by-value/" + prefix + "/"):
                raise ValueError("Shard is outside its declared bucket: " + relative)
            path = safe_path(root, relative)
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != chunk.get("sha256"):
                raise ValueError("SHA-256 mismatch: " + relative)
            payload = json.loads(raw.decode("utf-8"))
            items = payload.get("items")
            if payload.get("hash_prefix") != prefix or not isinstance(items, list):
                raise ValueError("Invalid shard structure: " + relative)
            if len(items) != int(chunk.get("entry_count", -1)):
                raise ValueError("Entry count mismatch: " + relative)
            for item in items:
                if bucket_for(str(item.get("value", ""))) != prefix:
                    raise ValueError("Entry is in the wrong hash bucket: " + relative)
            indexed_count += len(items)
        bucket_count += 1

    if indexed_count != int(manifest.get("indexed_entry_count", -1)):
        raise ValueError("Manifest index count mismatch")
    return {
        "game_data_version": manifest.get("game_data_version"),
        "indexed_entry_count": indexed_count,
        "bucket_count": bucket_count,
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
    }


def build_index(version_root: Path, chunk_size: int = DEFAULT_CHUNK_SIZE) -> dict[str, Any]:
    if chunk_size < 100 or chunk_size > 10000:
        raise ValueError("chunk_size must be between 100 and 10000")
    version_root = version_root.resolve()
    source_manifest_path = safe_path(version_root, "id-index/manifest.json")
    source_manifest_bytes = source_manifest_path.read_bytes()
    source_manifest = read_json(source_manifest_path)
    tables = source_manifest.get("tables")
    if not isinstance(tables, list):
        raise ValueError("id-index manifest has no tables array")

    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    source_entry_count = 0
    indexed_entry_count = 0
    skipped_entry_count = 0

    for table_info in tables:
        table = str(table_info.get("table", ""))
        source_file = str(table_info.get("source_file", ""))
        category = table_info.get("category")
        for chunk_info in table_info.get("chunks", []):
            relative = str(chunk_info.get("path", ""))
            chunk_path = safe_path(version_root, relative)
            if not relative.startswith("id-index/") or not relative.endswith(".json"):
                raise ValueError("Unexpected ID-index chunk path: " + relative)
            chunk_payload = read_json(chunk_path)
            entries = chunk_payload.get("entries", [])
            if not isinstance(entries, list):
                raise ValueError("ID-index chunk has no entries array: " + relative)
            for raw in entries:
                source_entry_count += 1
                parsed = unpack_entry(raw)
                if parsed is None:
                    skipped_entry_count += 1
                    continue
                value, field, row_index, internal_name, text_id = parsed
                if value == "":
                    skipped_entry_count += 1
                    continue
                record = {
                    "value": value,
                    "normalized_value": lower_value(value),
                    "field": field,
                    "normalized_field": normalize_field(field),
                    "table": table,
                    "source_file": source_file,
                    "category": category,
                    "source_row_index": row_index,
                    "internal_name": internal_name,
                    "text_id": text_id,
                }
                buckets[bucket_for(value)].append(record)
                indexed_entry_count += 1

    output_dir = version_root / "identifier-lookup-index"
    output_dir.mkdir(parents=True, exist_ok=True)
    bucket_manifest: dict[str, list[dict[str, Any]]] = {}

    for prefix in sorted(buckets):
        records = sorted(
            buckets[prefix],
            key=lambda item: (
                item["normalized_value"],
                item["normalized_field"],
                item["table"],
                item["source_row_index"] if item["source_row_index"] is not None else -1,
            ),
        )
        chunks: list[dict[str, Any]] = []
        for offset in range(0, len(records), chunk_size):
            part_number = offset // chunk_size + 1
            relative = "by-value/{}/part-{:04d}.json".format(prefix, part_number)
            part = records[offset: offset + chunk_size]
            shard = {
                "hash_prefix": prefix,
                "first_entry_index": offset,
                "entry_count": len(part),
                "items": part,
            }
            digest, byte_length = write_json(output_dir / relative, shard)
            chunks.append({
                "path": relative,
                "entry_count": len(part),
                "first_value": part[0]["normalized_value"],
                "last_value": part[-1]["normalized_value"],
                "bytes": byte_length,
                "sha256": digest,
            })
        bucket_manifest[prefix] = chunks

    manifest = {
        "schema_version": 1,
        "game_data_version": source_manifest.get("game_version", version_root.name),
        "index_kind": "exact_value_hash_shards",
        "hash_algorithm": "sha256",
        "hash_prefix_hex_chars": BUCKET_HEX_LENGTH,
        "value_normalization": "Unicode lowercase; UTF-8 SHA-256; result comparison is case-insensitive after lowercase",
        "field_normalization": "lowercase and remove every non-ASCII alphanumeric character",
        "source_index_manifest": "../id-index/manifest.json",
        "source_index_manifest_sha256": hashlib.sha256(source_manifest_bytes).hexdigest(),
        "source_entry_count": source_entry_count,
        "indexed_entry_count": indexed_entry_count,
        "skipped_entry_count": skipped_entry_count,
        "shard_chunk_size": chunk_size,
        "bucket_count": len(bucket_manifest),
        "buckets": bucket_manifest,
    }
    write_json(output_dir / "manifest.json", manifest)
    report = validate_generated_index(output_dir)
    return {
        **report,
        "source_entry_count": source_entry_count,
        "indexed_entry_count": indexed_entry_count,
        "skipped_entry_count": skipped_entry_count,
        "bucket_count": len(bucket_manifest),
        "shard_file_count": sum(len(items) for items in bucket_manifest.values()),
        "output_bytes": sum(
            int(chunk["bytes"])
            for chunks in bucket_manifest.values()
            for chunk in chunks
        ) + (output_dir / "manifest.json").stat().st_size,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version_root", type=Path, help="data/generated/<version> catalog directory")
    parser.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE)
    args = parser.parse_args(argv)
    try:
        report = build_index(args.version_root, args.chunk_size)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print("Identifier lookup index build failed: " + str(error), file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
