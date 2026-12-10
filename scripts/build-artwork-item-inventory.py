#!/usr/bin/env python3
"""Build a conservative artwork-item candidate inventory from direct APK GlobalID rows."""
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
        raise SystemExit(f"Unsafe relative path in manifest: {relative}") from error
    return candidate


def explicit_base(table: str, raw: dict[str, Any]) -> tuple[str | None, list[dict[str, str]]]:
    """Return only a Base explicitly named in source values; numeric enum codes stay UNKNOWN."""
    evidence: list[dict[str, str]] = []
    candidates: set[str] = set()
    for field in ("Base", "BaseType", "VillageType", "HomeType"):
        value = raw.get(field)
        if value in (None, ""):
            continue
        text_value = str(value).strip().upper()
        mapped: str | None = None
        if text_value in {"HOME", "BUILDER", "GLOBAL"}:
            mapped = text_value
        elif field == "HomeType" and table == "logic/village_backgrounds" and text_value == "BB":
            mapped = "BUILDER"
        evidence.append({"field": field, "sourceValue": str(value)})
        if mapped:
            candidates.add(mapped)
    if len(candidates) == 1:
        return next(iter(candidates)), evidence
    return None, evidence


def build_inventory(root: Path) -> dict[str, Any]:
    links_root = safe_path(root, "logic-asset-links")
    manifest_path = links_root / "manifest.json"
    manifest = read_json(manifest_path)
    manifest_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    direct_rows = 0
    continuation_rows_skipped = 0
    rows_without_direct_id = 0
    source_row_count = 0
    table_counts: Counter[str] = Counter()

    for table_entry in manifest.get("tables", []):
        table = str(table_entry.get("table") or "")
        if not table:
            raise SystemExit("Logic asset link manifest contains a table without a name")
        for chunk in table_entry.get("chunks", []):
            payload = read_json(safe_path(links_root, str(chunk.get("path") or "")))
            records = payload.get("records")
            if not isinstance(records, list):
                raise SystemExit(f"Expected records array in {chunk.get('path')}")
            if len(records) != int(chunk.get("record_count", -1)):
                raise SystemExit(f"Record count mismatch in {chunk.get('path')}")
            for record in records:
                source_row_count += 1
                identity = record.get("identity_context") or {}
                identity_status = identity.get("status")
                raw = record.get("raw_entity_fields") or {}

                if identity_status == "continuation_row_candidate":
                    continuation_rows_skipped += 1
                    continue
                if identity_status != "direct_global_id":
                    rows_without_direct_id += 1
                    continue

                global_id = str(raw.get("GlobalID") or "").strip()
                if not global_id:
                    raise SystemExit(
                        f"Row marked direct_global_id has blank source GlobalID: {table} row {record.get('source_row_index')}"
                    )
                anchor = identity.get("anchor") or {}
                if str(anchor.get("global_id") or "").strip() != global_id:
                    raise SystemExit(
                        f"Direct source GlobalID disagrees with identity anchor: {table} row {record.get('source_row_index')}"
                    )

                name = str(raw.get("Name") or "").strip()
                if not name:
                    raise SystemExit(
                        f"Row marked direct_global_id has blank source Name: {table} row {record.get('source_row_index')}"
                    )

                base, base_evidence = explicit_base(table, raw)
                tid = str(raw.get("TID") or "").strip()
                info_tid = str(raw.get("InfoTID") or "").strip()
                reference = {
                    "table": table,
                    "sourceFile": str(table) + ".csv",
                    "sourceRowIndex": int(record.get("source_row_index", 0)),
                    "globalIdField": "GlobalID",
                    "globalIdValue": global_id,
                    "nameField": "Name",
                    "nameValue": name,
                    "tid": tid or None,
                    "infoTid": info_tid or None,
                    "identityStatus": "direct_global_id",
                    "baseEvidence": base_evidence,
                }
                grouped[global_id].append({
                    "reference": reference,
                    "name": name,
                    "table": table,
                    "base": base,
                    "tid": tid,
                    "infoTid": info_tid,
                })
                direct_rows += 1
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
        bases = sorted({item["base"] for item in source_rows if item["base"]})
        distinct_base_evidence = {
            (entry["field"], entry["sourceValue"])
            for item in source_rows
            for entry in item["reference"]["baseEvidence"]
        }
        if len(names) > 1:
            name_conflicts += 1
        if len(bases) > 1:
            base_conflicts += 1

        base = bases[0] if len(bases) == 1 else "UNKNOWN"
        if base != "UNKNOWN":
            known_base_count += 1
        category = tables[0].removeprefix("logic/") if len(tables) == 1 else "multi_source"
        tids = sorted({item["tid"] for item in source_rows if item["tid"]})
        info_tids = sorted({item["infoTid"] for item in source_rows if item["infoTid"]})
        review_status = "IN_REVIEW" if len(names) > 1 or len(bases) > 1 else "NOT_REVIEWED"
        items.append({
            "dataId": global_id,
            "name": names[0],
            "sourceNames": names,
            "base": base,
            "category": category,
            "sourceTables": tables,
            "catalogFingerprint": root.name,
            "coverageStatus": "UNKNOWN",
            "reviewStatus": review_status,
            "tids": tids,
            "infoTids": info_tids,
            "baseEvidenceValues": [
                {"field": field, "sourceValue": value}
                for field, value in sorted(distinct_base_evidence)
            ],
            "sourceReferences": [item["reference"] for item in source_rows],
        })

    return {
        "schemaVersion": 1,
        "inventoryType": "direct-apk-global-id-artwork-item-candidates",
        "catalog": {
            "gameDataVersion": root.name,
            "sourceApkBuildVersion": manifest.get("source_apk_build_version"),
            "sourceApkSha256": manifest.get("source_apk_sha256"),
        },
        "source": {
            "manifest": "logic-asset-links/manifest.json",
            "manifestSha256": manifest_sha,
            "selectionRule": (
                "Only rows whose identity_context.status is direct_global_id and whose "
                "raw_entity_fields.GlobalID equals identity_context.anchor.global_id are included. "
                "Continuation rows with inherited group IDs are excluded."
            ),
            "baseRule": (
                "Only literal HOME/BUILDER/GLOBAL source values are interpreted. Numeric VillageType "
                "codes and blank values remain UNKNOWN."
            ),
        },
        "counts": {
            "logicRowsScanned": source_row_count,
            "directGlobalIdRows": direct_rows,
            "continuationRowsExcluded": continuation_rows_skipped,
            "otherRowsWithoutDirectGlobalId": rows_without_direct_id,
            "uniqueDirectGlobalIds": len(items),
            "itemsWithKnownBaseFromLiteralSourceValue": known_base_count,
            "itemsWithUnknownBase": len(items) - known_base_count,
            "itemsWithNameConflict": name_conflicts,
            "itemsWithBaseConflict": base_conflicts,
            "sourceTablesWithDirectIds": len(table_counts),
        },
        "tableCounts": dict(sorted(table_counts.items())),
        "items": items,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a candidate inventory from direct source GlobalID rows; continuation rows are never promoted."
    )
    parser.add_argument("--version-root", help="Catalog directory; defaults to data/latest.json.")
    parser.add_argument("--output", help="Output JSON path; defaults to artwork-registry/item-inventory.candidates.json under the catalog.")
    parser.add_argument("--summary-only", action="store_true", help="Print counts only and do not write inventory.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.version_root:
        root = Path(args.version_root).resolve()
    else:
        latest = read_json(Path("data/latest.json"))
        version = latest.get("active_catalog", {}).get("game_data_version")
        if not version:
            raise SystemExit("data/latest.json has no active_catalog.game_data_version")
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

    destination = Path(args.output).resolve() if args.output else root / "artwork-registry" / "item-inventory.candidates.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(destination),
        "gameDataVersion": inventory["catalog"]["gameDataVersion"],
        "counts": inventory["counts"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
