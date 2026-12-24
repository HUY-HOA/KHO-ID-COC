#!/usr/bin/env python3
"""Audit all ExportNameBase references against the complete movie-clip SCINDEX."""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from typing import Any

CSV_COLUMNS = [
    "catalog_fingerprint", "source_table", "source_file", "source_row_index",
    "global_id", "entity_name", "text_id", "source_export_field", "export_name",
    "source_container_path", "source_reference_index_status",
    "source_reference_match_method", "source_reference_relation",
    "source_asset_keys", "matched_asset_filenames",
    "source_pair_reference_row_count", "source_pair_distinct_global_ids",
    "source_pair_global_ids", "source_pair_entities", "source_pair_source_rows",
    "scindex_exact_pair_status", "scindex_source_row_index",
    "scindex_source_key_index", "scindex_key_hex", "scindex_checksum_u64",
    "scindex_payload_offset", "scindex_payload_size_bytes", "scindex_payload_sha256",
    "scindex_path_evidence_matches", "scindex_swf_asset_mapping_status",
    "scindex_stored_container_path", "scindex_stored_container_sha256",
    "same_export_name_other_path_candidate_count", "same_export_name_other_paths",
    "same_export_name_other_scindex_rows", "same_export_name_other_key_hexes",
    "candidate_decision_status", "runtime_mapping_status", "asset_role_status",
]


BUILDING_BASE_CANDIDATE_COLUMNS = [
    "catalog_fingerprint", "source_container_path", "export_name",
    "source_pair_reference_row_count", "source_tables", "source_global_ids",
    "source_entities", "source_source_rows", "source_path_exact_pair_status",
    "candidate_swf_path", "candidate_scindex_source_row_index",
    "candidate_scindex_source_key_index", "candidate_scindex_key_hex",
    "candidate_scindex_checksum_u64", "candidate_payload_offset",
    "candidate_payload_size_bytes", "candidate_payload_sha256",
    "candidate_path_evidence_matches", "candidate_swf_asset_mapping_status",
    "candidate_stored_container_path", "candidate_stored_container_sha256",
    "candidate_status", "decision_status", "runtime_mapping_status",
    "asset_role_status",
]


