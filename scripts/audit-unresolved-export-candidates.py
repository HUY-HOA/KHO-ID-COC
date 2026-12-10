#!/usr/bin/env python3
"""Find exact APK-derived movie-clip export-name candidates for unresolved refs.

This is an investigation report only. It never edits asset-map status or creates
a verified mapping. A unique exact export-name occurrence may provide a useful
container candidate; multiple containers remain ambiguous and all candidates
require source-policy review before any mapping change.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from typing import Any


class CandidateAuditError(RuntimeError):
    pass


def require(ok: bool, message: str) -> None:
    if not ok:
        raise CandidateAuditError(message)


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CandidateAuditError(f"Cannot read valid JSON {path}: {exc}") from exc
    require(isinstance(value, dict), f"Expected JSON object: {path}")
    return value


def safe_relative(root: Path, relative: str) -> Path:
    pure = PurePosixPath(relative)
    require(bool(relative) and not pure.is_absolute() and ".." not in pure.parts,
            f"Unsafe relative path: {relative!r}")
    path = (root / Path(*pure.parts)).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError as exc:
        raise CandidateAuditError(f"Path escapes catalog root: {relative}") from exc
    return path


def catalog_root(repo_root: Path, explicit: Path | None) -> Path:
    if explicit is not None:
        root = explicit.resolve()
    else:
        latest = read_json(repo_root / "data/latest.json")
        version = str((latest.get("active_catalog") or {}).get("game_data_version") or "")
        require(bool(version), "data/latest.json has no active game_data_version")
        root = (repo_root / "data/generated" / version).resolve()
    require(root.is_dir(), f"Catalog version directory is missing: {root}")
    return root


def load_unresolved_references(root: Path) -> tuple[list[dict[str, Any]], int]:
    asset_root = root / "asset-map"
    manifest = read_json(asset_root / "manifest.json")
    chunk_specs = (manifest.get("chunks") or {}).get("references")
    require(isinstance(chunk_specs, list), "asset-map/manifest.json has no reference chunks")
    unresolved: list[dict[str, Any]] = []
    total = 0
    for spec in chunk_specs:
        relative = str(spec.get("path") or "")
        payload = read_json(safe_relative(asset_root, relative))
        rows = payload.get("references")
        require(isinstance(rows, list), f"{relative} has no references array")
        require(len(rows) == spec.get("record_count"),
                f"{relative} record count differs from manifest")
        total += len(rows)
        unresolved.extend(row for row in rows if row.get("status") != "matched")
    require(total == manifest.get("game_asset_reference_count"),
            "Reference chunk total differs from asset-map manifest")
    require(len(unresolved) == manifest.get("game_asset_reference_unresolved_count"),
            "Unresolved rows differ from asset-map manifest")
    return unresolved, total


def load_movie_clip_index(root: Path) -> tuple[dict[str, list[dict[str, Any]]], int]:
    links_root = root / "assetdata-links"
    manifest = read_json(links_root / "manifest.json")
    table = next((x for x in manifest.get("tables", [])
                  if x.get("table_name") == "movie-clip"), None)
    require(isinstance(table, dict), "assetdata-links manifest has no movie-clip table")
    index: dict[str, list[dict[str, Any]]] = defaultdict(list)
    total = 0
    for spec in table.get("chunks") or []:
        relative = str(spec.get("path") or "")
        payload = read_json(safe_relative(links_root, relative))
        records = payload.get("records")
        require(isinstance(records, list), f"{relative} has no records array")
        require(len(records) == spec.get("record_count"),
                f"{relative} record count differs from manifest")
        total += len(records)
        for row in records:
            name = str(row.get("export_name") or "").strip()
            path = str(row.get("swf_path") or "").strip()
            if not name or not path:
                continue
            swf_asset = row.get("swf_asset") or {}
            asset = swf_asset.get("asset_map") or {}
            path_evidence = row.get("path_evidence") or {}
            index[name].append({
                "swfPath": path,
                "movieClipSourceRowIndex": row.get("source_row_index"),
                "sourceKeyIndex": row.get("source_key_index"),
                "sourceKeyHex": row.get("source_key_hex"),
                "bundleMappingStatus": swf_asset.get("mapping_status"),
                "pathEvidence": {
                    "valueIndexPath": path_evidence.get("value_index_path"),
                    "flatbufferSwfPath": path_evidence.get("flatbuffer_swf_path"),
                    "pathsMatch": path_evidence.get("paths_match"),
                },
                "assetKey": asset.get("asset_key"),
                "assetFilename": asset.get("asset_filename"),
                "assetUuid": asset.get("uuid"),
                "assetShortId": asset.get("short_id"),
                "assetType": asset.get("asset_type"),
                "binaryStored": bool(asset.get("stored_in_repository")),
                "storagePath": asset.get("storage_path"),
                "sha256": asset.get("sha256"),
                "payloadSha256": (row.get("payload_reference") or {}).get("payload_sha256"),
                "payloadOffset": (row.get("payload_reference") or {}).get("payload_offset"),
                "payloadSize": (row.get("payload_reference") or {}).get("payload_size"),
            })
    require(total == table.get("record_count"),
            "movie-clip chunk total differs from assetdata-links manifest")
    return index, total


def build_candidate_report(root: Path) -> dict[str, Any]:
    unresolved, total_refs = load_unresolved_references(root)
    index, movie_clip_count = load_movie_clip_index(root)
    by_status: Counter[str] = Counter()
    by_field: dict[str, Counter[str]] = defaultdict(Counter)
    results: list[dict[str, Any]] = []

    for ref in unresolved:
        field = str(ref.get("field") or "")
        export_name = str(ref.get("export_name") or ref.get("value") or "").strip()
        hits = index.get(export_name, []) if export_name else []
        paths = sorted({hit["swfPath"] for hit in hits})
        if not export_name:
            status = "MISSING_EXPORT_VALUE"
        elif not hits:
            status = "NO_EXACT_MOVIE_CLIP_EXPORT"
        elif len(paths) == 1:
            status = "UNIQUE_CONTAINER_CANDIDATE"
        else:
            status = "AMBIGUOUS_CONTAINER_CANDIDATE"

        by_status[status] += 1
        by_field[field][status] += 1
        candidates = []
        for path in paths:
            rows = [hit for hit in hits if hit["swfPath"] == path]
            candidates.append({
                "swfPath": path,
                "movieClipRows": len(rows),
                "sourceRows": [x["movieClipSourceRowIndex"] for x in rows],
                "sourceKeyIndexes": sorted({x["sourceKeyIndex"] for x in rows if x["sourceKeyIndex"] is not None}),
                "sourceKeyHexes": sorted({str(x["sourceKeyHex"]) for x in rows if x["sourceKeyHex"]}),
                "pathEvidenceVerified": all(
                    x["pathEvidence"]["pathsMatch"] is True
                    and x["pathEvidence"]["valueIndexPath"] == path
                    and x["pathEvidence"]["flatbufferSwfPath"] == path
                    for x in rows
                ),
                "assetKeys": sorted({str(x["assetKey"]) for x in rows if x["assetKey"]}),
                "assetFilenames": sorted({str(x["assetFilename"]) for x in rows if x["assetFilename"]}),
                "assetUuids": sorted({str(x["assetUuid"]) for x in rows if x["assetUuid"]}),
                "assetTypes": sorted({str(x["assetType"]) for x in rows if x["assetType"]}),
                "binaryStored": all(x["binaryStored"] for x in rows),
                "bundleMappingStatuses": sorted({str(x["bundleMappingStatus"]) for x in rows}),
                "storagePaths": sorted({str(x["storagePath"]) for x in rows if x["storagePath"]}),
                "sha256Values": sorted({str(x["sha256"]) for x in rows if x["sha256"]}),
                "payloadSha256Values": sorted({str(x["payloadSha256"]) for x in rows if x["payloadSha256"]}),
                "payloadOffsets": sorted({x["payloadOffset"] for x in rows if x["payloadOffset"] is not None}),
                "payloadSizes": sorted({x["payloadSize"] for x in rows if x["payloadSize"] is not None}),
            })

        results.append({
            "table": ref.get("table"),
            "sourceFile": ref.get("source_file"),
            "sourceRowIndex": ref.get("source_row_index"),
            "globalId": ref.get("global_id"),
            "entityName": ref.get("entity_name"),
            "field": field,
            "sourceValue": ref.get("value"),
            "exportName": export_name or None,
            "originalStatus": ref.get("status"),
            "candidateStatus": status,
            "exactMovieClipMatchCount": len(hits),
            "uniqueContainerCount": len(paths),
            "containerCandidates": candidates,
        })

    return {
        "schemaVersion": 1,
        "catalogFingerprint": root.name,
        "reportType": "unresolved-export-name-candidate-audit",
        "mappingStatusChanged": False,
        "verifiedMappingsCreated": 0,
        "scope": "Exact, case-sensitive export_name equality against APK-derived assetdata.scindex/movie-clip. Candidates do not become mappings.",
        "counts": {
            "assetReferencesTotal": total_refs,
            "unresolvedReferences": len(unresolved),
            "movieClipRowsIndexed": movie_clip_count,
            "uniqueMovieClipExportNames": len(index),
            "candidateStatusCounts": dict(sorted(by_status.items())),
            "fieldStatusCounts": {k: dict(sorted(v.items())) for k, v in sorted(by_field.items())},
        },
        "results": results,
        "notes": [
            "UNIQUE_CONTAINER_CANDIDATE means the exact export string points to one distinct SWF path in the current APK catalog; it is not automatically approved.",
            "AMBIGUOUS_CONTAINER_CANDIDATE retains every exact container candidate and must remain unresolved.",
            "A missing exact export is not proof that the asset is absent from the game or from server-delivered resources.",
            "This report does not modify asset-map references, artwork registry mappings, or source binaries.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--version-root", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        report = build_candidate_report(catalog_root(args.repo_root.resolve(), args.version_root))
    except CandidateAuditError as exc:
        print(f"EXPORT CANDIDATE AUDIT FAILED: {exc}", file=sys.stderr)
        return 1
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    else:
        sys.stdout.write(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
