#!/usr/bin/env python3
"""Extract direct APK video files that are not stored by the asset registry."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path, PurePosixPath

if len(sys.argv) != 3:
    print("Usage: extract-media-assets.py <game.apk> <generated-version-root>")
    raise SystemExit(2)

apk_path = Path(sys.argv[1])
root = Path(sys.argv[2])
manifest_path = root / "apk-assets" / "manifest.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
VIDEO_EXTENSIONS = {".mp4", ".webm", ".mov", ".m4v"}

def safe_asset_path(value):
    path = PurePosixPath(str(value or "").replace("\\", "/").lstrip("/"))
    if not path.parts or path.is_absolute() or ".." in path.parts:
        raise ValueError("unsafe asset path")
    return str(path)

other_entries = []
for chunk_path in sorted((root / "apk-assets" / "other").glob("part-*.json")):
    payload = json.loads(chunk_path.read_text(encoding="utf-8"))
    other_entries.extend(payload.get("entries", []))

selected = []
seen = set()
for item in other_entries:
    source_path = safe_asset_path(item.get("asset_path"))
    extension = Path(source_path.lower()).suffix
    if extension not in VIDEO_EXTENSIONS or source_path in seen:
        continue
    seen.add(source_path)
    selected.append((item, source_path, extension))

out_root = root / "media-assets" / "files"
out_root.mkdir(parents=True, exist_ok=True)
records = []
failures = []
with zipfile.ZipFile(apk_path, "r") as zf:
    for item, source_path, extension in selected:
        archive_path = item.get("archive_path")
        try:
            destination = out_root / source_path
            destination.parent.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256()
            with zf.open(archive_path, "r") as src, destination.open("wb") as dst:
                while True:
                    block = src.read(1024 * 1024)
                    if not block:
                        break
                    dst.write(block)
                    digest.update(block)
            records.append({
                "asset_path": source_path,
                "asset_filename": source_path,
                "archive_path": archive_path,
                "stored_path": "media-assets/files/" + source_path,
                "extension": extension,
                "category": "video",
                "media_kind": "video",
                "size_bytes": destination.stat().st_size,
                "sha256": digest.hexdigest(),
                "crc32": item.get("crc32"),
            })
        except Exception as error:
            failures.append({
                "asset_path": source_path,
                "archive_path": archive_path,
                "error": str(error),
            })

out_path = root / "media-assets" / "manifest.json"
out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(json.dumps({
    "game_data_version": root.name,
    "source_apk_name": apk_path.name,
    "selected_video_file_count": len(selected),
    "extracted_video_file_count": len(records),
    "extracted_payload_bytes": sum(x["size_bytes"] for x in records),
    "extension_counts": {ext: sum(1 for x in records if x["extension"] == ext) for ext in sorted({x["extension"] for x in records})},
    "failure_count": len(failures),
    "failures": failures,
    "assets": records,
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({
    "selected_video_file_count": len(selected),
    "extracted_video_file_count": len(records),
    "bytes": sum(x["size_bytes"] for x in records),
    "failure_count": len(failures),
    "manifest": str(out_path),
}, ensure_ascii=False, indent=2))
if failures:
    raise SystemExit(1)
