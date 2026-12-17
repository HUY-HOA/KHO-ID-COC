#!/usr/bin/env python3
"""Prove every APK ZIP entry is stored, separately processed, or explicitly excluded."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

if len(sys.argv) != 2:
    raise SystemExit("Usage: validate-apk-source-accounting.py <generated-version-root>")

root = Path(sys.argv[1]).resolve()

def load(rel: str) -> dict:
    path = root / rel
    if not path.is_file():
        raise SystemExit("Missing accounting input: " + rel)
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise SystemExit("Expected JSON object: " + rel)
    return value

def read_chunk_entries(specs: list[dict], base: str) -> list[dict]:
    output = []
    for spec in specs:
        rel = str(spec.get("path") or "")
        path = (root / base / rel).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise SystemExit("Missing or unsafe inventory chunk: " + rel)
        payload = json.loads(path.read_text(encoding="utf-8"))
        rows = payload.get("entries")
        if not isinstance(rows, list) or len(rows) != int(spec.get("entry_count", -1)):
            raise SystemExit("Inventory chunk count mismatch: " + rel)
        output.extend(rows)
    return output

inventory = load("apk-assets/manifest.json")
categories = inventory.get("asset_categories") or {}
expected_assets = {}
for category in ("2d", "3d", "other"):
    section = categories.get(category) or {}
    items = read_chunk_entries(section.get("chunks") or [], "apk-assets")
    if len(items) != int(section.get("entry_count", -1)):
        raise SystemExit("APK asset category count mismatch: " + category)
    for item in items:
        path = str(item.get("archive_path") or "")
        if not path or path in expected_assets:
            raise SystemExit("Duplicate or empty APK asset archive path: " + path)
        expected_assets[path] = item

package_section = inventory.get("package_files") or {}
package_items = read_chunk_entries(package_section.get("chunks") or [], "apk-assets")
if len(package_items) != int(package_section.get("entry_count", -1)):
    raise SystemExit("Package-file metadata count mismatch")

accounted: dict[str, list[str]] = {}
def add(path, source):
    if path:
        accounted.setdefault(str(path), []).append(source)

manifest_specs = [
    ("2d-assets/manifest.json", "assets", "2d-assets"),
    ("3d-assets/manifest.json", "assets", "3d-assets"),
    ("attachment-assets/manifest.json", "assets", "attachment-assets"),
    ("media-assets/attachments-manifest.json", "assets", "audio-attachments"),
    ("media-assets/manifest.json", "assets", "direct-media"),
    ("registry-assets/manifest.json", "files", "registered-assets"),
    ("support-assets/manifest.json", "files", "support-assets"),
    ("apk-resource-assets/manifest.json", "files", "apk-resource-assets"),
    ("structured-source-assets/manifest.json", "files", "structured-source-assets"),
    ("opaque-assets/manifest.json", "files", "opaque-assets"),
    ("excluded-assets/manifest.json", "files", "excluded-metadata"),
]
for rel, list_key, label in manifest_specs:
    manifest = load(rel)
    for item in manifest.get(list_key, []):
        if label == "structured-source-assets":
            stored = str(item.get("stored_path") or "")
            safe = Path(stored)
            if not stored or safe.is_absolute() or ".." in safe.parts:
                raise SystemExit("Unsafe structured source storage path: " + stored)
            payload_path = (root / safe).resolve()
            if not payload_path.is_relative_to(root) or not payload_path.is_file():
                raise SystemExit("Structured source payload missing: " + stored)
            if payload_path.stat().st_size != int(item.get("size_bytes", -1)):
                raise SystemExit("Structured source payload size mismatch: " + stored)
            digest = hashlib.sha256()
            with payload_path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
            if digest.hexdigest() != str(item.get("sha256") or "").lower():
                raise SystemExit("Structured source payload SHA-256 mismatch: " + stored)
        add(item.get("archive_path"), label)

# These two sources are handled by their own database/index decoding pipelines.
binary_index = load("binary-indexes.json")
special_map = {
    "assets.scdb": "assets/assets.scdb",
    "data/assetdata.scindex": "assets/data/assetdata.scindex",
}
for item in binary_index.get("indexes", []):
    source = str(item.get("source_file") or "")
    if source in special_map and item.get("status") in {"decoded", "decoded_sqlite", "decoded_multitable"}:
        add(special_map[source], "dedicated-binary-index")

unaccounted = []
for path, item in expected_assets.items():
    if not accounted.get(path):
        unaccounted.append({
            "archive_path": path,
            "size_bytes": item.get("size_bytes"),
            "extension": item.get("extension"),
            "category": item.get("category"),
        })

package_paths = [str(x.get("archive_path") or "") for x in package_items]
if len(set(package_paths)) != len(package_paths) or any(not x for x in package_paths):
    raise SystemExit("Duplicate/empty package archive path in package-files inventory")

expected_total = int(inventory.get("apk_file_entry_count", -1))
asset_total = int(inventory.get("asset_entry_count", -1))
package_total = int(inventory.get("apk_package_entry_count", -1))
if asset_total != len(expected_assets):
    raise SystemExit(f"Asset/res inventory mismatch: manifest={asset_total} actual={len(expected_assets)}")
if package_total != len(package_items):
    raise SystemExit(f"Package inventory mismatch: manifest={package_total} actual={len(package_items)}")
if expected_total != asset_total + package_total:
    raise SystemExit(f"APK ZIP total mismatch: {expected_total} != {asset_total} + {package_total}")

structured = load("structured-source-assets/manifest.json")
if structured.get("failure_count", 0) or int(structured.get("stored_source_file_count", -1)) != int(structured.get("selected_source_count", -2)):
    raise SystemExit("Structured-source extraction reports missing files or failures")
excluded = load("excluded-assets/manifest.json")
opaque = load("opaque-assets/manifest.json")
if excluded.get("failure_count", 0) or opaque.get("failure_count", 0):
    raise SystemExit("Excluded/opaque extraction reports failures")

status = "all_zip_entries_accounted_for" if not unaccounted else "incomplete"
report = {
    "game_data_version": root.name,
    "source_apk_sha256": inventory.get("source", {}).get("apk_sha256"),
    "source_apk_bytes": inventory.get("source", {}).get("apk_size_bytes"),
    "apk_zip_file_entries": expected_total,
    "assets_and_res_entries": asset_total,
    "package_files_metadata_only": package_total,
    "assets_res_accounted_for": len(expected_assets) - len(unaccounted),
    "excluded_metadata_only_count": int(excluded.get("file_count", 0)),
    "opaque_payload_preserved_count": int(opaque.get("stored_file_count", 0)),
    "structured_source_files_stored": int(structured.get("stored_source_file_count", 0)),
    "structured_source_bytes_stored": int(structured.get("stored_payload_bytes", 0)),
    "unaccounted_asset_res_entries": len(unaccounted),
    "status": status,
    "unaccounted": unaccounted,
    "policy": "100% refers only to accounting of file entries in this exact APK ZIP. Package code/native libraries remain in the original APK release, and metadata-only excluded SDK/service entries are not copied into game payload folders. This does not claim that server-delivered or semantically opaque game data has been decoded.",
}
out = root / "apk-assets" / "accounting-report.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({
    "status": status,
    "apk_zip_file_entries": expected_total,
    "assets_and_res_entries": asset_total,
    "package_files_metadata_only": package_total,
    "assets_res_accounted_for": len(expected_assets) - len(unaccounted),
    "excluded_metadata_only_count": int(excluded.get("file_count", 0)),
    "opaque_payload_preserved_count": int(opaque.get("stored_file_count", 0)),
    "structured_source_files_stored": int(structured.get("stored_source_file_count", 0)),
    "structured_source_bytes_stored": int(structured.get("stored_payload_bytes", 0)),
    "unaccounted_asset_res_entries": len(unaccounted),
    "unaccounted_sample": unaccounted[:50],
    "accounting_report": str(out),
}, ensure_ascii=False, indent=2))
if status != "all_zip_entries_accounted_for":
    raise SystemExit(1)
