#!/usr/bin/env python3
"""Validate a generated Clash of Clans ID and asset catalog."""
import argparse
import hashlib
import json
import sys
from pathlib import Path, PurePosixPath

parser = argparse.ArgumentParser()
parser.add_argument("version_root", help="Generated version directory")
parser.add_argument("--hash", action="store_true", help="Recompute SHA-256 for every stored payload")
args = parser.parse_args()

ROOT = Path(args.version_root)
errors = []
warnings = []
checked = 0
hashed = 0
seen_hashes = {}

def load_json(path, required=False):
    if not path.is_file():
        if required:
            errors.append("Missing required file: " + str(path))
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append("Invalid JSON " + str(path) + ": " + str(exc))
        return {}

def safe_file(relative_path, base=None):
    raw = str(relative_path or "").replace("\\", "/")
    p = PurePosixPath(raw)
    if not raw or p.is_absolute() or ".." in p.parts:
        errors.append("Unsafe or empty storage path: " + raw)
        return None
    return (base or ROOT) / Path(*p.parts)

def verify_records(manifest_path, entry_key, base_resolver, label):
    global checked, hashed
    manifest = load_json(manifest_path, required=True)
    records = manifest.get(entry_key, [])
    if not isinstance(records, list):
        errors.append(label + " manifest field is not an array: " + str(manifest_path))
        return {"records": 0, "bytes": 0}
    total_bytes = 0
    found = 0
    for item in records:
        stored = item.get("stored_path")
        path = base_resolver(item, stored)
        if path is None:
            continue
        if not path.is_file():
            errors.append(label + " payload missing: " + str(path))
            continue
        found += 1
        checked += 1
        size = path.stat().st_size
        total_bytes += size
        expected_size = item.get("size_bytes")
        if expected_size is not None and int(expected_size) != size:
            errors.append(label + " size mismatch: " + str(path))
        expected_sha = item.get("sha256")
        if args.hash and expected_sha:
            key = str(path.resolve())
            actual_sha = seen_hashes.get(key)
            if actual_sha is None:
                h = hashlib.sha256()
                with path.open("rb") as stream:
                    for block in iter(lambda: stream.read(1024 * 1024), b""):
                        h.update(block)
                actual_sha = h.hexdigest()
                seen_hashes[key] = actual_sha
                hashed += 1
            if actual_sha.lower() != str(expected_sha).lower():
                errors.append(label + " SHA-256 mismatch: " + str(path))
    if manifest.get("failure_count", 0):
        errors.append(label + " extractor reports failures: " + str(manifest.get("failure_count")))
    return {"records": len(records), "files_found": found, "bytes": total_bytes}

if not ROOT.is_dir():
    raise SystemExit("Version directory not found: " + str(ROOT))

results = {}
results["2d"] = verify_records(
    ROOT / "2d-assets" / "manifest.json", "assets",
    lambda item, stored: safe_file(stored, ROOT / "2d-assets" / "files"), "2D"
)
results["3d"] = verify_records(
    ROOT / "3d-assets" / "manifest.json", "assets",
    lambda item, stored: safe_file(stored, ROOT / "3d-assets"), "3D"
)
results["visual_attachments"] = verify_records(
    ROOT / "attachment-assets" / "manifest.json", "assets",
    lambda item, stored: safe_file(stored), "Visual attachment"
)
results["registered_assets"] = verify_records(
    ROOT / "registry-assets" / "manifest.json", "files",
    lambda item, stored: safe_file(stored), "Registered asset"
)
support_manifest = ROOT / "support-assets" / "manifest.json"
if support_manifest.is_file():
    results["support_assets"] = verify_records(
        support_manifest, "files", lambda item, stored: safe_file(stored), "Support asset"
    )
resource_manifest = ROOT / "apk-resource-assets" / "manifest.json"
if resource_manifest.is_file():
    results["apk_resource_assets"] = verify_records(
        resource_manifest, "files", lambda item, stored: safe_file(stored), "APK resource asset"
    )
fingerprint_summary = load_json(ROOT / "support-assets" / "fingerprint-summary.json")
if fingerprint_summary:
    apk_fingerprint = load_json(ROOT / "support-assets" / "files" / "fingerprint.json", required=True)
    if fingerprint_summary.get("version") != apk_fingerprint.get("version"):
        errors.append("Extracted fingerprint summary version mismatch.")
    if fingerprint_summary.get("sha1") != apk_fingerprint.get("sha"):
        errors.append("Extracted fingerprint summary SHA-1 mismatch.")
media_direct = ROOT / "media-assets" / "manifest.json"
if media_direct.is_file():
    results["direct_media"] = verify_records(
        media_direct, "assets", lambda item, stored: safe_file(stored), "Direct media"
    )
media_attachments = ROOT / "media-assets" / "attachments-manifest.json"
if media_attachments.is_file():
    results["audio_attachments"] = verify_records(
        media_attachments, "assets", lambda item, stored: safe_file(stored), "Audio attachment"
    )

