#!/usr/bin/env python3
"""Build exact APK logic-row -> sc3d asset links without fuzzy path matching."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any

ASSET_EXTENSIONS = {".glb", ".sctx", ".png"}
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def read_json(path: Path) -> dict[str, Any]:
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SystemExit(f"Missing JSON file: {path}") from error
    except json.JSONDecodeError as error:
        raise SystemExit(f"Invalid JSON in {path}: {error}") from error
    if not isinstance(result, dict):
        raise SystemExit(f"Expected JSON object: {path}")
    return result


def safe_relative(value: str, label: str) -> PurePosixPath:
    normalized = str(value).replace("\\", "/")
    path = PurePosixPath(normalized)
    if not normalized or path.is_absolute() or ".." in path.parts:
        raise SystemExit(f"{label}: unsafe relative path {value!r}")
    return path


def resolve_under(root: Path, relative: PurePosixPath, label: str) -> Path:
    base = root.resolve()
    candidate = (base / Path(*relative.parts)).resolve()
    try:
        candidate.relative_to(base)
    except ValueError as error:
        raise SystemExit(f"{label}: resolved path escapes catalog root") from error
    return candidate


def load_3d_manifest(root: Path) -> dict[str, dict[str, Any]]:
    path = root / "3d-assets" / "manifest.json"
    manifest = read_json(path)
    assets = manifest.get("assets")
    if not isinstance(assets, list):
        raise SystemExit("3d-assets/manifest.json has no assets array")
    by_storage: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(assets):
        if not isinstance(item, dict):
            raise SystemExit(f"3D manifest assets[{index}] is invalid")
        stored = safe_relative(str(item.get("stored_path") or ""), f"3D assets[{index}].stored_path")
        full_storage = (PurePosixPath("3d-assets") / stored).as_posix()
        by_storage[full_storage] = item
    return by_storage


def classify_reference(
    row: dict[str, Any],
    reference: dict[str, Any],
    *,
    root: Path,
    three_d_manifest: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    source_value = str(reference.get("source_value") or "")
    source_path = safe_relative(source_value, "logic source_value")
    extension = source_path.suffix.lower()
    if source_path.parts[:1] != ("sc3d",) or extension not in ASSET_EXTENSIONS:
        raise ValueError("not a sc3d visual asset reference")

    table = str(row.get("source_table") or "")
    source_file = str(row.get("source_file") or "")
    row_index = row.get("source_row_index")
    identity = row.get("identity_context") or {}
    identity_status = str(identity.get("status") or "unknown")
    raw_fields = row.get("raw_entity_fields") or {}
    anchor = identity.get("anchor") or {}
    global_id = None
    if identity_status == "direct_global_id":
        candidate_id = str(anchor.get("global_id") or raw_fields.get("GlobalID") or "").strip()
        if candidate_id:
            global_id = candidate_id

    resolution = reference.get("asset_path_resolution") or {}
    mapping_status = str(resolution.get("mapping_status") or "unresolved")
    asset_map = resolution.get("asset_map")
    asset_meta = resolution.get("assets_scdb")
    result: dict[str, Any] = {
        "sourceTable": table,
        "sourceFile": source_file,
        "sourceRowIndex": row_index,
        "identityStatus": "DIRECT_GLOBAL_ID" if global_id else "NO_DIRECT_GLOBAL_ID",
        "globalId": global_id,
        "entityName": anchor.get("name") or raw_fields.get("Name"),
        "tid": anchor.get("tid") or raw_fields.get("TID"),
        "sourceField": reference.get("source_field"),
        "sourceValue": source_value,
        "referenceOrigin": reference.get("reference_origin"),
        "extension": extension,
        "assetRegistryStatus": mapping_status,
        "assetUuid": (asset_map or {}).get("uuid") or (asset_meta or {}).get("uuid"),
        "assetShortId": (asset_map or {}).get("short_id") or (asset_meta or {}).get("short_id"),
        "assetType": (asset_map or {}).get("asset_type") or (asset_meta or {}).get("asset_type"),
        "assetFilename": (asset_map or {}).get("asset_filename") or (asset_meta or {}).get("asset_filename"),
        "storagePath": None,
        "manifestSha256": None,
        "manifestSizeBytes": None,
        "binaryStatus": "NOT_STORED",
        "linkStatus": "UNRESOLVED",
    }

    if mapping_status != "matched_exact" or not isinstance(asset_map, dict):
        return result

    # Exact path equality is required; the builder never strips prefixes or
    # performs basename/substring/fuzzy lookup.
    if asset_map.get("asset_filename") != source_value:
        raise SystemExit(
            f"{table}[{row_index}] {reference.get('source_field')}: exact asset_filename "
            f"does not equal raw source value {source_value!r}"
        )

    if asset_map.get("stored_in_repository") is not True:
        result["binaryStatus"] = "EXACT_METADATA_ONLY"
        result["linkStatus"] = "EXACT_APK_METADATA_LINK"
        return result

    storage_path = str(asset_map.get("storage_path") or "")
    storage_relative = safe_relative(storage_path, "asset_map.storage_path")
    if storage_relative.parts[:2] != ("3d-assets", "sc3d"):
        raise SystemExit(f"Stored sc3d asset points outside 3d-assets/sc3d: {storage_path}")
    manifest_item = three_d_manifest.get(storage_path)
    if manifest_item is None:
        raise SystemExit(f"Stored path absent from 3D source manifest: {storage_path}")

    expected_sha = str(manifest_item.get("sha256") or "").lower()
    expected_size = manifest_item.get("size_bytes")
    if not SHA256_RE.fullmatch(expected_sha) or not isinstance(expected_size, int):
        raise SystemExit(f"Invalid size/SHA-256 in 3D manifest for {storage_path}")

    file_path = resolve_under(root, storage_relative, storage_path)
    if not file_path.is_file():
        raise SystemExit(f"3D asset is marked stored but file is missing: {storage_path}")
    payload = file_path.read_bytes()
    actual_sha = hashlib.sha256(payload).hexdigest()
    if len(payload) != expected_size or actual_sha != expected_sha:
        raise SystemExit(f"3D asset manifest integrity mismatch: {storage_path}")

    result.update({
        "storagePath": storage_path,
        "manifestSha256": expected_sha,
        "manifestSizeBytes": expected_size,
        "binaryStatus": "STORED_SIZE_SHA256_VERIFIED",
        "linkStatus": "EXACT_APK_LINK_AND_BINARY_VERIFIED",
    })
    return result


def build_report(catalog_root: Path, logic_links_root: Path) -> dict[str, Any]:
    root = catalog_root.resolve()
    links_root = logic_links_root.resolve()
    apk_manifest = read_json(root / "apk-assets" / "manifest.json")
    apk_source = apk_manifest.get("source") or {}
    game_data_version = root.name
    source_apk_build = str(
        apk_manifest.get("apk_build_version") or apk_source.get("version_name") or ""
    )
    source_apk_sha256 = str(apk_source.get("apk_sha256") or "").lower()
    if not source_apk_build:
        raise SystemExit("APK source manifest is missing apk_build_version/version_name")
    if not SHA256_RE.fullmatch(source_apk_sha256):
        raise SystemExit("APK source manifest is missing a valid source APK SHA-256")

    manifest = read_json(links_root / "manifest.json")
    if manifest.get("game_data_version") != game_data_version:
        raise SystemExit("Logic asset links manifest fingerprint mismatch")
    link_source_sha = str(manifest.get("source", {}).get("source_apk_sha256") or "").lower()
    if link_source_sha and link_source_sha != source_apk_sha256:
        raise SystemExit("Logic asset links manifest source APK hash mismatch")

    three_d_source_manifest = read_json(root / "3d-assets" / "manifest.json")
    # The 3D asset manifest is scoped by its versioned directory; its schema
    # intentionally contains asset entries only and does not repeat provenance.
    if three_d_source_manifest.get("source_apk_build_version") not in (None, source_apk_build):
        raise SystemExit("3D asset manifest source APK build mismatch")
    if three_d_source_manifest.get("source_apk_sha256") not in (None, source_apk_sha256):
        raise SystemExit("3D asset manifest source APK hash mismatch")
    three_d_manifest = load_3d_manifest(root)
    references: list[dict[str, Any]] = []
    table_counts: Counter[str] = Counter()
    field_counts: Counter[str] = Counter()
    status_counts: Counter[str] = Counter()
    binary_counts: Counter[str] = Counter()
    direct_ids: set[str] = set()
    rows_with_links: set[tuple[str, int]] = set()
    source_rows_scanned = 0

    tables = manifest.get("tables")
    if not isinstance(tables, list):
        raise SystemExit("logic-asset-links manifest has no tables array")

    for table_meta in tables:
        table_name = str(table_meta.get("table") or "")
        for chunk in table_meta.get("chunks", []):
            chunk_path = safe_relative(str(chunk.get("path") or ""), "logic chunk path")
            chunk_file = resolve_under(links_root, chunk_path, chunk_path.as_posix())
            payload = read_json(chunk_file)
            rows = payload.get("records")
            if not isinstance(rows, list):
                raise SystemExit(f"{chunk_path}: expected records array")
            if len(rows) != int(chunk.get("record_count", -1)):
                raise SystemExit(f"{chunk_path}: record count differs from manifest")
            for row in rows:
                source_rows_scanned += 1
                if row.get("source_table") != table_name:
                    raise SystemExit(f"{chunk_path}: row source_table differs from table manifest")
                row_refs = row.get("asset_references")
                if not isinstance(row_refs, list):
                    continue
                for reference in row_refs:
                    value = str(reference.get("source_value") or "")
                    path = PurePosixPath(value.replace("\\", "/"))
                    if path.parts[:1] != ("sc3d",) or path.suffix.lower() not in ASSET_EXTENSIONS:
                        continue
                    link = classify_reference(
                        row, reference, root=root, three_d_manifest=three_d_manifest
                    )
                    references.append(link)
                    table_counts[table_name] += 1
                    field_counts[str(link.get("sourceField") or "UNKNOWN")] += 1
                    status_counts[str(link["linkStatus"])] += 1
                    binary_counts[str(link["binaryStatus"])] += 1
                    if link["globalId"]:
                        direct_ids.add(link["globalId"])
                    rows_with_links.add((table_name, int(row.get("source_row_index", -1))))

    references.sort(
        key=lambda item: (
            item.get("sourceTable") or "",
            int(item.get("sourceRowIndex") or -1),
            item.get("sourceField") or "",
            item.get("sourceValue") or "",
        )
    )

    unique_paths = {item["sourceValue"] for item in references}
    unique_stored = {
        item["storagePath"] for item in references if item.get("storagePath")
    }
    return {
        "schemaVersion": 1,
        "catalog": {
            "gameDataVersion": game_data_version,
            "sourceApkBuildVersion": source_apk_build,
            "sourceApkSha256": source_apk_sha256,
        },
        "source": {
            "logicAssetLinksManifest": "logic-asset-links/manifest.json",
            "logicAssetLinksManifestSha256": hashlib.sha256(
                (links_root / "manifest.json").read_bytes()
            ).hexdigest(),
            "3dAssetsManifest": "3d-assets/manifest.json",
        },
        "scope": (
            "Exact direct logic source-field paths under sc3d/ joined to exact "
            "assets.scdb/asset-map records. Only rows with a direct GlobalID are "
            "item-identity links. This report does not infer Base, artwork role, "
            "level, or renderer readiness."
        ),
        "summary": {
            "sourceRowsScanned": source_rows_scanned,
            "sc3dReferenceCount": len(references),
            "uniqueDirectGlobalIds": len(direct_ids),
            "rowsWithSc3dReferences": len(rows_with_links),
            "uniqueSourcePaths": len(unique_paths),
            "uniqueStoredBinaryPaths": len(unique_stored),
            "linkStatusCounts": dict(sorted(status_counts.items())),
            "binaryStatusCounts": dict(sorted(binary_counts.items())),
            "fieldCounts": dict(sorted(field_counts.items())),
            "tableCounts": dict(sorted(table_counts.items())),
        },
        "references": references,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build exact APK-derived direct logic to 3D model/texture links."
    )
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument(
        "--logic-links-root",
        type=Path,
        help="Defaults to <catalog-root>/logic-asset-links",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Defaults to <catalog-root>/3d-assets/logic-3d-asset-links.json",
    )
    args = parser.parse_args()
    root = args.catalog_root.resolve()
    links_root = args.logic_links_root or root / "logic-asset-links"
    output = args.output or root / "3d-assets" / "logic-3d-asset-links.json"

    report = build_report(root, links_root)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
