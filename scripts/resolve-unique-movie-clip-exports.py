#!/usr/bin/env python3
"""Resolve globally unique APK-derived movie-clip exports into the canonical asset map.

Only exact export-name matches from the complete decoded assetdata.scindex
movie-clip table are eligible. A reference is resolved only when the export
name identifies one unique SWF path and one unique stored asset-map key. Names
that occur in multiple containers remain unresolved.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

METHOD = "unique_exact_movie_clip_export_name"
EXPORT_FIELD_RE = re.compile(r"exportname", re.I)
SHA256_RE = re.compile(r"^[a-fA-F0-9]{64}$")


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SystemExit(f"Missing required catalog file: {path}") from error
    except json.JSONDecodeError as error:
        raise SystemExit(f"Invalid JSON in {path}: {error}") from error
    if not isinstance(value, dict):
        raise SystemExit(f"Expected JSON object in {path}")
    return value


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def safe_path(root: Path, relative: str) -> Path:
    raw = str(relative or "").replace("\\", "/")
    candidate = (root / raw).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise SystemExit(f"Unsafe relative path in catalog: {relative}") from error
    return candidate


def source_row(
    root: Path,
    table: str,
    row_index: int,
    cache: dict[str, dict[int, dict[str, Any]]],
) -> dict[str, Any]:
    if not table.startswith("logic/"):
        raise SystemExit(f"Unexpected source table for export reference: {table}")
    if table not in cache:
        payload = read_json(safe_path(root, f"tables/{table}.json"))
        rows = payload.get("rows")
        if not isinstance(rows, list):
            raise SystemExit(f"Source table {table} has no rows array")
        mapped: dict[int, dict[str, Any]] = {}
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("_row_index"), int):
                raise SystemExit(f"Invalid source row in {table}")
            key = row["_row_index"]
            if key in mapped:
                raise SystemExit(f"Duplicate source row index {key} in {table}")
            mapped[key] = row
        cache[table] = mapped
    row = cache[table].get(row_index)
    if row is None:
        raise SystemExit(f"Missing source row {table}#{row_index}")
    return row


def effective_source_container_fields(
    root: Path,
    table: str,
    row_index: int,
    cache: dict[str, dict[int, dict[str, str]]],
) -> dict[str, str]:
    """Mirror build-asset-map container inheritance for continuation rows."""
    if table not in cache:
        payload = read_json(safe_path(root, f"tables/{table}.json"))
        rows = payload.get("rows")
        if not isinstance(rows, list):
            raise SystemExit(f"Source table {table} has no rows array")
        current: dict[str, str] = {}
        by_row: dict[int, dict[str, str]] = {}
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("_row_index"), int):
                raise SystemExit(f"Invalid source row in {table}")
            gid = str(row.get("GlobalID") or "").strip()
            name = str(row.get("Name") or "").strip()
            if gid or name:
                current = {}
            for field, value in row.items():
                if str(field).casefold().endswith(("swf", "file", "path")):
                    raw = str(value or "").strip()
                    if raw:
                        current[str(field)] = raw
            by_row[row["_row_index"]] = dict(current)
        cache[table] = by_row
    return cache[table].get(row_index, {})



def validate_source_reference(
    root: Path,
    reference: dict[str, Any],
    cache: dict[str, dict[int, dict[str, Any]]],
) -> dict[str, Any]:
    table = str(reference.get("table") or "")
    source_file = str(reference.get("source_file") or "")
    field = str(reference.get("field") or "")
    row_index = reference.get("source_row_index")
    if not isinstance(row_index, int):
        raise SystemExit(f"Export reference has invalid source row: {table}.{field}")
    if source_file != f"{table}.csv":
        raise SystemExit(
            f"Export reference table/source_file mismatch at {table}#{row_index}"
        )
    row = source_row(root, table, row_index, cache)
    raw_value = str(row.get(field) or "").strip()
    indexed_value = str(reference.get("value") or "").strip()
    if not raw_value or raw_value != indexed_value:
        raise SystemExit(
            f"Export source value mismatch at {table}#{row_index}.{field}: "
            f"index={indexed_value!r}, raw={raw_value!r}"
        )

    indexed_gid = reference.get("global_id")
    raw_gid = str(row.get("GlobalID") or "").strip()
    if indexed_gid not in (None, "") and raw_gid and raw_gid != str(indexed_gid):
        raise SystemExit(f"Export GlobalID/source row mismatch at {table}#{row_index}")

    indexed_name = reference.get("entity_name")
    raw_name = str(row.get("Name") or "").strip()
    if indexed_name not in (None, "") and raw_name and raw_name != str(indexed_name):
        raise SystemExit(f"Export Name/source row mismatch at {table}#{row_index}")
    return row


def build_movie_clip_index(
    root: Path,
) -> tuple[dict[str, list[dict[str, Any]]], int]:
    manifest = read_json(root / "assetdata-links" / "manifest.json")
    movie_table = next(
        (item for item in manifest.get("tables", [])
         if item.get("table_name") == "movie-clip"),
        None,
    )
    if not isinstance(movie_table, dict):
        raise SystemExit("assetdata-links manifest has no movie-clip table")
    chunks = movie_table.get("chunks")
    if not isinstance(chunks, list) or not chunks:
        raise SystemExit("movie-clip table has no chunks")

    by_export: dict[str, list[dict[str, Any]]] = defaultdict(list)
    seen_records = 0
    for spec in chunks:
        relative = str(spec.get("path") or "")
        if not relative:
            raise SystemExit("movie-clip chunk has no path")
        path = safe_path(root / "assetdata-links", relative)
        payload = read_json(path)
        records = payload.get("records")
        if not isinstance(records, list):
            raise SystemExit(f"Movie-clip chunk has no records array: {relative}")
        if spec.get("record_count") != len(records):
            raise SystemExit(
                f"Movie-clip chunk count mismatch in {relative}: "
                f"manifest={spec.get('record_count')}, actual={len(records)}"
            )
        seen_records += len(records)
        for record in records:
            if not isinstance(record, dict):
                raise SystemExit(f"Invalid movie-clip record in {relative}")
            export_name = str(record.get("export_name") or "").strip()
            swf_path = str(record.get("swf_path") or "").strip()
            if not export_name or not swf_path:
                continue
            link = (record.get("swf_asset") or {}).get("asset_map") or {}
            by_export[export_name].append({
                "export_name": export_name,
                "swf_path": swf_path,
                "movie_clip_source_row_index": record.get("source_row_index"),
                "asset_key": link.get("asset_key"),
                "asset_filename": link.get("asset_filename"),
                "uuid": link.get("uuid"),
                "stored_in_repository": link.get("stored_in_repository"),
                "storage_path": link.get("storage_path"),
                "sha256": link.get("sha256"),
            })

    declared = movie_table.get("record_count")
    if isinstance(declared, int) and declared != seen_records:
        raise SystemExit(
            f"Movie-clip total mismatch: manifest={declared}, actual={seen_records}"
        )
    return by_export, seen_records


def distinct_asset_candidates(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    unique: dict[tuple[str, str, str], dict[str, Any]] = {}
    for record in records:
        key = (
            str(record.get("swf_path") or ""),
            str(record.get("asset_key") or ""),
            str(record.get("asset_filename") or ""),
        )
        unique.setdefault(key, record)
    return list(unique.values())


def resolve_candidate(
    root: Path,
    reference: dict[str, Any],
    movie_index: dict[str, list[dict[str, Any]]],
    row_cache: dict[str, dict[int, dict[str, Any]]],
    container_cache: dict[str, dict[int, dict[str, str]]],
) -> tuple[dict[str, Any] | None, str]:
    field = str(reference.get("field") or "")
    value = str(reference.get("value") or "").strip()
    if not (EXPORT_FIELD_RE.search(field) or field == "BannerSWF"):
        return None, "not_an_export_reference"
    validate_source_reference(root, reference, row_cache)
    source_container_fields = effective_source_container_fields(
        root, str(reference.get("table") or ""), int(reference["source_row_index"]),
        container_cache,
    )
    source_containers = {
        path for source_field, path in source_container_fields.items()
        if source_field != field and source_field.casefold() != "bannerswf"
    }

    candidates = distinct_asset_candidates(movie_index.get(value, []))
    paths = {str(item.get("swf_path") or "") for item in candidates}
    pairs = {
        (str(item.get("swf_path") or ""), str(item.get("asset_key") or ""))
        for item in candidates
    }
    if len(paths) != 1 or len(pairs) != 1:
        return None, "ambiguous_or_missing_movie_clip_export"
    candidate = candidates[0]
    candidate_path = str(candidate.get("swf_path") or "")
    if len(source_containers) > 1:
        return None, "ambiguous_source_container_context"
    if source_containers and candidate_path not in source_containers:
        return None, "source_container_conflict"
    asset_key = str(candidate.get("asset_key") or "")
    asset_filename = str(candidate.get("asset_filename") or "")
    container = str(candidate.get("swf_path") or "")
    storage_path = str(candidate.get("storage_path") or "")
    expected_sha = str(candidate.get("sha256") or "")
    if not asset_key.startswith("uuid:") or not candidate.get("uuid"):
        return None, "movie_clip_asset_identity_missing"
    if asset_filename != container:
        return None, "movie_clip_container_filename_mismatch"
    if candidate.get("stored_in_repository") is not True:
        return None, "movie_clip_binary_not_stored"
    if not storage_path or not safe_path(root, storage_path).is_file():
        raise SystemExit(
            f"Movie-clip reports a stored binary but the file is missing: {storage_path}"
        )
    if not SHA256_RE.fullmatch(expected_sha):
        raise SystemExit(f"Stored movie-clip asset has invalid SHA-256: {storage_path}")

    return {
        "container_reference": container,
        "asset_key": asset_key,
        "asset_filename": asset_filename,
        "export_name": value,
        "movie_clip_source_row_index": candidate.get("movie_clip_source_row_index"),
        "storage_path": storage_path,
        "sha256": expected_sha,
    }, "resolved_unique_exact_movie_clip_export"


def reference_key(reference: dict[str, Any]) -> tuple[Any, ...]:
    return (
        str(reference.get("table") or ""),
        str(reference.get("source_file") or ""),
        reference.get("source_row_index"),
        str(reference.get("field") or ""),
        str(reference.get("value") or ""),
    )


def apply_resolution(reference: dict[str, Any], candidate: dict[str, Any]) -> None:
    reference.update({
        "relation": "export_inside_asset_container",
        "container_reference": candidate["container_reference"],
        "match_method": METHOD,
        "asset_keys": [candidate["asset_key"]],
        "matched_asset_filenames": [candidate["asset_filename"]],
        "export_name": candidate["export_name"],
        "status": "matched",
    })


def load_chunk_records(root: Path, directory: Path, specs: list[dict[str, Any]], key: str):
    output = []
    for spec in specs:
        relative = str(spec.get("path") or "")
        if not relative:
            raise SystemExit(f"Missing chunk path in {directory}")
        path = safe_path(directory, relative)
        payload = read_json(path)
        records = payload.get(key)
        if not isinstance(records, list):
            raise SystemExit(f"{path} has no {key} array")
        if spec.get("record_count") != len(records):
            raise SystemExit(f"Chunk count mismatch in {path}")
        output.append((path, payload, records))
    return output


def update_reference_copies(
    root: Path,
    manifest: dict[str, Any],
    updates: dict[tuple[Any, ...], dict[str, Any]],
    chunk_key: str,
    record_key: str,
) -> int:
    directory = root / "asset-map"
    groups = load_chunk_records(
        root, directory, manifest.get("chunks", {}).get(chunk_key, []), record_key
    )
    copy_updates = 0
    for path, payload, records in groups:
        dirty = False
        for record in records:
            if chunk_key == "game_entities":
                entities = [record]
            elif chunk_key == "by_global_id":
                entities = record.get("entities", [])
            else:
                raise SystemExit(f"Unsupported nested asset-map index: {chunk_key}")
            for entity in entities:
                if not isinstance(entity, dict):
                    continue
                refs = entity.get("asset_references", [])
                if not isinstance(refs, list):
                    raise SystemExit(f"Invalid asset_references in {path}")
                for ref in refs:
                    if not isinstance(ref, dict):
                        continue
                    candidate = updates.get(reference_key(ref))
                    if candidate is None or ref.get("status") == "matched":
                        continue
                    apply_resolution(ref, candidate)
                    copy_updates += 1
                    dirty = True
        if dirty:
            write_json(path, payload)
    return copy_updates


def build_report(
    root: Path,
    manifest: dict[str, Any],
    updates: dict[tuple[Any, ...], dict[str, Any]],
    ambiguous: list[dict[str, Any]],
    no_candidate: list[dict[str, Any]],
    movie_clip_count: int,
    copy_stats: dict[str, int],
    export_refs_considered: int,
    non_export_unresolved: int,
) -> dict[str, Any]:
    return {
        "schemaVersion": 1,
        "auditType": "unique-exact-movie-clip-export-resolution",
        "catalog": {
            "gameDataVersion": root.name,
            "sourceApkBuildVersion": manifest.get("source_apk_build_version"),
            "sourceApkSha256": manifest.get("source_apk_sha256"),
        },
        "method": METHOD,
        "movieClipRecordsScanned": movie_clip_count,
        "counts": {
            "exportReferencesConsidered": export_refs_considered,
            "nonExportUnresolvedReferences": non_export_unresolved,
            "referencesResolved": len(updates),
            "ambiguousOrMissingLeftUnresolved": len(ambiguous),
            "otherExportCandidatesLeftUnresolved": len(no_candidate),
            "gameEntityCopiesUpdated": copy_stats.get("game_entities", 0),
            "byGlobalIdCopiesUpdated": copy_stats.get("by_global_id", 0),
        },
        "policy": {
            "exactMovieClipExportNameOnly": True,
            "requiresOneUniqueSwfPath": True,
            "requiresOneUniqueAssetKey": True,
            "requiresStoredBinary": True,
            "doesNotUseFuzzyOrBasenameMatching": True,
            "ambiguousExportsRemainUnresolved": True,
            "canonicalSourceTablesAndBinariesModified": False,
        },
        "resolvedReferences": [
            {"reference": list(key), **value}
            for key, value in sorted(updates.items(), key=lambda item: tuple(str(x) for x in item[0]))
        ],
        "unresolvedCandidates": ambiguous + no_candidate,
    }


def resolve_catalog(root: Path) -> dict[str, Any]:
    asset_map_root = root / "asset-map"
    manifest_path = asset_map_root / "manifest.json"
    manifest = read_json(manifest_path)
    if not (root / "assetdata-links" / "manifest.json").is_file():
        raise SystemExit("Missing assetdata-links/manifest.json")
    movie_index, movie_clip_count = build_movie_clip_index(root)
    row_cache: dict[str, dict[int, dict[str, Any]]] = {}
    container_cache: dict[str, dict[int, dict[str, str]]] = {}
    reference_chunks = load_chunk_records(
        root, asset_map_root, manifest.get("chunks", {}).get("references", []), "references"
    )

    updates: dict[tuple[Any, ...], dict[str, Any]] = {}
    ambiguous: list[dict[str, Any]] = []
    no_candidate: list[dict[str, Any]] = []
    total_refs = 0
    existing_matched = 0
    export_refs_considered = 0
    previous_matched = int(manifest.get("game_asset_reference_matched_count", -1))
    previous_unresolved = int(manifest.get("game_asset_reference_unresolved_count", -1))
    declared_total = int(manifest.get("game_asset_reference_count", -1))
    if previous_matched < 0 or previous_unresolved < 0 or declared_total < 0:
        raise SystemExit("Asset-map manifest is missing reference totals")
    if previous_matched + previous_unresolved != declared_total:
        raise SystemExit("Asset-map manifest reference totals do not add up")

    for path, payload, refs in reference_chunks:
        dirty = False
        for reference in refs:
            total_refs += 1
            if reference.get("status") == "matched":
                existing_matched += 1
                continue
            field = str(reference.get("field") or "")
            if not (EXPORT_FIELD_RE.search(field) or field == "BannerSWF"):
                continue
            export_refs_considered += 1
            candidate, status = resolve_candidate(
                root, reference, movie_index, row_cache, container_cache
            )
            key = reference_key(reference)
            if candidate:
                updates[key] = candidate
                apply_resolution(reference, candidate)
                dirty = True
            else:
                entry = {
                    "table": reference.get("table"),
                    "sourceFile": reference.get("source_file"),
                    "sourceRowIndex": reference.get("source_row_index"),
                    "field": field,
                    "value": reference.get("value"),
                    "candidateStatus": status,
                }
                if status == "ambiguous_or_missing_movie_clip_export":
                    ambiguous.append(entry)
                else:
                    no_candidate.append(entry)
        if dirty:
            write_json(path, payload)

    if total_refs != declared_total:
        raise SystemExit(
            f"Asset reference count mismatch: read={total_refs}, manifest={declared_total}"
        )
    if existing_matched != previous_matched:
        raise SystemExit(
            f"Matched reference count mismatch: chunks={existing_matched}, "
            f"manifest={previous_matched}"
        )
    if total_refs - existing_matched != previous_unresolved:
        raise SystemExit("Unresolved reference count mismatch before resolution")

    # Mirror changes into the per-row and per-GlobalID copies so every lookup
    # path returns the same status and exact container/export tuple.
    entity_updates = update_reference_copies(
        root, manifest, updates, "game_entities", "entities"
    )
    gid_updates = update_reference_copies(
        root, manifest, updates, "by_global_id", "items"
    )

    resolved_count = len(updates)
    remaining = previous_unresolved - resolved_count
    if remaining < 0:
        raise SystemExit("Resolved more references than the manifest declares unresolved")
    manifest["game_asset_reference_matched_count"] = previous_matched + resolved_count
    manifest["game_asset_reference_unresolved_count"] = remaining
    manifest["status"] = (
        "generated_with_unresolved_references" if remaining else "generated"
    )
    manifest["movie_clip_export_resolution"] = {
        "method": METHOD,
        "resolved_reference_count": resolved_count,
        "remaining_unresolved_reference_count": remaining,
        "movie_clip_records_scanned": movie_clip_count,
        "report_path": "movie-clip-export-resolution.json",
    }

    rules_path = asset_map_root / "mapping-rules.json"
    rules = read_json(rules_path)
    policy = rules.setdefault("matching_policy", [])
    statement = (
        "Exact unique export-name join against the complete APK-derived "
        "assetdata.scindex movie-clip table; the name must identify exactly one "
        "SWF container path and one stored asset-map key. Ambiguous names remain unresolved."
    )
    if statement not in policy:
        policy.append(statement)
    rules["movie_clip_export_resolution_policy"] = {
        "method": METHOD,
        "source": "assetdata-links/tables/movie-clip",
        "requires_unique_export_name": True,
        "requires_unique_container_path": True,
        "requires_unique_asset_key": True,
        "requires_stored_binary": True,
        "ambiguous_policy": "remain unresolved",
    }
    write_json(rules_path, rules)

    if entity_updates != resolved_count:
        raise SystemExit(
            f"game-entity copy count mismatch: expected {resolved_count}, updated {entity_updates}"
        )
    copy_stats = {
        "game_entities": entity_updates,
        "by_global_id": gid_updates,
    }
    report = build_report(
        root, manifest, updates, ambiguous, no_candidate, movie_clip_count,
        copy_stats, export_refs_considered,
        previous_unresolved - export_refs_considered,
    )
    write_json(asset_map_root / "movie-clip-export-resolution.json", report)
    write_json(manifest_path, manifest)

    if (
        int(manifest.get("game_asset_reference_matched_count", -1))
        + int(manifest.get("game_asset_reference_unresolved_count", -1))
        != declared_total
    ):
        raise SystemExit("Resolved asset reference totals do not add up")
    if manifest.get("game_asset_reference_unresolved_count") != remaining:
        raise SystemExit("Unresolved reference count consistency check failed")
    return {
        "assetReferencesScanned": total_refs,
        "previouslyMatched": existing_matched,
        "resolvedByUniqueMovieClipExport": resolved_count,
        "remainingUnresolved": remaining,
        "gameEntityCopiesUpdated": entity_updates,
        "byGlobalIdCopiesUpdated": gid_updates,
        "movieClipRecordsScanned": movie_clip_count,
        "ambiguousCandidates": len(ambiguous),
        "otherUnresolvedExportCandidates": len(no_candidate),
        "report": "asset-map/movie-clip-export-resolution.json",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Resolve only unique exact APK-derived movie-clip export names."
    )
    parser.add_argument("--version-root", required=True, help="Versioned catalog directory.")
    args = parser.parse_args(argv)
    root = Path(args.version_root).resolve()
    if not root.is_dir():
        raise SystemExit(f"Version root does not exist: {root}")
    print(json.dumps(resolve_catalog(root), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
