#!/usr/bin/env python3
"""Query the derived exact crosswalk between assetdata.scindex and stored APK assets."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SystemExit("Missing link-map file: " + str(path)) from error
    if not isinstance(value, dict):
        raise SystemExit("Expected JSON object in " + str(path))
    return value


def safe_path(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise SystemExit("Unsafe relative path in manifest: " + relative) from error
    return candidate


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Find SWF exports, sound resources, bundle UUIDs, and stored paths from the assetdata crosswalk."
    )
    parser.add_argument("--version-root", help="Existing data/generated/<version>; defaults to data/latest.json.")
    query = parser.add_mutually_exclusive_group()
    query.add_argument("--summary", action="store_true", help="Show crosswalk coverage by source table.")
    query.add_argument("--table", help="Filter to swf, movie-clip, sound, or swf-texture.")
    query.add_argument("--path", help="Exact SWF path or sound asset path.")
    query.add_argument("--swf-path", help="Exact SWF bundle path used by a movie-clip export.")
    query.add_argument("--export-name", help="Exact movie-clip ExportName.")
    query.add_argument("--uuid", help="Exact assets.scdb UUID reached by the crosswalk.")
    query.add_argument("--storage-path", help="Exact repository storage path.")
    query.add_argument("--key-hex", help="Exact opaque SCINDEX 128-bit key in 32 hexadecimal characters.")
    query.add_argument("--search", help="Case-insensitive substring search in path/export/storage fields.")
    parser.add_argument("--limit", type=int, default=200, help="Maximum records returned (default: 200).")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be at least 1.")
    if not args.summary and not any(
        getattr(args, name) is not None
        for name in ("table", "path", "swf_path", "export_name", "uuid", "storage_path", "key_hex", "search")
    ):
        parser.error("Choose a query option or --summary.")
    if args.table and args.table not in {"swf", "movie-clip", "sound", "swf-texture"}:
        parser.error("--table must be swf, movie-clip, sound, or swf-texture.")
    if args.key_hex and (
        len(args.key_hex) != 32 or any(c not in "0123456789abcdefABCDEF" for c in args.key_hex)
    ):
        parser.error("--key-hex must contain 32 hexadecimal characters.")
    return args


def asset_map_record(row: dict[str, Any]) -> dict[str, Any] | None:
    link = row.get("link") or {}
    swf_asset = row.get("swf_asset") or {}
    return link.get("asset_map") or swf_asset.get("asset_map")


def row_matches(row: dict[str, Any], table: str, args: argparse.Namespace) -> bool:
    asset = asset_map_record(row) or {}
    values = {
        "path": row.get("source_path") or row.get("swf_path"),
        "swf_path": row.get("swf_path") or (row.get("source_path") if table == "swf" else None),
        "export_name": row.get("export_name"),
        "uuid": asset.get("uuid"),
        "storage_path": asset.get("storage_path"),
        "key_hex": row.get("source_key_hex"),
    }
    if args.table is not None and table != args.table:
        return False
    for field in ("path", "swf_path", "export_name", "uuid", "storage_path", "key_hex"):
        expected = getattr(args, field)
        if expected is not None:
            actual = values[field]
            if actual is None or str(actual).casefold() != str(expected).casefold():
                return False
    if args.search is not None:
        searchable = " ".join(str(value) for value in values.values() if value is not None).casefold()
        if args.search.casefold() not in searchable:
            return False
    return True


def main() -> int:
    args = parse_args()
    if args.version_root:
        root = Path(args.version_root).resolve()
    else:
        latest = read_json(Path("data/latest.json"))
        version = latest.get("active_catalog", {}).get("game_data_version")
        if not version:
            raise SystemExit("data/latest.json has no active_catalog.game_data_version.")
        root = (Path("data/generated") / str(version)).resolve()
    if not root.is_dir():
        raise SystemExit("Catalog version directory not found: " + str(root))

    link_root = safe_path(root, "assetdata-links")
    manifest = read_json(link_root / "manifest.json")
    if args.summary:
        print(json.dumps({
            "game_data_version": root.name,
            "source": manifest.get("source"),
            "record_count": manifest.get("record_count"),
            "tables": manifest.get("tables", []),
        }, ensure_ascii=False, indent=2))
        return 0

    results = []
    total = 0
    for table in manifest.get("tables", []):
        table_name = str(table.get("table_name", ""))
        for chunk in table.get("chunks", []):
            payload = read_json(safe_path(link_root, str(chunk.get("path", ""))))
            for row in payload.get("records", []):
                if row_matches(row, table_name, args):
                    total += 1
                    if len(results) < args.limit:
                        results.append(row)

    print(json.dumps({
        "game_data_version": root.name,
        "query": {
            "table": args.table,
            "path": args.path,
            "swf_path": args.swf_path,
            "export_name": args.export_name,
            "uuid": args.uuid,
            "storage_path": args.storage_path,
            "key_hex": args.key_hex,
            "search": args.search,
        },
        "matched_records": total,
        "returned_records": results,
        "truncated": total > len(results),
    }, ensure_ascii=False, indent=2))
    return 0 if total else 1


if __name__ == "__main__":
    raise SystemExit(main())
