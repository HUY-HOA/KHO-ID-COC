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
for chunk_path in sorted(inventory_root.glob("part-*.json")):
    payload = json.loads(chunk_path.read_text(encoding="utf-8"))
    for item in payload.get("entries", []):
        source_path = safe_path(item.get("asset_path"))
        lower = source_path.casefold()
        if lower in EXCLUDED_EXACT_PATHS:
            continue
        if any(lower.startswith(prefix) for prefix in EXCLUDED_PREFIXES):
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
        "prefixes": list(EXCLUDED_PREFIXES),
        "reason": "Excluded authentication/service config, telemetry/marketing bridge scripts, platform binaries, and unvalidated opaque app files.",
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
    "manifest": str(manifest_path),
}, ensure_ascii=False, indent=2))
if failures:
    raise SystemExit(1)
