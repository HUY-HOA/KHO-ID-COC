#!/usr/bin/env python3
"""Build an exact source-field to movie-clip SCINDEX crosswalk for Builder Base buildings."""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

TARGET_GLOBAL_IDS = {
    "1000044", "1000048", "1000041", "1000050", "1000055", "1000043",
    "1000054", "1000045", "1000056", "1000057", "1000052", "1000063", "1000081",
}
EXPECTED_FIELDS = {
    "ExportName": (125, 125, 125, 0),
    "ExportNameConstruction": (13, 8, 3, 5),
    "ExportNameLocked": (2, 2, 2, 0),
    "ExportNameBuildAnim": (49, 9, 4, 5),
    "ExportNameDamaged": (18, 12, 4, 8),
    "ExportNameBase": (93, 45, 18, 27),
    "AlternateExportName": (15, 15, 15, 0),
    "ExportNameTriggered": (10, 10, 10, 0),
    "ExportNameUpgradeAnim": (5, 5, 5, 0),
    "AlternateUpgradeExportName": (5, 5, 5, 0),
}
CSV_COLUMNS = [
    "catalog_fingerprint", "global_id", "entity_name", "base", "category", "tid",
    "info_tid", "village_type", "building_level", "level_count", "source_file",
    "source_row_index", "source_row_kind", "global_id_field_present_on_level_row",
    "identity_basis", "source_export_field", "export_name", "source_container_path",
    "source_reference_index_status", "source_reference_match_method",
    "source_reference_relation", "source_asset_keys", "matched_asset_filenames",
    "pair_reference_row_count", "pair_distinct_source_field_count", "pair_source_fields",
    "scindex_exact_pair_status", "scindex_table", "scindex_source_row_index",
    "scindex_source_key_index", "scindex_key_hex", "scindex_checksum_u64",
    "scindex_payload_offset", "scindex_payload_size_bytes", "scindex_payload_sha256",
    "scindex_path_evidence_matches", "scindex_swf_asset_mapping_status",
    "stored_container_path", "stored_container_sha256", "runtime_mapping_status",
    "asset_role_status", "visual_review_status",
]


NAME_ONLY_CANDIDATE_COLUMNS = [
    "source_container_path",
    "export_name",
    "source_reference_row_count",
    "source_export_fields",
    "source_row_indices",
    "global_ids",
    "entity_names",
    "building_levels",
    "candidate_swf_path",
    "candidate_scindex_source_row_index",
    "candidate_scindex_source_key_hex",
    "candidate_swf_asset_mapping_status",
    "candidate_stored_container_path",
    "candidate_container_sha256",
    "candidate_path_evidence_matches",
    "exact_pair_status",
    "candidate_status",
    "decision_status",
    "runtime_mapping_status",
    "asset_role_status",
]

CANDIDATE_USAGE_COLUMNS = [
    "source_container_path", "export_name", "source_reference_row_count",
    "source_export_fields", "source_row_indices", "source_global_ids",
    "source_entity_names", "source_building_levels", "candidate_swf_path",
    "candidate_scindex_source_row_index", "candidate_scindex_source_key_hex",
    "candidate_swf_asset_mapping_status", "candidate_stored_container_path",
    "candidate_container_sha256", "candidate_path_evidence_matches",
    "same_path_exact_source_reference_row_count", "same_path_exact_source_reference_tables",
    "same_path_exact_source_reference_fields", "same_path_exact_source_reference_global_ids",
    "same_path_exact_source_reference_entities", "same_path_exact_source_reference_rows",
    "same_path_other_global_ids", "same_path_other_entity_names",
    "candidate_container_direct_swf_reference_count", "candidate_container_direct_swf_reference_sources",
    "source_field_role_hint", "visual_preview_status", "exact_pair_status", "candidate_status",
    "decision_status", "runtime_mapping_status", "asset_role_status",
]

class AuditError(RuntimeError):
    """Raised when source evidence or exact-join invariants fail."""


@dataclass(frozen=True)
class Expectations:
    reference_rows: int | None = None
    unique_pairs: int | None = None
    matched_pairs: int | None = None
    missing_pairs: int | None = None
    movie_clip_rows: int | None = None
    entity_count: int | None = None
    require_field_counts: bool = False


