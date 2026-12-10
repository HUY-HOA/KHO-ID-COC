#!/usr/bin/env python3
"""Build conservative exact-export candidates for unresolved APK asset references.

The tool never changes the canonical asset map. It only links unresolved source
rows to the decoded movie-clip index when an exact export-name occurrence exists,
and labels whether an exact source-row container pair was available.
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


def source_table_path(table: str) -> str:
    if not table.startswith("logic/"):
        raise SystemExit(f"Unexpected unresolved source table: {table}")
    return f"tables/{table}.json"


def row_from_source(
    root: Path,
    table: str,
    row_index: int,
    cache: dict[str, dict[int, dict[str, Any]]],
) -> dict[str, Any]:
    if table not in cache:
        payload = read_json(safe_path(root, source_table_path(table)))
        rows = payload.get("rows")
        if not isinstance(rows, list):
            raise SystemExit(f"Expected rows in {table}")
        mapped: dict[int, dict[str, Any]] = {}
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("_row_index"), int):
                raise SystemExit(f"Invalid source row in {table}")
            if row["_row_index"] in mapped:
                raise SystemExit(f"Duplicate row index in {table}: {row['_row_index']}")
            mapped[row["_row_index"]] = row
        cache[table] = mapped
    row = cache[table].get(row_index)
    if row is None:
        raise SystemExit(f"Missing source row {table}#{row_index}")
    return row


def exact_source_container(row: dict[str, Any], source_field: str) -> tuple[str | None, str | None]:
    """Find a single explicit or inherited SWF container field."""
    candidates = []
    for name, value in row.items():
        if name == source_field or not str(name).casefold().endswith("swf"):
            continue
        raw = str(value or "").strip()
        if raw:
            candidates.append((str(name), raw))
    unique_values = sorted({value for _, value in candidates})
    if len(unique_values) == 1:
        field_names = sorted({name for name, _ in candidates})
        return field_names[0], unique_values[0]
    if len(unique_values) > 1:
        return "(multiple_swf_fields)", None
    return None, None


def load_effective_source_rows(
    root: Path,
    table: str,
    cache: dict[str, dict[int, dict[str, Any]]],
) -> dict[int, dict[str, Any]]:
    """Mirror build-asset-map's exact continuation-row container inheritance."""
    if table in cache:
        return cache[table]
    payload = read_json(safe_path(root, source_table_path(table)))
    rows = payload.get("rows")
    if not isinstance(rows, list):
        raise SystemExit(f"Expected rows in {table}")
    current_containers: dict[str, str] = {}
    effective_by_index: dict[int, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("_row_index"), int):
            raise SystemExit(f"Invalid source row in {table}")
        row_index = row["_row_index"]
        if row_index in effective_by_index:
            raise SystemExit(f"Duplicate row index in {table}: {row_index}")
        row_gid = str(row.get("GlobalID") or "").strip()
        row_name = str(row.get("Name") or "").strip()
        if row_gid or row_name:
            current_containers = {}
        for field, value in row.items():
            if str(field).casefold().endswith(("swf", "file", "path")):
                raw = str(value or "").strip()
                if raw:
                    current_containers[str(field)] = raw
        effective = dict(current_containers)
        for field, value in row.items():
            if str(value or "").strip() or field not in effective:
                effective[field] = value
        effective_by_index[row_index] = effective
    cache[table] = effective_by_index
    return effective_by_index


