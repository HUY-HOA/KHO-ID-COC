#!/usr/bin/env python3
"""Audit APK-derived sound references against exact extracted audio paths.

This audit is deliberately conservative: it compares full relative paths (case
sensitive, with only a known audio suffix removed for the manifest formats
that omit it). It never matches by basename, substring, or guessed UUID and
never changes source records or asset-map statuses.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path, PurePosixPath
from typing import Any

AUDIO_EXTENSIONS = {".ogg", ".mp3", ".wav", ".m4a"}


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SystemExit(f"Missing catalog file: {path}") from error
    except json.JSONDecodeError as error:
        raise SystemExit(f"Invalid JSON in {path}: {error}") from error
    if not isinstance(value, dict):
        raise SystemExit(f"Expected JSON object in {path}")
    return value


def safe_relative(value: str) -> PurePosixPath:
    path = PurePosixPath(str(value).replace("\\", "/"))
    if not value or path.is_absolute() or ".." in path.parts:
        raise ValueError(f"Unsafe relative path: {value!r}")
    return path


def inside(root: Path, relative: str) -> Path:
    rel = safe_relative(relative)
    base = root.resolve()
    target = (base / Path(*rel.parts)).resolve()
    try:
        target.relative_to(base)
    except ValueError as error:
        raise ValueError(f"Path escapes catalog root: {relative!r}") from error
    return target


def canonical_audio_key(value: str) -> str:
    """Normalize only separators and the recognized terminal audio suffix."""
    rel = safe_relative(value)
    suffix = rel.suffix.lower()
    if suffix in AUDIO_EXTENSIONS:
        rel = rel.with_suffix("")
    return rel.as_posix()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_audio_inventory(root: Path) -> tuple[dict[str, dict[str, list[dict[str, Any]]]], dict[str, int]]:
    media = read_json(root / "media-assets" / "attachments-manifest.json")
    registry = read_json(root / "registry-assets" / "manifest.json")
    media_assets = media.get("assets")
    registry_files = registry.get("files")
    if not isinstance(media_assets, list) or not isinstance(registry_files, list):
        raise SystemExit("Audio manifests must contain assets/files arrays")

    # Keep two exact indexes: relative asset path for references without an
    # asset-map entry, and repository storage path for already-resolved keys.
    by_exact_path: dict[str, list[dict[str, Any]]] = {}
    by_storage_path: dict[str, list[dict[str, Any]]] = {}
    media_count = 0
    registry_audio_count = 0

    for origin, records in (
        ("media-assets", media_assets),
        ("registry-assets", registry_files),
    ):
        for item in records:
            if not isinstance(item, dict):
                raise SystemExit(f"Invalid record in {origin} manifest")
            category = str(item.get("category") or item.get("media_kind") or "")
            extension = str(item.get("extension") or Path(str(item.get("asset_filename") or "")).suffix).lower()
            if category != "audio" and extension not in AUDIO_EXTENSIONS:
                continue
            asset_path = str(item.get("asset_path") or item.get("asset_filename") or "")
            storage_path = str(item.get("stored_path") or "")
            if not asset_path or not storage_path:
                raise SystemExit(f"Audio record in {origin} has no asset_path/asset_filename or stored_path")
            entry = dict(item)
            entry["_inventory_origin"] = origin
            by_exact_path.setdefault(canonical_audio_key(asset_path), []).append(entry)
            by_storage_path.setdefault(storage_path, []).append(entry)
            if origin == "media-assets":
                media_count += 1
            else:
                registry_audio_count += 1

    return {
        "by_exact_path": by_exact_path,
        "by_storage_path": by_storage_path,
    }, {
        "media_audio_files": media_count,
        "registry_audio_files": registry_audio_count,
    }


def verify_inventory_files(root: Path, inventory: dict[str, list[dict[str, Any]]]) -> dict[str, int]:
    checked = 0
    missing = 0
    errors = 0
    seen: set[str] = set()
    for entries in inventory.values():
        for entry in entries:
            storage_path = str(entry.get("stored_path") or "")
            if not storage_path:
                errors += 1
                continue
            if storage_path in seen:
                continue
            seen.add(storage_path)
            path = inside(root, storage_path)
            if not path.is_file():
                missing += 1
                continue
            expected_size = entry.get("size_bytes")
            expected_hash = str(entry.get("sha256") or "").lower()
            actual_size = path.stat().st_size
            actual_hash = sha256_file(path)
            checked += 1
            if expected_size is None or actual_size != int(expected_size):
                errors += 1
            if not expected_hash or actual_hash != expected_hash:
                errors += 1
    return {
        "unique_inventory_files_checked": checked,
        "inventory_files_missing": missing,
        "inventory_integrity_errors": errors,
    }


def build_report(root: Path, verify_hashes: bool = True) -> dict[str, Any]:
    assetdata_manifest = read_json(root / "assetdata-links" / "manifest.json")
    table = next(
        (item for item in assetdata_manifest.get("tables", []) if item.get("table_name") == "sound"),
        None,
    )
    if not isinstance(table, dict):
        raise SystemExit("assetdata-links manifest has no sound table entry")
    chunks = table.get("chunks")
    if not isinstance(chunks, list):
        raise SystemExit("sound table manifest has no chunks list")

    records: list[dict[str, Any]] = []
    for chunk in chunks:
        relative = str(chunk.get("path") or "")
        if not relative:
            raise SystemExit("sound chunk has no path")
        payload = read_json(inside(root / "assetdata-links", relative))
        chunk_records = payload.get("records")
        if not isinstance(chunk_records, list):
            raise SystemExit(f"Expected records array in {relative}")
        expected = int(chunk.get("record_count", -1))
        if len(chunk_records) != expected:
            raise SystemExit(
                f"Sound chunk count mismatch in {relative}: expected {expected}, got {len(chunk_records)}"
            )
        records.extend(chunk_records)

    declared_count = int(table.get("record_count", -1))
    if len(records) != declared_count:
        raise SystemExit(
            f"Sound total mismatch: manifest={declared_count}, actual={len(records)}"
        )

    inventory, inventory_counts = load_audio_inventory(root)
    by_exact_path = inventory["by_exact_path"]
    by_storage_path = inventory["by_storage_path"]
    matched = 0
    missing_from_inventory = 0
    inventory_present_without_exact_map = 0
    mapped_binary_missing = 0
    mapped_join_mismatch = 0
    ambiguous = 0
    missing_examples: list[dict[str, Any]] = []
    inventory_present_examples: list[dict[str, Any]] = []
    map_status_counts: dict[str, int] = {}

    for record in records:
        source_path = str(record.get("source_path") or "")
        if not source_path:
            raise SystemExit("Sound record has no source_path")
        key = canonical_audio_key(source_path)
        link = record.get("link") if isinstance(record.get("link"), dict) else {}
        status = str(link.get("mapping_status") or "no_mapping_status")
        map_status_counts[status] = map_status_counts.get(status, 0) + 1
        asset_map = link.get("asset_map") if isinstance(link.get("asset_map"), dict) else {}

        if status == "matched_exact":
            # The source SCINDEX sound key is exact to asset-map key
            # apk-path:<source_path>. The stored manifest filename can retain
            # original case (for example Alchemist_Activate.ogg) while the
            # decoded SCINDEX path is lowercase. Follow the validated
            # asset-map storage_path, not a case-mutated display path.
            expected_key = "apk-path:" + source_path
            storage_path = str(asset_map.get("storage_path") or "")
            candidates = by_storage_path.get(storage_path, []) if storage_path else []
            if len(candidates) > 1:
                ambiguous += 1
                continue
            if not candidates:
                mapped_binary_missing += 1
                if len(missing_examples) < 25:
                    missing_examples.append({
                        "source_row_index": record.get("source_row_index"),
                        "source_path": source_path,
                        "asset_key": asset_map.get("asset_key"),
                        "storage_path": storage_path,
                        "status": "matched_asset_map_but_binary_missing_from_audio_manifest",
                    })
                continue

            candidate = candidates[0]
            exact_map = (
                asset_map.get("asset_key") == expected_key
                and bool(asset_map.get("stored_in_repository"))
                and str(asset_map.get("storage_path") or "") == str(candidate.get("stored_path") or "")
                and str(asset_map.get("sha256") or "").lower() == str(candidate.get("sha256") or "").lower()
                and asset_map.get("present_in_apk") is True
            )
            if exact_map:
                matched += 1
            else:
                mapped_join_mismatch += 1
                inventory_present_without_exact_map += 1
                if len(inventory_present_examples) < 25:
                    inventory_present_examples.append({
                        "source_row_index": record.get("source_row_index"),
                        "source_path": source_path,
                        "mapping_status": status,
                        "expected_asset_key": expected_key,
                        "actual_asset_key": asset_map.get("asset_key"),
                        "inventory_storage_path": candidate.get("stored_path"),
                        "asset_map_storage_path": asset_map.get("storage_path"),
                    })
            continue

        # Unmapped rows have no storage pointer to follow. Only consider a
        # case-sensitive full relative path; never match on basename/fuzzy
        # or case-folded names.
        candidates = by_exact_path.get(key, [])
        if len(candidates) > 1:
            ambiguous += 1
        elif candidates:
            inventory_present_without_exact_map += 1
            if len(inventory_present_examples) < 25:
                inventory_present_examples.append({
                    "source_row_index": record.get("source_row_index"),
                    "source_path": source_path,
                    "mapping_status": status,
                    "inventory_storage_path": candidates[0].get("stored_path"),
                    "asset_map_storage_path": None,
                })
        else:
            missing_from_inventory += 1
            if len(missing_examples) < 25:
                missing_examples.append({
                    "source_row_index": record.get("source_row_index"),
                    "source_path": source_path,
                    "source_key_hex": record.get("source_key_hex"),
                    "status": "no_exact_file_in_supplied_apk_audio_inventories",
                })

    integrity = verify_inventory_files(root, by_storage_path) if verify_hashes else {
        "unique_inventory_files_checked": 0,
        "inventory_files_missing": 0,
        "inventory_integrity_errors": 0,
    }

    counts = {
        "sound_table_records": len(records),
        "sound_manifest_matched_exact": int(table.get("counts", {}).get("matched_exact", -1)),
        "sound_asset_map_missing": int(table.get("counts", {}).get("not_in_asset_map", -1)),
        "matched_exact_to_stored_audio_file": matched,
        "no_exact_file_in_supplied_apk_audio_inventories": missing_from_inventory,
        "exact_file_exists_but_asset_map_join_needs_review": inventory_present_without_exact_map,
        "ambiguous_exact_audio_path_matches": ambiguous,
        "matched_asset_map_rows_missing_audio_manifest_binary": mapped_binary_missing,
        "matched_asset_map_rows_with_storage_mismatch": mapped_join_mismatch,
        **inventory_counts,
        **integrity,
    }
    if counts["sound_manifest_matched_exact"] != matched + mapped_binary_missing + mapped_join_mismatch:
        raise SystemExit(
            "Manifest matched_exact count does not reconcile with asset-map storage pointers: "
            f"{counts['sound_manifest_matched_exact']} != "
            f"{matched + mapped_binary_missing + mapped_join_mismatch}"
        )
    if counts["sound_asset_map_missing"] != missing_from_inventory + inventory_present_without_exact_map + ambiguous:
        raise SystemExit("Manifest not_in_asset_map count does not reconcile with the exact inventory audit")

    return {
        "schema_version": 1,
        "game_data_version": str(assetdata_manifest.get("game_data_version") or root.name),
        "source_apk": {
            "build_version": assetdata_manifest.get("source", {}).get("source_apk_build_version"),
            "sha256": assetdata_manifest.get("source_apk_sha256"),
        },
        "counts": counts,
        "method": {
            "comparison": (
                "mapped sound rows follow exact asset-map asset_key/storage_path and SHA-256; "
                "unmapped rows use case-sensitive exact full relative paths with known audio suffix normalization"
            ),
            "inventories": [
                "media-assets/attachments-manifest.json",
                "registry-assets/manifest.json (audio category only)",
            ],
            "forbidden": "no basename-only, substring, fuzzy, inferred UUID, or external/community lookup",
            "meaning": (
                "No exact match means the supplied APK-derived audio inventories contain no file for this "
                "sound path. Source SCINDEX rows and opaque 128-bit keys are preserved; this audit does not "
                "delete them or rewrite mapping status. Original-case audio filenames may differ in case from the "
                "SCINDEX path; mapped rows are validated through their exact asset-map key and storage pointer."
            ),
        },
        "mapping_status_counts": dict(sorted(map_status_counts.items())),
        "missing_path_examples": missing_examples,
        "inventory_present_but_unmapped_examples": inventory_present_examples,
        "integrity": integrity,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version-root", required=True, help="Path to data/generated/<fingerprint>.")
    parser.add_argument("--output", help="Optional JSON output path; stdout is used by default.")
    parser.add_argument("--skip-hash-verification", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = Path(args.version_root).resolve()
    if not root.is_dir():
        raise SystemExit(f"Catalog directory does not exist: {root}")
    report = build_report(root, verify_hashes=not args.skip_hash_verification)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        destination = Path(args.output).resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
