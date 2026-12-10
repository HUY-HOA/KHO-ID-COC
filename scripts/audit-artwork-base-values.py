#!/usr/bin/env python3
"""Audit Base-like fields in exact raw APK rows referenced by the artwork item registry.

This utility reports source values only. It never maps numeric enums to HOME/BUILDER/GLOBAL.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

FIELD_PATTERN = re.compile(r"(?:base|village|home|builder|capital|district|stage)", re.IGNORECASE)


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SystemExit(f"Missing JSON file: {path}") from error
    except json.JSONDecodeError as error:
        raise SystemExit(f"Invalid JSON in {path}: {error}") from error
    if not isinstance(value, dict):
        raise SystemExit(f"Expected JSON object in {path}")
    return value


def safe_catalog_path(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise SystemExit(f"Unsafe catalog-relative path: {relative}") from error
    return candidate


def build_report(registry_path: Path, catalog_root: Path, sample_limit: int = 8) -> dict[str, Any]:
    registry = read_json(registry_path)
    items = registry.get("items")
    if not isinstance(items, list):
        raise SystemExit("Artwork registry has no items array")

    loaded_tables: dict[str, dict[int, dict[str, Any]]] = {}
    stats: dict[tuple[str, str], dict[str, Any]] = {}
    scanned_refs = 0
    verified_refs = 0
    values_seen: Counter[str] = Counter()
    field_tables = set()

    def load_table(table: str) -> dict[int, dict[str, Any]]:
        if table in loaded_tables:
            return loaded_tables[table]
        if not table.startswith("logic/") or ".." in Path(table).parts:
            raise SystemExit(f"Invalid source table in registry: {table}")
        path = safe_catalog_path(catalog_root, f"tables/{table}.json")
        payload = read_json(path)
        rows = payload.get("rows")
        if not isinstance(rows, list):
            raise SystemExit(f"Source table has no rows array: {path}")
        row_map: dict[int, dict[str, Any]] = {}
        for row in rows:
            if isinstance(row, dict) and isinstance(row.get("_row_index"), int):
                row_map[row["_row_index"]] = row
        loaded_tables[table] = row_map
        return row_map

    for item in items:
        if not isinstance(item, dict):
            raise SystemExit("Invalid item in artwork registry")
        data_id = str(item.get("dataId") or "")
        source_refs = item.get("sourceReferences")
        if not isinstance(source_refs, list) or not source_refs:
            raise SystemExit(f"Item {data_id} lacks sourceReferences")
        for ref in source_refs:
            scanned_refs += 1
            if not isinstance(ref, dict):
                raise SystemExit(f"Item {data_id} has invalid source reference")
            table = str(ref.get("table") or "")
            row_index = ref.get("sourceRowIndex")
            rows = load_table(table)
            raw = rows.get(row_index) if isinstance(row_index, int) else None
            if raw is None:
                raise SystemExit(f"Missing raw source row: {table} row {row_index}")
            if str(raw.get("GlobalID") or "").strip() != data_id:
                raise SystemExit(f"GlobalID mismatch: item {data_id}, {table} row {row_index}")
            if str(raw.get("Name") or "").strip() != str(ref.get("nameValue") or ""):
                raise SystemExit(f"Name mismatch: item {data_id}, {table} row {row_index}")
            verified_refs += 1

            for field, value in raw.items():
                if field.startswith("_") or not FIELD_PATTERN.search(field):
                    continue
                field_tables.add((table, field))
                key = (table, field)
                if key not in stats:
                    stats[key] = {
                        "table": table,
                        "field": field,
                        "item_row_count": 0,
                        "non_empty_count": 0,
                        "values": Counter(),
                        "samples": [],
                    }
                entry = stats[key]
                entry["item_row_count"] += 1
                normalized = str(value if value is not None else "").strip()
                if not normalized:
                    continue
                entry["non_empty_count"] += 1
                entry["values"][normalized] += 1
                values_seen[normalized] += 1
                if len(entry["samples"]) < sample_limit:
                    entry["samples"].append({
                        "dataId": data_id,
                        "name": str(raw.get("Name") or ""),
                        "sourceRowIndex": row_index,
                        "value": normalized,
                    })

    groups = []
    for key in sorted(stats):
        entry = stats[key]
        groups.append({
            "table": entry["table"],
            "field": entry["field"],
            "itemRowCount": entry["item_row_count"],
            "nonEmptyCount": entry["non_empty_count"],
            "emptyCount": entry["item_row_count"] - entry["non_empty_count"],
            "distinctValues": len(entry["values"]),
            "valueCounts": dict(sorted(entry["values"].items())),
            "samples": entry["samples"],
        })

    return {
        "schemaVersion": 1,
        "gameDataVersion": registry.get("catalog", {}).get("gameDataVersion"),
        "sourceApkBuildVersion": registry.get("catalog", {}).get("sourceApkBuildVersion"),
        "sourceApkSha256": registry.get("catalog", {}).get("sourceApkSha256"),
        "registry": str(registry_path),
        "counts": {
            "items": len(items),
            "sourceReferencesScanned": scanned_refs,
            "sourceReferencesVerifiedAgainstRawRows": verified_refs,
            "sourceTablesLoaded": len(loaded_tables),
            "baseLikeTableFieldPairs": len(field_tables),
            "nonEmptyValuesAcrossFields": sum(entry["non_empty_count"] for entry in stats.values()),
        },
        "interpretationPolicy": (
            "Report raw values only. Numeric enum values are not assigned to HOME, BUILDER or GLOBAL. "
            "Fields such as ExportNameBase are not interpreted as the item Base. "
            "Base assignment requires explicit APK enum/schema evidence or an explicit literal source value."
        ),
        "fields": groups,
    }


def to_markdown(report: dict[str, Any]) -> str:
    lines = [
        f"# Artwork Base-field audit — {report.get('gameDataVersion')}",
        "",
        f"- Items audited: **{report['counts']['items']}**",
        f"- Source rows verified: **{report['counts']['sourceReferencesVerifiedAgainstRawRows']} / {report['counts']['sourceReferencesScanned']}**",
        f"- Tables loaded: **{report['counts']['sourceTablesLoaded']}**",
        "",
        "| Table | Field | Non-empty | Empty | Distinct values | Values |",
        "|---|---|---:|---:|---:|---|",
    ]
    for field in report["fields"]:
        values = ", ".join(f"`{value}` ({count})" for value, count in field["valueCounts"].items())
        lines.append(
            f"| `{field['table']}` | `{field['field']}` | "
            f"{field['nonEmptyCount']} | {field['emptyCount']} | "
            f"{field['distinctValues']} | {values or '—'} |"
        )
    lines.extend([
        "",
        "**Policy:** raw source values only; numeric enum values are not translated into Base labels without APK enum/schema evidence.",
        "",
    ])
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit Base-like raw fields without inferring enum meanings.")
    parser.add_argument("--registry", required=True, help="Canonical artwork registry JSON path.")
    parser.add_argument("--catalog-root", required=True, help="Versioned catalog root.")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--output", help="Optional output file; defaults to stdout.")
    parser.add_argument("--sample-limit", type=int, default=8)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.sample_limit < 0:
        raise SystemExit("--sample-limit must be non-negative")
    registry_path = Path(args.registry).resolve()
    catalog_root = Path(args.catalog_root).resolve()
    report = build_report(registry_path, catalog_root, args.sample_limit)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n" if args.format == "json" else to_markdown(report)
    if args.output:
        destination = Path(args.output).resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
