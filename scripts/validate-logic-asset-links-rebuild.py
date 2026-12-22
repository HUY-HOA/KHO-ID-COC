#!/usr/bin/env python3
"""Validate a regenerated APK-derived logic-to-SWF crosswalk without approving artwork."""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any

EXPECTED_ABILITY_PAIRS = [
    (3, "Barbarian King", "TID_BARBARIAN_KING", "sc/info_barbarian.sc", "unit_barbarianKing_ability_big"),
    (118, "Archer Queen", "TID_ARCHER_QUEEN", "sc/info_archer.sc", "unit_archerQueen_ability1_big"),
    (233, "Grand Warden", "TID_GRAND_WARDEN", "sc/info_ancientelder.sc", "unit_elder_ability_big"),
    (418, "BB Battle Copter", "TID_HERO_BATTLE_COPTER", "sc/info_battlecopter.sc", "unit_battlecopter_ability_big"),
    (539, "Dragon Duke", "TID_DRAGON_DUKE", "sc/info_battlecopter.sc", "unit_battlecopter_ability_big"),
    (439, "Minion Prince", "TID_MINION_HERO", "sc/info_minion_prince.sc", "unit_minion_prince_ability_big"),
    (358, "Royal Champion", "TID_HERO_ROYAL_CHAMPION", "sc/info_royal_champion.sc", "unit_royal_champion_ability_big"),
    (323, "BB Battle Machine", "TID_WARMACHINE", "sc/info_warmachine.sc", "unit_warmachine_ability_big"),
]

EXPECTED_UNREFERENCED_INFO_FILES = {
    "sc/info_elprimo.sc",
    "sc/info_jolly_ram_rider.sc",
    "sc/info_pumpkin_barbarian.sc",
    "sc/info_rocketeer.sc",
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def read_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(payload, dict), f"Expected JSON object: {path}")
    return payload


def canonical_info_storage_path(value: str) -> bool:
    path = PurePosixPath(value)
    return (
        len(path.parts) == 4
        and path.parts[:3] == ("attachment-assets", "files", "sc")
        and path.name.startswith("info_")
        and path.suffix.lower() == ".sc"
    )


def canonical_info_source_path(value: str) -> bool:
    path = PurePosixPath(value)
    return len(path.parts) == 2 and path.parts[0] == "sc" and path.name.startswith("info_") and path.suffix.lower() == ".sc"


