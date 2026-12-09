#!/usr/bin/env python3
"""Extract visual containers/textures and audio payloads from base attachments."""
import collections
import hashlib
import json
import struct
import sys
import zipfile
from pathlib import Path, PurePosixPath

if len(sys.argv) != 3:
    print("Usage: extract-base-attachments.py <game.apk> <generated-version-root>")
    raise SystemExit(2)

apk_path = Path(sys.argv[1])
root = Path(sys.argv[2])
apk_manifest_path = root / "apk-assets" / "manifest.json"
apk_manifest = json.loads(apk_manifest_path.read_text(encoding="utf-8"))
entries = apk_manifest.get("base_attachments", {}).get("attachments", [])

VISUAL_EXTENSIONS = {".sc", ".sctx"}
AUDIO_EXTENSIONS = {".ogg", ".mp3", ".wav", ".m4a", ".aac", ".flac", ".opus"}

def clean_path(value):
    p = str(value or "").replace("\\", "/")
    p = p.removeprefix("source_assets:/").lstrip("/")
    path = PurePosixPath(p)
    if not p or path.is_absolute() or ".." in path.parts:
        raise ValueError("unsafe or empty attachment source path")
    return str(path)

selected_visual = []
selected_audio = []
for item in entries:
    source_path = clean_path(item.get("source_asset_path"))
    extension = Path(source_path.lower()).suffix
    if extension in VISUAL_EXTENSIONS:
        low = source_path.casefold()
        category = "3d-texture" if low.startswith(("sc3d/", "3d/")) else "2d-container-or-texture"
        selected_visual.append((item, source_path, extension, category))
    elif extension in AUDIO_EXTENSIONS:
        selected_audio.append((item, source_path, extension, "audio"))

visual_root = root / "attachment-assets" / "files"
audio_root = root / "media-assets" / "files"
visual_root.mkdir(parents=True, exist_ok=True)
audio_root.mkdir(parents=True, exist_ok=True)

visual_records = []
audio_records = []
failures = []
seen = set()

with zipfile.ZipFile(apk_path, "r") as zf:
    for item, source_path, extension, category in selected_visual + selected_audio:
        if source_path in seen:
            failures.append({"source_asset_path": source_path, "error": "duplicate_attachment_source_path"})
            continue
        seen.add(source_path)
        archive_path = item["archive_path"]
        try:
            with zf.open(archive_path, "r") as src:
                blob = src.read()
            if len(blob) < 12:
                raise ValueError("attachment shorter than its 12-byte header")
            version, header_bytes, path_bytes = struct.unpack_from("<III", blob, 0)
            if path_bytes <= 0 or 12 + path_bytes > len(blob):
                raise ValueError("invalid attachment path length")
            if header_bytes < 12 + path_bytes or header_bytes > len(blob):
                raise ValueError("invalid attachment header length")
            embedded_path = blob[12:12 + path_bytes].decode("utf-8").removeprefix("source_assets:/")
            embedded_path = clean_path(embedded_path)
            if embedded_path != source_path:
                raise ValueError("attachment header path does not match inventory path")
            payload = blob[header_bytes:]
            if extension in VISUAL_EXTENSIONS:
                storage_path = "attachment-assets/files/" + source_path
                destination = visual_root / source_path
            else:
                storage_path = "media-assets/files/" + source_path
                destination = audio_root / source_path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(payload)
            record = {
                "asset_path": source_path,
                "asset_filename": source_path,
                "archive_path": archive_path,
                "attachment_id": item.get("attachment_id"),
                "stored_path": storage_path,
                "extension": extension,
                "category": category,
                "media_kind": "audio" if extension in AUDIO_EXTENSIONS else "visual-container",
                "attachment_version": version,
                "header_bytes": header_bytes,
                "attachment_size_bytes": len(blob),
                "size_bytes": len(payload),
                "sha256": hashlib.sha256(payload).hexdigest(),
                "attachment_sha256": hashlib.sha256(blob).hexdigest(),
                "crc32": item.get("crc32"),
            }
            if extension in VISUAL_EXTENSIONS:
                visual_records.append(record)
            else:
                audio_records.append(record)
        except Exception as error:
            failures.append({
                "archive_path": archive_path,
                "source_asset_path": source_path,
                "error": str(error),
            })

visual_manifest = {
    "game_data_version": root.name,
    "source_apk_name": apk_path.name,
    "source_base_attachment_count": len(entries),
    "selected_visual_attachment_count": len(selected_visual),
    "extracted_visual_asset_count": len(visual_records),
    "extracted_payload_bytes": sum(x["size_bytes"] for x in visual_records),
    "categories": dict(sorted(collections.Counter(x["category"] for x in visual_records).items())),
    "extension_counts": dict(sorted(collections.Counter(x["extension"] for x in visual_records).items())),
    "failure_count": len(failures),
    "failures": failures,
    "assets": visual_records,
}
audio_manifest = {
    "game_data_version": root.name,
    "source_apk_name": apk_path.name,
    "source_base_attachment_count": len(entries),
    "selected_audio_attachment_count": len(selected_audio),
    "extracted_audio_asset_count": len(audio_records),
    "extracted_payload_bytes": sum(x["size_bytes"] for x in audio_records),
    "extension_counts": dict(sorted(collections.Counter(x["extension"] for x in audio_records).items())),
    "failure_count": len(failures),
    "failures": failures,
    "assets": audio_records,
}
visual_path = root / "attachment-assets" / "manifest.json"
audio_path = root / "media-assets" / "attachments-manifest.json"
visual_path.parent.mkdir(parents=True, exist_ok=True)
audio_path.parent.mkdir(parents=True, exist_ok=True)
visual_path.write_text(json.dumps(visual_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
audio_path.write_text(json.dumps(audio_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

print(json.dumps({
    "base_attachment_count": len(entries),
    "visual_selected": len(selected_visual),
    "visual_extracted": len(visual_records),
    "audio_selected": len(selected_audio),
    "audio_extracted": len(audio_records),
    "visual_bytes": visual_manifest["extracted_payload_bytes"],
    "audio_bytes": audio_manifest["extracted_payload_bytes"],
    "visual_extensions": visual_manifest["extension_counts"],
    "audio_extensions": audio_manifest["extension_counts"],
    "failure_count": len(failures),
    "visual_manifest": str(visual_path),
    "audio_manifest": str(audio_path),
}, ensure_ascii=False, indent=2))
if failures:
    raise SystemExit(1)