STRICT_EXPECTATIONS = Expectations(
    reference_rows=335,
    unique_pairs=228,
    matched_pairs=183,
    missing_pairs=45,
    movie_clip_rows=26675,
    entity_count=13,
    require_field_counts=True,
)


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
    require(path.is_file(), f"{label}: file does not exist: {raw}")
    return path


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
            writer = csv.DictWriter(
                stream, fieldnames=CSV_COLUMNS, extrasaction="ignore",
                lineterminator="\n",
            )
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
    except OSError as exc:
        raise AuditError(f"Cannot write crosswalk {path}: {exc}") from exc




def write_name_only_candidate_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(
                stream, fieldnames=NAME_ONLY_CANDIDATE_COLUMNS,
                extrasaction="ignore", lineterminator="\n",
            )
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
    except OSError as exc:
        raise AuditError(f"Cannot write name-only candidate crosswalk {path}: {exc}") from exc


def build_name_only_candidate_rows(summary: dict[str, Any]) -> list[dict[str, Any]]:
    """Flatten alternate-path name matches while preserving that they are not exact pairs."""
    output: list[dict[str, Any]] = []
    for candidate in summary.get("missing_pair_name_only_candidates", []):
        sources = candidate.get("source_references") or []
        fields = sorted({str(item.get("source_export_field") or "") for item in sources if item.get("source_export_field")})
        source_rows = sorted({str(item.get("source_row_index") or "") for item in sources if item.get("source_row_index")}, key=int)
        global_ids = sorted({str(item.get("global_id") or "") for item in sources if item.get("global_id")})
        entities = sorted({str(item.get("entity_name") or "") for item in sources if item.get("entity_name")})
        levels = sorted({str(item.get("building_level") or "") for item in sources if item.get("building_level")}, key=int)
        for match in candidate.get("other_path_matches", []):
            output.append({
                "source_container_path": candidate.get("source_container", ""),
                "export_name": candidate.get("export_name", ""),
                "source_reference_row_count": len(sources),
                "source_export_fields": ";".join(fields),
                "source_row_indices": ";".join(source_rows),
                "global_ids": ";".join(global_ids),
                "entity_names": ";".join(entities),
                "building_levels": ";".join(levels),
                "candidate_swf_path": match.get("swf_path", ""),
                "candidate_scindex_source_row_index": match.get("source_row_index", ""),
                "candidate_scindex_source_key_hex": match.get("source_key_hex", ""),
                "candidate_swf_asset_mapping_status": match.get("swf_asset_mapping_status", ""),
                "candidate_stored_container_path": match.get("stored_container_path", ""),
                "candidate_container_sha256": match.get("stored_container_sha256", ""),
                "candidate_path_evidence_matches": str(match.get("path_evidence_matches", "")).lower()
                    if match.get("path_evidence_matches") is not None else "",
                "exact_pair_status": "NO_EXACT_PAIR",
                "candidate_status": candidate.get("candidate_status", "FOUND_OTHER_PATH"),
                "decision_status": "UNREVIEWED_DO_NOT_MAP",
                "runtime_mapping_status": "NOT_CREATED",
                "asset_role_status": "UNKNOWN",
            })
    output.sort(key=lambda row: (
        row["source_container_path"], row["export_name"], row["candidate_swf_path"],
        str(row["candidate_scindex_source_row_index"]),
    ))
    return output







