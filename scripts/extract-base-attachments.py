#!/usr/bin/env python3
"""Extract .sc/.sctx payloads from hash-named Supercell base attachments."""
import collections
import hashlib
import json
import struct
import sys
import zipfile
from pathlib import Path, PurePosixPath

if len(sys.argv) != 3:
    print("Usage: python scripts/extract-base-attachments.py <game.apk> <generated-version-root>")
    raise SystemExit(2)

apk_path = Path(sys.argv[1])
root = Path(sys.argv[2])
apk_manifest_path = root / "apk-assets" / "manifest.json"
apk_manifest = json.loads(apk_manifest_path.read_text(encoding="utf-8"))
entries = apk_manifest.get("base_attachments", {}).get("attachments", [])

def clean_path(value):
    p = str(value or "").replace("\\", "/")
    p = p.removeprefix("source_assets:/").lstrip("/")
    path = PurePosixPath(p)
    if not p or path.is_absolute() or ".." in path.parts:
        raise ValueError("unsafe or empty attachment source path")
    return str(path)

selected = []
for item in entries:
    source_path = clean_path(item.get("source_asset_path"))
    extension = Path(source_path.lower()).suffix
    if extension not in {".sc", ".sctx"}:
        continue
    low = source_path.casefold()
    category = "3d-texture" if low.startswith(("sc3d/", "3d/")) else "2d-container-or-texture"
    selected.append((item, source_path, extension, category))

out_root = root / "attachment-assets" / "files"
out_root.mkdir(parents=True, exist_ok=True)
records = []
failures = []
seen = set()
with zipfile.ZipFile(apk_path, "r") as zf:
    for item, source_path, extension, category in selected:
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
            dest = out_root / source_path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(payload)
            records.append({
                "asset_path": source_path,
                "asset_filename": source_path,
                "archive_path": archive_path,
                "attachment_id": item.get("attachment_id"),
                "stored_path": "attachment-assets/files/" + source_path,
                "extension": extension,
                "category": category,
                "attachment_version": version,
                "header_bytes": header_bytes,
                "attachment_size_bytes": len(blob),
                "size_bytes": len(payload),
                "sha256": hashlib.sha256(payload).hexdigest(),
                "attachment_sha256": hashlib.sha256(blob).hexdigest(),
                "crc32": item.get("crc32"),
            })
        except Exception as error:
            failures.append({
                "archive_path": archive_path,
                "source_asset_path": source_path,
                "error": str(error),
            })

manifest = {
    "game_data_version": root.name,
    "source_apk_name": apk_path.name,
    "source_base_attachment_count": len(entries),
    "selected_visual_attachment_count": len(selected),
    "extracted_visual_asset_count": len(records),
    "extracted_payload_bytes": sum(x["size_bytes"] for x in records),
    "categories": dict(sorted(collections.Counter(x["category"] for x in records).items())),
    "extension_counts": dict(sorted(collections.Counter(x["extension"] for x in records).items())),
    "failure_count": len(failures),
    "failures": failures,
    "assets": records,
}
out_path = root / "attachment-assets" / "manifest.json"
out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({
    "source_base_attachment_count": len(entries),
    "selected_visual_attachment_count": len(selected),
    "extracted_visual_asset_count": len(records),
    "extracted_payload_bytes": manifest["extracted_payload_bytes"],
    "categories": manifest["categories"],
    "extension_counts": manifest["extension_counts"],
    "failure_count": len(failures),
    "output": str(out_path),
}, ensure_ascii=False, indent=2))
if failures:
    raise SystemExit(1)
