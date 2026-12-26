#!/usr/bin/env python3
"""Build a path/size index of all APK assets and extract structured game tables for decoding."""
import collections
import hashlib
import json
import os
import re
import struct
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

VERSION = os.environ.get("GAME_VERSION", "unknown")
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
base_attachments = []
base_attachment_bytes = 0
base_attachment_extensions = collections.Counter()
base_attachment_categories = collections.Counter()
base_attachment_header_failures = []
apk_entries = 0
asset_entries = 0
apk_package_entries = []
package_entry_bytes = 0
package_extension_counts = collections.Counter()
package_top_level_counts = collections.Counter()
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

        # Base attachments are hash-named containers. Their little-endian
        # header stores version, header byte length, and UTF-8 source path length.
        if archive_path.startswith("assets/base-attachments/") and archive_path.endswith(".scattachment"):
            try:
                with zf.open(info, "r") as src:
                    header = src.read(96)
                if len(header) < 12:
                    raise ValueError("short attachment header")
                version, header_bytes, path_bytes = struct.unpack_from("<III", header, 0)
                if path_bytes <= 0 or 12 + path_bytes > len(header) or header_bytes < 12 + path_bytes or header_bytes > info.file_size:
                    raise ValueError("invalid attachment header bounds")
                source_path = header[12:12 + path_bytes].decode("utf-8").removeprefix("source_assets:/")
                source_path = norm(source_path)
                ext = Path(source_path.lower()).suffix or "[no extension]"
                lower = source_path.lower()
                if lower.startswith("sc3d/") or ext in {".glb", ".gltf", ".fbx", ".obj", ".mesh", ".smesh"}:
                    category = "3d"
                elif ext in {".png", ".jpg", ".jpeg", ".webp", ".sctx", ".si", ".sc", ".atlas", ".plist"} or lower.startswith(("sc/", "image/", "ui/")):
                    category = "2d-or-container"
                elif lower.startswith("music/") or ext in {".ogg", ".mp3", ".wav", ".m4a"}:
                    category = "audio"
                else:
                    category = "runtime-or-other"
                base_attachments.append({
                    "archive_path": archive_path,
                    "attachment_id": Path(archive_path).stem,
                    "source_asset_path": source_path,
                    "extension": ext,
                    "category": category,
                    "attachment_version": version,
                    "header_bytes": header_bytes,
                    "payload_bytes": info.file_size - header_bytes,
                    "file_size_bytes": info.file_size,
                    "compressed_bytes": info.compress_size,
                    "crc32": format(info.CRC, "08x"),
                })
                base_attachment_bytes += info.file_size
                base_attachment_extensions[ext] += 1
                base_attachment_categories[category] += 1
            except Exception as error:
                base_attachment_header_failures.append({
                    "archive_path": archive_path,
                    "file_size_bytes": info.file_size,
                    "error": str(error),
                })

        # APK payload is normally under assets/. Keep other game-specific asset roots too,
        # but do not index Android dex/native libraries as visual assets.
        if archive_path.startswith("assets/"):
            asset_path = archive_path[len("assets/"):]
        elif archive_path.startswith("res/"):
            asset_path = archive_path
        else:
            top_level = archive_path.split("/", 1)[0]
            package_extension = Path(archive_path.lower()).suffix or "[no extension]"
            apk_package_entries.append({
                "archive_path": archive_path,
                "filename": Path(archive_path).name,
                "extension": package_extension,
                "top_level": top_level,
                "size_bytes": info.file_size,
                "compressed_bytes": info.compress_size,
                "crc32": format(info.CRC, "08x"),
                "classification": "outside assets/ and res/ roots; inventory metadata only, not copied as game data"
            })
            package_entry_bytes += info.file_size
            package_extension_counts[package_extension] += 1
            package_top_level_counts[top_level] += 1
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
package_file_manifest = {
    "entry_count": len(apk_package_entries),
    "total_bytes": package_entry_bytes,
    "extension_counts": dict(sorted(package_extension_counts.items())),
    "top_level_directory_counts": dict(sorted(package_top_level_counts.items())),
    "storage_policy": "Complete path/size/CRC inventory only for APK files outside assets/ and res/. Executable code, native libraries, signatures and platform/package metadata are not copied as game data.",
    "chunks": write_chunks("package-files", apk_package_entries)
}

sha256 = os.environ.get("SOURCE_APK_SHA256")
apk_bytes = apk_path.stat().st_size
manifest = {
    "game_version": VERSION,
    "source": {
        "repository": os.environ.get("SOURCE_REPOSITORY_URL", ""),
        "release": os.environ.get("SOURCE_RELEASE_TAG", ""),
        "release_url": os.environ.get("SOURCE_RELEASE_URL", ""),
        "apk_name": os.environ.get("SOURCE_APK_NAME") or apk_path.name,
        "apk_sha256": sha256,
        "apk_size_bytes": apk_bytes,
        "signing_certificate_sha256": os.environ.get("APK_SIGNING_CERT_SHA256") or None,
        "version_name": os.environ.get("GAME_VERSION") or None,
        "version_code": os.environ.get("SOURCE_APK_VERSION_CODE") or None
    },
    "status": "apk_scanned",
    "apk_file_entry_count": apk_entries,
    "asset_entry_count": asset_entries,
    "apk_package_entry_count": len(apk_package_entries),
    "apk_package_entry_bytes": package_entry_bytes,
    "package_files": package_file_manifest,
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
    "base_attachments": {
        "attachment_count": len(base_attachments),
        "total_bytes": base_attachment_bytes,
        "extensions": dict(sorted(base_attachment_extensions.items())),
        "categories": dict(sorted(base_attachment_categories.items())),
        "header_failure_count": len(base_attachment_header_failures),
        "header_failures": base_attachment_header_failures,
        "attachments": base_attachments
    },
    "extension_counts": dict(sorted(extension_counts.items())),
    "top_level_directory_counts": dict(sorted(top_level_counts.items())),
    "classification_note": "All files under assets/ and res/ are inventoried. 2D/UI bucket files and all files under assets/sc3d/ are extracted with SHA-256 checksums. Base attachments are indexed by their embedded source_asset_path and extracted by dedicated attachment/media steps. APK files outside assets/ and res/ are retained in package-files/ as path/size/CRC metadata only.",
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
    "apk_package_entry_count": len(apk_package_entries),
    "apk_package_entry_bytes": package_entry_bytes,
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
    "base_attachment_count": len(base_attachments),
    "base_attachment_total_bytes": base_attachment_bytes,
    "base_attachment_header_failure_count": len(base_attachment_header_failures),
    "base_attachment_categories": dict(sorted(base_attachment_categories.items())),
    "has_csv_dir": (extract_root / "csv").is_dir(),
    "has_logic_dir": (extract_root / "logic").is_dir(),
    "has_assets_scdb": any(Path(x["archive_path"]).name.lower() == "assets.scdb" for x in selected),
    "sha256": sha256,
    "apk_size_bytes": apk_bytes
}
write_json(out_root / "summary.json", summary)
print(json.dumps(summary, ensure_ascii=False, indent=2))
