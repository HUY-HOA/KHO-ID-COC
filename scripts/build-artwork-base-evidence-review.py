#!/usr/bin/env python3
"""Build item-level Base evidence review from exact APK logic source rows.

This report never decodes numeric enums by guesswork and never changes the
canonical artwork registry. It records raw evidence and review hints only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

BASE_FIELDS = ("Base", "BaseType", "VillageType", "HomeType", "VillageBase")
LITERAL_BASES = {"HOME", "BUILDER", "GLOBAL"}
NUMERIC_RE = re.compile(r"^[+-]?\d+$")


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


def safe_path(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise SystemExit(f"Unsafe relative path: {relative}") from error
    return candidate


def source_row(
    catalog_root: Path,
    cache: dict[str, dict[int, dict[str, Any]]],
    table: str,
    row_index: int,
    data_id: str,
    expected_name: str,
) -> dict[str, Any]:
    if table not in cache:
        table_path = safe_path(catalog_root, f"tables/{table}.json")
        payload = read_json(table_path)
        rows = payload.get("rows")
        if not isinstance(rows, list):
            raise SystemExit(f"Expected rows array in {table_path}")
        indexed: dict[int, dict[str, Any]] = {}
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("_row_index"), int):
                raise SystemExit(f"Invalid source row in {table_path}")
            index = row["_row_index"]
            if index in indexed:
                raise SystemExit(f"Duplicate source row index {index} in {table_path}")
            indexed[index] = row
        cache[table] = indexed

    raw = cache[table].get(row_index)
    if raw is None:
        raise SystemExit(f"Missing raw row: {table} row {row_index}")
    if str(raw.get("GlobalID") or "").strip() != data_id:
        raise SystemExit(
            f"GlobalID mismatch: item {data_id}, {table} row {row_index}"
        )
    raw_name = str(raw.get("Name") or "").strip()
    if expected_name and raw_name != expected_name:
        raise SystemExit(
            f"Name mismatch: item {data_id}, {table} row {row_index}"
        )
    return raw


def classify_item(
    item: dict[str, Any],
    catalog_root: Path,
    cache: dict[str, dict[int, dict[str, Any]]],
) -> dict[str, Any]:
    data_id = str(item.get("dataId") or "").strip()
    name = str(item.get("name") or "").strip()
    references = item.get("sourceReferences")
    if not data_id or not isinstance(references, list) or not references:
        raise SystemExit(f"Invalid item identity record: {data_id!r}")

    evidence: list[dict[str, Any]] = []
    row_provenance: list[dict[str, Any]] = []
    literal_candidates: set[str] = set()
    numeric_values: list[dict[str, str]] = []

    for ref in references:
        if not isinstance(ref, dict) or ref.get("sourceType") != "csv":
            raise SystemExit(f"Invalid CSV source reference for item {data_id}")
        table = str(ref.get("table") or "")
        row_index = ref.get("sourceRowIndex")
        if not table.startswith("logic/") or not isinstance(row_index, int):
            raise SystemExit(f"Invalid source table/row for item {data_id}")
        raw = source_row(catalog_root, cache, table, row_index, data_id, name)
        row_provenance.append({
            "table": table,
            "sourceFile": ref.get("sourceFile"),
            "sourceRowIndex": row_index,
            "globalIdField": "GlobalID",
            "globalIdValue": data_id,
            "nameField": "Name",
            "nameValue": name,
        })

        for field in BASE_FIELDS:
            raw_value = raw.get(field)
            if raw_value in (None, ""):
                continue
            value = str(raw_value).strip()
            normalized = value.upper()
            if normalized in LITERAL_BASES:
                literal_candidates.add(normalized)
                evidence.append({
                    "table": table,
                    "sourceRowIndex": row_index,
                    "field": field,
                    "rawValue": value,
                    "evidenceType": "literal_base_value",
                    "candidateBase": normalized,
                })
            elif field == "HomeType" and table == "logic/village_backgrounds" and normalized == "BB":
                literal_candidates.add("BUILDER")
                evidence.append({
                    "table": table,
                    "sourceRowIndex": row_index,
                    "field": field,
                    "rawValue": value,
                    "evidenceType": "documented_home_type_literal",
                    "candidateBase": "BUILDER",
                })
            elif NUMERIC_RE.fullmatch(value):
                numeric_values.append({"field": field, "rawValue": value})
                evidence.append({
                    "table": table,
                    "sourceRowIndex": row_index,
                    "field": field,
                    "rawValue": value,
                    "evidenceType": "numeric_enum_unresolved",
                    "candidateBase": None,
                })
            else:
                evidence.append({
                    "table": table,
                    "sourceRowIndex": row_index,
                    "field": field,
                    "rawValue": value,
                    "evidenceType": "noncanonical_literal",
                    "candidateBase": None,
                })

    name_hints: list[str] = []
    upper_name = name.upper()
    if upper_name.startswith("BB "):
        name_hints.append("NAME_PREFIX_BB")
    if upper_name.endswith("_VILLAGE2"):
        name_hints.append("NAME_SUFFIX_VILLAGE2")
    if any(ref.get("table", "").startswith("logic/capital_") for ref in row_provenance):
        name_hints.append("SOURCE_TABLE_CAPITAL_NAMESPACE")

    if len(literal_candidates) == 1:
        status = "LITERAL_BASE_CANDIDATE"
        candidate_base = next(iter(literal_candidates))
    elif len(literal_candidates) > 1:
        status = "CONFLICTING_LITERAL_BASE_VALUES"
        candidate_base = None
    elif numeric_values:
        status = "NUMERIC_ENUM_REQUIRES_DEFINITION"
        candidate_base = None
    elif name_hints:
        status = "NAME_OR_TABLE_HINT_ONLY"
        candidate_base = None
    else:
        status = "NO_BASE_EVIDENCE"
        candidate_base = None

    return {
        "dataId": data_id,
        "name": name,
        "category": item.get("category"),
        "existingCanonicalBase": item.get("base", "UNKNOWN"),
        "candidateBase": candidate_base,
        "reviewStatus": status,
        "nameHints": name_hints,
        "sourceRows": row_provenance,
        "rawBaseEvidence": evidence,
    }


def build_report(catalog_root: Path, inventory_path: Path) -> dict[str, Any]:
    inventory = read_json(inventory_path)
    items = inventory.get("items")
    if not isinstance(items, list):
        raise SystemExit("Candidate inventory has no items array")

    cache: dict[str, dict[int, dict[str, Any]]] = {}
    results = [
        classify_item(item, catalog_root, cache)
        for item in items
        if isinstance(item, dict)
    ]
    if len(results) != len(items):
        raise SystemExit("Candidate inventory contains a non-object item")
    ids = [item["dataId"] for item in results]
    if len(ids) != len(set(ids)):
        raise SystemExit("Candidate inventory has duplicate dataId values")

    status_counts = Counter(item["reviewStatus"] for item in results)
    hint_counts = Counter(
        hint for item in results for hint in item["nameHints"]
    )
    field_value_counts: Counter[str] = Counter()
    for item in results:
        for evidence in item["rawBaseEvidence"]:
            if evidence["evidenceType"] == "numeric_enum_unresolved":
                key = "|".join([
                    evidence["table"],
                    evidence["field"],
                    evidence["rawValue"],
                ])
                field_value_counts[key] += 1

    return {
        "schemaVersion": 1,
        "catalog": inventory.get("catalog"),
        "sourceInventory": {
            "path": inventory_path.name,
            "sha256": hashlib.sha256(inventory_path.read_bytes()).hexdigest(),
        },
        "policy": (
            "No numeric enum interpretation. No name-only Base assignment. "
            "Only literal canonical values already present in the raw source "
            "are emitted as candidateBase; every candidate still requires review. "
            "This report does not modify canonical artwork-registry/registry.json."
        ),
        "counts": {
            "itemCount": len(results),
            "sourceRowsVerified": sum(len(item["sourceRows"]) for item in results),
            "literalBaseCandidateCount": status_counts["LITERAL_BASE_CANDIDATE"],
            "numericEnumRequiresDefinitionCount": status_counts["NUMERIC_ENUM_REQUIRES_DEFINITION"],
            "conflictingLiteralBaseCount": status_counts["CONFLICTING_LITERAL_BASE_VALUES"],
            "nameOrTableHintOnlyCount": status_counts["NAME_OR_TABLE_HINT_ONLY"],
            "noBaseEvidenceCount": status_counts["NO_BASE_EVIDENCE"],
        },
        "nameHintCounts": dict(sorted(hint_counts.items())),
        "numericEnumValueCounts": {
            key: field_value_counts[key] for key in sorted(field_value_counts)
        },
        "items": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build source-row-level Base evidence review for APK artwork items."
    )
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument(
        "--inventory",
        type=Path,
        help="Candidate inventory; defaults to artwork-registry/item-inventory.candidates.json",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Output report; defaults to artwork-registry/base-evidence-review.json",
    )
    args = parser.parse_args()
    root = args.catalog_root.resolve()
    inventory = args.inventory or root / "artwork-registry" / "item-inventory.candidates.json"
    output = args.output or root / "artwork-registry" / "base-evidence-review.json"
    report = build_report(root, inventory)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report["counts"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