def build_candidate_usage_evidence(
    candidate_rows: list[dict[str, Any]],
    reference_rows: list[dict[str, str]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Add source-index usage evidence without promoting name-only candidates to exact mappings."""
    output: list[dict[str, Any]] = []
    for candidate in candidate_rows:
        origin_ids = {
            value for value in str(candidate.get("global_ids") or "").split(";") if value
        }
        path = str(candidate.get("candidate_swf_path") or "")
        export_name = str(candidate.get("export_name") or "")
        exact_uses = [
            row for row in reference_rows
            if row.get("relation") == "export_inside_asset_container"
            and row.get("status") == "matched"
            and row.get("container_reference") == path
            and row.get("export_name") == export_name
        ]
        direct_swf = [
            row for row in reference_rows
            if row.get("field") == "SWF"
            and row.get("status") == "matched"
            and row.get("value") == path
        ]
        other_entity_uses = [
            row for row in exact_uses
            if row.get("global_id") and row.get("global_id") not in origin_ids
        ]

        def unique_values(rows: list[dict[str, str]], key: str) -> list[str]:
            return sorted({str(row.get(key) or "") for row in rows if row.get(key)})

        fields = str(candidate.get("source_export_fields") or "")
        role_hint = {
            "ExportNameBase": "BASE_COMPONENT_CANDIDATE",
            "ExportNameConstruction": "CONSTRUCTION_ARTWORK_CANDIDATE",
            "ExportNameBuildAnim": "UPGRADE_ANIMATION_CANDIDATE",
            "ExportNameDamaged": "DAMAGED_ARTWORK_CANDIDATE",
        }.get(fields, "OTHER_CANDIDATE")
        output.append({
            **candidate,
            "source_global_ids": candidate.get("global_ids", ""),
            "source_entity_names": candidate.get("entity_names", ""),
            "source_building_levels": candidate.get("building_levels", ""),
            "same_path_exact_source_reference_row_count": len(exact_uses),
            "same_path_exact_source_reference_tables": ";".join(unique_values(exact_uses, "table")),
            "same_path_exact_source_reference_fields": ";".join(unique_values(exact_uses, "field")),
            "same_path_exact_source_reference_global_ids": ";".join(unique_values(exact_uses, "global_id")),
            "same_path_exact_source_reference_entities": ";".join(unique_values(exact_uses, "entity_name")),
            "same_path_exact_source_reference_rows": ";".join(sorted(
                unique_values(exact_uses, "source_row_index"), key=int
            )),
            "same_path_other_global_ids": ";".join(unique_values(other_entity_uses, "global_id")),
            "same_path_other_entity_names": ";".join(unique_values(other_entity_uses, "entity_name")),
            "candidate_container_direct_swf_reference_count": len(direct_swf),
            "candidate_container_direct_swf_reference_sources": ";".join(
                f"{row.get('table', '')}:{row.get('source_row_index', '')}:"
                f"{row.get('global_id', '')}:{row.get('entity_name', '')}"
                for row in direct_swf
            ),
            "source_field_role_hint": role_hint,
            "visual_preview_status": "RENDERED_SC_STUDIO_0.6.2_OFFLINE_HUMAN_REVIEW_PENDING",
        })
    output.sort(key=lambda row: (
        str(row.get("source_container_path") or ""),
        str(row.get("export_name") or ""),
        str(row.get("candidate_swf_path") or ""),
        str(row.get("candidate_scindex_source_row_index") or ""),
    ))
    summary = {
        "candidate_rows": len(output),
        "candidate_rows_with_same_path_exact_source_use": sum(
            1 for row in output if int(row["same_path_exact_source_reference_row_count"]) > 0
        ),
        "candidate_rows_without_same_path_exact_source_use": sum(
            1 for row in output if int(row["same_path_exact_source_reference_row_count"]) == 0
        ),
        "candidate_rows_used_by_other_global_ids": sum(
            1 for row in output if row["same_path_other_global_ids"]
        ),
        "candidate_source_reference_rows_across_all_source_tables": sum(
            int(row["same_path_exact_source_reference_row_count"]) for row in output
        ),
        "direct_swf_reference_counts_by_container": {
            path: max(int(row["candidate_container_direct_swf_reference_count"]) for row in output if row["candidate_swf_path"] == path)
            for path in sorted({str(row["candidate_swf_path"]) for row in output})
        },
    }
    return output, summary


def write_candidate_usage_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(
                stream, fieldnames=CANDIDATE_USAGE_COLUMNS,
                extrasaction="ignore", lineterminator="\n",
            )
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
    except OSError as exc:
        raise AuditError(f"Cannot write candidate usage evidence {path}: {exc}") from exc




def build_crosswalk(
    exports_root: Path,
    version_root: Path,
    *,
    expectations: Expectations | None = STRICT_EXPECTATIONS,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Join source-field references to full movie-clip SCINDEX by exact path/name only."""
    index_path = exports_root / "asset-reference-index.csv"
    primary_path = exports_root / "builder-base-level-export-crosswalk.csv"
    manifest_path = version_root / "assetdata-links" / "manifest.json"
    _, reference_rows_all = read_csv(index_path)
    primary_header, primary_rows = read_csv(primary_path)

    required_primary = {
        "global_id", "entity_name", "base", "category", "tid", "info_tid",
        "village_type", "building_level", "level_count", "source_file",
        "source_row_index", "source_row_kind", "global_id_field_present_on_level_row",
        "identity_basis", "stored_container_path", "stored_container_sha256",
    }
    require(required_primary.issubset(set(primary_header)),
            "Primary Builder Base crosswalk is missing required columns")
    primary_by_source_row: dict[str, dict[str, str]] = {}
    for row in primary_rows:
        source_row = str(row.get("source_row_index") or "")
        require(source_row and source_row not in primary_by_source_row,
                f"Primary crosswalk has a blank or duplicate source row: {source_row}")
        primary_by_source_row[source_row] = row

    references = [
        row for row in reference_rows_all
        if row.get("source_file") == "logic/buildings.csv"
        and row.get("global_id") in TARGET_GLOBAL_IDS
        and row.get("field") != "SWF"
    ]
    require(bool(references), "No Builder Base export reference rows found")
    pair_references: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    field_rows: Counter[str] = Counter()
    entity_ids: set[str] = set()
    seen_source_fields: set[tuple[str, str]] = set()
    for row in references:
        field = row.get("field", "")
        container = row.get("container_reference", "")
        export_name = row.get("export_name", "")
        source_row_index = row.get("source_row_index", "")
        require(field in EXPECTED_FIELDS, f"Unexpected Builder Base export field: {field}")
        require(row.get("relation") == "export_inside_asset_container",
                f"Source row {source_row_index} {field}: unexpected relation")
        require(row.get("status") == "matched" and row.get("match_method") == "paired_container_path",
                f"Source row {source_row_index} {field}: container path is not paired")
        require(container in {"sc/buildings.sc", "sc/buildings2.sc"},
                f"Source row {source_row_index} {field}: unexpected container {container}")
        require(bool(export_name) and bool(source_row_index),
                f"Source row {source_row_index} {field}: blank export name or source row")
        primary = primary_by_source_row.get(source_row_index)
        require(primary is not None,
                f"Source row {source_row_index}: absent from primary level crosswalk")
        require(primary.get("global_id") == row.get("global_id")
                and primary.get("entity_name") == row.get("entity_name"),
                f"Source row {source_row_index}: GlobalID/entity context disagrees with primary crosswalk")
        require(primary.get("base") == "BUILDER" and primary.get("village_type") == "1",
                f"Source row {source_row_index}: primary crosswalk does not identify Builder Base")
        source_field_key = (source_row_index, field)
        require(source_field_key not in seen_source_fields,
                f"Duplicate source row/field reference: {source_field_key}")
        seen_source_fields.add(source_field_key)
        pair_references[(container, export_name)].append(row)
        field_rows[field] += 1
        entity_ids.add(row["global_id"])

    manifest = read_json(manifest_path)
    tables = manifest.get("tables")
    require(isinstance(tables, list), "assetdata-links manifest has no tables array")
    table = next((item for item in tables if item.get("table_name") == "movie-clip"), None)
    require(isinstance(table, dict), "assetdata-links manifest has no movie-clip table")
    declared_count = int(table.get("record_count", -1))
    chunks = table.get("chunks")
    require(isinstance(chunks, list) and chunks, "movie-clip manifest has no chunks")
    indexed_records: dict[tuple[str, str], dict[str, Any]] = {}
    name_index: dict[str, list[dict[str, Any]]] = defaultdict(list)
    wanted_export_names = {export_name for _container, export_name in pair_references}
    scanned_count = 0
    for chunk in chunks:
        relative = str(chunk.get("path") or "")
        chunk_path = safe_file(version_root / "assetdata-links", relative,
                               "movie-clip SCINDEX link chunk")
        payload = read_json(chunk_path)
        records = payload.get("records")
        require(isinstance(records, list), f"{relative}: records array is missing")
        expected_chunk_count = int(chunk.get("record_count", -1))
        require(len(records) == expected_chunk_count,
                f"{relative}: record count {len(records)} differs from manifest {expected_chunk_count}")
        scanned_count += len(records)
        for record in records:
            swf_path = str(record.get("swf_path") or "")
            export_name = str(record.get("export_name") or "")
            if not swf_path or not export_name:
                continue
            if export_name in wanted_export_names:
                name_index[export_name].append(record)
            pair = (swf_path, export_name)
            if pair not in pair_references:
                continue
            require(pair not in indexed_records,
                    f"Ambiguous exact movie-clip pair occurs more than once: {pair}")
            indexed_records[pair] = record

    require(scanned_count == declared_count,
            f"Scanned {scanned_count} movie-clip rows, manifest declares {declared_count}")

    output_rows: list[dict[str, Any]] = []
    field_pairs: dict[str, dict[str, set[tuple[str, str]]]] = defaultdict(
        lambda: {"all": set(), "matched": set(), "missing": set()}
    )
    source_rows_matched = 0
    source_rows_missing = 0
    for source in references:
        pair = (source["container_reference"], source["export_name"])
        pair_list = pair_references[pair]
        pair_fields = sorted({item["field"] for item in pair_list})
        scindex = indexed_records.get(pair)
        primary = primary_by_source_row[source["source_row_index"]]
        field = source["field"]
        field_pairs[field]["all"].add(pair)
        if scindex:
            field_pairs[field]["matched"].add(pair)
            source_rows_matched += 1
        else:
            field_pairs[field]["missing"].add(pair)
            source_rows_missing += 1

        swf_asset = (scindex or {}).get("swf_asset") or {}
        asset_map = swf_asset.get("asset_map") or {}
        payload_ref = (scindex or {}).get("payload_reference") or {}
        path_evidence = (scindex or {}).get("path_evidence") or {}
        if scindex:
            require(path_evidence.get("paths_match") is True,
                    f"Exact pair {pair}: flatbuffer/value-index SWF paths disagree")
            require(swf_asset.get("mapping_status") == "matched_exact",
                    f"Exact pair {pair}: SWF asset mapping is not exact")
            require(asset_map.get("storage_path") == primary.get("stored_container_path"),
                    f"Exact pair {pair}: stored SC path disagrees with primary crosswalk")
            require(asset_map.get("sha256") == primary.get("stored_container_sha256"),
                    f"Exact pair {pair}: stored SC SHA-256 disagrees with primary crosswalk")
            require(re.fullmatch(r"[0-9a-f]{32}", str(scindex.get("source_key_hex") or "")) is not None,
                    f"Exact pair {pair}: invalid 128-bit SCINDEX key")
            require(re.fullmatch(r"[0-9a-f]{64}", str(payload_ref.get("payload_sha256") or "")) is not None,
                    f"Exact pair {pair}: invalid payload SHA-256")

        output_rows.append({
            "catalog_fingerprint": manifest.get("game_data_version", ""),
            "global_id": source.get("global_id", ""),
            "entity_name": source.get("entity_name", ""),
            "base": primary.get("base", ""),
            "category": primary.get("category", ""),
            "tid": primary.get("tid", ""),
            "info_tid": primary.get("info_tid", ""),
            "village_type": primary.get("village_type", ""),
            "building_level": primary.get("building_level", ""),
            "level_count": primary.get("level_count", ""),
            "source_file": source.get("source_file", ""),
            "source_row_index": source.get("source_row_index", ""),
            "source_row_kind": primary.get("source_row_kind", ""),
            "global_id_field_present_on_level_row": primary.get("global_id_field_present_on_level_row", ""),
            "identity_basis": primary.get("identity_basis", ""),
            "source_export_field": field,
            "export_name": source.get("export_name", ""),
            "source_container_path": source.get("container_reference", ""),
            "source_reference_index_status": source.get("status", ""),
            "source_reference_match_method": source.get("match_method", ""),
            "source_reference_relation": source.get("relation", ""),
            "source_asset_keys": source.get("asset_keys", ""),
            "matched_asset_filenames": source.get("matched_asset_filenames", ""),
            "pair_reference_row_count": len(pair_list),
            "pair_distinct_source_field_count": len(pair_fields),
            "pair_source_fields": ";".join(pair_fields),
            "scindex_exact_pair_status": "MATCHED_EXACT" if scindex else "NO_EXACT_SCINDEX_PAIR",
            "scindex_table": "movie-clip" if scindex else "",
            "scindex_source_row_index": (scindex or {}).get("source_row_index", ""),
            "scindex_source_key_index": (scindex or {}).get("source_key_index", ""),
            "scindex_key_hex": (scindex or {}).get("source_key_hex", ""),
            "scindex_checksum_u64": (scindex or {}).get("checksum_u64", ""),
            "scindex_payload_offset": payload_ref.get("payload_offset", ""),
            "scindex_payload_size_bytes": payload_ref.get("payload_size", ""),
            "scindex_payload_sha256": payload_ref.get("payload_sha256", ""),
            "scindex_path_evidence_matches": (
                str(path_evidence.get("paths_match")).lower()
                if path_evidence.get("paths_match") is not None else ""
            ),
            "scindex_swf_asset_mapping_status": swf_asset.get("mapping_status", ""),
            "stored_container_path": asset_map.get("storage_path", ""),
            "stored_container_sha256": asset_map.get("sha256", ""),
            "runtime_mapping_status": "NOT_CREATED",
            "asset_role_status": "UNKNOWN",
            "visual_review_status": (
                "PRIMARY_LEVEL_PREVIEW_GENERATED_HUMAN_REVIEW_PENDING"
                if field == "ExportName" else "NOT_RENDERED_FOR_SECONDARY_EXPORT"
            ),
        })

    matched_pairs = set(indexed_records)
    target_pairs = set(pair_references)
    missing_pairs = target_pairs - matched_pairs
    missing_with_same_name_elsewhere = sum(
        1 for container, export_name in missing_pairs
        if any(str(item.get("swf_path") or "") != container
               for item in name_index.get(export_name, []))
    )
    missing_without_any_name_match = len(missing_pairs) - missing_with_same_name_elsewhere
    name_only_candidates = []
    for container, export_name in sorted(missing_pairs):
        other_records = sorted(
            (
                item for item in name_index.get(export_name, [])
                if str(item.get("swf_path") or "") != container
            ),
            key=lambda item: (
                str(item.get("swf_path") or ""),
                int(item.get("source_row_index") or -1),
            ),
        )
        source_contexts = []
        for reference in pair_references[(container, export_name)]:
            primary = primary_by_source_row[reference["source_row_index"]]
            source_contexts.append({
                "source_export_field": reference.get("field", ""),
                "source_row_index": reference.get("source_row_index", ""),
                "global_id": primary.get("global_id", ""),
                "entity_name": primary.get("entity_name", ""),
                "building_level": primary.get("building_level", ""),
                "global_id_field_present_on_level_row": primary.get("global_id_field_present_on_level_row", ""),
            })
        name_only_candidates.append({
            "source_container": container,
            "export_name": export_name,
            "candidate_status": "FOUND_OTHER_PATH" if other_records else "NO_MOVIE_CLIP_NAME_MATCH",
            "source_references": source_contexts,
            "other_path_matches": [{
                "swf_path": item.get("swf_path"),
                "source_row_index": item.get("source_row_index"),
                "source_key_hex": item.get("source_key_hex"),
                "swf_asset_mapping_status": (item.get("swf_asset") or {}).get("mapping_status", ""),
                "stored_container_path": ((item.get("swf_asset") or {}).get("asset_map") or {}).get("storage_path", ""),
                "stored_container_sha256": ((item.get("swf_asset") or {}).get("asset_map") or {}).get("sha256", ""),
                "path_evidence_matches": ((item.get("path_evidence") or {}).get("paths_match")),
            } for item in other_records],
        })
    field_summary: dict[str, Any] = {}
    for field in sorted(field_rows):
        all_pairs = field_pairs[field]["all"]
        matched = field_pairs[field]["matched"]
        missing = field_pairs[field]["missing"]
        field_summary[field] = {
            "source_rows": field_rows[field],
            "unique_pairs": len(all_pairs),
            "matched_exact_pairs": len(matched),
            "missing_exact_pairs": len(missing),
        }

    summary = {
        "catalog_fingerprint": manifest.get("game_data_version"),
        "target_global_id_count": len(entity_ids),
        "source_reference_rows": len(references),
        "unique_container_export_pairs": len(target_pairs),
        "exact_scindex_pairs": len(matched_pairs),
        "missing_exact_scindex_pairs": len(missing_pairs),
        "ambiguous_scindex_pairs": 0,
        "missing_pairs_with_same_export_name_in_other_path": missing_with_same_name_elsewhere,
        "missing_pairs_with_no_movie_clip_name_match_anywhere": missing_without_any_name_match,
        "missing_pair_name_only_candidates": name_only_candidates,
        "movie_clip_scindex_rows_scanned": scanned_count,
        "movie_clip_scindex_rows_declared": declared_count,
        "source_reference_rows_with_exact_scindex_pair": source_rows_matched,
        "source_reference_rows_without_exact_scindex_pair": source_rows_missing,
        "field_summary": field_summary,
        "matching_policy": "Exact (source container_reference == SCINDEX swf_path) AND (source export_name == SCINDEX export_name); no fuzzy, basename, or name-only matches.",
    }

    if expectations is not None:
        for name in ("reference_rows", "unique_pairs", "matched_pairs", "missing_pairs",
                     "movie_clip_rows", "entity_count"):
            expected = getattr(expectations, name)
            if expected is not None:
                actual_key = {
                    "reference_rows": "source_reference_rows",
                    "unique_pairs": "unique_container_export_pairs",
                    "matched_pairs": "exact_scindex_pairs",
                    "missing_pairs": "missing_exact_scindex_pairs",
                    "movie_clip_rows": "movie_clip_scindex_rows_scanned",
                    "entity_count": "target_global_id_count",
                }[name]
                require(summary[actual_key] == expected,
                        f"{actual_key}: expected {expected}, found {summary[actual_key]}")
        if expectations.require_field_counts:
            require(set(field_summary) == set(EXPECTED_FIELDS),
                    "Source export field set differs from the audited baseline")
            for field, (source_n, unique_n, matched_n, missing_n) in EXPECTED_FIELDS.items():
                actual = field_summary[field]
                observed = (
                    actual["source_rows"], actual["unique_pairs"],
                    actual["matched_exact_pairs"], actual["missing_exact_pairs"],
                )
                require(observed == (source_n, unique_n, matched_n, missing_n),
                        f"{field}: expected {(source_n, unique_n, matched_n, missing_n)}, found {observed}")

    return output_rows, summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exports-root", type=Path, required=True)
    parser.add_argument("--version-root", type=Path, required=True)
    parser.add_argument("--output-csv", type=Path, required=True)
    parser.add_argument("--summary-json", type=Path, required=True)
    parser.add_argument("--output-name-candidates-csv", type=Path, required=True,
                        help="Write name-only alternate-path candidates separately; these are not exact mappings.")
    parser.add_argument("--output-candidate-usage-evidence-csv", type=Path, required=True,
                        help="Write exact source-use evidence for alternate-path candidates without approving them.")
    parser.add_argument("--allow-nonbaseline-fixture", action="store_true",
                        help="Skip fixed 19.32.2 production row-count expectations (for tests only).")
    args = parser.parse_args()
    try:
        expected = None if args.allow_nonbaseline_fixture else STRICT_EXPECTATIONS
        rows, summary = build_crosswalk(
            args.exports_root, args.version_root, expectations=expected,
        )
        write_csv(args.output_csv, rows)
        candidate_rows = build_name_only_candidate_rows(summary)
        write_name_only_candidate_csv(args.output_name_candidates_csv, candidate_rows)
        _, all_reference_rows = read_csv(args.exports_root / "asset-reference-index.csv")
        usage_rows, usage_summary = build_candidate_usage_evidence(candidate_rows, all_reference_rows)
        write_candidate_usage_csv(args.output_candidate_usage_evidence_csv, usage_rows)
        summary["name_only_candidate_crosswalk_rows"] = len(candidate_rows)
        summary["candidate_usage_evidence"] = usage_summary
        args.summary_json.parent.mkdir(parents=True, exist_ok=True)
        args.summary_json.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
        )
    except (AuditError, OSError) as exc:
        print(f"BUILDER BASE SECONDARY EXPORT AUDIT FAILED: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
