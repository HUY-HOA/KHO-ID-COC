#!/usr/bin/env python3
"""Query APK-derived identifiers and localization rows without collapsing ID namespaces."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit("Missing catalog file: " + str(path))
    except json.JSONDecodeError as error:
        raise SystemExit("Invalid JSON in " + str(path) + ": " + str(error))
    if not isinstance(value, dict):
        raise SystemExit("Expected a JSON object in " + str(path))
    return value


def safe_catalog_path(root: Path, relative_path: str) -> Path:
    candidate = (root / relative_path).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        raise SystemExit("Catalog manifest contains an unsafe relative path: " + relative_path)
    return candidate


def get_version_root(explicit: str | None) -> Path:
    if explicit:
        root = Path(explicit).resolve()
        if not root.is_dir():
            raise SystemExit("Version directory does not exist: " + str(root))
        return root
    pointer = read_json(Path("data/latest.json"))
    version = pointer.get("active_catalog", {}).get("game_data_version")
    if not version:
        raise SystemExit("data/latest.json does not contain active_catalog.game_data_version.")
    root = Path("data/generated") / str(version)
    if not root.is_dir():
        raise SystemExit("Active version directory does not exist: " + str(root))
    return root.resolve()


def normalize_field(value: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value or "").casefold())


def unpack_entry(entry: Any) -> tuple[str, str, int | None, str | None, str | None] | None:
    """Support the current compact array schema and future named-object entries."""
    if isinstance(entry, list) and len(entry) >= 5:
        value, field, row_index, internal_name, text_id = entry[:5]
    elif isinstance(entry, dict):
        value = entry.get("value")
        field = entry.get("field")
        row_index = entry.get("row_index")
        internal_name = entry.get("internal_name")
        text_id = entry.get("text_id")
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


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Exact lookup for APK-derived GlobalID, TID, InfoTID, names and other indexed fields."
    )
    parser.add_argument(
        "--version-root",
        help="Explicit data/generated/<game-data-version> directory; defaults to data/latest.json.",
    )
    query = parser.add_mutually_exclusive_group()
    query.add_argument("--global-id", help="Exact GlobalID value.")
    query.add_argument("--tid", help="Exact normal TID/TextID value.")
    query.add_argument("--info-tid", help="Exact InfoTID/InfoTextID value.")
    query.add_argument("--name", help="Exact Name/InternalName/ExportName/FileName value.")
    query.add_argument("--identifier", help="Exact value in any indexed identifier-like field.")
    query.add_argument("--text", help="Substring search in localization text values.")
    query.add_argument("--value", help="Exact value; combine with --field for a typed lookup.")
    parser.add_argument("--field", help="Exact source field name for --value; without it, all fields are searched.")
    parser.add_argument("--table", help="Restrict lookup to a table name such as logic/buildings.")
    parser.add_argument("--language", default="vi", help="Localization language for TID results (default: vi; use en for English).")
    parser.add_argument("--all-languages", action="store_true", help="Return translations from every localization table.")
    parser.add_argument("--limit", type=int, default=200, help="Maximum matching records to print (default: 200).")
    parser.add_argument("--no-rows", action="store_true", help="Return compact index matches without loading full source rows.")
    parser.add_argument("--list-fields", action="store_true", help="List indexed source fields and occurrence counts.")
    args = parser.parse_args(argv)

    if args.limit < 1:
        parser.error("--limit must be at least 1.")
    if args.field and args.value is None:
        parser.error("--field requires --value.")
    if args.value is not None and not args.field:
        parser.error("--value without --field is ambiguous; use --identifier or supply --field.")
    if args.list_fields:
        if any(getattr(args, key) is not None for key in ("global_id", "tid", "info_tid", "name", "identifier", "text", "value")):
            parser.error("--list-fields cannot be combined with a query.")
    elif not any(getattr(args, key) is not None for key in ("global_id", "tid", "info_tid", "name", "identifier", "text", "value")):
        parser.error("Choose a query option or use --list-fields.")
    return args


def load_index_manifest(root: Path) -> dict[str, Any]:
    manifest = read_json(root / "id-index" / "manifest.json")
    if not isinstance(manifest.get("tables"), list):
        raise SystemExit("id-index/manifest.json has no tables array.")
    return manifest


def each_table_chunk(root: Path, table_info: dict[str, Any]):
    for chunk in table_info.get("chunks", []):
        relative_path = chunk.get("path")
        if not relative_path:
            continue
        payload = read_json(safe_catalog_path(root, str(relative_path)))
        for raw_entry in payload.get("entries", []):
            parsed = unpack_entry(raw_entry)
            if parsed:
                yield parsed


def mode_filter(args: argparse.Namespace, field: str) -> bool:
    normalized = normalize_field(field)
    if args.global_id is not None:
        return normalized == "globalid"
    if args.tid is not None:
        return normalized in {"tid", "textid", "nametid", "displaytid"}
    if args.info_tid is not None:
        return normalized in {"infotid", "infotextid"}
    if args.name is not None:
        return "name" in normalized or normalized in {"filename", "objectname"}
    if args.field:
        return normalized == normalize_field(args.field)
    return True


def requested_value(args: argparse.Namespace) -> str | None:
    for key in ("global_id", "tid", "info_tid", "name", "identifier", "value"):
        value = getattr(args, key)
        if value is not None:
            return str(value)
    return None


def field_stats(root: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    counts: Counter[str] = Counter()
    tables_by_field: dict[str, set[str]] = defaultdict(set)
    for table_info in manifest["tables"]:
        table = str(table_info.get("table", ""))
        for value, field, _row, _name, _tid in each_table_chunk(root, table_info):
            counts[field] += 1
            tables_by_field[field].add(table)
    result = [
        {"field": field, "occurrences": counts[field], "table_count": len(tables_by_field[field]),
         "tables": sorted(tables_by_field[field])}
        for field in sorted(counts, key=lambda item: (-counts[item], item.casefold()))
    ]
    return {"game_data_version": manifest.get("game_version"), "indexed_field_count": len(result),
            "identifier_like_entry_count": sum(counts.values()), "fields": result}


def load_source_rows(root: Path, table: str, row_indexes: set[int]) -> dict[int, dict[str, Any]]:
    relative = "tables/" + table + ".json"
    path = safe_catalog_path(root, relative)
    if not path.is_file():
        return {}
    payload = read_json(path)
    found: dict[int, dict[str, Any]] = {}
    for row in payload.get("rows", []):
        try:
            row_index = int(row.get("_row_index"))
        except (TypeError, ValueError, AttributeError):
            continue
        if row_index in row_indexes:
            found[row_index] = row
            if len(found) == len(row_indexes):
                break
    return found


def localization_tables(manifest: dict[str, Any], language: str, all_languages: bool) -> list[dict[str, Any]]:
    tables = [item for item in manifest["tables"] if str(item.get("table", "")).startswith("localization/")]
    if all_languages:
        return tables
    lang = language.casefold()
    table_key = "texts" if lang == "en" else lang
    return [item for item in tables if str(item.get("table", "")).casefold() == "localization/" + table_key]


def lookup_localizations(
    root: Path,
    manifest: dict[str, Any],
    tids: set[str],
    language: str,
    all_languages: bool,
) -> list[dict[str, Any]]:
    if not tids:
        return []
    results: list[dict[str, Any]] = []
    for table_info in localization_tables(manifest, language, all_languages):
        table = str(table_info.get("table", ""))
        # Load the language file once. Localization tables are small compared with the full catalog.
        relative = "tables/" + table + ".json"
        path = safe_catalog_path(root, relative)
        if not path.is_file():
            continue
        payload = read_json(path)
        headers = payload.get("headers", [])
        text_fields = [header for header in headers if normalize_field(header) != "tid"]
        text_field = text_fields[0] if text_fields else None
        for row in payload.get("rows", []):
            tid = str(row.get("TID", ""))
            if tid not in tids:
                continue
            results.append({
                "tid": tid,
                "language": "en" if table == "localization/texts" else table.split("/", 1)[1],
                "table": table,
                "source_file": payload.get("source_file"),
                "source_row_index": row.get("_row_index"),
                "text_field": text_field,
                "text": row.get(text_field) if text_field else None,
            })
    return results


def search_localized_text(
    root: Path,
    manifest: dict[str, Any],
    needle: str,
    language: str,
    all_languages: bool,
    limit: int,
) -> tuple[list[dict[str, Any]], int]:
    matches: list[dict[str, Any]] = []
    total = 0
    for table_info in localization_tables(manifest, language, all_languages):
        table = str(table_info.get("table", ""))
        path = safe_catalog_path(root, "tables/" + table + ".json")
        if not path.is_file():
            continue
        payload = read_json(path)
        headers = payload.get("headers", [])
        text_fields = [header for header in headers if normalize_field(header) != "tid"]
        for row in payload.get("rows", []):
            for field in text_fields:
                value = row.get(field)
                if value is not None and needle.casefold() in str(value).casefold():
                    total += 1
                    if len(matches) < limit:
                        matches.append({
                            "tid": row.get("TID"),
                            "language": "en" if table == "localization/texts" else table.split("/", 1)[1],
                            "table": table,
                            "source_file": payload.get("source_file"),
                            "source_row_index": row.get("_row_index"),
                            "text_field": field,
                            "text": value,
                        })
    return matches, total


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = get_version_root(args.version_root)
    manifest = load_index_manifest(root)
    if args.list_fields:
        print(json.dumps(field_stats(root, manifest), ensure_ascii=False, indent=2))
        return 0

    if args.text is not None:
        matches, total = search_localized_text(
            root, manifest, args.text, args.language, args.all_languages, args.limit
        )
        result = {
            "game_data_version": manifest.get("game_version"),
            "query": {"type": "localized_text_contains", "value": args.text,
                      "language": "all" if args.all_languages else args.language},
            "matched_records": total,
            "returned_records": matches,
            "truncated": total > len(matches),
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if total else 1

    value = requested_value(args)
    expected = value.casefold() if value is not None else None
    wanted_field = normalize_field(args.field) if args.field else None
    table_filter = args.table.casefold().strip("/") if args.table else None

    matches: list[dict[str, Any]] = []
    for table_info in manifest["tables"]:
        table = str(table_info.get("table", ""))
        # Language tables are resolved separately, so a TID lookup reports game-data
        # references once rather than duplicating the same key for every locale.
        if (args.tid is not None or args.info_tid is not None) and table.startswith("localization/"):
            continue
        if table_filter and table.casefold().strip("/") != table_filter:
            continue
        for chunk_value, field, row_index, internal_name, text_id in each_table_chunk(root, table_info):
            if not mode_filter(args, field):
                continue
            if expected is not None and chunk_value.casefold() != expected:
                continue
            matches.append({
                "table": table,
                "source_file": table_info.get("source_file"),
                "field": field,
                "value": chunk_value,
                "source_row_index": row_index,
                "internal_name": internal_name,
                "text_id": text_id,
            })

    total = len(matches)
    displayed = matches[:args.limit]
    if not args.no_rows:
        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for item in displayed:
            if item["source_row_index"] is not None:
                grouped[item["table"]].append(item)
        for table, items in grouped.items():
            rows = load_source_rows(root, table, {int(item["source_row_index"]) for item in items})
            for item in items:
                item["source_row"] = rows.get(int(item["source_row_index"]))

    tids: set[str] = set()
    if args.tid is not None:
        tids.add(args.tid)
    elif args.info_tid is not None:
        tids.add(args.info_tid)
    for item in displayed:
        if item.get("text_id"):
            tids.add(str(item["text_id"]))
        row = item.get("source_row")
        if isinstance(row, dict):
            for field in ("TID", "InfoTID", "TextID", "NameTID", "DisplayTID"):
                if row.get(field):
                    tids.add(str(row[field]))
        elif item["field"] in {"TID", "InfoTID", "TextID", "NameTID", "DisplayTID"}:
            tids.add(str(item["value"]))

    translations = lookup_localizations(
        root, manifest, tids, args.language, args.all_languages
    )
    preferred_tid = args.tid if args.tid is not None else args.info_tid
    if preferred_tid is not None:
        translations.sort(key=lambda item: 0 if item.get("tid") == preferred_tid else 1)
    query_type = (
        "global_id" if args.global_id is not None else
        "tid" if args.tid is not None else
        "info_tid" if args.info_tid is not None else
        "name" if args.name is not None else
        "identifier" if args.identifier is not None else
        "field_value"
    )
    result = {
        "game_data_version": manifest.get("game_version"),
        "query": {"type": query_type, "value": value, "field": args.field},
        "matched_index_records": total,
        "returned_records": displayed,
        "localizations": translations,
        "truncated": total > len(displayed),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if total or translations else 1


if __name__ == "__main__":
    raise SystemExit(main())
