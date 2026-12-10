#!/usr/bin/env python3
"""Apply only uniquely proven APK-derived export-name -> SWF container links.

The resolver accepts an unresolved reference only when an exact, case-sensitive
export_name match in assetdata.scindex/movie-clip yields exactly one record and
one SWF path; the SCINDEX value-index path and FlatBuffer path agree; the SWF
path matches one assets.scdb/asset-map record; and its physical binary is stored
with SHA-256 evidence. Ambiguous or missing candidates remain unresolved.

It updates the canonical reference chunks and their game-entity / GlobalID
mirrors together. It never edits source CSV/SCINDEX/binary files or artwork maps.
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import sys
from pathlib import Path, PurePosixPath
from typing import Any


class ResolutionError(RuntimeError):
    pass


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ResolutionError(message)


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ResolutionError(f"Cannot read valid JSON {path}: {exc}") from exc
    require(isinstance(value, dict), f"Expected JSON object: {path}")
    return value


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def safe_path(root: Path, relative: str) -> Path:
    pure = PurePosixPath(relative)
    require(bool(relative) and not pure.is_absolute() and ".." not in pure.parts,
            f"Unsafe relative path: {relative!r}")
    result = (root / Path(*pure.parts)).resolve()
    try:
        result.relative_to(root.resolve())
    except ValueError as exc:
        raise ResolutionError(f"Path escapes catalog root: {relative}") from exc
    return result


def load_candidate_builder():
    path = Path(__file__).resolve().with_name("audit-unresolved-export-candidates.py")
    spec = importlib.util.spec_from_file_location("audit_unresolved_export_candidates", path)
    require(spec is not None and spec.loader is not None, "Cannot load export-candidate auditor")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build_candidate_report


def reference_key(ref: dict[str, Any]) -> tuple[str, str, int, str, str]:
    return (
        str(ref.get("table") or ""),
        str(ref.get("source_file") or ""),
        int(ref.get("source_row_index") or 0),
        str(ref.get("field") or ""),
        str(ref.get("value") or ""),
    )


def candidate_key(item: dict[str, Any]) -> tuple[str, str, int, str, str]:
    return (
        str(item.get("table") or ""),
        str(item.get("sourceFile") or ""),
        int(item.get("sourceRowIndex") or 0),
        str(item.get("field") or ""),
        str(item.get("sourceValue") or ""),
    )


def make_resolution(item: dict[str, Any]) -> dict[str, Any]:
    candidates = item.get("containerCandidates") or []
    require(item.get("candidateStatus") == "UNIQUE_CONTAINER_CANDIDATE",
            "Attempted to resolve a non-unique export candidate")
    require(item.get("exactMovieClipMatchCount") == 1 and item.get("uniqueContainerCount") == 1
            and len(candidates) == 1, "Unique candidate does not contain exactly one movie-clip row/container")
    c = candidates[0]
    require(c.get("movieClipRows") == 1 and c.get("pathEvidenceVerified") is True,
            "Candidate movie-clip row or dual-path evidence is not exact")
    require(len(c.get("sourceRows") or []) == 1
            and len(c.get("sourceKeyIndexes") or []) == 1
            and len(c.get("sourceKeyHexes") or []) == 1,
            "Candidate SCINDEX row/key evidence is incomplete")
    require(len(c.get("assetKeys") or []) == 1
            and len(c.get("assetFilenames") or []) == 1
            and len(c.get("assetUuids") or []) == 1
            and len(c.get("assetTypes") or []) == 1,
            "Candidate asset identity is not unique")
    require(c.get("binaryStored") is True
            and len(c.get("storagePaths") or []) == 1
            and len(c.get("sha256Values") or []) == 1,
            "Candidate binary is not stored with one exact size/hash-validated asset record")
    require(c.get("bundleMappingStatuses") == ["matched_exact"],
            "Candidate SWF bundle is not matched exactly")
    swf_path = str(c.get("swfPath") or "")
    require(bool(swf_path) and c["assetFilenames"][0] == swf_path,
            "Candidate asset filename differs from SCINDEX SWF path")
    return {
        "relation": "export_inside_asset_container",
        "container_reference": swf_path,
        "match_method": "exact_unique_export_name_from_assetdata_scindex",
        "asset_keys": list(c["assetKeys"]),
        "matched_asset_filenames": list(c["assetFilenames"]),
        "export_name": str(item.get("exportName") or ""),
        "status": "matched",
        "resolution_evidence": {
            "source": "data/assetdata.scindex",
            "source_table": "movie-clip",
            "source_row_index": c["sourceRows"][0],
            "source_key_index": c["sourceKeyIndexes"][0],
            "source_key_hex": c["sourceKeyHexes"][0],
            "payload_sha256": (c.get("payloadSha256Values") or [None])[0],
            "payload_offset": (c.get("payloadOffsets") or [None])[0],
            "payload_size": (c.get("payloadSizes") or [None])[0],
            "path_evidence": {
                "value_index_path": swf_path,
                "flatbuffer_swf_path": swf_path,
                "paths_match": True,
            },
            "asset_key": c["assetKeys"][0],
            "asset_uuid": c["assetUuids"][0],
            "asset_type": c["assetTypes"][0],
            "asset_filename": c["assetFilenames"][0],
            "storage_path": c["storagePaths"][0],
            "asset_sha256": c["sha256Values"][0],
        },
    }


def apply_reference(ref: dict[str, Any], resolution: dict[str, Any]) -> None:
    for field, value in resolution.items():
        ref[field] = copy.deepcopy(value)


def load_chunk_records(root: Path, asset_root: Path, specs: list[dict[str, Any]],
                       list_key: str) -> list[tuple[Path, dict[str, Any]]]:
    loaded = []
    for spec in specs:
        rel = str(spec.get("path") or "")
        path = safe_path(asset_root, rel)
        payload = read_json(path)
        records = payload.get(list_key)
        require(isinstance(records, list), f"{rel} has no {list_key} array")
        require(len(records) == spec.get("record_count"), f"{rel} record count differs from manifest")
        loaded.append((path, payload))
    return loaded


def update_nested_views(chunks: list[tuple[Path, dict[str, Any]]], *,
                        list_key: str, resolutions: dict[tuple, dict],
                        expected_keys: set[tuple], label: str,
                        global_only: set[tuple] | None = None,
                        write: bool = True) -> tuple[int, list[Path]]:
    found: dict[tuple, int] = {}
    changed_paths: list[Path] = []
    updated = 0
    for path, payload in chunks:
        dirty = False
        for outer in payload.get(list_key, []):
            entities = outer.get("entities", []) if list_key == "items" else [outer]
            for entity in entities:
                for ref in entity.get("asset_references", []):
                    key = reference_key(ref)
                    if key not in resolutions:
                        continue
                    if global_only is not None and key not in global_only:
                        continue
                    found[key] = found.get(key, 0) + 1
                    if ref.get("status") == "unresolved":
                        apply_reference(ref, resolutions[key])
                        updated += 1
                        dirty = True
                    else:
                        require(ref.get("match_method") == "exact_unique_export_name_from_assetdata_scindex"
                                and ref.get("resolution_evidence") == resolutions[key]["resolution_evidence"],
                                f"{label} already contains a conflicting mapping for {key}")
        if dirty and write:
            write_json(path, payload)
            changed_paths.append(path)
    expected = expected_keys if global_only is None else (expected_keys & global_only)
    missing = sorted(expected - set(found))
    duplicates = {k: v for k, v in found.items() if v != 1}
    require(not missing, f"{label} mirror is missing {len(missing)} resolved references; first={missing[:3]}")
    require(not duplicates, f"{label} mirror has duplicate references: {list(duplicates.items())[:3]}")
    return updated, changed_paths


def apply_resolutions(version_root: Path, *, write: bool = True) -> dict[str, Any]:
    root = version_root.resolve()
    require(root.is_dir(), f"Catalog directory does not exist: {root}")
    asset_root = root / "asset-map"
    manifest_path = asset_root / "manifest.json"
    rules_path = asset_root / "mapping-rules.json"
    manifest = read_json(manifest_path)
    rules = read_json(rules_path)

    build_candidate_report = load_candidate_builder()
    candidate_report = build_candidate_report(root)
    eligible = [x for x in candidate_report["results"]
                if x.get("candidateStatus") == "UNIQUE_CONTAINER_CANDIDATE"]
    resolutions: dict[tuple, dict[str, Any]] = {}
    for item in eligible:
        key = candidate_key(item)
        require(key not in resolutions, f"Duplicate candidate reference key: {key}")
        resolutions[key] = make_resolution(item)
    expected_keys = set(resolutions)

    # A repeat run after all unique candidates have been applied must not rewrite
    # manifests or append a misleading "0 resolved" history note.
    if not expected_keys:
        return {
            "schemaVersion": 1,
            "catalogFingerprint": root.name,
            "resolvedCount": 0,
            "ambiguousRemaining": candidate_report["counts"]["candidateStatusCounts"].get("AMBIGUOUS_CONTAINER_CANDIDATE", 0),
            "noExactMatchRemaining": candidate_report["counts"]["candidateStatusCounts"].get("NO_EXACT_MOVIE_CLIP_EXPORT", 0),
            "matchedReferencesAfter": int(manifest.get("game_asset_reference_matched_count", 0)),
            "unresolvedReferencesAfter": int(manifest.get("game_asset_reference_unresolved_count", 0)),
            "topLevelReferencesUpdated": 0,
            "gameEntityReferencesUpdated": 0,
            "globalIdReferencesUpdated": 0,
            "globalIdReferencesExpected": 0,
            "writeApplied": False,
            "noOp": True,
            "changedFilePaths": [],
            "unresolvedAmbiguousKeys": [
                candidate_key(x) for x in candidate_report["results"]
                if x.get("candidateStatus") == "AMBIGUOUS_CONTAINER_CANDIDATE"
            ],
        }

    ref_chunks = load_chunk_records(root, asset_root,
        (manifest.get("chunks") or {}).get("references", []), "references")
    current_refs: dict[tuple, dict[str, Any]] = {}
    for _, payload in ref_chunks:
        for ref in payload["references"]:
            key = reference_key(ref)
            if ref.get("status") == "unresolved" and key in expected_keys:
                require(key not in current_refs, f"Duplicate top-level asset reference: {key}")
                current_refs[key] = ref
    require(set(current_refs) == expected_keys,
            f"Candidate/top-level reference mismatch: candidates={len(expected_keys)}, refs={len(current_refs)}, missing={len(expected_keys-set(current_refs))}")

    # Refuse to overwrite an existing or differently interpreted record.
    for key, ref in current_refs.items():
        require(ref.get("status") == "unresolved", f"Reference is no longer unresolved: {key}")
        require(str(ref.get("export_name") or ref.get("value") or "") == resolutions[key]["export_name"],
                f"Reference export value differs from candidate: {key}")

    top_updated = 0
    changed_paths: set[Path] = set()
    for path, payload in ref_chunks:
        dirty = False
        for ref in payload["references"]:
            key = reference_key(ref)
            if key in resolutions:
                apply_reference(ref, resolutions[key])
                top_updated += 1
                dirty = True
        if dirty:
            write_json(path, payload) if write else None
            changed_paths.add(path)

    game_specs = (manifest.get("chunks") or {}).get("game_entities", [])
    gid_specs = (manifest.get("chunks") or {}).get("by_global_id", [])
    game_chunks = load_chunk_records(root, asset_root, game_specs, "entities")
    gid_chunks = load_chunk_records(root, asset_root, gid_specs, "items")
    game_updated, game_paths = update_nested_views(
        game_chunks, list_key="entities", resolutions=resolutions,
        expected_keys=expected_keys, label="game-entities", write=write)
    expected_global_keys = {key for key, ref in current_refs.items() if ref.get("global_id") not in (None, "")}
    gid_updated, gid_paths = update_nested_views(
        gid_chunks, list_key="items", resolutions=resolutions,
        expected_keys=expected_global_keys, label="by-global-id", global_only=expected_global_keys, write=write)

    # Make sure mirror update counts are exact. A non-GlobalID entity must not be
    # forced into by-global-id; the game-entities view must contain every resolved ref.
    require(top_updated == len(expected_keys), f"Top-level references updated {top_updated}, expected {len(expected_keys)}")
    require(game_updated == len(expected_keys), f"game-entities updated {game_updated}, expected {len(expected_keys)}")
    require(gid_updated == len(expected_global_keys),
            f"by-global-id updated {gid_updated}, expected {len(expected_global_keys)}")

    matched_before = int(manifest.get("game_asset_reference_matched_count", 0))
    unresolved_before = int(manifest.get("game_asset_reference_unresolved_count", 0))
    resolved_count = len(expected_keys)
    require(unresolved_before >= resolved_count, "Manifest unresolved count is smaller than candidate resolutions")
    manifest["game_asset_reference_matched_count"] = matched_before + resolved_count
    manifest["game_asset_reference_unresolved_count"] = unresolved_before - resolved_count
    manifest["status"] = "generated_with_unresolved_references" if manifest["game_asset_reference_unresolved_count"] else "generated"
    note = (
        f"{resolved_count} unresolved export references resolved using exact unique "
        "assetdata.scindex/movie-clip export_name + dual SWF path evidence + stored assets.scdb binary. "
        "Three multi-container Town Hall base exports remain unresolved."
    )
    notes = manifest.setdefault("notes", [])
    if note not in notes:
        notes.append(note)

    policy_note = (
        "Exact, case-sensitive assetdata.scindex/movie-clip export_name resolution is allowed only "
        "when exactly one movie-clip row and one SWF path exist, the value-index and FlatBuffer paths "
        "agree, the SWF path exactly matches one assets.scdb/asset-map record, and the stored binary "
        "has size/SHA-256 provenance. Multiple containers, missing paths, or unstored binaries remain unresolved."
    )
    policy = rules.setdefault("matching_policy", [])
    if policy_note not in policy:
        policy.append(policy_note)
    methods = rules.setdefault("resolution_methods", [])
    method_obj = {
        "method": "exact_unique_export_name_from_assetdata_scindex",
        "source": "data/assetdata.scindex/movie-clip",
        "case_sensitive": True,
        "requires_unique_movie_clip_row": True,
        "requires_unique_swf_path": True,
        "requires_value_index_and_flatbuffer_path_match": True,
        "requires_exact_assets_scdb_assetFilename_and_asset_map_uuid": True,
        "requires_stored_binary_and_sha256": True,
        "ambiguous_policy": "remain_unresolved",
    }
    if method_obj not in methods:
        methods.append(method_obj)

    if write:
        write_json(manifest_path, manifest)
        write_json(rules_path, rules)

    return {
        "schemaVersion": 1,
        "catalogFingerprint": root.name,
        "resolvedCount": resolved_count,
        "ambiguousRemaining": candidate_report["counts"]["candidateStatusCounts"].get("AMBIGUOUS_CONTAINER_CANDIDATE", 0),
        "noExactMatchRemaining": candidate_report["counts"]["candidateStatusCounts"].get("NO_EXACT_MOVIE_CLIP_EXPORT", 0),
        "matchedReferencesAfter": manifest["game_asset_reference_matched_count"],
        "unresolvedReferencesAfter": manifest["game_asset_reference_unresolved_count"],
        "topLevelReferencesUpdated": top_updated,
        "gameEntityReferencesUpdated": game_updated,
        "globalIdReferencesUpdated": gid_updated,
        "globalIdReferencesExpected": len(expected_global_keys),
        "writeApplied": write,
        "changedFilePaths": sorted(str(p.relative_to(root)) for p in
            (changed_paths | set(game_paths) | set(gid_paths) | ({manifest_path, rules_path} if write else set()))),
        "unresolvedAmbiguousKeys": [
            candidate_key(x) for x in candidate_report["results"]
            if x.get("candidateStatus") == "AMBIGUOUS_CONTAINER_CANDIDATE"
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version-root", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        result = apply_resolutions(args.version_root, write=not args.dry_run)
    except ResolutionError as exc:
        print(f"EXPORT RESOLUTION FAILED: {exc}", file=sys.stderr)
        return 1
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
