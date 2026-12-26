#!/usr/bin/env python3
"""Add APK-derived visual binary records to the canonical artwork registry.

Binary integrity is checked independently from visual/item verification. The
records created here always remain NEEDS_REVIEW with UNKNOWN Base and role;
this script never creates item-to-asset mappings.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path, PurePosixPath
from typing import Any

DEFAULT_REVIEWED_AT = "2026-12-10T10:26:27Z"
VISUAL_EXTENSIONS = {".png", ".sctx", ".si", ".sc", ".glb"}
MIME_TYPES = {
    ".png": "image/png",
    ".sctx": "application/vnd.supercell.sctx",
    ".si": "application/vnd.supercell.si",
    ".sc": "application/vnd.supercell.sc",
    ".glb": "model/gltf-binary",
}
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


def resolve_file(root: Path, relative: PurePosixPath, label: str) -> Path:
    base = root.resolve()
    candidate = (base / Path(*relative.parts)).resolve()
    try:
        candidate.relative_to(base)
    except ValueError as error:
        raise SystemExit(f"{label}: resolved path escapes catalog root") from error
    if not candidate.is_file():
        raise SystemExit(f"{label}: stored file does not exist: {relative.as_posix()}")
    return candidate


def detect_png_dimensions(data: bytes, label: str) -> tuple[int, int]:
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise SystemExit(f"{label}: .png extension does not contain a PNG IHDR")
    width, height = struct.unpack_from(">II", data, 16)
    if width < 1 or height < 1:
        raise SystemExit(f"{label}: invalid PNG dimensions {width}x{height}")
    return width, height


def record_from_entry(
    entry: dict[str, Any],
    *,
    source_namespace: str,
    storage_prefix: str,
    root: Path,
    reviewed_at: str,
    game_data_version: str,
    source_apk_sha256: str,
) -> dict[str, Any] | None:
    extension = str(entry.get("extension") or Path(str(entry.get("asset_path") or "")).suffix).lower()
    if extension not in VISUAL_EXTENSIONS:
        return None

    stored_path = str(entry.get("stored_path") or "")
    storage_relative = PurePosixPath()
    if source_namespace == "attachment":
        storage_relative = safe_relative(stored_path, f"{source_namespace}.stored_path")
        if storage_relative.parts[:2] != ("attachment-assets", "files"):
            raise SystemExit(
                f"attachment stored_path must be catalog-root-relative: {stored_path}"
            )
    else:
        local = safe_relative(stored_path, f"{source_namespace}.stored_path")
        prefix = safe_relative(storage_prefix, f"{source_namespace}.storage_prefix")
        storage_relative = prefix / local

    storage_path = storage_relative.as_posix()
    file_path = resolve_file(root, storage_relative, storage_path)
    binary = file_path.read_bytes()
    actual_size = len(binary)
    actual_sha = hashlib.sha256(binary).hexdigest()

    expected_size = entry.get("size_bytes")
    expected_sha = str(entry.get("sha256") or "").lower()
    if not isinstance(expected_size, int) or expected_size != actual_size:
        raise SystemExit(
            f"{storage_path}: size mismatch (manifest={expected_size}, actual={actual_size})"
        )
    if not SHA256_RE.fullmatch(expected_sha) or expected_sha != actual_sha:
        raise SystemExit(f"{storage_path}: SHA-256 missing or mismatched")

    archive_path = str(entry.get("archive_path") or "")
    asset_title = str(
        entry.get("asset_path")
        or entry.get("asset_filename")
        or archive_path
        or storage_path
    )
    source_apk_path = safe_relative(archive_path, f"{storage_path}.archive_path")
    mime = MIME_TYPES[extension]

    record: dict[str, Any] = {
        "assetId": f"apk:{game_data_version}:{storage_path}",
        "sourceProvider": "APK supplied for the COC ID archive",
        "sourceApkPath": source_apk_path.as_posix(),
        "sourceApkSha256": source_apk_sha256,
        "assetTitle": asset_title,
        "declaredBase": "UNKNOWN",
        "verifiedBase": "UNKNOWN",
        "assetRole": "UNKNOWN",
        "mimeType": mime,
        "sizeBytes": actual_size,
        "sha256": actual_sha,
        "storagePath": storage_path,
        "assetVerificationStatus": "NEEDS_REVIEW",
        "verificationMethod": (
            "Exact source manifest size and SHA-256 matched the stored binary; "
            "visual semantics, item, Base, role, level and renderer compatibility "
            "have not been reviewed."
        ),
        "reviewedAt": reviewed_at,
        "notes": (
            f"Source namespace: {source_namespace}. Extension: {extension}. "
            "Binary integrity is verified against the APK-derived manifest. "
            "This record is not an approved artwork mapping; Base and role remain "
            "UNKNOWN and runtime resolver must not render it."
        ),
    }
    if source_namespace == "attachment":
        record["notes"] += (
            f" Original attachment member: {archive_path}; original asset path: "
            f"{entry.get('asset_path') or entry.get('asset_filename') or 'unknown'}."
        )
    if extension == ".png":
        width, height = detect_png_dimensions(binary, storage_path)
        record["width"] = width
        record["height"] = height
    return record


def build_asset_inventory(
    catalog_root: Path,
    registry_path: Path,
    reviewed_at: str = DEFAULT_REVIEWED_AT,
) -> tuple[dict[str, Any], dict[str, Any]]:
    root = catalog_root.resolve()
    registry = read_json(registry_path)
    if registry.get("schemaVersion") != 1:
        raise SystemExit("Unsupported artwork registry schemaVersion")
    catalog = registry.get("catalog") or {}
    apk_manifest = read_json(root / "apk-assets" / "manifest.json")
    source = apk_manifest.get("source") or {}
    game_data_version = str(root.name)
    source_apk_build = str(apk_manifest.get("apk_build_version") or source.get("version_name") or "")
    source_apk_sha256 = str(source.get("apk_sha256") or "").lower()
    if not source_apk_build:
        raise SystemExit("APK manifest has no source apk_build_version")
    if not re.fullmatch(r"[0-9a-f]{64}", source_apk_sha256):
        raise SystemExit("APK manifest has no valid source APK SHA-256")
    if catalog.get("gameDataVersion") != game_data_version:
        raise SystemExit("Registry gameDataVersion differs from this APK asset inventory")
    if catalog.get("sourceApkBuildVersion") != source_apk_build:
        raise SystemExit("Registry APK build differs from this asset inventory")
    if catalog.get("sourceApkSha256") != source_apk_sha256:
        raise SystemExit("Registry source APK SHA-256 differs from this asset inventory")

    namespaces = [
        ("2d", "2d-assets/manifest.json", "2d-assets/files"),
        ("3d", "3d-assets/manifest.json", "3d-assets"),
        ("attachment", "attachment-assets/manifest.json", ""),
    ]
    existing = registry.get("assets")
    if not isinstance(existing, list):
        raise SystemExit("Canonical registry assets member must be an array")

    by_id: dict[str, dict[str, Any]] = {}
    for index, asset in enumerate(existing):
        if not isinstance(asset, dict) or not isinstance(asset.get("assetId"), str):
            raise SystemExit(f"Existing registry assets[{index}] is invalid")
        asset_id = asset["assetId"]
        if asset_id in by_id:
            raise SystemExit(f"Duplicate existing assetId: {asset_id}")
        by_id[asset_id] = asset

    added = 0
    skipped_non_visual = 0
    namespace_counts: dict[str, int] = {}
    for namespace, manifest_relative, prefix in namespaces:
        manifest_path = resolve_file(
            root, safe_relative(manifest_relative, "manifest path"), manifest_relative
        )
        manifest = read_json(manifest_path)
        entries = manifest.get("assets")
        if not isinstance(entries, list):
            raise SystemExit(f"{manifest_relative}: expected assets array")
        count = 0
        for index, entry in enumerate(entries):
            if not isinstance(entry, dict):
                raise SystemExit(f"{manifest_relative}: assets[{index}] is not an object")
            candidate = record_from_entry(
                entry,
                source_namespace=namespace,
                storage_prefix=prefix,
                root=root,
                reviewed_at=reviewed_at,
                game_data_version=game_data_version,
                source_apk_sha256=source_apk_sha256,
            )
            if candidate is None:
                skipped_non_visual += 1
                continue
            asset_id = candidate["assetId"]
            old = by_id.get(asset_id)
            if old is not None:
                compare_fields = (
                    "sourceApkPath", "sourceApkSha256", "sizeBytes", "sha256",
                    "storagePath", "assetTitle",
                )
                if any(old.get(field) != candidate.get(field) for field in compare_fields):
                    raise SystemExit(
                        f"Existing assetId conflicts with source manifest: {asset_id}"
                    )
                count += 1
                continue
            by_id[asset_id] = candidate
            added += 1
            count += 1
        namespace_counts[namespace] = count

    registry["assets"] = sorted(by_id.values(), key=lambda item: item["assetId"])
    registry["mappings"] = registry.get("mappings", [])
    if not isinstance(registry["mappings"], list):
        raise SystemExit("Canonical registry mappings member must be an array")

    summary = {
        "addedAssets": added,
        "totalVisualAssets": len(registry["assets"]),
        "namespaceCounts": namespace_counts,
        "skippedNonVisualManifestEntries": skipped_non_visual,
        "mappingCount": len(registry["mappings"]),
        "allAddedAssetsNeedReview": all(
            item.get("assetVerificationStatus") == "NEEDS_REVIEW"
            and item.get("verifiedBase") == "UNKNOWN"
            and item.get("assetRole") == "UNKNOWN"
            for item in registry["assets"]
            if str(item.get("assetId", "")).startswith(f"apk:{game_data_version}:")
        ),
        "reviewedAt": reviewed_at,
    }
    return registry, summary


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Populate canonical artwork registry with APK visual binary candidates."
    )
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument(
        "--registry",
        type=Path,
        help="Registry path; defaults to artwork-registry/registry.json",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Output registry path; defaults to the input registry",
    )
    parser.add_argument("--reviewed-at", default=DEFAULT_REVIEWED_AT)
    args = parser.parse_args()

    root = args.catalog_root.resolve()
    registry_path = args.registry or root / "artwork-registry" / "registry.json"
    output_path = args.output or registry_path
    result, summary = build_asset_inventory(root, registry_path, args.reviewed_at)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