coverage = load_json(ROOT / "coverage.json", required=True)
asset_map = load_json(ROOT / "asset-map" / "manifest.json", required=True)
if asset_map:
    total = int(asset_map.get("game_asset_reference_count", 0))
    matched = int(asset_map.get("game_asset_reference_matched_count", 0))
    unresolved = int(asset_map.get("game_asset_reference_unresolved_count", 0))
    if matched + unresolved != total:
        errors.append("Asset reference totals do not add up.")
    for section in asset_map.get("chunks", {}).values():
        for chunk in section if isinstance(section, list) else []:
            rel = chunk.get("path")
            if rel and not safe_file(rel, ROOT / "asset-map").is_file():
                errors.append("Asset-map chunk missing: " + rel)
    stored_records = 0
    asset_records_by_key = {}
    for chunk_info in asset_map.get("chunks", {}).get("assets", []):
        payload = load_json(ROOT / "asset-map" / chunk_info.get("path", ""))
        for record in payload.get("assets", []):
            asset_key = str(record.get("asset_key") or "")
            if not asset_key:
                errors.append("Asset-map record is missing asset_key.")
            elif asset_key in asset_records_by_key:
                errors.append("Duplicate asset-map asset_key: " + asset_key)
            else:
                asset_records_by_key[asset_key] = record
            if record.get("stored_in_repository"):
                stored_records += 1
                storage = safe_file(record.get("storage_path"))
                if storage is None or not storage.is_file():
                    errors.append("Asset-map record points to missing payload: " + str(record.get("storage_path")))
    results["asset_map"] = {
        "assets": asset_map.get("asset_records"),
        "stored_asset_records": stored_records,
        "references": total,
        "matched": matched,
        "unresolved": unresolved,
    }

    # Recount every canonical reference chunk, not just the manifest totals.
    reference_status_counts = {"matched": 0, "unresolved": 0}
    reference_rows = 0
    unique_movie_clip_resolutions = 0
    for chunk_info in asset_map.get("chunks", {}).get("references", []):
        rel = chunk_info.get("path", "")
        reference_path = safe_file(rel, ROOT / "asset-map")
        if reference_path is None:
            continue
        payload = load_json(reference_path, required=True)
        references = payload.get("references", [])
        if not isinstance(references, list):
            errors.append("Asset-map reference chunk has no references array: " + str(rel))
            continue
        if chunk_info.get("record_count") != len(references):
            errors.append("Asset-map reference chunk count mismatch: " + str(rel))
        for reference in references:
            reference_rows += 1
            status = str(reference.get("status") or "")
            if status not in reference_status_counts:
                errors.append("Unknown asset-map reference status: " + status)
                continue
            reference_status_counts[status] += 1
            if reference.get("match_method") == "unique_exact_movie_clip_export_name":
                unique_movie_clip_resolutions += 1
                if status != "matched":
                    errors.append("Unique movie-clip resolution is not marked matched.")
                if reference.get("relation") != "export_inside_asset_container":
                    errors.append("Unique movie-clip resolution has wrong relation.")
                container = str(reference.get("container_reference") or "")
                export_name = str(reference.get("export_name") or "")
                if not container or export_name != str(reference.get("value") or ""):
                    errors.append("Unique movie-clip resolution lacks exact container/export evidence.")
                keys = reference.get("asset_keys")
                if not isinstance(keys, list) or len(keys) != 1:
                    errors.append("Unique movie-clip resolution must name exactly one asset key.")
                    continue
                asset = asset_records_by_key.get(str(keys[0]))
                if asset is None:
                    errors.append("Unique movie-clip resolution points to an unknown asset key: " + str(keys[0]))
                    continue
                if asset.get("asset_filename") != container:
                    errors.append("Unique movie-clip resolution container does not match the asset filename.")
                if not asset.get("stored_in_repository"):
                    errors.append("Unique movie-clip resolution points to a non-stored binary.")
                if not asset.get("sha256"):
                    errors.append("Unique movie-clip resolution points to an asset without SHA-256.")
                storage = safe_file(asset.get("storage_path"))
                if storage is None or not storage.is_file():
                    errors.append("Unique movie-clip resolution points to a missing binary.")
    if reference_rows != total:
        errors.append(
            "Asset-map reference chunk total mismatch: manifest="
            + str(total) + ", chunks=" + str(reference_rows)
        )
    if reference_status_counts["matched"] != matched:
        errors.append("Asset-map matched count does not match the reference chunks.")
    if reference_status_counts["unresolved"] != unresolved:
        errors.append("Asset-map unresolved count does not match the reference chunks.")
    results["asset_map_reference_validation"] = {
        "references": reference_rows,
        "matched": reference_status_counts["matched"],
        "unresolved": reference_status_counts["unresolved"],
        "unique_movie_clip_export_resolutions": unique_movie_clip_resolutions,
    }

if coverage.get("failed_csv_file_count", 0):
    warnings.append("Some CSV tables failed decoding.")
if coverage.get("scindex_failed_count", 0):
    warnings.append(str(coverage["scindex_failed_count"]) + " SCINDEX source(s) remain unresolved or failed.")
if asset_map.get("game_asset_reference_unresolved_count", 0):
    warnings.append(str(asset_map["game_asset_reference_unresolved_count"]) + " game asset reference(s) remain unresolved; they are retained for audit.")

summary = {
    "version": ROOT.name,
    "coverage_status": coverage.get("status"),
    "checked_payload_files": checked,
    "hashed_payload_files": hashed,
    "assets": results,
    "warnings": warnings,
    "errors": errors,
}
print(json.dumps(summary, ensure_ascii=False, indent=2))
if errors:
    sys.exit(1)
