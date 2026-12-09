#!/usr/bin/env python3
"""Extract assets.scdb-registered files that are embedded in the APK but are not in 2D/3D folders."""
import collections
import hashlib
import json
import sys
import zipfile
from pathlib import Path

if len(sys.argv) != 3:
    print("Usage: python scripts/extract-registered-assets.py <game.apk> <generated-version-root>")
    raise SystemExit(2)

apk_path = Path(sys.argv[1])
root = Path(sys.argv[2])
meta_root = root / "assets-scdb" / "tables" / "meta"
out_root = root / "registry-assets" / "files"
out_root.mkdir(parents=True, exist_ok=True)

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def norm(value):
    return str(value or "").replace("\\", "/").lstrip("/")

# These files have already been committed into the dedicated 2D/3D trees.
already_stored = set()
for manifest_path in (root / "2d-assets" / "manifest.json", root / "3d-assets" / "manifest.json"):
    if not manifest_path.is_file():
        continue
    manifest = read_json(manifest_path)
    for item in manifest.get("assets", []):
        already_stored.add(norm(item.get("asset_path")))

metadata = []
for chunk_path in sorted(meta_root.glob("part-*.json")):
    payload = read_json(chunk_path)
    metadata.extend(payload.get("rows", []))

results = []
not_in_apk = []
already = []
seen_archive_paths = set()
with zipfile.ZipFile(apk_path, "r") as zf:
    names = set(zf.namelist())
    for row in metadata:
        filename = norm(row.get("assetFilename"))
        if not filename:
            continue
        # APK asset paths in assets.scdb are relative to the APK assets/ root.
        archive_path = filename if filename.startswith("assets/") else "assets/" + filename
        if archive_path not in names:
            not_in_apk.append({
                "source_row_index": row.get("_row_index"),
                "asset_path": row.get("path"),
                "asset_filename": filename,
                "asset_type": row.get("assetType"),
                "short_id": row.get("shortid"),
                "uuid": row.get("uuid"),
            })
            continue
        relative_path = archive_path[len("assets/"):]
        if relative_path in already_stored:
            already.append(relative_path)
            continue
        if archive_path in seen_archive_paths:
            continue
        seen_archive_paths.add(archive_path)
        info = zf.getinfo(archive_path)
        dest = out_root / relative_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256()
        with zf.open(info, "r") as src, dest.open("wb") as dst:
            while True:
                block = src.read(1024 * 1024)
                if not block:
                    break
                dst.write(block)
                digest.update(block)
        suffix = dest.suffix.lower()
        if suffix in {".ogg", ".mp3", ".wav", ".m4a"}:
            category = "audio"
        elif suffix in {".spe", ".spg", ".zflex", ".bin", ".dat"}:
            category = "runtime-effect-or-data"
        else:
            category = "other-registered-asset"
        results.append({
            "asset_path": row.get("path"),
            "asset_filename": filename,
            "archive_path": archive_path,
            "stored_path": "registry-assets/files/" + relative_path,
            "extension": suffix or "[no extension]",
            "category": category,
            "asset_type": row.get("assetType"),
            "short_id": str(row.get("shortid")) if row.get("shortid") is not None else None,
            "uuid": row.get("uuid"),
            "source_row_index": row.get("_row_index"),
            "size_bytes": info.file_size,
            "sha256": digest.hexdigest(),
            "crc32": format(info.CRC, "08x"),
        })

manifest = {
    "game_data_version": root.name,
    "source_apk_name": apk_path.name,
    "assets_scdb_metadata_rows": len(metadata),
    "metadata_files_embedded_in_apk": len(results) + len(already),
    "already_stored_in_2d_or_3d_directories": len(already),
    "additional_registered_files_extracted": len(results),
    "additional_registered_bytes": sum(x["size_bytes"] for x in results),
    "files_not_embedded_as_standalone_apk_entries": len(not_in_apk),
    "extension_counts": dict(sorted(collections.Counter(x["extension"] for x in results).items())),
    "category_counts": dict(sorted(collections.Counter(x["category"] for x in results).items())),
    "files": results,
    "not_in_apk": not_in_apk,
}
out_path = root / "registry-assets" / "manifest.json"
out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({
    "assets_scdb_metadata_rows": len(metadata),
    "metadata_files_embedded_in_apk": len(results) + len(already),
    "already_stored_in_2d_or_3d_directories": len(already),
    "additional_registered_files_extracted": len(results),
    "additional_registered_bytes": manifest["additional_registered_bytes"],
    "files_not_embedded_as_standalone_apk_entries": len(not_in_apk),
    "extension_counts": manifest["extension_counts"],
    "category_counts": manifest["category_counts"],
    "output": str(out_path),
}, ensure_ascii=False, indent=2))
