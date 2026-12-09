#!/usr/bin/env python3
"""Extract APK fingerprint, font and shader support resources with hashes."""
import collections
import hashlib
import json
import sys
import zipfile
from pathlib import Path, PurePosixPath

if len(sys.argv) != 3:
    print("Usage: extract-support-assets.py <game.apk> <generated-version-root>")
    raise SystemExit(2)

apk_path = Path(sys.argv[1])
root = Path(sys.argv[2])
inventory_root = root / "apk-assets" / "other"

SELECTED_EXTENSIONS = {".ttf", ".otf", ".fnt", ".shader"}
selected = {}
for chunk_path in sorted(inventory_root.glob("part-*.json")):
    payload = json.loads(chunk_path.read_text(encoding="utf-8"))
    for item in payload.get("entries", []):
        source_path = str(item.get("asset_path") or "").replace("\\", "/").lstrip("/")
        pure = PurePosixPath(source_path)
        if not source_path or pure.is_absolute() or ".." in pure.parts:
            continue
        extension = pure.suffix.lower()
        is_font_or_shader = extension in SELECTED_EXTENSIONS
        is_fingerprint = source_path.casefold() == "fingerprint.json"
        if is_font_or_shader or is_fingerprint:
            selected[source_path] = item

out_root = root / "support-assets" / "files"
out_root.mkdir(parents=True, exist_ok=True)
records = []
failures = []

with zipfile.ZipFile(apk_path, "r") as archive:
    for source_path, item in sorted(selected.items()):
        destination = out_root / source_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256()
        try:
            with archive.open(item["archive_path"], "r") as source, destination.open("wb") as target:
                while True:
                    block = source.read(1024 * 1024)
                    if not block:
                        break
                    target.write(block)
                    digest.update(block)
            extension = Path(source_path).suffix.lower()
            if source_path.casefold() == "fingerprint.json":
                category = "version-fingerprint"
            elif extension == ".shader":
                category = "shader"
            else:
                category = "font"
            records.append({
                "asset_path": source_path,
                "asset_filename": source_path,
                "archive_path": item.get("archive_path"),
                "stored_path": "support-assets/files/" + source_path,
                "extension": extension,
                "category": category,
                "size_bytes": destination.stat().st_size,
                "sha256": digest.hexdigest(),
                "crc32": item.get("crc32"),
            })
        except Exception as error:
            failures.append({
                "asset_path": source_path,
                "archive_path": item.get("archive_path"),
                "error": str(error),
            })

manifest = {
    "game_data_version": root.name,
    "source_apk_name": apk_path.name,
    "selected_support_file_count": len(selected),
    "extracted_support_file_count": len(records),
    "extracted_payload_bytes": sum(item["size_bytes"] for item in records),
    "category_counts": dict(sorted(collections.Counter(item["category"] for item in records).items())),
    "extension_counts": dict(sorted(collections.Counter(item["extension"] for item in records).items())),
    "failure_count": len(failures),
    "failures": failures,
    "files": records,
}
manifest_path = root / "support-assets" / "manifest.json"
manifest_path.parent.mkdir(parents=True, exist_ok=True)
manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

fingerprint_record = next((item for item in records if item["category"] == "version-fingerprint"), None)
if not fingerprint_record:
    raise SystemExit("The source APK did not contain fingerprint.json or it could not be extracted.")

fingerprint_path = root / fingerprint_record["stored_path"]
fingerprint = json.loads(fingerprint_path.read_text(encoding="utf-8"))
fingerprint_info = {
    "version": fingerprint.get("version"),
    "sha1": fingerprint.get("sha"),
    "file_count": len(fingerprint.get("files", [])),
    "image_directory_file_count": sum(
        1 for row in fingerprint.get("files", [])
        if isinstance(row, dict) and str(row.get("file", "")).startswith("image/")
    ),
    "image_sctx_file_count": sum(
        1 for row in fingerprint.get("files", [])
        if isinstance(row, dict)
        and str(row.get("file", "")).startswith("image/")
        and str(row.get("file", "")).lower().endswith(".sctx")
    ),
    "image_png_file_count": sum(
        1 for row in fingerprint.get("files", [])
        if isinstance(row, dict)
        and str(row.get("file", "")).startswith("image/")
        and str(row.get("file", "")).lower().endswith(".png")
    ),
}
(root / "support-assets" / "fingerprint-summary.json").write_text(
    json.dumps(fingerprint_info, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)

print(json.dumps({
    "selected_support_file_count": len(selected),
    "extracted_support_file_count": len(records),
    "bytes": manifest["extracted_payload_bytes"],
    "category_counts": manifest["category_counts"],
    "extension_counts": manifest["extension_counts"],
    "fingerprint": fingerprint_info,
    "failure_count": len(failures),
    "manifest": str(manifest_path),
}, ensure_ascii=False, indent=2))
if failures:
    raise SystemExit(1)