def build_movie_clip_index(root: Path) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    manifest = read_json(safe_path(root, "assetdata-links/manifest.json"))
    table = next(
        (item for item in manifest.get("tables", []) if item.get("table_name") == "movie-clip"),
        None,
    )
    if not isinstance(table, dict):
        raise SystemExit("assetdata-links manifest has no movie-clip table")
    chunks = table.get("chunks")
    if not isinstance(chunks, list):
        raise SystemExit("movie-clip manifest has no chunks array")

    by_export: dict[str, list[dict[str, Any]]] = defaultdict(list)
    total_records = 0
    for chunk in chunks:
        relative = str(chunk.get("path") or "")
        if not relative:
            raise SystemExit("movie-clip chunk has no path")
        payload = read_json(safe_path(root, f"assetdata-links/{relative}"))
        records = payload.get("records")
        if not isinstance(records, list):
            raise SystemExit(f"Expected records in {relative}")
        declared = chunk.get("record_count")
        if not isinstance(declared, int) or declared != len(records):
            raise SystemExit(f"movie-clip record count mismatch in {relative}")
        for record in records:
            if not isinstance(record, dict):
                raise SystemExit(f"Invalid movie-clip record in {relative}")
            export_name = str(record.get("export_name") or "").strip()
            if not export_name:
                continue
            asset = (record.get("swf_asset") or {}).get("asset_map") or {}
            by_export[export_name].append({
                "exportName": export_name,
                "swfPath": record.get("swf_path"),
                "sourceRowIndex": record.get("source_row_index"),
                "assetKey": asset.get("asset_key"),
                "assetFilename": asset.get("asset_filename"),
                "assetUuid": asset.get("uuid"),
                "storedInRepository": asset.get("stored_in_repository"),
                "storagePath": asset.get("storage_path"),
                "sha256": asset.get("sha256"),
            })
        total_records += len(records)

    expected = table.get("record_count")
    if isinstance(expected, int) and total_records != expected:
        raise SystemExit(
            f"movie-clip total mismatch: manifest={expected}, actual={total_records}"
        )
    return by_export, {
        "recordCount": total_records,
        "uniqueExportNames": len(by_export),
        "manifest": "assetdata-links/manifest.json",
    }


def classify_candidate(
    candidates: list[dict[str, Any]],
    source_container_field: str | None,
    source_container: str | None,
) -> tuple[str, list[str]]:
    paths = sorted({str(item.get("swfPath") or "") for item in candidates if item.get("swfPath")})
    if source_container == None and source_container_field == "(multiple_swf_fields)":
        return "AMBIGUOUS_SOURCE_ROW_CONTAINER", paths
    if source_container:
        exact = [path for path in paths if path == source_container]
        if len(exact) == 1:
            return "EXACT_SOURCE_PAIR_MATCH", exact
        if len(exact) > 1:
            return "EXACT_SOURCE_PAIR_MATCH", exact
        return "SOURCE_CONTAINER_MISMATCH", paths
    if not paths:
        return "NO_EXACT_MOVIE_CLIP_CANDIDATE", paths
    if len(paths) == 1:
        return "UNIQUE_EXPORT_CANDIDATE_NO_SOURCE_CONTAINER", paths
    return "AMBIGUOUS_EXPORT_NAME_ACROSS_CONTAINERS", paths


