#!/usr/bin/env python3
"""Extract useful structured and app-support resources from the APK inventory."""
import collections
import hashlib
import json
import sys
import zipfile
from pathlib import Path, PurePosixPath

if len(sys.argv) != 3:
    print("Usage: extract-apk-resource-assets.py <game.apk> <generated-version-root>")
    raise SystemExit(2)

apk_path = Path(sys.argv[1])
root = Path(sys.argv[2])
inventory_root = root / "apk-assets" / "other"

# These are source-data and packaged app-resource directories that are useful
# for inspecting logic, localization, resource layouts and the bundled UI.
SELECTED_PREFIXES = (
    "flutter_assets/",
    "res/",
    "logic/",
    "csv/",
    "localization/",
)
SELECTED_EXACT_PATHS = {
    "boombox/fallback_maintenance.html.txt",
    "gfxconfig/vulkan_device_whitelist.txt",
    "data/assetdependencies.flat",
    "build.tag",
    "globals.json",
    "globals_definition.json",
}
# Deliberately excluded from this public archive: authentication/service
# configuration, telemetry/marketing bridge scripts, platform binaries,
# signing/keystore material, and unknown opaque files without a validated use.
EXCLUDED_EXACT_PATHS = {
    "supercell_id_config.json",
    "sentry-debug-meta.properties",
    "sentry-external-modules.txt",
    "braze-html-bridge.js",
    "braze-html-in-app-message-bridge.js",
}
QUARANTINED_EXACT_PATHS = {
    "khbieklakjmh.dat",
}
EXCLUDED_PREFIXES = (
    "dexopt/",
    "com/",
    "helpshift/",
)

def safe_path(value):
    raw = str(value or "").replace("\\", "/").lstrip("/")
    path = PurePosixPath(raw)
    if not raw or path.is_absolute() or ".." in path.parts:
        raise ValueError("unsafe or empty APK asset path")
    return raw

selected = {}
quarantined = {}
excluded = {}
for chunk_path in sorted(inventory_root.glob("part-*.json")):
    payload = json.loads(chunk_path.read_text(encoding="utf-8"))
    for item in payload.get("entries", []):
        source_path = safe_path(item.get("asset_path"))
        lower = source_path.casefold()
        if lower in QUARANTINED_EXACT_PATHS:
            quarantined[source_path] = item
            continue
        if lower in EXCLUDED_EXACT_PATHS or any(lower.startswith(prefix) for prefix in EXCLUDED_PREFIXES):
            excluded[source_path] = item
            continue
        if source_path in SELECTED_EXACT_PATHS or any(source_path.startswith(prefix) for prefix in SELECTED_PREFIXES):
            selected[source_path] = item

out_root = root / "apk-resource-assets" / "files"
out_root.mkdir(parents=True, exist_ok=True)
records = []
failures = []
with zipfile.ZipFile(apk_path, "r") as archive:
    for source_path, item in sorted(selected.items()):
        archive_path = item.get("archive_path")
        try:
            destination = out_root / source_path
            destination.parent.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256()
            total = 0
            with archive.open(archive_path, "r") as source, destination.open("wb") as target:
                while True:
                    block = source.read(1024 * 1024)
                    if not block:
                        break
                    target.write(block)
                    digest.update(block)
                    total += len(block)
            expected_size = item.get("size_bytes")
            if expected_size is not None and int(expected_size) != total:
                raise ValueError("extracted byte count does not match APK inventory")
            root_name = source_path.split("/", 1)[0]
            category = {
                "flutter_assets": "bundled-ui-resource",
                "res": "android-resource",
                "logic": "game-logic-source",
                "csv": "game-logic-csv-source",
                "localization": "game-localization-source",
                "boombox": "game-support-page",
                "gfxconfig": "graphics-device-config",
                "data": "game-runtime-data",
            }.get(root_name, "game-metadata")
            records.append({
                "asset_path": source_path,
                "asset_filename": source_path,
                "archive_path": archive_path,
                "stored_path": "apk-resource-assets/files/" + source_path,
                "extension": Path(source_path).suffix.lower(),
                "category": category,
                "media_kind": "structured-or-runtime-resource",
                "size_bytes": total,
                "sha256": digest.hexdigest(),
                "crc32": item.get("crc32"),
            })
        except Exception as error:
            failures.append({
                "asset_path": source_path,
                "archive_path": archive_path,
                "error": str(error),
            })

opaque_root = root / "opaque-assets" / "files"
opaque_records = []
opaque_failures = []
with zipfile.ZipFile(apk_path, "r") as archive:
    for source_path, item in sorted(quarantined.items()):
        archive_path = item.get("archive_path")
        try:
            destination = opaque_root / source_path
            destination.parent.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256()
            total = 0
            with archive.open(archive_path, "r") as source, destination.open("wb") as target:
                while True:
                    block = source.read(1024 * 1024)
                    if not block:
                        break
                    target.write(block)
                    digest.update(block)
                    total += len(block)
            expected_size = item.get("size_bytes")
            if expected_size is not None and int(expected_size) != total:
                raise ValueError("quarantined payload size does not match APK inventory")
            opaque_records.append({
                "asset_path": source_path,
                "archive_path": archive_path,
                "stored_path": "opaque-assets/files/" + source_path,
                "extension": Path(source_path).suffix.lower(),
                "category": "unclassified-apk-payload",
                "status": "preserved_unparsed",
                "decoded": False,
                "size_bytes": total,
                "sha256": digest.hexdigest(),
                "crc32": item.get("crc32"),
            })
        except Exception as error:
            opaque_failures.append({
                "asset_path": source_path,
                "archive_path": archive_path,
                "error": str(error),
            })

