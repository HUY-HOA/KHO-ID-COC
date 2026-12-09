#!/usr/bin/env python3
"""Query the multi-table assetdata SCINDEX catalog by table, key, path, or export name."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


CATALOG_RELATIVE = Path("scindex-catalog") / "data__assetdata.multitable"


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit("Missing catalog file: " + str(path))
    except json.JSONDecodeError as error:
        raise SystemExit("Invalid JSON in " + str(path) + ": " + str(error))
    if not isinstance(value, dict):
        raise SystemExit("Expected JSON object in " + str(path))
    return value


def safe_path(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        raise SystemExit("Unsafe relative path in manifest: " + relative)
    return candidate


def version_root(explicit: str | None) -> Path:
    if explicit:
        root = Path(explicit).resolve()
        if not root.is_dir():
            raise SystemExit("Version directory does not exist: " + str(root))
        return root
    latest = read_json(Path("data/latest.json"))
    version = latest.get("active_catalog", {}).get("game_data_version")
    if not version:
        raise SystemExit("data/latest.json has no active_catalog.game_data_version.")
    root = (Path("data/generated") / str(version)).resolve()
    if not root.is_dir():
        raise SystemExit("Active catalog directory does not exist: " + str(root))
    return root


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Search the APK-derived assetdata SCINDEX by its exact table, path, 128-bit key, or export name."
    )
    parser.add_argument("--version-root", help="Catalog directory; defaults to data/latest.json.")
    query = parser.add_mutually_exclusive_group()
    query.add_argument("--table-list", action="store_true", help="List decoded tables and row counts.")
    query.add_argument("--table", help="Filter by table name (swf-texture, swf, movie-clip, sound).")
    query.add_argument("--key-hex", help="Exact opaque 128-bit key represented as 32 hexadecimal characters.")
    query.add_argument("--path", help="Exact source path, e.g. sc/buildings.sc or sfx/example.ogg.")
    query.add_argument("--export-name", help="Exact movie-clip ExportName.")
    query.add_argument("--search", help="Substring search in table name, path, SWF path, or ExportName.")
    parser.add_argument("--limit", type=int, default=200, help="Maximum records to print (default: 200).")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be at least 1.")
    if args.key_hex and not re.fullmatch(r"[0-9a-fA-F]{32}", args.key_hex):
        parser.error("--key-hex must contain exactly 32 hexadecimal characters.")
    if not args.table_list and not any(
        getattr(args, name) is not None for name in ("table", "key_hex", "path", "export_name", "search")
    ):
        parser.error("Choose one of --table-list, --table, --key-hex, --path, --export-name or --search.")
    return args


def row_matches(row: dict[str, Any], args: argparse.Namespace) -> bool:
    table_name = str(row.get("table_name", ""))
    metadata = row.get("decoded_metadata") or {}
    path = str(row.get("path") or "")
    swf_path = str(metadata.get("swf_path") or "")
    export_name = str(metadata.get("export_name") or "")

    if args.table is not None:
        return table_name.casefold() == args.table.casefold()
    if args.key_hex is not None:
        return str(row.get("key_hex", "")).casefold() == args.key_hex.casefold()
    if args.path is not None:
        needle = args.path.casefold()
        return path.casefold() == needle or swf_path.casefold() == needle
    if args.export_name is not None:
        return export_name.casefold() == args.export_name.casefold()
    if args.search is not None:
        needle = args.search.casefold()
        return any(
            needle in value.casefold()
            for value in (table_name, path, swf_path, export_name)
            if value
        )
    return False


def main() -> int:
    args = parse_args()
    root = version_root(args.version_root)
    catalog_root = safe_path(root, CATALOG_RELATIVE.as_posix())
    manifest_path = catalog_root / "manifest.json"
    manifest = read_json(manifest_path)

    if args.table_list:
        print(json.dumps(
            {
                "game_data_version": root.name,
                "source_file": manifest.get("source_file"),
                "binary_sha256": manifest.get("binary_sha256"),
                "value_count": manifest.get("value_count"),
                "path_count": manifest.get("path_count"),
                "table_count": manifest.get("table_count"),
                "tables": [
                    {"table_name": table.get("table_name"), "row_count": table.get("row_count")}
                    for table in manifest.get("tables", [])
                ],
            },
            ensure_ascii=False,
            indent=2,
        ))
        return 0

    if args.table is not None and not any(
        table.get("table_name", "").casefold() == args.table.casefold()
        for table in manifest.get("tables", [])
    ):
        raise SystemExit(
            "Unknown table. Available: " + ", ".join(
                table.get("table_name", "") for table in manifest.get("tables", [])
            )
        )

    results: list[dict[str, Any]] = []
    total = 0
    for table in manifest.get("tables", []):
        if args.table is not None and table.get("table_name", "").casefold() != args.table.casefold():
            continue
        for chunk in table.get("chunks", []):
            chunk_path = safe_path(catalog_root, str(chunk.get("path", "")))
            payload = read_json(chunk_path)
            for row in payload.get("rows", []):
                if not row_matches(row, args):
                    continue
                total += 1
                if len(results) < args.limit:
                    results.append(row)

    result = {
        "game_data_version": root.name,
        "source_file": manifest.get("source_file"),
        "binary_source": manifest.get("binary_source"),
        "binary_sha256": manifest.get("binary_sha256"),
        "query": {
            "table": args.table,
            "key_hex": args.key_hex,
            "path": args.path,
            "export_name": args.export_name,
            "search": args.search,
        },
        "matched_records": total,
        "returned_records": results,
        "truncated": total > len(results),
        "payload_note": "payload_offset and block offsets refer to the immutable binary_source; verify payload_sha256 before consuming raw bytes.",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if total else 1


if __name__ == "__main__":
    raise SystemExit(main())
