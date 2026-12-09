#!/usr/bin/env python3
"""Query the derived logic-table to SWF/2D/3D asset crosswalk."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def read_json(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SystemExit("Missing logic asset link catalog: " + str(path)) from error
    except json.JSONDecodeError as error:
        raise SystemExit(f"Invalid JSON in {path}: {error}") from error
    if not isinstance(payload, dict):
        raise SystemExit("Expected JSON object in " + str(path))
    return payload


def safe_path(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise SystemExit("Unsafe relative path in manifest: " + relative) from error
    return candidate


def catalog_root(explicit: str | None) -> Path:
    if explicit:
        root = Path(explicit).resolve()
    else:
        latest = read_json(Path("data/latest.json"))
        version = latest.get("active_catalog", {}).get("game_data_version")
        if not version:
            raise SystemExit("data/latest.json has no active_catalog.game_data_version.")
        root = (Path("data/generated") / str(version)).resolve()
    if not root.is_dir():
        raise SystemExit("Catalog version directory does not exist: " + str(root))
    return root


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Find exact APK logic entity, SWF export, 2D/3D path, UUID and stored asset references."
    )
    parser.add_argument("--version-root", help="Catalog directory; defaults to data/latest.json.")
    query = parser.add_mutually_exclusive_group()
    query.add_argument("--summary", action="store_true", help="Show logic crosswalk coverage.")
    query.add_argument("--table-list", action="store_true", help="List source logic tables in this crosswalk.")
    query.add_argument("--global-id", help="Exact GlobalID; continuation rows are excluded unless explicitly included.")
    query.add_argument("--name", help="Exact source Name.")
    query.add_argument("--tid", help="Exact source TID.")
    query.add_argument("--info-tid", help="Exact source InfoTID.")
    query.add_argument("--path", help="Exact source path in a logic field.")
    query.add_argument("--export-name", help="Exact movie-clip ExportName.")
    query.add_argument("--uuid", help="Exact SCDB/asset-map UUID.")
    query.add_argument("--storage-path", help="Exact repository path for stored asset bytes.")
    query.add_argument("--field", help="Exact logic field or export field.")
    query.add_argument("--status", help="Exact mapping status, e.g. matched_exact or not_found_exact.")
    query.add_argument("--search", help="Case-insensitive substring search in entity and asset-reference fields.")
    parser.add_argument("--table", help="Restrict query to a logic table such as logic/buildings.")
    parser.add_argument("--level", help="Exact BuildingLevel/VisualLevel/Level value.")
    parser.add_argument("--include-continuation-candidates", action="store_true",
                        help="For --global-id, include contiguous level rows whose GlobalID is blank but whose group anchor matches.")
    parser.add_argument("--limit", type=int, default=200, help="Maximum records to return.")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be at least 1.")
    if args.include_continuation_candidates and args.global_id is None:
        parser.error("--include-continuation-candidates requires --global-id.")
    if not args.summary and not args.table_list and not any(
        getattr(args, name) is not None
        for name in ("global_id", "name", "tid", "info_tid", "path", "export_name",
                     "uuid", "storage_path", "field", "status", "search")
    ):
        parser.error("Choose a query option, --summary, or --table-list.")
    return args


def linked_assets(record: dict[str, Any]):
    for ref in record.get("asset_references", []):
        direct = ref.get("asset_path_resolution") or {}
        direct_asset = direct.get("asset_map") or {}
        if direct_asset:
            yield direct_asset
        for movie in ref.get("movie_clip_exports", []):
            bundle = movie.get("bundle_asset") or {}
            if bundle:
                yield bundle


def text_values(record: dict[str, Any]) -> list[str]:
    values: list[str] = []
    values.extend(str(v) for v in (record.get("raw_entity_fields") or {}).values() if v not in (None, ""))
    for ref in record.get("asset_references", []):
        values.extend(str(ref.get(k)) for k in ("source_field", "source_value", "reference_origin") if ref.get(k))
        direct = ref.get("asset_path_resolution") or {}
        for asset in (direct.get("asset_map") or {},):
            values.extend(str(asset.get(k)) for k in ("uuid", "asset_filename", "storage_path") if asset.get(k))
        for movie in ref.get("movie_clip_exports", []):
            values.extend(str(movie.get(k)) for k in ("export_name", "swf_path", "mapping_status") if movie.get(k))
            bundle = movie.get("bundle_asset") or {}
            values.extend(str(bundle.get(k)) for k in ("uuid", "asset_filename", "storage_path") if bundle.get(k))
    return values


def matches(record: dict[str, Any], table: str, args: argparse.Namespace) -> bool:
    raw = record.get("raw_entity_fields") or {}
    identity = record.get("identity_context") or {}
    anchor = identity.get("anchor") or {}

    if args.table and table.casefold() != args.table.casefold():
        return False

    if args.global_id is not None:
        direct_id = str(raw.get("GlobalID") or "")
        if direct_id:
            if direct_id != args.global_id:
                return False
        elif args.include_continuation_candidates:
            if identity.get("status") != "continuation_row_candidate":
                return False
            if str(anchor.get("global_id") or "") != args.global_id:
                return False
        else:
            return False
    for field, expected in (
        ("Name", args.name), ("TID", args.tid), ("InfoTID", args.info_tid),
    ):
        if expected is not None and str(raw.get(field) or "") != expected:
            return False
    if args.level is not None:
        levels = [raw.get(k) for k in ("BuildingLevel", "VisualLevel", "Level")]
        if args.level not in [str(x) for x in levels if x not in (None, "")]:
            return False

    refs = record.get("asset_references", [])
    if args.path is not None and not any(ref.get("source_value") == args.path for ref in refs):
        return False
    if args.export_name is not None and not any(
        movie.get("export_name") == args.export_name
        for ref in refs for movie in ref.get("movie_clip_exports", [])
    ):
        return False
    if args.field is not None and not any(
        ref.get("source_field") == args.field
        or any(movie.get("export_field") == args.field for movie in ref.get("movie_clip_exports", []))
        for ref in refs
    ):
        return False
    if args.status is not None and not any(
        (ref.get("asset_path_resolution") or {}).get("mapping_status") == args.status
        or movie.get("mapping_status") == args.status
        for ref in refs for movie in ([None] + ref.get("movie_clip_exports", []))
        if movie is not None or ref.get("asset_path_resolution")
    ):
        return False
    assets = list(linked_assets(record))
    if args.uuid is not None and not any(str(x.get("uuid") or "") == args.uuid for x in assets):
        return False
    if args.storage_path is not None and not any(
        str(x.get("storage_path") or "") == args.storage_path for x in assets
    ):
        return False
    if args.search is not None:
        combined = " ".join(text_values(record)).casefold()
        if args.search.casefold() not in combined:
            return False
    return True


def main() -> int:
    args = parse_args()
    root = catalog_root(args.version_root)
    links_root = safe_path(root, "logic-asset-links")
    manifest = read_json(links_root / "manifest.json")

    if args.summary:
        print(json.dumps({
            "game_data_version": root.name,
            "logic_table_count": manifest.get("logic_table_count"),
            "logic_tables_with_rows_files": manifest.get("logic_tables_with_rows_files"),
            "logic_tables_missing_rows_files": manifest.get("logic_tables_missing_rows_files"),
            "source_rows_scanned": manifest.get("source_rows_scanned"),
            "rows_with_asset_references": manifest.get("rows_with_asset_references"),
            "asset_reference_count": manifest.get("asset_reference_count"),
            "reference_status_counts": manifest.get("reference_status_counts"),
            "inventory_status_counts": manifest.get("inventory_status_counts"),
        }, ensure_ascii=False, indent=2))
        return 0

    if args.table_list:
        print(json.dumps({
            "game_data_version": root.name,
            "tables": manifest.get("tables", []),
        }, ensure_ascii=False, indent=2))
        return 0

    results: list[dict[str, Any]] = []
    total = 0
    for table in manifest.get("tables", []):
        table_name = str(table.get("table", ""))
        for chunk in table.get("chunks", []):
            payload = read_json(safe_path(links_root, str(chunk.get("path", ""))))
            for record in payload.get("records", []):
                if not matches(record, table_name, args):
                    continue
                total += 1
                if len(results) < args.limit:
                    results.append(record)

    print(json.dumps({
        "game_data_version": root.name,
        "query": {
            "global_id": args.global_id, "name": args.name, "tid": args.tid,
            "info_tid": args.info_tid, "path": args.path, "export_name": args.export_name,
            "uuid": args.uuid, "storage_path": args.storage_path, "field": args.field,
            "status": args.status, "search": args.search, "table": args.table,
            "level": args.level,
            "include_continuation_candidates": args.include_continuation_candidates,
        },
        "matched_records": total,
        "returned_records": results,
        "truncated": total > len(results),
    }, ensure_ascii=False, indent=2))
    return 0 if total else 1


if __name__ == "__main__":
    raise SystemExit(main())
