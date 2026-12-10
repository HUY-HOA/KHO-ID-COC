#!/usr/bin/env python3
"""Build a complete, source-preserving provenance report for the GlobalID index.

This report classifies existing GlobalID references by their recorded source.
It does not promote SCINDEX or non-logic CSV references into artwork items,
and it never changes the canonical GlobalID or artwork registries.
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
        raise SystemExit(f"Unsafe relative path in GlobalID manifest: {relative}") from error
    return candidate


def id_sort_key(value: str) -> tuple[int, str]:
    return (len(value), value)


def classify_reference(reference: dict[str, Any]) -> str:
    source_type = str(reference.get("source_type") or "")
    table = str(reference.get("table") or "")
    if source_type == "csv":
        return "direct_logic_csv" if table.startswith("logic/") else "non_logic_csv"
    if source_type == "scindex":
        return "scindex"
    return "other"


def build_report(root: Path) -> dict[str, Any]:
    root = root.resolve()
    manifest_path = safe_path(root, "global-id-index/manifest.json")
    manifest = read_json(manifest_path)
    manifest_sha256 = hashlib.sha256(manifest_path.read_bytes()).hexdigest()

    chunks = manifest.get("chunks")
    if not isinstance(chunks, list) or not chunks:
        raise SystemExit("global-id-index/manifest.json has no chunks")

    ids_seen: set[str] = set()
    records: list[dict[str, Any]] = []
    reference_counts: Counter[str] = Counter()
    ids_by_category: dict[str, set[str]] = defaultdict(set)
    refs_by_csv_table: Counter[str] = Counter()
    refs_by_scindex_file: Counter[str] = Counter()
    refs_by_other_source: Counter[str] = Counter()
    source_type_counts: Counter[str] = Counter()
    total_references = 0

    for chunk in chunks:
        relative = str(chunk.get("path") or "")
        if not relative:
            raise SystemExit("GlobalID chunk entry has no path")
        payload = read_json(safe_path(root, relative))
        ids = payload.get("ids")
        if not isinstance(ids, list):
            raise SystemExit(f"Expected ids array in {relative}")
        expected_count = chunk.get("id_count")
        if not isinstance(expected_count, int) or len(ids) != expected_count:
            raise SystemExit(
                f"GlobalID count mismatch in {relative}: "
                f"manifest={expected_count} actual={len(ids)}"
            )

        for entry in ids:
            if not isinstance(entry, dict):
                raise SystemExit(f"Invalid GlobalID entry in {relative}")
            global_id = str(entry.get("global_id") or "").strip()
            if not global_id:
                raise SystemExit(f"Blank GlobalID in {relative}")
            if global_id in ids_seen:
                raise SystemExit(f"Duplicate GlobalID across index chunks: {global_id}")
            ids_seen.add(global_id)

            references = entry.get("references")
            if not isinstance(references, list):
                raise SystemExit(f"GlobalID {global_id} has an invalid references array")

            categorized: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for reference in references:
                if not isinstance(reference, dict):
                    raise SystemExit(f"Invalid source reference for GlobalID {global_id}")
                source_type = str(reference.get("source_type") or "")
                source_file = str(reference.get("source_file") or "")
                if not source_type or not source_file:
                    raise SystemExit(
                        f"GlobalID {global_id} has a source reference without source_type/source_file"
                    )

                category = classify_reference(reference)
                if category in {"direct_logic_csv", "non_logic_csv"}:
                    table = str(reference.get("table") or "")
                    row_index = reference.get("row_index")
                    if not table or not isinstance(row_index, int):
                        raise SystemExit(
                            f"GlobalID {global_id}: CSV reference lacks table/row_index"
                        )
                    refs_by_csv_table[table] += 1
                elif category == "scindex":
                    row_index = reference.get("row_index")
                    if not isinstance(row_index, int):
                        raise SystemExit(
                            f"GlobalID {global_id}: SCINDEX reference lacks row_index"
                        )
                    refs_by_scindex_file[source_file] += 1
                else:
                    refs_by_other_source[source_file] += 1

                categorized[category].append(dict(reference))
                reference_counts[category] += 1
                source_type_counts[source_type] += 1
                ids_by_category[category].add(global_id)
                total_references += 1

            records.append({
                "globalId": global_id,
                "referenceCount": len(references),
                "sourceCategories": sorted(categorized),
                "referenceCountsByCategory": {
                    category: len(categorized[category])
                    for category in sorted(categorized)
                },
                "references": [
                    reference
                    for category in sorted(categorized)
                    for reference in sorted(
                        categorized[category],
                        key=lambda item: (
                            str(item.get("source_file") or ""),
                            str(item.get("table") or ""),
                            int(item.get("row_index") or 0),
                            int(item.get("source_index") or 0),
                        ),
                    )
                ],
            })

    records.sort(key=lambda item: id_sort_key(item["globalId"]))

    declared_ids = manifest.get("unique_global_id_count")
    declared_references = manifest.get("reference_count")
    declared_csv_references = manifest.get("csv_global_id_reference_count")
    declared_scindex_references = manifest.get("scindex_global_id_reference_count")
    if isinstance(declared_ids, int) and len(ids_seen) != declared_ids:
        raise SystemExit(
            f"GlobalID total mismatch: manifest={declared_ids} actual={len(ids_seen)}"
        )
    if isinstance(declared_references, int) and total_references != declared_references:
        raise SystemExit(
            f"GlobalID reference total mismatch: manifest={declared_references} "
            f"actual={total_references}"
        )

    actual_csv = reference_counts["direct_logic_csv"] + reference_counts["non_logic_csv"]
    actual_scindex = reference_counts["scindex"]
    if isinstance(declared_csv_references, int) and actual_csv != declared_csv_references:
        raise SystemExit(
            f"CSV GlobalID reference total mismatch: manifest={declared_csv_references} "
            f"actual={actual_csv}"
        )
    if (
        isinstance(declared_scindex_references, int)
        and actual_scindex != declared_scindex_references
    ):
        raise SystemExit(
            f"SCINDEX GlobalID reference total mismatch: manifest={declared_scindex_references} "
            f"actual={actual_scindex}"
        )

    return {
        "schemaVersion": 1,
        "reportType": "global-id-source-provenance",
        "catalog": {
            "gameDataVersion": str(manifest.get("game_version") or root.name),
        },
        "source": {
            "manifest": "global-id-index/manifest.json",
            "manifestSha256": manifest_sha256,
            "classificationRules": {
                "direct_logic_csv": (
                    "source_type=csv and table starts with logic/; source references "
                    "remain source rows, not automatic artwork approvals."
                ),
                "non_logic_csv": (
                    "source_type=csv and table does not start with logic/; kept separate "
                    "from logic entity/item identities."
                ),
                "scindex": (
                    "source_type=scindex; kept as SCINDEX/resource provenance, never "
                    "relabelled as CSV entity identity, ShortID, UUID or artwork mapping."
                ),
                "other": "Any source type outside the CSV and SCINDEX categories is preserved verbatim.",
            },
        },
        "summary": {
            "uniqueGlobalIds": len(ids_seen),
            "sourceReferences": total_references,
            "sourceTypeCounts": dict(sorted(source_type_counts.items())),
            "referenceCountsByCategory": {
                category: reference_counts[category]
                for category in ("direct_logic_csv", "non_logic_csv", "scindex", "other")
            },
            "uniqueGlobalIdsByCategory": {
                category: len(ids_by_category[category])
                for category in ("direct_logic_csv", "non_logic_csv", "scindex", "other")
            },
            "csvReferencesByTable": dict(sorted(refs_by_csv_table.items())),
            "scindexReferencesBySourceFile": dict(sorted(refs_by_scindex_file.items())),
            "otherReferencesBySourceFile": dict(sorted(refs_by_other_source.items())),
        },
        "ids": records,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Audit all GlobalID references by exact source provenance."
    )
    parser.add_argument(
        "--version-root",
        help="Catalog directory; defaults to the active catalog from data/latest.json.",
    )
    parser.add_argument(
        "--output",
        help="Output JSON path; defaults to global-id-provenance-report.json in the catalog.",
    )
    parser.add_argument(
        "--summary-only",
        action="store_true",
        help="Print only summary counts and source group counts.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.version_root:
        root = Path(args.version_root).resolve()
    else:
        latest = read_json(Path("data/latest.json"))
        version = (latest.get("active_catalog") or {}).get("game_data_version")
        if not version:
            raise SystemExit("data/latest.json has no active_catalog.game_data_version")
        root = (Path("data/generated") / str(version)).resolve()
    if not root.is_dir():
        raise SystemExit(f"Catalog directory does not exist: {root}")

    report = build_report(root)
    if args.summary_only:
        print(json.dumps({
            "catalog": report["catalog"],
            "summary": report["summary"],
        }, ensure_ascii=False, indent=2))
        return 0

    destination = (
        Path(args.output).resolve()
        if args.output
        else root / "global-id-provenance-report.json"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(destination),
        "catalog": report["catalog"],
        "summary": report["summary"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
