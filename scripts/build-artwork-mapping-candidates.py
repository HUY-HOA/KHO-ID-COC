#!/usr/bin/env python3
"""Build exact APK-derived GlobalID-to-visual-resource mapping candidates.

This is a separate review index, not the canonical artwork mapping registry.
It never assigns Base/role/level, approves assets, or promotes candidates to VERIFIED.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from typing import Any

VISUAL_EXTENSIONS = {".sc", ".sctx", ".png", ".jpg", ".jpeg", ".webp", ".si", ".glb", ".gltf"}
LEVEL_FIELDS = ("BuildingLevel", "VisualLevel", "Level", "LevelIndex", "VillageType")


class CandidateBuildError(RuntimeError):
    pass


def require(ok: bool, message: str) -> None:
    if not ok:
        raise CandidateBuildError(message)


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CandidateBuildError(f"Cannot read valid JSON {path}: {exc}") from exc
    require(isinstance(value, dict), f"Expected JSON object: {path}")
    return value


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def safe_path(root: Path, relative: Any, label: str) -> Path:
    raw = str(relative or "").replace("\\", "/")
    rel = PurePosixPath(raw)
    require(bool(raw) and not rel.is_absolute() and ".." not in rel.parts,
            f"{label}: unsafe relative path {raw!r}")
    candidate = (root / Path(*rel.parts)).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as exc:
        raise CandidateBuildError(f"{label}: path escapes catalog root: {raw}") from exc
    return candidate


def is_visual_path(value: Any) -> bool:
    return isinstance(value, str) and PurePosixPath(value).suffix.lower() in VISUAL_EXTENSIONS


def read_table_records(root: Path, manifest: dict[str, Any]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    tables = manifest.get("tables")
    require(isinstance(tables, list), "logic-asset-links manifest has no tables array")
    for table in tables:
        require(isinstance(table, dict), "logic table manifest entry is invalid")
        for chunk in table.get("chunks", []):
            relative = str(chunk.get("path") or "")
            payload = read_json(safe_path(root, relative, "logic chunk"))
            chunk_records = payload.get("records")
            require(isinstance(chunk_records, list), f"{relative} has no records array")
            require(len(chunk_records) == int(chunk.get("record_count", -1)),
                    f"{relative}: record count differs from manifest")
            records.extend(chunk_records)
    return records


def stable_candidate_id(candidate: dict[str, Any]) -> str:
    encoded = json.dumps(candidate, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "candidate:sha256:" + hashlib.sha256(encoded).hexdigest()


def exact_stored_asset(
    catalog_root: Path,
    asset_map_record: dict[str, Any] | None,
    artwork_assets_by_storage: dict[str, dict[str, Any]],
) -> tuple[str, dict[str, Any] | None]:
    if not isinstance(asset_map_record, dict):
        return "EXACT_METADATA_ONLY", None
    storage = str(asset_map_record.get("storage_path") or "")
    if not storage or not asset_map_record.get("stored_in_repository"):
        return "EXACT_METADATA_ONLY", None

    file_path = safe_path(catalog_root, storage, "asset-map storage path")
    if not file_path.is_file():
        return "STORED_FLAG_BUT_FILE_MISSING", None
    binary = file_path.read_bytes()
    digest = hashlib.sha256(binary).hexdigest()
    expected_sha = str(asset_map_record.get("sha256") or "").lower()
    if not expected_sha or digest != expected_sha:
        return "STORED_BINARY_HASH_MISMATCH", None

    artwork_asset = artwork_assets_by_storage.get(storage)
    if artwork_asset is None:
        return "EXACT_STORED_BINARY_NOT_IN_ARTWORK_REGISTRY", None
    if artwork_asset.get("sizeBytes") != len(binary):
        raise CandidateBuildError(f"{storage}: artwork registry size differs from the physical file")
    if str(artwork_asset.get("sha256") or "").lower() != digest:
        raise CandidateBuildError(f"{storage}: artwork registry SHA-256 differs from the physical file")

    return "EXACT_STORED_ARTWORK_BINARY_CANDIDATE", {
        "assetId": artwork_asset.get("assetId"),
        "storagePath": storage,
        "sha256": digest,
        "sizeBytes": len(binary),
        "assetVerificationStatus": artwork_asset.get("assetVerificationStatus"),
        "assetRole": artwork_asset.get("assetRole"),
        "declaredBase": artwork_asset.get("declaredBase"),
        "verifiedBase": artwork_asset.get("verifiedBase"),
    }


def make_link(
    *,
    data_id: str | None,
    identity_status: str,
    anchor_source_row: int | None,
    source_record: dict[str, Any],
    source_ref: dict[str, Any],
    relation_type: str,
    export: dict[str, Any] | None,
    asset_record: dict[str, Any] | None,
    catalog_root: Path,
    artwork_assets_by_storage: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    direct_status = str((asset_record or {}).get("mapping_status") or "not_found_exact")
    visual_value = str(source_ref.get("source_value") or "")
    if relation_type == "SC_EXPORT":
        if not export:
            raise CandidateBuildError("SC_EXPORT relation requires an export record")
        export_status = str(export.get("mapping_status") or "export_not_found_exact")
        if export_status == "matched_exact":
            bundle = export.get("bundle_asset")
            candidate_status, physical_asset = exact_stored_asset(
                catalog_root, bundle if isinstance(bundle, dict) else None,
                artwork_assets_by_storage,
            )
            if candidate_status == "EXACT_STORED_ARTWORK_BINARY_CANDIDATE":
                candidate_status = "EXACT_SC_EXPORT_ARTWORK_BINARY_CANDIDATE"
            elif candidate_status == "EXACT_STORED_BINARY_NOT_IN_ARTWORK_REGISTRY":
                candidate_status = "EXACT_SC_EXPORT_BINARY_NOT_IN_ARTWORK_REGISTRY"
            elif candidate_status == "EXACT_METADATA_ONLY":
                candidate_status = "EXACT_SC_EXPORT_METADATA_ONLY"
            asset_key = (bundle or {}).get("asset_key") if isinstance(bundle, dict) else None
            container_path = (bundle or {}).get("asset_filename") if isinstance(bundle, dict) else None
        elif export_status == "ambiguous_movie_clip":
            candidate_status, physical_asset, asset_key, container_path = (
                "AMBIGUOUS_EXACT_CONTAINER_EXPORT", None, None, None
            )
        else:
            candidate_status, physical_asset, asset_key, container_path = (
                "EXPORT_NOT_FOUND_EXACT", None, None, None
            )
        relation = {
            "type": "SC_EXPORT",
            "exportField": export.get("export_field"),
            "exportName": export.get("export_name"),
            "containerPath": (export.get("swf_path") or container_path),
            "assetdataTable": export.get("source_table"),
            "assetdataRowIndex": export.get("source_row_index"),
            "assetdataKeyHex": export.get("assetdata_key_hex"),
            "assetKey": asset_key,
        }
    else:
        resolution = source_ref.get("asset_path_resolution") or {}
        resolved_status = str(resolution.get("mapping_status") or "not_found_exact")
        if resolved_status == "metadata_only":
            candidate_status, physical_asset = "EXACT_METADATA_ONLY", None
        elif resolved_status != "matched_exact":
            candidate_status, physical_asset = "UNRESOLVED_DIRECT_REFERENCE", None
        else:
            candidate_status, physical_asset = exact_stored_asset(
                catalog_root, asset_record, artwork_assets_by_storage
            )
        if candidate_status == "EXACT_STORED_ARTWORK_BINARY_CANDIDATE":
            candidate_status = "EXACT_DIRECT_ARTWORK_BINARY_CANDIDATE"
        relation = {
            "type": "DIRECT_ASSET_PATH",
            "resolutionStatus": resolved_status,
            "assetKey": (asset_record or {}).get("asset_key"),
            "assetType": (asset_record or {}).get("asset_type"),
            "assetFilename": (asset_record or {}).get("asset_filename"),
            "storagePath": (asset_record or {}).get("storage_path"),
        }
        asset_key = relation["assetKey"]
        container_path = None

    raw = source_record.get("raw_entity_fields") or {}
    source_table = str(source_record.get("source_table") or "")
    source_row = source_record.get("source_row_index")
    anchor = (source_record.get("identity_context") or {}).get("anchor") or {}
    identity_context = {
        "identityStatus": identity_status,
        "directGlobalId": data_id if identity_status == "direct_global_id" else None,
        "anchorGlobalIdContextOnly": data_id if identity_status == "continuation_row_candidate" else None,
        "anchorSourceRowIndex": anchor_source_row,
    }
    candidate = {
        "dataId": data_id,
        "identityContext": identity_context,
        "source": {
            "table": source_table,
            "sourceFile": source_record.get("source_file"),
            "sourceRowIndex": source_row,
            "field": source_ref.get("source_field"),
            "sourceValue": visual_value,
            "referenceOrigin": source_ref.get("reference_origin"),
            "sourceLevelFields": {
                field: raw.get(field) for field in LEVEL_FIELDS if raw.get(field) not in (None, "")
            },
            "entityName": anchor.get("name") or raw.get("Name") or None,
            "tid": anchor.get("tid") or raw.get("TID") or None,
        },
        "relation": relation,
        "candidateStatus": candidate_status,
        "assetCandidate": physical_asset,
        "review": {
            "baseInferred": False,
            "roleInferred": False,
            "levelInferred": False,
            "mappingVerified": False,
            "requiresVisualReview": True,
        },
    }
    candidate["candidateId"] = stable_candidate_id(candidate)
    return candidate


def build_report(
    catalog_root: Path,
    *,
    logic_links_root: Path | None = None,
    registry_path: Path | None = None,
) -> dict[str, Any]:
    root = catalog_root.resolve()
    links_root = (logic_links_root or root / "logic-asset-links").resolve()
    registry_file = (registry_path or root / "artwork-registry" / "registry.json").resolve()
    registry = read_json(registry_file)
    item_records = registry.get("items")
    asset_records = registry.get("assets")
    require(isinstance(item_records, list), "canonical registry has no items array")
    require(isinstance(asset_records, list), "canonical registry has no assets array")

    items_by_id = {
        str(item.get("dataId")): item for item in item_records if isinstance(item, dict)
    }
    artwork_assets_by_storage = {
        str(asset.get("storagePath")): asset
        for asset in asset_records
        if isinstance(asset, dict) and is_visual_path(str(asset.get("storagePath") or ""))
    }

    manifest = read_json(links_root / "manifest.json")
    records = read_table_records(links_root, manifest)
    direct_by_item: dict[str, list[dict[str, Any]]] = defaultdict(list)
    continuation_candidates: list[dict[str, Any]] = []
    status_counts: Counter[str] = Counter()
    relation_counts: Counter[str] = Counter()
    seen_ids: set[str] = set()

    for record in records:
        identity = record.get("identity_context") or {}
        identity_status = str(identity.get("status") or "unknown")
        anchor = identity.get("anchor") or {}
        raw = record.get("raw_entity_fields") or {}
        global_id = str(raw.get("GlobalID") or "").strip()
        if identity_status == "direct_global_id":
            source_name = str(raw.get("Name") or "").strip()
            anchor_global_id = str(anchor.get("global_id") or "").strip()
            anchor_name = str(anchor.get("name") or "").strip()
            if not global_id or global_id not in items_by_id:
                raise CandidateBuildError(
                    f"{record.get('source_table')} row {record.get('source_row_index')}: "
                    "direct identity row is missing its own raw GlobalID or is outside the canonical item inventory"
                )
            if anchor_global_id and anchor_global_id != global_id:
                raise CandidateBuildError(
                    f"{record.get('source_table')} row {record.get('source_row_index')}: "
                    f"anchor GlobalID {anchor_global_id} differs from raw source GlobalID {global_id}"
                )
            if anchor_name and source_name and anchor_name != source_name:
                raise CandidateBuildError(
                    f"{record.get('source_table')} row {record.get('source_row_index')}: "
                    "direct source identity does not match canonical item source row; "
                    f"anchor Name {anchor_name!r} does not match canonical item source row raw Name {source_name!r}"
                )
            item = items_by_id[global_id]
            item_source_refs = item.get("sourceReferences") or []
            source_match = bool(source_name) and any(
                ref.get("table") == record.get("source_table")
                and ref.get("sourceRowIndex") == record.get("source_row_index")
                and ref.get("globalIdValue") == global_id
                and ref.get("nameValue") == source_name
                for ref in item_source_refs if isinstance(ref, dict)
            )
            if not source_match:
                raise CandidateBuildError(
                    f"{record.get('source_table')} row {record.get('source_row_index')}: "
                    f"direct raw GlobalID/Name {global_id}/{source_name!r} does not match canonical item source row"
                )
        elif identity_status == "continuation_row_candidate":
            global_id = str(anchor.get("global_id") or "").strip()
            if not global_id or global_id not in items_by_id:
                continue
        else:
            continue

        for reference in record.get("asset_references", []):
            if not isinstance(reference, dict):
                continue
            source_value = str(reference.get("source_value") or "")
            if not is_visual_path(source_value):
                continue

            direct_resolution = reference.get("asset_path_resolution") or {}
            direct_map = direct_resolution.get("asset_map")
            if isinstance(direct_map, dict) or direct_resolution.get("mapping_status") != "matched_exact":
                candidate = make_link(
                    data_id=global_id,
                    identity_status=identity_status,
                    anchor_source_row=anchor.get("source_row_index"),
                    source_record=record,
                    source_ref=reference,
                    relation_type="DIRECT_ASSET_PATH",
                    export=None,
                    asset_record=direct_map if isinstance(direct_map, dict) else None,
                    catalog_root=root,
                    artwork_assets_by_storage=artwork_assets_by_storage,
                )
                if identity_status == "direct_global_id":
                    direct_by_item[global_id].append(candidate)
                else:
                    continuation_candidates.append(candidate)
                status_counts[candidate["candidateStatus"]] += 1
                relation_counts["DIRECT_ASSET_PATH"] += 1

            for export in reference.get("movie_clip_exports", []):
                if not isinstance(export, dict):
                    continue
                candidate = make_link(
                    data_id=global_id,
                    identity_status=identity_status,
                    anchor_source_row=anchor.get("source_row_index"),
                    source_record=record,
                    source_ref=reference,
                    relation_type="SC_EXPORT",
                    export=export,
                    asset_record=None,
                    catalog_root=root,
                    artwork_assets_by_storage=artwork_assets_by_storage,
                )
                if identity_status == "direct_global_id":
                    direct_by_item[global_id].append(candidate)
                else:
                    continuation_candidates.append(candidate)
                status_counts[candidate["candidateStatus"]] += 1
                relation_counts["SC_EXPORT"] += 1

    output_items = []
    for data_id in sorted(items_by_id, key=lambda x: (len(x), x)):
        item = items_by_id[data_id]
        links = direct_by_item.get(data_id, [])
        links.sort(key=lambda x: (
            x["source"]["table"], x["source"]["sourceRowIndex"],
            x["source"]["field"], x["relation"]["type"],
            x["relation"].get("exportName") or "",
        ))
        output_items.append({
            "dataId": data_id,
            "name": item.get("name"),
            "baseFromCanonicalItem": item.get("base"),
            "category": item.get("category"),
            "directCandidateLinkCount": len(links),
            "candidateLinks": links,
        })

    continuation_candidates.sort(key=lambda x: (
        str(x["identityContext"].get("anchorGlobalIdContextOnly") or ""),
        x["source"]["table"],
        x["source"]["sourceRowIndex"] if isinstance(x["source"]["sourceRowIndex"], int) else -1,
        x["source"]["field"],
        x["relation"]["type"],
        x["relation"].get("exportName") or "",
    ))

    total_direct = sum(len(item["candidateLinks"]) for item in output_items)
    items_with_links = sum(bool(item["candidateLinks"]) for item in output_items)
    return {
        "schemaVersion": 1,
        "reportType": "apk-exact-global-id-visual-resource-mapping-candidates",
        "catalog": registry.get("catalog"),
        "source": {
            "canonicalRegistry": "artwork-registry/registry.json",
            "logicAssetLinksManifest": "logic-asset-links/manifest.json",
            "logicAssetLinksManifestSha256": hashlib.sha256(
                (links_root / "manifest.json").read_bytes()
            ).hexdigest(),
            "matchingPolicy": "exact source GlobalID row + exact source field/path + exact asset-map record; SC exports additionally require exact (SWF path, ExportName) tuple",
            "continuationPolicy": "continuation rows remain separate context-only candidates and are never assigned a direct item GlobalID",
        },
        "summary": {
            "canonicalItemIdentities": len(output_items),
            "itemsWithDirectCandidateLinks": items_with_links,
            "directCandidateLinks": total_direct,
            "continuationContextCandidateLinks": len(continuation_candidates),
            "candidateStatusCounts": dict(sorted(status_counts.items())),
            "relationTypeCounts": dict(sorted(relation_counts.items())),
            "itemsWithoutCandidateLinks": len(output_items) - items_with_links,
            "verifiedArtworkMappingsCreated": 0,
        },
        "items": output_items,
        "continuationContextCandidates": continuation_candidates,
        "notes": [
            "This file is a separate review index; it does not populate canonical registry.mappings.",
            "Exact source/resource joins are candidates, not proof of visual item/Base/role/level association.",
            "Base is copied only as the current canonical item field; UNKNOWN remains UNKNOWN.",
            "Role and level are deliberately not inferred from filenames, SWF ExportNames or continuation-row positions.",
            "Stored candidate binaries must still undergo visual review; candidate links never change assetVerificationStatus.",
            "Continuation-row anchor GlobalIDs are context-only and are not assigned as the continuation row's direct identity.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--logic-links-root", type=Path)
    parser.add_argument("--registry", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = args.catalog_root.resolve()
    if not root.is_dir():
        raise SystemExit(f"Catalog root does not exist: {root}")
    output = args.output or root / "artwork-registry" / "mapping-candidates.json"
    try:
        report = build_report(root, logic_links_root=args.logic_links_root, registry_path=args.registry)
    except CandidateBuildError as exc:
        print(f"ARTWORK MAPPING CANDIDATE BUILD FAILED: {exc}", file=sys.stderr)
        return 1
    write_json(output, report)
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