def write_csv(path: Path, rows: list[dict[str, Any]], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def validate(catalog_root: Path, output_json: Path, output_csv: Path) -> dict[str, Any]:
    catalog_root = catalog_root.resolve()
    registry = read_json(catalog_root / "artwork-registry" / "registry.json")
    registry_assets = registry.get("assets")
    require(isinstance(registry_assets, list), "Canonical artwork registry has no assets array")
    info_storage_paths = {
        str(item.get("storagePath"))
        for item in registry_assets
        if isinstance(item, dict) and canonical_info_storage_path(str(item.get("storagePath") or ""))
    }
    require(len(info_storage_paths) == 137,
            f"Expected 137 canonical info SC files, found {len(info_storage_paths)}")

    assetdata_manifest = read_json(catalog_root / "assetdata-links" / "manifest.json")
    require(assetdata_manifest.get("game_data_version") == "19.32.2",
            "assetdata-links manifest fingerprint mismatch")
    assetdata_tables = {item.get("table_name"): item for item in assetdata_manifest.get("tables", [])}
    movie_clip = assetdata_tables.get("movie-clip") or {}
    require(movie_clip.get("record_count") == 26675,
            f"Expected 26,675 exact movie-clip source rows, found {movie_clip.get('record_count')}")

    logic_root = catalog_root / "logic-asset-links"
    manifest = read_json(logic_root / "manifest.json")
    require(manifest.get("game_data_version") == "19.32.2",
            "logic-asset-links manifest fingerprint mismatch")
    require(int(manifest.get("logic_table_count") or 0) >= 90,
            f"Too few logic tables rebuilt: {manifest.get('logic_table_count')}")
    require(int(manifest.get("source_rows_scanned") or 0) > 20000,
            f"Too few source logic rows scanned: {manifest.get('source_rows_scanned')}")

    info_source_paths: set[str] = set()
    ability_rows: dict[tuple[int, str], dict[str, Any]] = {}
    reference_status_counts: Counter[str] = Counter()
    total_records = 0
    total_refs = 0
    table_summaries = manifest.get("tables")
    require(isinstance(table_summaries, list), "Crosswalk manifest has no tables array")

    for table_summary in table_summaries:
        for chunk in table_summary.get("chunks", []):
            relative = str(chunk.get("path") or "")
            require(bool(relative), f"Missing crosswalk chunk path in {table_summary.get('table')}")
            chunk_path = logic_root / relative
            payload = read_json(chunk_path)
            records = payload.get("records")
            require(isinstance(records, list), f"{relative}: records array missing")
            require(len(records) == int(chunk.get("record_count", -1)),
                    f"{relative}: record count does not match manifest")
            total_records += len(records)
            for record in records:
                source_table = str(record.get("source_table") or "")
                source_row = record.get("source_row_index")
                for reference in record.get("asset_references") or []:
                    total_refs += 1
                    for export in reference.get("movie_clip_exports") or []:
                        reference_status_counts[str(export.get("mapping_status") or "UNKNOWN")] += 1
                    path = str(reference.get("source_value") or "")
                    if canonical_info_source_path(path):
                        info_source_paths.add(path)
                if source_table != "logic/heroes":
                    continue
                for reference in record.get("asset_references") or []:
                    if reference.get("source_field") != "BigPictureSWF":
                        continue
                    for export in reference.get("movie_clip_exports") or []:
                        if export.get("export_field") == "AbilityBigPictureExportName":
                            key = (int(source_row), str(export.get("export_name") or ""))
                            ability_rows[key] = {
                                "sourceRowIndex": int(source_row),
                                "name": (record.get("raw_entity_fields") or {}).get("Name"),
                                "tid": (record.get("raw_entity_fields") or {}).get("TID"),
                                "identityContextStatus": (record.get("identity_context") or {}).get("status"),
                                "globalId": (record.get("identity_context") or {}).get("anchor") or {},
                                "swfPath": reference.get("source_value"),
                                "exportField": export.get("export_field"),
                                "exportName": export.get("export_name"),
                                "mappingStatus": export.get("mapping_status"),
                                "assetdataKeyHex": export.get("assetdata_key_hex"),
                                "assetdataRowIndex": export.get("source_row_index"),
                            }

    expected_ability_keys = {(row, export) for row, _name, _tid, _path, export in EXPECTED_ABILITY_PAIRS}
    require(set(ability_rows) == expected_ability_keys,
            f"Ability export pairing mismatch. Expected {sorted(expected_ability_keys)}, got {sorted(ability_rows)}")
    pair_rows: list[dict[str, Any]] = []
    for row, name, tid, path, export_name in EXPECTED_ABILITY_PAIRS:
        found = ability_rows[(row, export_name)]
        require(found["name"] == name, f"Hero row {row}: Name mismatch")
        require(found["tid"] == tid, f"Hero row {row}: TID mismatch")
        require(found["swfPath"] == path, f"Hero row {row}: SWF path mismatch")
        require(found["exportField"] == "AbilityBigPictureExportName", f"Hero row {row}: wrong paired export field")
        require(found["identityContextStatus"] != "direct_global_id",
                f"Hero row {row}: source has no direct GlobalID; refusing to invent one")
        pair_rows.append({
            "sourceTable": "logic/heroes",
            "sourceRowIndex": row,
            "name": name,
            "tid": tid,
            "swfPath": path,
            "exportField": "AbilityBigPictureExportName",
            "exportName": export_name,
            "mappingStatus": found["mappingStatus"],
            "assetdataRowIndex": found["assetdataRowIndex"],
            "assetdataKeyHex": found["assetdataKeyHex"],
            "globalIdAssigned": False,
        })

    expected_missing_paths = EXPECTED_UNREFERENCED_INFO_FILES
    missing_source_paths = {
        f"sc/{PurePosixPath(storage).name}"
        for storage in info_storage_paths
        if f"sc/{PurePosixPath(storage).name}" not in info_source_paths
    }
    require(missing_source_paths == expected_missing_paths,
            f"Unexpected info SC path coverage. Missing: {sorted(missing_source_paths)}")

    report = {
        "schemaVersion": 1,
        "reportType": "rebuilt-apk-logic-asset-links-validation",
        "catalogFingerprint": "19.32.2",
        "sourceApkBuild": "19.32.4",
        "validation": "PASS",
        "summary": {
            "infoScFilesInCanonicalRegistry": len(info_storage_paths),
            "infoScFilesWithLogicPathReferences": len(info_source_paths),
            "infoScFilesWithoutLogicPathReferences": len(missing_source_paths),
            "missingInfoScPaths": sorted(missing_source_paths),
            "logicTablesRebuilt": manifest.get("logic_table_count"),
            "logicSourceRowsScanned": manifest.get("source_rows_scanned"),
            "logicAssetReferences": manifest.get("asset_reference_count"),
            "movieClipExportReferenceStatusCounts": dict(sorted(reference_status_counts.items())),
            "totalCrosswalkRecordsRead": total_records,
            "totalAssetReferencesRead": total_refs,
            "abilityExportSourceRows": len(pair_rows),
            "abilityExportNamesUnique": len({row["exportName"] for row in pair_rows}),
            "globalIdsAssigned": 0,
            "artworkMappingsCreated": 0,
            "runtimeApprovalChanged": False,
            "sourceModified": False,
        },
        "abilityExportPairs": pair_rows,
        "evidenceRules": [
            "AbilityBigPictureExportName is paired only with BigPictureSWF from the exact same logic/heroes source row.",
            "The exact movie-clip SWF-path + ExportName lookup status is retained; missing matches are not manufactured.",
            "logic/heroes rows in this source do not contain direct GlobalID values; no GlobalID is assigned.",
            "The 137 info SC file coverage comparison uses exact canonical stored paths and exact source SWF paths.",
            "No artwork registry mapping, role/Base/level assignment, runtime approval, source SC/SCTX/APK, build or deploy is modified.",
        ],
    }

    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_csv(output_csv, pair_rows, [
        "sourceTable", "sourceRowIndex", "name", "tid", "swfPath", "exportField",
        "exportName", "mappingStatus", "assetdataRowIndex", "assetdataKeyHex", "globalIdAssigned",
    ])
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-csv", type=Path, required=True)
    args = parser.parse_args()
    try:
        validate(args.catalog_root, args.output_json, args.output_csv)
    except Exception as exc:
        raise SystemExit(f"LOGIC ASSET CROSSWALK VALIDATION FAILED: {type(exc).__name__}: {exc}") from exc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
