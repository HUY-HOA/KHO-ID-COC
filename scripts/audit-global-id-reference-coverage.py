#!/usr/bin/env python3
"""Audit every identifier reference in the APK-derived GlobalID index.

This report deliberately separates direct logic-table CSV identities from other
CSV identifiers and SCINDEX references. It does not promote resource identifiers
to game entities or artwork items.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SystemExit(f"Missing JSON file: {path}") from error
    except json.JSONDecodeError as error:
        raise SystemExit(f"Invalid JSON in {path}: {error}") from error
    if not isinstance(value, dict):
        raise SystemExit(f"Expected a JSON object in {path}")
    return value


def safe_path(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise SystemExit(f"Unsafe relative path: {relative}") from error
    return candidate


def load_csv_rows(root: Path, table: str, cache: dict[str, dict[int, dict[str, Any]]]) -> dict[int, dict[str, Any]]:
    if table in cache:
        return cache[table]
    path = safe_path(root, f"tables/{table}.json")
    payload = read_json(path)
    rows = payload.get("rows")
    if not isinstance(rows, list):
        raise SystemExit(f"Expected rows array in {path}")
    mapped: dict[int, dict[str, Any]] = {}
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or not isinstance(row.get("_row_index"), int):
            raise SystemExit(f"Invalid source row {index} in {path}")
        row_index = row["_row_index"]
        if row_index in mapped:
            raise SystemExit(f"Duplicate source row index {row_index} in {path}")
        mapped[row_index] = row
    cache[table] = mapped
    return mapped


def validate_csv_reference(
    root: Path,
    global_id: str,
    reference: dict[str, Any],
    row_cache: dict[str, dict[int, dict[str, Any]]],
) -> None:
    table = str(reference.get("table") or "")
    source_file = str(reference.get("source_file") or "")
    row_index = reference.get("row_index")
    if not (table.startswith("logic/") or table.startswith("csv/")):
        raise SystemExit(
            f"GlobalID {global_id}: unsupported CSV table namespace {table!r}"
        )
    if source_file != f"{table}.csv":
        raise SystemExit(
            f"GlobalID {global_id}: CSV table/source_file mismatch "
            f"({table!r} vs {source_file!r})"
        )
    if not isinstance(row_index, int):
        raise SystemExit(f"GlobalID {global_id}: missing integer row_index in {table}")
    row = load_csv_rows(root, table, row_cache).get(row_index)
    if row is None:
        raise SystemExit(f"GlobalID {global_id}: missing raw row {table}#{row_index}")
    raw_id = str(row.get("GlobalID") or "").strip()
    if raw_id != global_id:
        raise SystemExit(
            f"GlobalID {global_id}: raw source row mismatch at {table}#{row_index}; "
            f"found {raw_id!r}"
        )
    indexed_name = str(reference.get("name") or "").strip()
    raw_name = str(row.get("Name") or "").strip()
    if indexed_name and indexed_name != raw_name:
        raise SystemExit(
            f"GlobalID {global_id}: Name mismatch at {table}#{row_index}; "
            f"index={indexed_name!r}, raw={raw_name!r}"
        )


def classify_id(source_types: set[str], has_logic_csv: bool, has_other_csv: bool) -> str:
    if has_logic_csv and (has_other_csv or "scindex" in source_types):
        return "mixed_source_identifier"
    if has_logic_csv:
        return "logic_csv_entity_candidate"
    if has_other_csv and "scindex" in source_types:
        return "mixed_source_identifier"
    if has_other_csv:
        return "other_csv_identifier"
    if "scindex" in source_types:
        return "scindex_reference_identifier"
    return "other_source_identifier"


def build_report(root: Path) -> dict[str, Any]:
    index_root = safe_path(root, "global-id-index")
    manifest_path = index_root / "manifest.json"
    manifest = read_json(manifest_path)
    chunks = manifest.get("chunks")
    if not isinstance(chunks, list) or not chunks:
        raise SystemExit("global-id-index/manifest.json has no chunks")

    seen_ids: set[str] = set()
    reference_count = 0
    source_type_counts: Counter[str] = Counter()
    table_counts: dict[str, Counter[str]] = defaultdict(Counter)
    source_file_counts: dict[str, Counter[str]] = defaultdict(Counter)
    table_id_sets: dict[str, set[str]] = defaultdict(set)
    row_cache: dict[str, dict[int, dict[str, Any]]] = {}
    non_logic_csv_references: list[dict[str, Any]] = []
    scindex_references_by_source: dict[str, dict[str, Any]] = {}
    classification_counts: Counter[str] = Counter()
    ids_with_logic_csv = 0
    ids_with_other_csv = 0
    ids_with_scindex = 0
    mixed_ids = 0
    direct_logic_csv_reference_count = 0
    other_csv_reference_count = 0
    csv_references_verified = 0
    scindex_reference_count = 0
    actual_chunk_ids = 0

    for chunk in chunks:
        relative = str(chunk.get("path") or "")
        if not relative:
            raise SystemExit("GlobalID manifest chunk has no path")
        payload = read_json(safe_path(root, relative))
        ids = payload.get("ids")
        if not isinstance(ids, list):
            raise SystemExit(f"Expected ids array in {relative}")
        declared_count = chunk.get("id_count")
        if not isinstance(declared_count, int) or declared_count != len(ids):
            raise SystemExit(
                f"GlobalID chunk count mismatch in {relative}: "
                f"manifest={declared_count}, actual={len(ids)}"
            )
        if payload.get("id_count") != len(ids):
            raise SystemExit(f"Chunk header count mismatch in {relative}")
        actual_chunk_ids += len(ids)

        for item in ids:
            if not isinstance(item, dict):
                raise SystemExit(f"Invalid GlobalID entry in {relative}")
            global_id = str(item.get("global_id") or "").strip()
            if not global_id:
                raise SystemExit(f"Blank GlobalID in {relative}")
            if global_id in seen_ids:
                raise SystemExit(f"Duplicate GlobalID across index chunks: {global_id}")
            seen_ids.add(global_id)

            references = item.get("references")
            if not isinstance(references, list) or not references:
                raise SystemExit(f"GlobalID {global_id} has no valid references")

            source_types: set[str] = set()
            has_logic_csv = False
            has_other_csv = False
            for reference in references:
                if not isinstance(reference, dict):
                    raise SystemExit(f"Invalid reference for GlobalID {global_id}")
                source_type = str(reference.get("source_type") or "").strip()
                if not source_type:
                    raise SystemExit(f"GlobalID {global_id}: reference source_type is blank")
                source_types.add(source_type)
                source_type_counts[source_type] += 1
                reference_count += 1

                table = str(reference.get("table") or "")
                source_file = str(reference.get("source_file") or "")
                table_key = table or "(no table)"
                source_key = source_file or "(no source file)"
                table_counts[table_key][source_type] += 1
                table_id_sets[table_key].add(global_id)
                source_file_counts[source_key][source_type] += 1

                if source_type == "csv":
                    validate_csv_reference(root, global_id, reference, row_cache)
                    csv_references_verified += 1
                    if table.startswith("logic/"):
                        has_logic_csv = True
                        direct_logic_csv_reference_count += 1
                    else:
                        has_other_csv = True
                        other_csv_reference_count += 1
                        non_logic_csv_references.append({
                            "globalId": global_id,
                            "sourceFile": source_file or None,
                            "table": table or None,
                            "rowIndex": reference.get("row_index"),
                            "name": reference.get("name"),
                            "textId": reference.get("text_id"),
                            "sourceRowVerified": True,
                        })
                elif source_type == "scindex":
                    scindex_reference_count += 1
                    source_report = scindex_references_by_source.setdefault(
                        source_key,
                        {"sourceFile": source_file or None, "references": 0, "globalIds": set()},
                    )
                    source_report["references"] += 1
                    source_report["globalIds"].add(global_id)

            if has_logic_csv:
                ids_with_logic_csv += 1
            if has_other_csv:
                ids_with_other_csv += 1
            if "scindex" in source_types:
                ids_with_scindex += 1
            category = classify_id(source_types, has_logic_csv, has_other_csv)
            classification_counts[category] += 1
            if category == "mixed_source_identifier":
                mixed_ids += 1

    declared_ids = manifest.get("unique_global_id_count")
    declared_references = manifest.get("reference_count")
    if isinstance(declared_ids, int) and declared_ids != len(seen_ids):
        raise SystemExit(
            f"GlobalID total mismatch: manifest={declared_ids}, actual={len(seen_ids)}"
        )
    if isinstance(declared_references, int) and declared_references != reference_count:
        raise SystemExit(
            f"GlobalID reference total mismatch: manifest={declared_references}, actual={reference_count}"
        )

    expected_source_counts = {
        "csv": manifest.get("csv_global_id_reference_count"),
        "scindex": manifest.get("scindex_global_id_reference_count"),
    }
    for source_type, expected in expected_source_counts.items():
        if isinstance(expected, int) and source_type_counts.get(source_type, 0) != expected:
            raise SystemExit(
                f"{source_type} reference count mismatch: "
                f"manifest={expected}, actual={source_type_counts.get(source_type, 0)}"
            )

    expected_scindex_ids = manifest.get("scindex_distinct_global_id_count")
    if isinstance(expected_scindex_ids, int) and ids_with_scindex != expected_scindex_ids:
        raise SystemExit(
            f"SCINDEX distinct GlobalID count mismatch: "
            f"manifest={expected_scindex_ids}, actual={ids_with_scindex}"
        )

    scindex_source_rows = []
    for source_key, data in sorted(scindex_references_by_source.items()):
        scindex_source_rows.append({
            "sourceFile": data["sourceFile"],
            "references": data["references"],
            "uniqueGlobalIds": len(data["globalIds"]),
        })

    table_rows = [
        {
            "table": table,
            "references": sum(counts.values()),
            "uniqueGlobalIds": len(table_id_sets[table]),
            "sourceTypes": dict(sorted(counts.items())),
        }
        for table, counts in sorted(table_counts.items())
    ]

    return {
        "schemaVersion": 1,
        "auditType": "apk-global-id-reference-coverage",
        "catalog": {
            "gameDataVersion": root.name,
            "globalIdManifestSha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        },
        "classificationRules": {
            "logic_csv_entity_candidate": (
                "At least one CSV reference is under logic/ and its raw source row "
                "matches the exact GlobalID and indexed Name."
            ),
            "other_csv_identifier": (
                "CSV reference exists, but no direct logic/ CSV identity is present; "
                "do not assume this is an artwork item."
            ),
            "scindex_reference_identifier": (
                "SCINDEX reference exists without a CSV reference; preserve its "
                "SCINDEX source namespace and do not promote it to an entity."
            ),
            "mixed_source_identifier": (
                "The same value appears in multiple source namespaces or in both "
                "logic and non-logic CSV contexts; review provenance before promotion."
            ),
            "other_source_identifier": "Reference source type is not CSV or SCINDEX.",
        },
        "counts": {
            "uniqueGlobalIds": len(seen_ids),
            "references": reference_count,
            "sourceTypeReferences": dict(sorted(source_type_counts.items())),
            "directLogicCsvReferences": direct_logic_csv_reference_count,
            "uniqueIdsWithDirectLogicCsv": ids_with_logic_csv,
            "otherCsvReferences": other_csv_reference_count,
            "uniqueIdsWithOtherCsv": ids_with_other_csv,
            "scindexReferences": scindex_reference_count,
            "uniqueIdsWithScindex": ids_with_scindex,
            "mixedSourceIds": mixed_ids,
            "classificationCounts": dict(sorted(classification_counts.items())),
            "csvSourceTablesValidated": len(row_cache),
            "csvReferencesVerifiedAgainstRawRows": csv_references_verified,
            "logicCsvReferencesVerified": direct_logic_csv_reference_count,
            "nonLogicCsvReferencesVerified": other_csv_reference_count,
            "nonLogicCsvReferencesListed": len(non_logic_csv_references),
            "scindexSourceFiles": len(scindex_source_rows),
        },
        "tables": table_rows,
        "scindexSources": scindex_source_rows,
        "nonLogicCsvReferences": sorted(
            non_logic_csv_references,
            key=lambda item: (
                str(item.get("table") or ""),
                str(item.get("globalId") or ""),
                int(item.get("rowIndex") or -1),
            ),
        ),
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Audit every GlobalID-index reference without collapsing source namespaces."
    )
    parser.add_argument("--version-root", help="Catalog directory; defaults to data/latest.json.")
    parser.add_argument("--output", help="Output JSON path; defaults inside global-id-index/.")
    parser.add_argument("--summary-only", action="store_true", help="Print only summary counts.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.version_root:
        root = Path(args.version_root).resolve()
    else:
        pointer = read_json(Path("data/latest.json"))
        version = pointer.get("active_catalog", {}).get("game_data_version")
        if not version:
            raise SystemExit("data/latest.json has no active_catalog.game_data_version")
        root = (Path("data/generated") / str(version)).resolve()
    if not root.is_dir():
        raise SystemExit(f"Catalog directory does not exist: {root}")

    report = build_report(root)
    if args.summary_only:
        print(json.dumps({"catalog": report["catalog"], "counts": report["counts"]}, ensure_ascii=False, indent=2))
        return 0

    destination = (
        Path(args.output).resolve()
        if args.output
        else root / "global-id-index" / "reference-coverage-audit.json"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(destination),
        "catalog": report["catalog"],
        "counts": report["counts"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
