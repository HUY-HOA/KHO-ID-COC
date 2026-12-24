#!/usr/bin/env python3
"""Audit Builder Base BaseGfx and ExportNameBase source-field coverage."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

TARGET_GLOBAL_IDS = {
    "1000044", "1000048", "1000041", "1000050", "1000055", "1000043",
    "1000054", "1000045", "1000056", "1000057", "1000052", "1000063", "1000081",
}
EXPECTED = {
    "builder_base_building_count": 13,
    "primary_level_row_count": 125,
    "nonempty_basegfx_row_count": 1,
    "basegfx_sentinel_global_ids": ["1000043"],
    "exportnamebase_source_rows": 93,
}
COLUMNS = [
    "catalog_fingerprint", "global_id", "entity_name", "tid", "info_tid",
    "village_type", "source_file", "anchor_source_row_index", "level_count",
    "nonempty_basegfx_rows", "basegfx_values", "basegfx_source_status",
    "nonempty_exportnamebase_rows", "unique_exportnamebase_values",
    "exportnamebase_values", "exportnamebase_reference_rows",
    "exportnamebase_reference_status", "exportnamebase_reference_container_paths",
    "primary_crosswalk_rows", "runtime_mapping_status", "asset_role_status",
    "decision_status",
]


class AuditError(RuntimeError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AuditError(message)


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AuditError(f"Cannot read JSON {path}: {exc}") from exc
    require(isinstance(value, dict), f"Expected JSON object: {path}")
    return value


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            require(reader.fieldnames is not None, f"CSV has no header: {path}")
            return list(reader.fieldnames), [
                {key: (value or "") for key, value in row.items()}
                for row in reader
            ]
    except OSError as exc:
        raise AuditError(f"Cannot read CSV {path}: {exc}") from exc


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    except OSError as exc:
        raise AuditError(f"Cannot write CSV {path}: {exc}") from exc


def build_report(
    buildings_json: Path,
    primary_crosswalk_csv: Path,
    asset_reference_csv: Path,
    *,
    require_baseline: bool = True,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    table = read_json(buildings_json)
    source_rows = table.get("rows")
    require(isinstance(source_rows, list), "logic/buildings.json has no rows list")

    primary_header, primary_rows = read_csv(primary_crosswalk_csv)
    require({"global_id", "source_row_index", "building_level", "level_count"}.issubset(primary_header),
            "Primary level crosswalk is missing identity or level columns")
    primary_by_id: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in primary_rows:
        if row.get("global_id") in TARGET_GLOBAL_IDS:
            primary_by_id[row["global_id"]].append(row)

    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    active_global_id = ""
    anchor_row: dict[str, Any] | None = None
    for row in source_rows:
        direct_id = str(row.get("GlobalID") or "").strip()
        if direct_id:
            active_global_id = direct_id
            anchor_row = row
        if active_global_id in TARGET_GLOBAL_IDS:
            groups[active_global_id].append(row)

    if require_baseline:
        require(set(groups) == TARGET_GLOBAL_IDS,
                f"Builder Base IDs differ from target list: {sorted(set(groups) ^ TARGET_GLOBAL_IDS)}")
        require(set(primary_by_id) == TARGET_GLOBAL_IDS,
                "Primary level crosswalk does not contain all 13 Builder Base GlobalIDs")
    else:
        require(bool(groups), "Fixture contains no target Builder Base rows")
        require(set(primary_by_id) == set(groups),
                "Fixture primary crosswalk GlobalIDs do not match source groups")

    _, references = read_csv(asset_reference_csv)
    output: list[dict[str, Any]] = []
    audited_global_ids = TARGET_GLOBAL_IDS if require_baseline else set(groups)
    for global_id in sorted(audited_global_ids, key=int):
        rows = groups[global_id]
        direct = next((row for row in rows if str(row.get("GlobalID") or "").strip() == global_id), None)
        require(direct is not None, f"{global_id}: direct GlobalID anchor row is missing")
        levels = [
            row for row in rows
            if str(row.get("BuildingLevel") or "").strip()
        ]
        primary = primary_by_id[global_id]
        declared_level_count = int(primary[0]["level_count"])
        primary_levels = sorted(int(row["building_level"]) for row in primary)
        source_levels = sorted(int(row["BuildingLevel"]) for row in levels)
        require(len(primary) == declared_level_count,
                f"{global_id}: primary crosswalk row count disagrees with level_count")
        require(primary_levels == list(range(1, declared_level_count + 1)),
                f"{global_id}: primary crosswalk levels are not contiguous")
        require(source_levels == list(range(1, declared_level_count + 1)),
                f"{global_id}: source levels are not contiguous")

        basegfx_rows = [
            row for row in levels
            if str(row.get("BaseGfx") or "").strip()
        ]
        basegfx_values = sorted({
            str(row.get("BaseGfx") or "").strip()
            for row in basegfx_rows
        })
        if not basegfx_rows:
            basegfx_status = "BLANK_ALL_LEVEL_ROWS"
        elif basegfx_values == ["-1"]:
            basegfx_status = "SENTINEL_MINUS_ONE"
        else:
            basegfx_status = "NONEMPTY_VALUE"

        base_export_rows = [
            row for row in levels
            if str(row.get("ExportNameBase") or "").strip()
        ]
        base_export_values = sorted({
            str(row.get("ExportNameBase") or "").strip()
            for row in base_export_rows
        })
        reference_rows = [
            row for row in references
            if row.get("source_file") == "logic/buildings.csv"
            and row.get("global_id") == global_id
            and row.get("field") == "ExportNameBase"
        ]
        require(len(reference_rows) == len(base_export_rows),
                f"{global_id}: ExportNameBase source rows and reference-index rows disagree")
        output.append({
            "catalog_fingerprint": "19.32.2",
            "global_id": global_id,
            "entity_name": direct.get("Name", ""),
            "tid": direct.get("TID", ""),
            "info_tid": direct.get("InfoTID", ""),
            "village_type": direct.get("VillageType", ""),
            "source_file": "logic/buildings.csv",
            "anchor_source_row_index": direct.get("_row_index", ""),
            "level_count": declared_level_count,
            "nonempty_basegfx_rows": len(basegfx_rows),
            "basegfx_values": ";".join(basegfx_values),
            "basegfx_source_status": basegfx_status,
            "nonempty_exportnamebase_rows": len(base_export_rows),
            "unique_exportnamebase_values": len(base_export_values),
            "exportnamebase_values": ";".join(base_export_values),
            "exportnamebase_reference_rows": len(reference_rows),
            "exportnamebase_reference_status": ";".join(sorted({
                row.get("status", "") for row in reference_rows if row.get("status")
            })),
            "exportnamebase_reference_container_paths": ";".join(sorted({
                row.get("container_reference", "")
                for row in reference_rows if row.get("container_reference")
            })),
            "primary_crosswalk_rows": len(primary),
            "runtime_mapping_status": "NOT_CREATED",
            "asset_role_status": "UNKNOWN",
            "decision_status": "UNREVIEWED_NO_SOURCE_BASEGFX_POINTER",
        })

    summary = {
        "catalog_fingerprint": "19.32.2",
        "builder_base_building_count": len(output),
        "primary_level_row_count": sum(int(row["level_count"]) for row in output),
        "nonempty_basegfx_row_count": sum(int(row["nonempty_basegfx_rows"]) for row in output),
        "basegfx_sentinel_global_ids": [
            row["global_id"] for row in output
            if row["basegfx_source_status"] == "SENTINEL_MINUS_ONE"
        ],
        "fully_blank_basegfx_global_ids": [
            row["global_id"] for row in output
            if row["basegfx_source_status"] == "BLANK_ALL_LEVEL_ROWS"
        ],
        "exportnamebase_source_rows": sum(int(row["nonempty_exportnamebase_rows"]) for row in output),
        "exportnamebase_reference_rows": sum(int(row["exportnamebase_reference_rows"]) for row in output),
        "runtime_mapping_created": False,
        "asset_role_approval_created": False,
    }
    if require_baseline:
        for key, expected in EXPECTED.items():
            require(summary[key] == expected,
                    f"{key}: expected {expected!r}, found {summary[key]!r}")
        require(summary["exportnamebase_reference_rows"] == summary["exportnamebase_source_rows"],
                "ExportNameBase source/reference totals differ")
    return output, summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--buildings-json", type=Path, required=True)
    parser.add_argument("--primary-crosswalk", type=Path, required=True)
    parser.add_argument("--asset-reference-index", type=Path, required=True)
    parser.add_argument("--output-csv", type=Path, required=True)
    parser.add_argument("--summary-json", type=Path, required=True)
    parser.add_argument("--allow-fixture", action="store_true")
    args = parser.parse_args()
    try:
        rows, summary = build_report(
            args.buildings_json, args.primary_crosswalk, args.asset_reference_index,
            require_baseline=not args.allow_fixture,
        )
        write_csv(args.output_csv, rows)
        args.summary_json.parent.mkdir(parents=True, exist_ok=True)
        args.summary_json.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    except (AuditError, OSError) as exc:
        print(f"BUILDER BASE BASEGFX AUDIT FAILED: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