def build_report(root: Path) -> dict[str, Any]:
    asset_root = safe_path(root, "asset-map")
    asset_manifest = read_json(asset_root / "manifest.json")
    chunks = asset_manifest.get("chunks", {}).get("references")
    if not isinstance(chunks, list):
        raise SystemExit("asset-map manifest has no reference chunks")

    movie_index, movie_meta = build_movie_clip_index(root)
    row_cache: dict[str, dict[int, dict[str, Any]]] = {}
    effective_row_cache: dict[str, dict[int, dict[str, Any]]] = {}
    rows: list[dict[str, Any]] = []
    ref_count = 0
    unresolved_count = 0
    source_rows_checked: set[tuple[str, int]] = set()

    for chunk in chunks:
        relative = str(chunk.get("path") or "")
        if not relative:
            raise SystemExit("asset-map reference chunk has no path")
        payload = read_json(safe_path(asset_root, relative))
        refs = payload.get("references")
        if not isinstance(refs, list):
            raise SystemExit(f"Expected references array in {relative}")
        declared = chunk.get("record_count")
        if not isinstance(declared, int) or declared != len(refs):
            raise SystemExit(f"asset-map reference count mismatch in {relative}")
        ref_count += len(refs)

        for ref in refs:
            if not isinstance(ref, dict):
                raise SystemExit(f"Invalid reference in {relative}")
            if ref.get("status") == "matched":
                continue
            unresolved_count += 1
            table = str(ref.get("table") or "")
            field = str(ref.get("field") or "")
            row_index = ref.get("source_row_index")
            if not isinstance(row_index, int):
                raise SystemExit(f"Unresolved reference has no source row: {table}.{field}")
            source = row_from_source(root, table, row_index, row_cache)
            effective_source = load_effective_source_rows(
                root, table, effective_row_cache
            ).get(row_index)
            if effective_source is None:
                raise SystemExit(f"Missing effective source row {table}#{row_index}")
            raw_source_value = str(source.get(field) or "").strip()
            if str(ref.get("source_file") or "") != f"{table}.csv":
                raise SystemExit(
                    f"Unresolved table/source_file mismatch at {table}#{row_index}"
                )
            if raw_source_value != str(ref.get("value") or "").strip():
                raise SystemExit(
                    f"Unresolved source value mismatch at {table}#{row_index}.{field}"
                )
            indexed_global_id = ref.get("global_id")
            raw_global_id = str(source.get("GlobalID") or "").strip()
            if indexed_global_id not in (None, "") and raw_global_id and raw_global_id != str(indexed_global_id):
                raise SystemExit(
                    f"Unresolved GlobalID/source row mismatch at {table}#{row_index}"
                )
            indexed_name = ref.get("entity_name")
            raw_name = str(source.get("Name") or "").strip()
            # Continuation level rows intentionally leave Name/GlobalID blank;
            # the asset-map entity context may carry the previous named anchor.
            if indexed_name not in (None, "") and raw_name and raw_name != str(indexed_name):
                raise SystemExit(
                    f"Unresolved Name/source row mismatch at {table}#{row_index}"
                )
            source_rows_checked.add((table, row_index))

            # These fields explicitly name an export inside an SWF file. BannerSWF
            # is included because the exact values are also indexed as movie clips.
            is_export = field.casefold().endswith("exportname") or field == "BannerSWF"
            if not is_export:
                continue
            export_name = raw_source_value
            source_container_field, source_container = exact_source_container(effective_source, field)
            direct_container_value = str(source.get(source_container_field) or "").strip() if source_container_field not in (None, "(multiple_swf_fields)") else ""
            container_evidence = (
                "direct_source_row" if direct_container_value == source_container and source_container
                else "inherited_continuation_context" if source_container
                else "none"
            )
            candidates = movie_index.get(export_name, [])
            status, candidate_paths = classify_candidate(
                candidates, source_container_field, source_container
            )
            candidate_assets = []
            seen_assets = set()
            for item in candidates:
                key = (item.get("swfPath"), item.get("assetKey"))
                if key in seen_assets:
                    continue
                seen_assets.add(key)
                candidate_assets.append(item)

            rows.append({
                "sourceTable": table,
                "sourceFile": ref.get("source_file"),
                "sourceRowIndex": row_index,
                "globalId": ref.get("global_id"),
                "entityName": ref.get("entity_name"),
                "sourceField": field,
                "exportName": export_name,
                "sourceContainerField": source_container_field,
                "sourceContainer": source_container,
                "sourceContainerEvidence": container_evidence,
                "candidateStatus": status,
                "candidateContainerPaths": candidate_paths,
                "candidateAssets": candidate_assets,
                "originalReferenceStatus": ref.get("status"),
            })

    status_counts = Counter(item["candidateStatus"] for item in rows)
    by_status = {
        status: sum(1 for item in rows if item["candidateStatus"] == status)
        for status in sorted(status_counts)
    }
    return {
        "schemaVersion": 1,
        "auditType": "unresolved-export-name-candidates",
        "catalogFingerprint": root.name,
        "source": {
            "assetMapManifest": "asset-map/manifest.json",
            "assetdataManifest": "assetdata-links/manifest.json",
            "movieClipIndex": movie_meta,
            "sourceRowsVerified": len(source_rows_checked),
            "sourceTableContextsBuilt": len(effective_row_cache),
        },
        "counts": {
            "assetReferencesScanned": ref_count,
            "unresolvedAssetReferencesScanned": unresolved_count,
            "exportReferencesWithCandidateAudit": len(rows),
            "candidateStatusCounts": by_status,
            "sourceTablesRead": len(row_cache),
        },
        "policy": {
            "exactOnly": True,
            "canonicalAssetMapModified": False,
            "uniqueExportWithoutSourceContainerAutoMatched": False,
            "note": (
                "A unique export-name occurrence without a source-row container is only a candidate. "
                "Do not promote it to matched until its container context is confirmed."
            ),
        },
        "candidates": rows,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Audit exact movie-clip candidates for unresolved asset export references."
    )
    parser.add_argument("--version-root", required=True, help="Versioned catalog directory.")
    parser.add_argument("--output", help="Output JSON path; defaults inside asset-map/.")
    parser.add_argument("--summary-only", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = Path(args.version_root).resolve()
    if not root.is_dir():
        raise SystemExit(f"Catalog directory does not exist: {root}")
    report = build_report(root)
    if args.summary_only:
        print(json.dumps({"counts": report["counts"], "source": report["source"]}, ensure_ascii=False, indent=2))
        return 0
    destination = (
        Path(args.output).resolve()
        if args.output
        else root / "asset-map" / "unresolved-export-candidates.json"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(destination),
        "counts": report["counts"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