opaque_manifest = {
    "game_data_version": root.name,
    "source_apk_name": apk_path.name,
    "status": "preserved_unparsed" if opaque_records and not opaque_failures else ("failed" if opaque_failures else "none_found"),
    "interpretation": "The payload is preserved byte-for-byte from the supplied APK. Its format and game semantics are not yet identified. It is isolated from decoded ID indexes and runtime asset mappings.",
    "selected_file_count": len(quarantined),
    "stored_file_count": len(opaque_records),
    "extracted_payload_bytes": sum(item["size_bytes"] for item in opaque_records),
    "failure_count": len(opaque_failures),
    "failures": opaque_failures,
    "files": opaque_records,
}
opaque_manifest_path = root / "opaque-assets" / "manifest.json"
opaque_manifest_path.parent.mkdir(parents=True, exist_ok=True)
opaque_manifest_path.write_text(json.dumps(opaque_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# Account for excluded SDK/auth/telemetry/optimization paths with checksums.
def exclusion_reason(source_path):
    lower = source_path.casefold()
    if lower == "supercell_id_config.json":
        return "authentication/service configuration; metadata only"
    if lower.startswith("sentry-"):
        return "telemetry SDK metadata; metadata only"
    if lower.startswith("braze-"):
        return "marketing/in-app-message SDK bridge; metadata only"
    if lower.startswith("com/"):
        return "third-party SDK implementation payload; metadata only"
    if lower.startswith("dexopt/"):
        return "Android runtime optimization profile; metadata only"
    if lower.startswith("helpshift/"):
        return "support-service SDK web client; metadata only"
    return "excluded by APK resource policy; metadata only"

excluded_records = []
excluded_failures = []
with zipfile.ZipFile(apk_path, "r") as archive:
    for source_path, item in sorted(excluded.items()):
        archive_path = item.get("archive_path")
        try:
            digest = hashlib.sha256()
            total = 0
            with archive.open(archive_path, "r") as source:
                while True:
                    block = source.read(1024 * 1024)
                    if not block:
                        break
                    digest.update(block)
                    total += len(block)
            expected_size = item.get("size_bytes")
            if expected_size is not None and int(expected_size) != total:
                raise ValueError("excluded APK entry size differs from inventory")
            excluded_records.append({
                "asset_path": source_path,
                "archive_path": archive_path,
                "extension": Path(source_path).suffix.lower(),
                "status": "metadata_only_excluded",
                "reason": exclusion_reason(source_path),
                "size_bytes": total,
                "sha256": digest.hexdigest(),
                "crc32": item.get("crc32"),
                "payload_copied": False,
                "source_preserved_in_apk_release": True,
            })
        except Exception as error:
            excluded_failures.append({
                "asset_path": source_path,
                "archive_path": archive_path,
                "error": str(error),
            })

excluded_manifest = {
    "game_data_version": root.name,
    "source_apk_name": apk_path.name,
    "status": "metadata_only_excluded" if excluded_records and not excluded_failures else ("failed" if excluded_failures else "none_found"),
    "file_count": len(excluded_records),
    "failure_count": len(excluded_failures),
    "files": excluded_records,
    "failures": excluded_failures,
    "policy": "Authentication, telemetry/marketing, third-party SDK and Android optimization entries are accounted for by exact APK path, size, CRC32 and SHA-256, but their payloads are not copied into the public game-data catalog. The complete original APK remains the immutable source.",
}
excluded_manifest_path = root / "excluded-assets" / "manifest.json"
excluded_manifest_path.parent.mkdir(parents=True, exist_ok=True)
excluded_manifest_path.write_text(json.dumps(excluded_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

manifest = {
    "game_data_version": root.name,
    "source_apk_name": apk_path.name,
    "selected_resource_file_count": len(selected),
    "extracted_resource_file_count": len(records),
    "extracted_payload_bytes": sum(item["size_bytes"] for item in records),
    "category_counts": dict(sorted(collections.Counter(item["category"] for item in records).items())),
    "extension_counts": dict(sorted(collections.Counter(item["extension"] for item in records).items())),
    "failure_count": len(failures),
    "excluded_policy": {
        "exact_paths": sorted(EXCLUDED_EXACT_PATHS),
        "quarantined_exact_paths": sorted(QUARANTINED_EXACT_PATHS),
        "prefixes": list(EXCLUDED_PREFIXES),
        "excluded_manifest": "excluded-assets/manifest.json",
        "excluded_file_count": len(excluded_records),
        "reason": "Excluded authentication/service config, telemetry/marketing bridges, platform binaries and app optimization files. Unknown opaque payloads are retained separately under opaque-assets/ with preserved_unparsed status.",
    },
    "failures": failures,
    "files": records,
}
manifest_path = root / "apk-resource-assets" / "manifest.json"
manifest_path.parent.mkdir(parents=True, exist_ok=True)
manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

print(json.dumps({
    "selected_resource_file_count": len(selected),
    "extracted_resource_file_count": len(records),
    "bytes": manifest["extracted_payload_bytes"],
    "category_counts": manifest["category_counts"],
    "extension_counts": manifest["extension_counts"],
    "failure_count": len(failures),
    "opaque_payload_count": len(opaque_records),
    "opaque_payload_bytes": sum(item["size_bytes"] for item in opaque_records),
    "opaque_failure_count": len(opaque_failures),
    "excluded_file_count": len(excluded_records),
    "excluded_failure_count": len(excluded_failures),
    "manifest": str(manifest_path),
}, ensure_ascii=False, indent=2))
if failures or opaque_failures or excluded_failures:
    raise SystemExit(1)
