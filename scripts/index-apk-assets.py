#!/usr/bin/env python3
"""Build a path/size index of all APK assets and extract structured game tables for decoding."""
import collections
import hashlib
import json
import os
import re
import sys
import zipfile
from pathlib import Path

if len(sys.argv) != 4:
    print("Usage: index-apk-assets.py <game.apk> <inventory-output> <selected-assets-output>")
    raise SystemExit(2)

apk_path = Path(sys.argv[1])
out_root = Path(sys.argv[2])
extract_root = Path(sys.argv[3])
if not apk_path.is_file():
    raise SystemExit("APK not found: " + str(apk_path))

VERSION = os.environ.get("GAME_VERSION", "19.32.4")
CHUNK = 3000
MODEL_EXT = {".sc3d", ".glb", ".gltf", ".fbx", ".obj", ".mesh", ".smesh"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".ktx", ".ktx2", ".pvr", ".dds", ".atlas", ".plist", ".svg"}
TEXTURE_EXT = {".sctx", ".tex", ".texture"}
DATA_EXT = {".csv", ".scindex"}

def norm(p):
    return p.replace("\\", "/").lstrip("/")

def classify(path):
    p = norm(path)
    low = p.lower()
    parts = [x for x in low.split("/") if x]
    ext = Path(low).suffix
    if any(x == "sc3d" or x == "3d" or x.startswith("3d_") or x.startswith("3d-") for x in parts):
        return "3d", "3D asset directory"
    if ext in MODEL_EXT or re.search(r"(^|[/_.-])(?:model|mesh|geometry)3d(?:[/_.-]|$)", low):
        return "3d", "3D model/mesh file type or name"
    if any("particle_effects_3d" in x for x in parts):
        return "3d", "3D particle asset path"
    if ext in IMAGE_EXT or ext in TEXTURE_EXT:
        return "2d", "image/texture asset outside a 3D directory"
    if any(x in {"ui", "icons", "icon", "sprites", "sc", "sc2d"} for x in parts):
        return "2d", "2D/UI asset directory"
    return "other", "non-visual or unclassified asset"

def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")

out_root.mkdir(parents=True, exist_ok=True)
extract_root.mkdir(parents=True, exist_ok=True)
buckets = {"2d": [], "3d": [], "other": []}
extension_counts = collections.Counter()
top_level_counts = collections.Counter()
totals = collections.Counter()
selected = []
raw_2d_assets = []
raw_2d_bytes = 0
raw_2d_extension_counts = collections.Counter()
raw_3d_assets = []
raw_3d_bytes = 0
raw_3d_extension_counts = collections.Counter()
apk_entries = 0
asset_entries = 0
selected_bytes = 0
model_bytes = 0
two_d_bytes = 0
with zipfile.ZipFile(apk_path, "r") as zf:
    # Trust the ZIP central directory; avoid decompressing the entire 1 GB APK twice.
    for info in zf.infolist():
        if info.is_dir():
            continue
        apk_entries += 1
        archive_path = norm(info.filename)
        # APK payload is normally under assets/. Keep other game-specific asset roots too,
        # but do not index Android dex/native libraries as visual assets.
        if archive_path.startswith("assets/"):
            asset_path = archive_path[len("assets/"):]
        elif archive_path.startswith(("res/raw/", "res/drawable/", "res/mipmap/")):
            asset_path = archive_path
        else:
            continue
        asset_entries += 1
        category, reason = classify(asset_path)
        ext = Path(asset_path.lower()).suffix or "[no extension]"
        extension_counts[ext] += 1
        top_level_counts[asset_path.split("/", 1)[0]] += 1
        totals[category + "_count"] += 1
        totals[category + "_bytes"] += info.file_size
        if category == "3d":
            model_bytes += info.file_size
        elif category == "2d":
            two_d_bytes += info.file_size
        buckets[category].append({
            "archive_path": archive_path,
            "asset_path": asset_path,
            "filename": Path(asset_path).name,
            "extension": ext,
            "size_bytes": info.file_size,
            "compressed_bytes": info.compress_size,
            "crc32": format(info.CRC, "08x"),
            "category": category,
            "classification_reason": reason
        })
        low = asset_path.lower()
        base = Path(low).name
        is_data = low.endswith((".csv", ".scindex")) or base in {"assets.scdb", "fingerprint.json"}
        # Extract structured tables for ID decoding.
        if is_data:
            dest = extract_root / asset_path
            dest.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as src, dest.open("wb") as dst:
                while True:
                    block = src.read(1024 * 1024)
                    if not block:
                        break
                    dst.write(block)
            selected.append({
                "archive_path": archive_path,
                "extracted_path": str(dest),
                "size_bytes": info.file_size
            })
            selected_bytes += info.file_size

        # Store every file in the APK's 2D/UI asset bucket, preserving its path.
        if category == "2d":
            raw_root = out_root.parent / "raw-2d"
            stored_path = Path(asset_path)
            dest = raw_root / stored_path
            dest.parent.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256()
            with zf.open(info, "r") as src, dest.open("wb") as dst:
                while True:
                    block = src.read(1024 * 1024)
                    if not block:
                        break
                    dst.write(block)
                    digest.update(block)
            raw_2d_assets.append({
                "archive_path": archive_path,
                "asset_path": asset_path,
                "stored_path": str(stored_path).replace("\\\\", "/"),
                "extension": ext,
                "size_bytes": info.file_size,
                "sha256": digest.hexdigest(),
                "crc32": format(info.CRC, "08x"),
                "classification_reason": reason
            })
            raw_2d_bytes += info.file_size
            raw_2d_extension_counts[ext] += 1

        # Store the actual model and companion texture/material files from assets/sc3d.
        if archive_path.startswith("assets/sc3d/"):
            raw_root = out_root.parent / "raw-3d"
            stored_path = Path("sc3d") / Path(asset_path).relative_to("sc3d")
            dest = raw_root / stored_path
            dest.parent.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256()
            with zf.open(info, "r") as src, dest.open("wb") as dst:
                while True:
                    block = src.read(1024 * 1024)
                    if not block:
                        break
                    dst.write(block)
                    digest.update(block)
            raw_3d_assets.append({
                "archive_path": archive_path,
                "asset_path": asset_path,
                "stored_path": str(stored_path).replace("\\\\", "/"),
                "extension": ext,
                "size_bytes": info.file_size,
                "sha256": digest.hexdigest(),
                "crc32": format(info.CRC, "08x")
            })
            raw_3d_bytes += info.file_size
            raw_3d_extension_counts[ext] += 1

