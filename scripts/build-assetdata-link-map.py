#!/usr/bin/env python3
"""Build an exact, provenance-preserving crosswalk from assetdata.scindex to assets.scdb/asset-map.

No fuzzy matching is used. SCINDEX 128-bit keys stay opaque unless another source
provides an exact declared mapping. Original binaries and source catalog rows are
read-only; this script writes only a new assetdata-links/ derived catalog.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

CHUNK_SIZE = 1000
ASSETDATA_RELATIVE = Path("scindex-catalog") / "data__assetdata.multitable"


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit("Missing input file: " + str(path))
    except json.JSONDecodeError as error:
        raise SystemExit(f"Invalid JSON in {path}: {error}") from error
    if not isinstance(value, dict):
        raise SystemExit("Expected JSON object in " + str(path))
    return value


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def safe_path(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise SystemExit("Unsafe relative path in catalog manifest: " + relative) from error
    return candidate


def chunks(root: Path, chunk_specs: list[dict[str, Any]], list_key: str) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for spec in chunk_specs:
        relative = spec.get("path")
        if not relative:
            raise SystemExit(f"Manifest chunk has no path: {spec}")
        payload = read_json(safe_path(root, str(relative)))
        items = payload.get(list_key)
        if not isinstance(items, list):
            raise SystemExit(f"{relative} has no {list_key} array.")
        output.extend(items)
    return output


def asset_record(
    asset_map_root: Path,
    index_items: dict[str, Any],
    key: str,
    cache: dict[str, list[dict[str, Any]]],
) -> dict[str, Any] | None:
    pointer = index_items.get(key)
    if not isinstance(pointer, dict):
        return None
    chunk_path = str(pointer.get("chunk_path", ""))
    if not chunk_path:
        raise SystemExit(f"Asset-map pointer has no chunk_path: {key}")
    if chunk_path not in cache:
        payload = read_json(safe_path(asset_map_root, chunk_path))
        records = payload.get("assets")
        if not isinstance(records, list):
            raise SystemExit(f"{chunk_path} has no assets array.")
        cache[chunk_path] = records
    try:
        record_index = int(pointer["record_index"])
    except (KeyError, TypeError, ValueError) as error:
        raise SystemExit(f"Asset-map pointer has invalid record_index: {key}") from error
    records = cache[chunk_path]
    if record_index < 0 or record_index >= len(records):
        raise SystemExit(f"Asset-map pointer is out of bounds: {key}")
    record = records[record_index]
    if record.get("asset_key") != key:
        raise SystemExit(
            f"Asset-map pointer mismatch for {key}: found {record.get('asset_key')!r}"
        )
    return record


def compact_asset_map(record: dict[str, Any]) -> dict[str, Any]:
    fields = (
        "asset_key",
        "source",
        "source_table",
        "source_row_index",
        "asset_path",
        "asset_filename",
        "asset_type",
        "short_id",
        "uuid",
        "parent",
        "present_in_apk",
        "apk_inventory_category",
        "asset_dimension",
        "stored_in_repository",
        "storage_path",
        "sha256",
    )
    return {field: record.get(field) for field in fields}


def build_swf_links(
    rows: list[dict[str, Any]],
    meta_by_filename: dict[str, list[dict[str, Any]]],
    asset_map_root: Path,
    asset_index: dict[str, Any],
    cache: dict[str, list[dict[str, Any]]],
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], dict[str, int]]:
    output: list[dict[str, Any]] = []
    path_links: dict[str, dict[str, Any]] = {}
    stats = defaultdict(int)

    for row in rows:
        path = row.get("path")
        candidates = meta_by_filename.get(str(path), []) if path else []
        link: dict[str, Any] = {
            "mapping_status": "unresolved",
            "mapping_method": "exact assetdata SWF path == assets.scdb assetFilename",
            "source_path": path,
            "assets_scdb": None,
            "asset_map": None,
        }
        if len(candidates) > 1:
            link["mapping_status"] = "ambiguous"
            link["candidate_count"] = len(candidates)
            stats["ambiguous"] += 1
        elif len(candidates) == 1:
            meta = candidates[0]
            link["assets_scdb"] = {
                "source_row_index": meta.get("_row_index"),
                "path": meta.get("path"),
                "asset_filename": meta.get("assetFilename"),
                "asset_type": meta.get("assetType"),
                "short_id": meta.get("shortid"),
                "uuid": meta.get("uuid"),
            }
            uuid = meta.get("uuid")
            map_record = asset_record(
                asset_map_root, asset_index, "uuid:" + str(uuid), cache
            ) if uuid else None
            if map_record:
                if (
                    map_record.get("uuid") == uuid
                    and map_record.get("asset_filename") == path
                    and map_record.get("source_row_index") == meta.get("_row_index")
                ):
                    link["mapping_status"] = "matched_exact"
                    link["asset_map"] = compact_asset_map(map_record)
                    stats["matched_exact"] += 1
                    if map_record.get("stored_in_repository"):
                        stats["stored_in_repository"] += 1
                    else:
                        stats["not_stored_in_repository"] += 1
                    if map_record.get("present_in_apk"):
                        stats["present_in_apk"] += 1
                    else:
                        stats["not_present_in_apk"] += 1
                else:
                    link["mapping_status"] = "metadata_only"
                    link["asset_map_validation"] = "asset-map record did not match SCDB uuid/file/row exactly"
                    stats["metadata_only"] += 1
            else:
                link["mapping_status"] = "metadata_only"
                stats["metadata_only"] += 1
            if link["mapping_status"] == "matched_exact":
                path_links[str(path)] = link
        else:
            stats["unresolved"] += 1

        output.append({
            "source_table": "swf",
            "source_row_index": row.get("table_row_index"),
            "source_key_index": row.get("key_index"),
            "source_key_hex": row.get("key_hex"),
            "checksum_u64": row.get("checksum_u64"),
            "payload_reference": {
                "binary_source": "binary-indexes/data__assetdata.scindex.bin",
                "payload_offset": row.get("payload_offset"),
                "payload_size": row.get("payload_size"),
                "payload_sha256": row.get("payload_sha256"),
                "blocks": row.get("blocks", []),
            },
            "link": link,
        })
    return output, path_links, dict(stats)


def build_movie_clip_links(
    rows: list[dict[str, Any]],
    value_by_index: dict[int, dict[str, Any]],
    swf_links_by_path: dict[str, dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    output: list[dict[str, Any]] = []
    stats = defaultdict(int)

    for row in rows:
        metadata = row.get("decoded_metadata") or {}
        raw_index = metadata.get("swf_value_index")
        try:
            value_index = int(raw_index) if raw_index is not None else None
        except (TypeError, ValueError):
            value_index = None
        value = value_by_index.get(value_index) if value_index is not None else None
        indexed_path = value.get("path") if value else None
        decoded_path = metadata.get("swf_path")
        path_matches_index = bool(indexed_path and decoded_path == indexed_path)
        swf_path = decoded_path if decoded_path else indexed_path

        swf_link = swf_links_by_path.get(str(swf_path)) if swf_path else None
        status = "unresolved"
        if decoded_path and indexed_path and not path_matches_index:
            status = "source_path_mismatch"
            stats["source_path_mismatch"] += 1
        elif swf_link and swf_link.get("mapping_status") == "matched_exact":
            status = "matched_exact"
            stats["matched_exact"] += 1
            swf_asset_map = swf_link.get("asset_map") or {}
            if swf_asset_map.get("stored_in_repository"):
                stats["stored_bundle_binary"] += 1
            else:
                stats["bundle_binary_not_stored"] += 1
        elif swf_link and swf_link.get("mapping_status") == "ambiguous":
            status = "ambiguous"
            stats["ambiguous"] += 1
        elif swf_link:
            status = "metadata_only"
            stats["metadata_only"] += 1
        else:
            stats["unresolved"] += 1

        output.append({
            "source_table": "movie-clip",
            "source_row_index": row.get("table_row_index"),
            "source_key_index": row.get("key_index"),
            "source_key_hex": row.get("key_hex"),
            "checksum_u64": row.get("checksum_u64"),
            "export_name": metadata.get("export_name"),
            "swf_value_index": value_index,
            "swf_path": swf_path,
            "path_evidence": {
                "value_index_path": indexed_path,
                "flatbuffer_swf_path": decoded_path,
                "paths_match": path_matches_index if indexed_path and decoded_path else None,
            },
            "swf_asset": {
                "mapping_status": swf_link.get("mapping_status") if swf_link else "unresolved",
                "assets_scdb": swf_link.get("assets_scdb") if swf_link else None,
                "asset_map": swf_link.get("asset_map") if swf_link else None,
            },
            "payload_reference": {
                "binary_source": "binary-indexes/data__assetdata.scindex.bin",
                "payload_offset": row.get("payload_offset"),
                "payload_size": row.get("payload_size"),
                "payload_sha256": row.get("payload_sha256"),
                "blocks": row.get("blocks", []),
            },
        })
    return output, dict(stats)


def build_sound_links(
    rows: list[dict[str, Any]],
    asset_map_root: Path,
    asset_index: dict[str, Any],
    cache: dict[str, list[dict[str, Any]]],
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    output: list[dict[str, Any]] = []
    stats = defaultdict(int)
    for row in rows:
        path = row.get("path")
        key = "apk-path:" + str(path) if path else None
        record = asset_record(asset_map_root, asset_index, key, cache) if key else None
        status = "not_in_asset_map"
        if record:
            status = "matched_exact"
            stats["matched_exact"] += 1
            if record.get("stored_in_repository"):
                stats["stored_in_repository"] += 1
            if record.get("asset_key") != key:
                raise SystemExit(f"Sound asset key mismatch for {path}")
        else:
            stats["not_in_asset_map"] += 1
        output.append({
            "source_table": "sound",
            "source_row_index": row.get("table_row_index"),
            "source_key_index": row.get("key_index"),
            "source_key_hex": row.get("key_hex"),
            "checksum_u64": row.get("checksum_u64"),
            "source_path": path,
            "link": {
                "mapping_status": status,
                "mapping_method": "exact asset-map key apk-path:<source path>",
                "asset_map": compact_asset_map(record) if record else None,
            },
            "payload_reference": {
                "binary_source": "binary-indexes/data__assetdata.scindex.bin",
                "payload_offset": row.get("payload_offset"),
                "payload_size": row.get("payload_size"),
                "payload_sha256": row.get("payload_sha256"),
                "blocks": row.get("blocks", []),
            },
        })
    return output, dict(stats)


def build_texture_links(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    output: list[dict[str, Any]] = []
    for row in rows:
        output.append({
            "source_table": "swf-texture",
            "source_row_index": row.get("table_row_index"),
            "source_key_index": row.get("key_index"),
            "source_key_hex": row.get("key_hex"),
            "key_type": "opaque_128_bit_key",
            "mapping_status": "opaque_unmapped",
            "mapping_note": "No exact path/UUID/asset-map join has been established. Preserve original key and payload reference; do not infer a texture UUID.",
            "checksum_u64": row.get("checksum_u64"),
            "payload_reference": {
                "binary_source": "binary-indexes/data__assetdata.scindex.bin",
                "payload_offset": row.get("payload_offset"),
                "payload_size": row.get("payload_size"),
                "payload_sha256": row.get("payload_sha256"),
                "blocks": row.get("blocks", []),
            },
        })
    return output, {"opaque_unmapped": len(output)}


def write_table(output_root: Path, table_name: str, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    table_root = output_root / "tables" / table_name
    chunk_manifest = []
    for offset in range(0, len(records), CHUNK_SIZE):
        part = records[offset:offset + CHUNK_SIZE]
        number = offset // CHUNK_SIZE + 1
        relative = f"tables/{table_name}/part-{number:04d}.json"
        write_json(
            output_root / relative,
            {
                "source_table": table_name,
                "first_record_index": offset,
                "record_count": len(part),
                "records": part,
            },
        )
        chunk_manifest.append({"path": relative, "record_count": len(part)})
    return chunk_manifest


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create exact links from assetdata SCINDEX to SCDB UUIDs and stored APK assets."
    )
    parser.add_argument("version_root", type=Path, help="Existing data/generated/<game-data-version> directory.")
    args = parser.parse_args()
    root = args.version_root.resolve()
    if not root.is_dir():
        raise SystemExit(f"Version root does not exist: {root}")

    assetdata_root = safe_path(root, ASSETDATA_RELATIVE.as_posix())
    assetdata_manifest = read_json(assetdata_root / "manifest.json")

    table_rows: dict[str, list[dict[str, Any]]] = {}
    for table in assetdata_manifest.get("tables", []):
        name = str(table.get("table_name", ""))
        table_rows[name] = chunks(assetdata_root, table.get("chunks", []), "rows")

    value_records = chunks(assetdata_root, assetdata_manifest.get("value_chunks", []), "values")
    value_by_index = {
        int(item["value_index"]): item
        for item in value_records
        if item.get("value_index") is not None
    }

    scdb_tables_manifest = read_json(root / "assets-scdb" / "tables-manifest.json")
    meta_table = next(
        (table for table in scdb_tables_manifest.get("tables", []) if table.get("name") == "meta"),
        None,
    )
    if meta_table is None:
        raise SystemExit("assets-scdb/tables-manifest.json has no meta table.")
    meta_rows = chunks(root, meta_table.get("row_chunks", []), "rows")

    meta_by_filename: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in meta_rows:
        filename = row.get("assetFilename")
        if filename:
            meta_by_filename[str(filename)].append(row)

    asset_map_root = root / "asset-map"
    asset_map_index = read_json(asset_map_root / "asset-key-index.json")
    index_items = asset_map_index.get("items")
    if not isinstance(index_items, dict):
        raise SystemExit("asset-map/asset-key-index.json has no items object.")
    asset_map_cache: dict[str, list[dict[str, Any]]] = {}

    swf_output, swf_links_by_path, swf_stats = build_swf_links(
        table_rows.get("swf", []),
        meta_by_filename,
        asset_map_root,
        index_items,
        asset_map_cache,
    )
    movie_output, movie_stats = build_movie_clip_links(
        table_rows.get("movie-clip", []),
        value_by_index,
        swf_links_by_path,
    )
    sound_output, sound_stats = build_sound_links(
        table_rows.get("sound", []),
        asset_map_root,
        index_items,
        asset_map_cache,
    )
    texture_output, texture_stats = build_texture_links(table_rows.get("swf-texture", []))

    output_root = root / "assetdata-links"
    output_tables = {
        "swf": swf_output,
        "movie-clip": movie_output,
        "sound": sound_output,
        "swf-texture": texture_output,
    }
    table_stats = {
        "swf": swf_stats,
        "movie-clip": movie_stats,
        "sound": sound_stats,
        "swf-texture": texture_stats,
    }

    table_manifests = []
    for name, records in output_tables.items():
        table_manifests.append({
            "table_name": name,
            "record_count": len(records),
            "counts": table_stats[name],
            "chunks": write_table(output_root, name, records),
        })

    total = sum(len(records) for records in output_tables.values())
    manifest = {
        "schema_version": 1,
        "game_data_version": root.name,
        "source": {
            "scindex_source_file": assetdata_manifest.get("source_file"),
            "scindex_binary_source": assetdata_manifest.get("binary_source"),
            "scindex_binary_sha256": assetdata_manifest.get("binary_sha256"),
            "assets_scdb_source_file": "assets.scdb",
            "asset_map_index": "asset-map/asset-key-index.json",
        },
        "record_count": total,
        "match_policy": "Exact source-key/path joins only. No fuzzy, substring, basename-only, or guessed UUID matching.",
        "tables": table_manifests,
        "notes": [
            "A matched movie-clip row identifies an ExportName inside an exact SWF bundle path; this is not yet a GlobalID-to-artwork mapping.",
            "SCINDEX 128-bit keys remain opaque unless a declared source relation proves their namespace.",
            "A missing sound key means the path has no current asset-map record in this APK snapshot; the source reference is retained.",
            "swf-texture records remain queryable through their original binary payload references until an exact dependency relation is established.",
        ],
    }
    write_json(output_root / "manifest.json", manifest)

    print(json.dumps({
        "status": "built",
        "game_data_version": root.name,
        "output": str(output_root),
        "record_count": total,
        "tables": [
            {"table_name": item["table_name"], "record_count": item["record_count"], "counts": item["counts"]}
            for item in table_manifests
        ],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
