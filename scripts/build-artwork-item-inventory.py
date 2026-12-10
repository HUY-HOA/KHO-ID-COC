#!/usr/bin/env python3
"""Build artwork-item candidates from direct CSV GlobalID references and exact raw rows."""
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
        raise SystemExit(f"Missing catalog file: {path}") from error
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
        raise SystemExit(f"Unsafe relative path in manifest/reference: {relative}") from error
    return candidate


def explicit_base(table: str, raw: dict[str, Any]) -> tuple[str, list[dict[str, str]]]:
    """Only interpret literal Base values; do not decode numeric enums by guessing."""
    evidence: list[dict[str, str]] = []
    candidates: set[str] = set()
    for field in ("Base", "BaseType", "VillageType", "HomeType", "VillageBase"):
        value = raw.get(field)
        if value in (None, ""):
            continue
        source_value = str(value).strip()
        normalized = source_value.upper()
        if normalized in {"HOME", "BUILDER", "GLOBAL"}:
            candidates.add(normalized)
            evidence.append({"field": field, "sourceValue": source_value})
        elif field == "HomeType" and table == "logic/village_backgrounds" and normalized == "BB":
            candidates.add("BUILDER")
            evidence.append({"field": field, "sourceValue": source_value})
    if len(candidates) == 1:
        return next(iter(candidates)), evidence
    return "UNKNOWN", evidence