def write_chunks(category, records):
    paths = []
    for offset in range(0, len(records), CHUNK):
        number = offset // CHUNK + 1
        rel = Path(category) / ("part-" + str(number).zfill(4) + ".json")
        write_json(out_root / rel, {
            "game_version": VERSION,
            "category": category,
            "first_record_index": offset,
            "entry_count": len(records[offset:offset + CHUNK]),
            "entries": records[offset:offset + CHUNK]
        })
        paths.append({"path": str(rel).replace("\\", "/"), "entry_count": len(records[offset:offset + CHUNK])})
    return paths

category_manifest = {}
for category, records in buckets.items():
    category_manifest[category] = {
        "entry_count": len(records),
        "total_bytes": sum(x["size_bytes"] for x in records),
        "chunks": write_chunks(category, records)
    }

sha256 = os.environ.get("SOURCE_APK_SHA256")
apk_bytes = apk_path.stat().st_size
manifest = {
    "game_version": VERSION,
    "source": {
        "repository": "https://github.com/HUY-HOA/COC-LIO",
        "release": "coc-apk-assets",
        "release_url": "https://github.com/HUY-HOA/COC-LIO/releases/tag/coc-apk-assets",
        "apk_name": apk_path.name,
        "apk_sha256": sha256,
        "apk_size_bytes": apk_bytes
    },
    "status": "apk_scanned",
    "apk_file_entry_count": apk_entries,
    "asset_entry_count": asset_entries,
    "asset_categories": category_manifest,
    "two_d_asset_bytes": two_d_bytes,
    "three_d_asset_bytes": model_bytes,
    "selected_structured_source_count": len(selected),
    "selected_structured_source_bytes": selected_bytes,
    "selected_sources": selected,
    "raw_2d_assets": {
        "asset_count": len(raw_2d_assets),
        "total_bytes": raw_2d_bytes,
        "stored_directory": "2d-assets/files",
        "extensions": dict(sorted(raw_2d_extension_counts.items())),
        "assets": raw_2d_assets
    },
    "raw_3d_assets": {
        "asset_count": len(raw_3d_assets),
        "total_bytes": raw_3d_bytes,
        "stored_directory": "3d-assets/sc3d",
        "extensions": dict(sorted(raw_3d_extension_counts.items())),
        "assets": raw_3d_assets
    },
    "extension_counts": dict(sorted(extension_counts.items())),
    "top_level_directory_counts": dict(sorted(top_level_counts.items())),
    "classification_note": "All 2D/UI bucket files and all files under assets/sc3d/ are extracted with SHA-256 checksums. The 2D bucket includes rendered images/textures plus UI source/layout files (.si/.json); extensions are kept distinct in the manifest.",
    "index_layout": {
        "2d": "2D/UI image and texture paths",
        "3d": "3D model, mesh, material/texture, and other files under 3D asset paths",
        "other": "Other or unclassified APK asset paths"
    }
}
write_json(out_root / "manifest.json", manifest)

# A machine-readable summary helps the next workflow step choose structured-table decoding.
summary = {
    "game_version": VERSION,
    "asset_entry_count": asset_entries,
    "two_d_entry_count": len(buckets["2d"]),
    "three_d_entry_count": len(buckets["3d"]),
    "other_entry_count": len(buckets["other"]),
    "selected_structured_source_count": len(selected),
    "raw_2d_asset_count": len(raw_2d_assets),
    "raw_2d_asset_bytes": raw_2d_bytes,
    "raw_2d_extensions": dict(sorted(raw_2d_extension_counts.items())),
    "raw_3d_asset_count": len(raw_3d_assets),
    "raw_3d_asset_bytes": raw_3d_bytes,
    "raw_3d_extensions": dict(sorted(raw_3d_extension_counts.items())),
    "has_csv_dir": (extract_root / "csv").is_dir(),
    "has_logic_dir": (extract_root / "logic").is_dir(),
    "has_assets_scdb": any(Path(x["archive_path"]).name.lower() == "assets.scdb" for x in selected),
    "sha256": sha256,
    "apk_size_bytes": apk_bytes
}
write_json(out_root / "summary.json", summary)
print(json.dumps(summary, ensure_ascii=False, indent=2))