class AuditError(RuntimeError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AuditError(message)


def safe_file(root: Path, relative: str, label: str) -> Path:
    raw = str(relative or "").replace("\\", "/")
    posix = PurePosixPath(raw)
    require(bool(raw) and not posix.is_absolute() and ".." not in posix.parts,
            f"{label}: unsafe relative path {raw!r}")
    path = (root / Path(*posix.parts)).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError as exc:
        raise AuditError(f"{label}: path escapes root: {raw}") from exc
    require(path.is_file(), f"{label}: missing file {raw}")
    return path


def read_json(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AuditError(f"Cannot read JSON {path}: {exc}") from exc
    require(isinstance(payload, dict), f"Expected JSON object at {path}")
    return payload


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            require(reader.fieldnames is not None, f"CSV header missing: {path}")
            return list(reader.fieldnames), [
                {k: (v or "") for k, v in row.items()} for row in reader
            ]
    except OSError as exc:
        raise AuditError(f"Cannot read CSV {path}: {exc}") from exc


def write_csv(path: Path, rows: list[dict[str, Any]], columns: list[str] = CSV_COLUMNS) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    except OSError as exc:
        raise AuditError(f"Cannot write CSV {path}: {exc}") from exc


def build_audit(
    exports_root: Path,
    version_root: Path,
    *,
    expected_source_rows: int | None = None,
    expected_unique_pairs: int | None = None,
    expected_movie_clip_rows: int | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    _, source_all = read_csv(exports_root / "asset-reference-index.csv")
    source_rows = [
        row for row in source_all
        if row.get("field") == "ExportNameBase"
        and row.get("relation") == "export_inside_asset_container"
    ]
    require(bool(source_rows), "No ExportNameBase source-reference rows found")

    pair_refs: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    seen_source = set()
    for row in source_rows:
        pair = (row.get("container_reference", ""), row.get("export_name", ""))
        require(bool(pair[0]) and bool(pair[1]), f"Blank source container/export pair at row {row.get('source_row_index')}")
        require(row.get("status") == "matched" and row.get("match_method") == "paired_container_path",
                f"Source ExportNameBase row {row.get('source_row_index')} has no paired container")
        key = (row.get("source_file", ""), row.get("source_row_index", ""), row.get("field", ""))
        require(key not in seen_source, f"Duplicate source file/row/field reference: {key}")
        seen_source.add(key)
        pair_refs[pair].append(row)

    manifest = read_json(version_root / "assetdata-links" / "manifest.json")
    tables = manifest.get("tables")
    require(isinstance(tables, list), "assetdata-links manifest missing tables")
    movie_clip = next((item for item in tables if item.get("table_name") == "movie-clip"), None)
    require(isinstance(movie_clip, dict), "movie-clip table missing from manifest")
    declared_rows = int(movie_clip.get("record_count", -1))
    chunks = movie_clip.get("chunks")
    require(isinstance(chunks, list) and chunks, "movie-clip chunk list missing")

    exact_records: dict[tuple[str, str], dict[str, Any]] = {}
    name_records: dict[str, list[dict[str, Any]]] = defaultdict(list)
    names = {export_name for _path, export_name in pair_refs}
    scanned_rows = 0
    for chunk in chunks:
        rel = str(chunk.get("path") or "")
        chunk_path = safe_file(version_root / "assetdata-links", rel, "movie-clip chunk")
        payload = read_json(chunk_path)
        records = payload.get("records")
        require(isinstance(records, list), f"{rel}: records array missing")
        expected_count = int(chunk.get("record_count", -1))
        require(len(records) == expected_count, f"{rel}: manifest count mismatch")
        scanned_rows += len(records)
        for record in records:
            path = str(record.get("swf_path") or "")
            name = str(record.get("export_name") or "")
            if name in names:
                name_records[name].append(record)
            pair = (path, name)
            if pair not in pair_refs:
                continue
            require(pair not in exact_records, f"Duplicate exact movie-clip pair: {pair}")
            exact_records[pair] = record

    require(scanned_rows == declared_rows,
            f"Scanned {scanned_rows} movie-clip rows, manifest declares {declared_rows}")

    output: list[dict[str, Any]] = []
    table_summary: dict[str, dict[str, Any]] = defaultdict(lambda: {
        "source_rows": 0, "unique_pairs": set(), "exact_pairs": set(),
        "missing_pairs": set(), "missing_with_name_elsewhere": set(),
    })
    container_summary: dict[str, dict[str, Any]] = defaultdict(lambda: {
        "source_rows": 0, "unique_pairs": set(), "exact_pairs": set(),
        "missing_pairs": set(),
    })
    occurrence_exact = occurrence_missing = 0

    for pair in sorted(pair_refs):
        pair_list = pair_refs[pair]
        path, name = pair
        exact = exact_records.get(pair)
        alternatives = sorted(
            (
                record for record in name_records.get(name, [])
                if str(record.get("swf_path") or "") != path
            ),
            key=lambda record: (str(record.get("swf_path") or ""), int(record.get("source_row_index") or -1)),
        )
        alt_paths = sorted({str(record.get("swf_path") or "") for record in alternatives if record.get("swf_path")})
        alt_rows = sorted({str(record.get("source_row_index")) for record in alternatives if record.get("source_row_index") is not None}, key=int)
        alt_keys = sorted({str(record.get("source_key_hex") or "") for record in alternatives if record.get("source_key_hex")})
        pair_gids = sorted({row.get("global_id", "") for row in pair_list if row.get("global_id")})
        pair_entities = sorted({row.get("entity_name", "") for row in pair_list if row.get("entity_name")})
        pair_source_rows = sorted({row.get("source_row_index", "") for row in pair_list if row.get("source_row_index")}, key=int)

        swf_asset = (exact or {}).get("swf_asset") or {}
        asset_map = swf_asset.get("asset_map") or {}
        payload_ref = (exact or {}).get("payload_reference") or {}
        path_evidence = (exact or {}).get("path_evidence") or {}
        if exact:
            require(path_evidence.get("paths_match") is True,
                    f"Exact pair {pair}: SCINDEX SWF path evidence mismatch")
            require(swf_asset.get("mapping_status") == "matched_exact",
                    f"Exact pair {pair}: SWF asset mapping is not exact")
            require(re.fullmatch(r"[0-9a-f]{32}", str(exact.get("source_key_hex") or "")) is not None,
                    f"Exact pair {pair}: invalid SCINDEX key")
            require(re.fullmatch(r"[0-9a-f]{64}", str(payload_ref.get("payload_sha256") or "")) is not None,
                    f"Exact pair {pair}: invalid payload SHA-256")

        exact_status = "MATCHED_EXACT" if exact else "NO_EXACT_PAIR"
        candidate_status = (
            "NOT_A_CANDIDATE_EXACT_SOURCE_PAIR" if exact else
            "FOUND_OTHER_PATH_NAME_ONLY" if alternatives else
            "NO_NAME_MATCH_IN_MOVIE_CLIP"
        )
        if exact:
            occurrence_exact += len(pair_list)
        else:
            occurrence_missing += len(pair_list)

        for source in pair_list:
            table = source.get("table", "")
            ts = table_summary[table]
            ts["source_rows"] += 1
            ts["unique_pairs"].add(pair)
            (ts["exact_pairs"] if exact else ts["missing_pairs"]).add(pair)
            if not exact and alternatives:
                ts["missing_with_name_elsewhere"].add(pair)
            cs = container_summary[path]
            cs["source_rows"] += 1
            cs["unique_pairs"].add(pair)
            (cs["exact_pairs"] if exact else cs["missing_pairs"]).add(pair)

            output.append({
                "catalog_fingerprint": manifest.get("game_data_version", ""),
                "source_table": source.get("table", ""),
                "source_file": source.get("source_file", ""),
                "source_row_index": source.get("source_row_index", ""),
                "global_id": source.get("global_id", ""),
                "entity_name": source.get("entity_name", ""),
                "text_id": source.get("text_id", ""),
                "source_export_field": "ExportNameBase",
                "export_name": name,
                "source_container_path": path,
                "source_reference_index_status": source.get("status", ""),
                "source_reference_match_method": source.get("match_method", ""),
                "source_reference_relation": source.get("relation", ""),
                "source_asset_keys": source.get("asset_keys", ""),
                "matched_asset_filenames": source.get("matched_asset_filenames", ""),
                "source_pair_reference_row_count": len(pair_list),
                "source_pair_distinct_global_ids": len(pair_gids),
                "source_pair_global_ids": ";".join(pair_gids),
                "source_pair_entities": ";".join(pair_entities),
                "source_pair_source_rows": ";".join(pair_source_rows),
                "scindex_exact_pair_status": exact_status,
                "scindex_source_row_index": (exact or {}).get("source_row_index", ""),
                "scindex_source_key_index": (exact or {}).get("source_key_index", ""),
                "scindex_key_hex": (exact or {}).get("source_key_hex", ""),
                "scindex_checksum_u64": (exact or {}).get("checksum_u64", ""),
                "scindex_payload_offset": payload_ref.get("payload_offset", ""),
                "scindex_payload_size_bytes": payload_ref.get("payload_size", ""),
                "scindex_payload_sha256": payload_ref.get("payload_sha256", ""),
                "scindex_path_evidence_matches": path_evidence.get("paths_match", ""),
                "scindex_swf_asset_mapping_status": swf_asset.get("mapping_status", ""),
                "scindex_stored_container_path": asset_map.get("storage_path", ""),
                "scindex_stored_container_sha256": asset_map.get("sha256", ""),
                "same_export_name_other_path_candidate_count": len(alternatives),
                "same_export_name_other_paths": ";".join(alt_paths),
                "same_export_name_other_scindex_rows": ";".join(alt_rows),
                "same_export_name_other_key_hexes": ";".join(alt_keys),
                "candidate_decision_status": "UNREVIEWED_DO_NOT_MAP" if not exact and alternatives else "NO_CANDIDATE_OR_NO_NAME_MATCH",
                "runtime_mapping_status": "NOT_CREATED",
                "asset_role_status": "UNKNOWN",
            })

    output.sort(key=lambda row: (
        row["source_table"], row["source_file"], int(row["source_row_index"] or -1),
        row["source_container_path"], row["export_name"],
    ))
    exact_pairs = set(exact_records)
    source_pairs = set(pair_refs)
    missing = source_pairs - exact_pairs


    building_bases_candidates: list[dict[str, Any]] = []
    missing_pairs = set(pair_refs) - set(exact_records)
    for source_path, export_name in sorted(missing_pairs):
        candidate_records = [
            record for record in name_records.get(export_name, [])
            if str(record.get("swf_path") or "") == "sc/building_bases.sc"
        ]
        if not candidate_records:
            continue
        require(len(candidate_records) == 1,
                f"Ambiguous building_bases.sc candidate for {(source_path, export_name)}")
        record = candidate_records[0]
        require((record.get("path_evidence") or {}).get("paths_match") is True,
                f"building_bases.sc candidate {(source_path, export_name)} has inconsistent path evidence")
        swf_asset = record.get("swf_asset") or {}
        asset_map = swf_asset.get("asset_map") or {}
        payload_ref = record.get("payload_reference") or {}
        require(swf_asset.get("mapping_status") == "matched_exact",
                f"building_bases.sc candidate {(source_path, export_name)} does not have exact SWF asset mapping")
        require(asset_map.get("storage_path") == "attachment-assets/files/sc/building_bases.sc",
                f"building_bases.sc candidate {(source_path, export_name)} has unexpected stored path")
        require(re.fullmatch(r"[0-9a-f]{32}", str(record.get("source_key_hex") or "")) is not None,
                f"building_bases.sc candidate {(source_path, export_name)} has invalid key")
        require(re.fullmatch(r"[0-9a-f]{64}", str(payload_ref.get("payload_sha256") or "")) is not None,
                f"building_bases.sc candidate {(source_path, export_name)} has invalid payload SHA-256")
        pair_list = pair_refs[(source_path, export_name)]
        building_bases_candidates.append({
            "catalog_fingerprint": manifest.get("game_data_version", ""),
            "source_container_path": source_path,
            "export_name": export_name,
            "source_pair_reference_row_count": len(pair_list),
            "source_tables": ";".join(sorted({row.get("table", "") for row in pair_list if row.get("table")})),
            "source_global_ids": ";".join(sorted({row.get("global_id", "") for row in pair_list if row.get("global_id")})),
            "source_entities": ";".join(sorted({row.get("entity_name", "") for row in pair_list if row.get("entity_name")})),
            "source_source_rows": ";".join(sorted({row.get("source_row_index", "") for row in pair_list if row.get("source_row_index")}, key=int)),
            "source_path_exact_pair_status": "NO_EXACT_PAIR",
            "candidate_swf_path": "sc/building_bases.sc",
            "candidate_scindex_source_row_index": record.get("source_row_index", ""),
            "candidate_scindex_source_key_index": record.get("source_key_index", ""),
            "candidate_scindex_key_hex": record.get("source_key_hex", ""),
            "candidate_scindex_checksum_u64": record.get("checksum_u64", ""),
            "candidate_payload_offset": payload_ref.get("payload_offset", ""),
            "candidate_payload_size_bytes": payload_ref.get("payload_size", ""),
            "candidate_payload_sha256": payload_ref.get("payload_sha256", ""),
            "candidate_path_evidence_matches": str((record.get("path_evidence") or {}).get("paths_match")).lower(),
            "candidate_swf_asset_mapping_status": swf_asset.get("mapping_status", ""),
            "candidate_stored_container_path": asset_map.get("storage_path", ""),
            "candidate_stored_container_sha256": asset_map.get("sha256", ""),
            "candidate_status": "EXACT_NAME_MATCH_IN_FIELD_SPECIFIC_CONTAINER_CANDIDATE",
            "decision_status": "UNREVIEWED_DO_NOT_MAP",
            "runtime_mapping_status": "NOT_CREATED",
            "asset_role_status": "UNKNOWN",
        })

    missing_with_other_name = sum(
        1 for path, name in missing
        if any(str(r.get("swf_path") or "") != path for r in name_records.get(name, []))
    )
    summary = {
        "catalog_fingerprint": manifest.get("game_data_version"),
        "source_reference_rows": len(source_rows),
        "unique_source_container_export_pairs": len(source_pairs),
        "exact_scindex_pairs": len(exact_pairs),
        "missing_exact_pairs": len(missing),
        "missing_pairs_with_same_name_elsewhere": missing_with_other_name,
        "missing_pairs_with_no_name_anywhere": len(missing) - missing_with_other_name,
        "missing_pairs_with_building_bases_candidate": len(building_bases_candidates),
        "missing_pairs_without_building_bases_candidate": len(missing) - len(building_bases_candidates),
        "ambiguous_exact_pairs": 0,
        "movie_clip_rows_scanned": scanned_rows,
        "movie_clip_rows_declared": declared_rows,
        "source_reference_occurrences_exact": occurrence_exact,
        "source_reference_occurrences_missing": occurrence_missing,
        "by_source_table": {
            table: {
                "source_rows": value["source_rows"],
                "unique_pairs": len(value["unique_pairs"]),
                "exact_pairs": len(value["exact_pairs"]),
                "missing_pairs": len(value["missing_pairs"]),
                "missing_with_name_elsewhere": len(value["missing_with_name_elsewhere"]),
            } for table, value in sorted(table_summary.items())
        },
        "by_source_container": {
            path: {
                "source_rows": value["source_rows"],
                "unique_pairs": len(value["unique_pairs"]),
                "exact_pairs": len(value["exact_pairs"]),
                "missing_pairs": len(value["missing_pairs"]),
            } for path, value in sorted(container_summary.items())
        },
        "matching_policy": "Exact source_container_path == SCINDEX swf_path AND export_name == SCINDEX export_name. Name-only alternate paths are candidate evidence only.",
        "runtime_mapping_created": False,
        "asset_role_approval_created": False,
    }

    if expected_source_rows is not None:
        require(summary["source_reference_rows"] == expected_source_rows,
                f"source_reference_rows expected {expected_source_rows}, got {summary['source_reference_rows']}")
    if expected_unique_pairs is not None:
        require(summary["unique_source_container_export_pairs"] == expected_unique_pairs,
                f"unique_source_container_export_pairs expected {expected_unique_pairs}, got {summary['unique_source_container_export_pairs']}")
    if expected_movie_clip_rows is not None:
        require(summary["movie_clip_rows_scanned"] == expected_movie_clip_rows,
                f"movie_clip_rows_scanned expected {expected_movie_clip_rows}, got {summary['movie_clip_rows_scanned']}")
    return output, building_bases_candidates, summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exports-root", type=Path, required=True)
    parser.add_argument("--version-root", type=Path, required=True)
    parser.add_argument("--output-csv", type=Path, required=True)
    parser.add_argument("--output-building-bases-candidates-csv", type=Path, required=True)
    parser.add_argument("--summary-json", type=Path, required=True)
    parser.add_argument("--expected-source-rows", type=int, default=None)
    parser.add_argument("--expected-unique-pairs", type=int, default=None)
    parser.add_argument("--expected-movie-clip-rows", type=int, default=None)
    args = parser.parse_args()
    try:
        rows, building_bases_candidates, summary = build_audit(
            args.exports_root, args.version_root,
            expected_source_rows=args.expected_source_rows,
            expected_unique_pairs=args.expected_unique_pairs,
            expected_movie_clip_rows=args.expected_movie_clip_rows,
        )
        write_csv(args.output_csv, rows)
        write_csv(args.output_building_bases_candidates_csv, building_bases_candidates, BUILDING_BASE_CANDIDATE_COLUMNS)
        args.summary_json.parent.mkdir(parents=True, exist_ok=True)
        args.summary_json.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
        )
    except (AuditError, OSError) as exc:
        print(f"GLOBAL EXPORTNAMEBASE AUDIT FAILED: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