def build_inventory(root: Path) -> dict[str, Any]:
    index_root = safe_path(root, "global-id-index")
    manifest_path = index_root / "manifest.json"
    manifest = read_json(manifest_path)
    manifest_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()

    source_tables: dict[str, dict[int, dict[str, Any]]] = {}
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    table_counts: Counter[str] = Counter()
    csv_logic_reference_count = 0
    non_logic_csv_reference_count = 0
    scindex_reference_count = 0
    index_id_count = 0

    chunks = manifest.get("chunks")
    if not isinstance(chunks, list) or not chunks:
        raise SystemExit("global-id-index/manifest.json has no chunks")

    for chunk in chunks:
        relative = str(chunk.get("path") or "")
        payload = read_json(safe_path(root, relative))
        ids = payload.get("ids")
        if not isinstance(ids, list):
            raise SystemExit(f"Expected ids array in {relative}")
        if len(ids) != int(chunk.get("id_count", -1)):
            raise SystemExit(f"GlobalID count mismatch in {relative}")
        index_id_count += len(ids)

        for entry in ids:
            if not isinstance(entry, dict):
                raise SystemExit(f"Invalid GlobalID entry in {relative}")
            global_id = str(entry.get("global_id") or "").strip()
            if not global_id:
                raise SystemExit(f"Blank GlobalID in {relative}")
            references = entry.get("references")
            if not isinstance(references, list):
                raise SystemExit(f"GlobalID {global_id} has invalid references")

            for reference in references:
                if not isinstance(reference, dict):
                    raise SystemExit(f"Invalid source reference for GlobalID {global_id}")
                source_type = reference.get("source_type")
                table = str(reference.get("table") or "")
                if source_type == "scindex":
                    scindex_reference_count += 1
                    continue
                if source_type != "csv":
                    continue
                if not table.startswith("logic/"):
                    non_logic_csv_reference_count += 1
                    continue

                source_file = str(reference.get("source_file") or "")
                row_index = reference.get("row_index")
                if not source_file or not isinstance(row_index, int):
                    raise SystemExit(f"Missing source file/row for GlobalID {global_id}")
                if source_file != table + ".csv":
                    raise SystemExit(
                        f"GlobalID {global_id}: table/source_file mismatch "
                        f"({table} vs {source_file})"
                    )

                if table not in source_tables:
                    table_path = safe_path(root, f"tables/{table}.json")
                    table_payload = read_json(table_path)
                    rows = table_payload.get("rows")
                    if not isinstance(rows, list):
                        raise SystemExit(f"Expected rows array in {table_path}")
                    row_map: dict[int, dict[str, Any]] = {}
                    for row in rows:
                        if not isinstance(row, dict) or not isinstance(row.get("_row_index"), int):
                            raise SystemExit(f"Invalid source row in {table_path}")
                        row_map[row["_row_index"]] = row
                    source_tables[table] = row_map

                raw = source_tables[table].get(row_index)
                if raw is None:
                    raise SystemExit(f"GlobalID {global_id}: source row missing ({table} row {row_index})")
                if str(raw.get("GlobalID") or "").strip() != global_id:
                    raise SystemExit(
                        f"GlobalID {global_id}: source row GlobalID mismatch at {table} row {row_index}"
                    )
                name = str(raw.get("Name") or "").strip()
                indexed_name = str(reference.get("name") or "").strip()
                if not name:
                    raise SystemExit(f"GlobalID {global_id}: source row Name is blank at {table} row {row_index}")
                if indexed_name and indexed_name != name:
                    raise SystemExit(
                        f"GlobalID {global_id}: source row Name mismatch at {table} row {row_index}"
                    )

                tid = str(raw.get("TID") or "").strip()
                info_tid = str(raw.get("InfoTID") or "").strip()
                base, base_evidence = explicit_base(table, raw)
                source_ref = {
                    "sourceType": "csv",
                    "sourceFile": source_file,
                    "table": table,
                    "sourceRowIndex": row_index,
                    "globalIdField": "GlobalID",
                    "globalIdValue": global_id,
                    "nameField": "Name",
                    "nameValue": name,
                    "tid": tid or None,
                    "infoTid": info_tid or None,
                    "identityStatus": "direct_source_global_id",
                    "baseEvidence": base_evidence,
                }
                grouped[global_id].append({
                    "name": name,
                    "table": table,
                    "tid": tid,
                    "infoTid": info_tid,
                    "base": base,
                    "reference": source_ref,
                })
                csv_logic_reference_count += 1
                table_counts[table] += 1

    items: list[dict[str, Any]] = []
    name_conflicts = 0
    base_conflicts = 0
    known_base_count = 0

    for global_id in sorted(grouped, key=lambda value: (len(value), value)):
        source_rows = sorted(
            grouped[global_id],
            key=lambda item: (item["table"], item["reference"]["sourceRowIndex"]),
        )
        names = sorted({item["name"] for item in source_rows})
        tables = sorted({item["table"] for item in source_rows})
        bases = sorted({item["base"] for item in source_rows if item["base"] != "UNKNOWN"})
        if len(names) > 1:
            name_conflicts += 1
        if len(bases) > 1:
            base_conflicts += 1
        base = bases[0] if len(bases) == 1 else "UNKNOWN"
        if base != "UNKNOWN":
            known_base_count += 1

        tids = sorted({item["tid"] for item in source_rows if item["tid"]})
        info_tids = sorted({item["infoTid"] for item in source_rows if item["infoTid"]})
        items.append({
            "dataId": global_id,
            "name": names[0],
            "sourceNames": names,
            "base": base,
            "category": tables[0].removeprefix("logic/") if len(tables) == 1 else "multi_source",
            "sourceTables": tables,
            "catalogFingerprint": root.name,
            "coverageStatus": "UNKNOWN",
            "reviewStatus": "IN_REVIEW" if len(names) > 1 or len(bases) > 1 else "NOT_REVIEWED",
            "tids": tids,
            "infoTids": info_tids,
            "sourceReferences": [item["reference"] for item in source_rows],
        })

    unique_id_count = int(manifest.get("unique_global_id_count", index_id_count))
    if index_id_count != unique_id_count:
        raise SystemExit(
            f"GlobalID index manifest mismatch: declared {unique_id_count}, read {index_id_count}"
        )

    source_apk_build_version = None
    source_apk_sha256 = None
    source_apk_name = None
    source_apk_bytes = None
    latest_path = root.parent.parent / "latest.json"
    if latest_path.is_file():
        latest = read_json(latest_path)
        active_catalog = latest.get("active_catalog") or {}
        if active_catalog.get("game_data_version") == root.name:
            source_apk_build_version = active_catalog.get("source_apk_build_version")
            source_apk_sha256 = active_catalog.get("source_apk_sha256")
            source_apk_name = active_catalog.get("source_apk_name")
            source_apk_bytes = active_catalog.get("source_apk_bytes")

    return {
        "schemaVersion": 1,
        "inventoryType": "direct-apk-csv-global-id-artwork-item-candidates",
        "catalog": {
            "gameDataVersion": root.name,
            "sourceApkBuildVersion": source_apk_build_version,
            "sourceApkSha256": source_apk_sha256,
            "sourceApkName": source_apk_name,
            "sourceApkBytes": source_apk_bytes,
        },
        "source": {
            "manifest": "global-id-index/manifest.json",
            "manifestSha256": manifest_sha,
            "selectionRule": (
                "Only GlobalID references with source_type=csv and table under logic/ are included. "
                "Every candidate is verified against the exact source row's raw GlobalID and Name. "
                "SCINDEX references are not treated as entity/item rows."
            ),
            "baseRule": (
                "Only literal HOME/BUILDER/GLOBAL source values are interpreted. Numeric VillageType "
                "codes and blank values remain UNKNOWN."
            ),
        },
        "counts": {
            "globalIdIndexIds": index_id_count,
            "directCsvLogicGlobalIdReferences": csv_logic_reference_count,
            "otherCsvGlobalIdReferencesExcluded": non_logic_csv_reference_count,
            "scindexGlobalIdReferencesExcluded": scindex_reference_count,
            "uniqueDirectCsvLogicGlobalIds": len(items),
            "itemsWithKnownBaseFromLiteralSourceValue": known_base_count,
            "itemsWithUnknownBase": len(items) - known_base_count,
            "itemsWithNameConflict": name_conflicts,
            "itemsWithBaseConflict": base_conflicts,
            "sourceTablesWithDirectGlobalIds": len(table_counts),
        },
        "tableCounts": dict(sorted(table_counts.items())),
        "items": items,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build artwork-item candidates only from direct APK CSV GlobalID source rows."
    )
    parser.add_argument("--version-root", help="Catalog directory; defaults to data/latest.json.")
    parser.add_argument(
        "--output",
        help="Output JSON path; defaults to artwork-registry/item-inventory.candidates.json under the catalog.",
    )
    parser.add_argument("--summary-only", action="store_true", help="Print counts only and do not write inventory.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.version_root:
        root = Path(args.version_root).resolve()
    else:
        latest = read_json(Path("data/latest.json"))
        version = latest.get("game_data_version")
        if not version:
            raise SystemExit("data/latest.json has no game_data_version")
        root = (Path("data/generated") / str(version)).resolve()
    if not root.is_dir():
        raise SystemExit(f"Catalog directory does not exist: {root}")

    inventory = build_inventory(root)
    if args.summary_only:
        print(json.dumps({
            "gameDataVersion": inventory["catalog"]["gameDataVersion"],
            "counts": inventory["counts"],
            "tableCounts": inventory["tableCounts"],
        }, ensure_ascii=False, indent=2))
        return 0

    destination = (
        Path(args.output).resolve()
        if args.output
        else root / "artwork-registry" / "item-inventory.candidates.json"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(inventory, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(destination),
        "gameDataVersion": inventory["catalog"]["gameDataVersion"],
        "counts": inventory["counts"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
