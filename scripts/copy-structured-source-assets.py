#!/usr/bin/env python3
"""Preserve the exact ZIP-decompressed bytes of every structured APK source file."""
from __future__ import annotations
import hashlib, json, sys, zlib
from pathlib import Path, PurePosixPath

if len(sys.argv) != 3:
    raise SystemExit("Usage: copy-structured-source-assets.py <apk-source-root> <generated-version-root>")
source_root = Path(sys.argv[1]).resolve()
root = Path(sys.argv[2]).resolve()
inventory_path = root / "apk-assets" / "manifest.json"
if not inventory_path.is_file():
    raise SystemExit("APK inventory manifest is missing")
inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
source_sha = str(inventory.get("source", {}).get("apk_sha256") or "")
if not source_sha:
    raise SystemExit("APK source SHA-256 is missing")
selected = inventory.get("selected_sources")
if not isinstance(selected, list):
    raise SystemExit("selected_sources is not an array")

entry_index = {}
for section in (inventory.get("asset_categories") or {}).values():
    for spec in section.get("chunks", []):
        path = root / "apk-assets" / str(spec.get("path") or "")
        if not path.is_file():
            raise SystemExit("Missing APK inventory chunk: " + str(path))
        payload = json.loads(path.read_text(encoding="utf-8"))
        for entry in payload.get("entries", []):
            if entry.get("archive_path"):
                entry_index[entry["archive_path"]] = entry

out_root = root / "structured-source-assets" / "files"
out_root.mkdir(parents=True, exist_ok=True)
records, failures, seen = [], [], set()
for item in sorted(selected, key=lambda x: str(x.get("archive_path") or "")):
    archive_path = str(item.get("archive_path") or "")
    if not archive_path.startswith("assets/"):
        failures.append({"archive_path": archive_path, "error": "source is outside assets/"})
        continue
    relative = archive_path[len("assets/"):]
    safe = PurePosixPath(relative)
    if not relative or safe.is_absolute() or ".." in safe.parts or archive_path in seen:
        failures.append({"archive_path": archive_path, "error": "unsafe or duplicate source path"})
        continue
    seen.add(archive_path)
    source = (source_root / Path(*safe.parts)).resolve()
    if not source.is_relative_to(source_root) or not source.is_file():
        failures.append({"archive_path": archive_path, "error": "raw source missing from workspace"})
        continue
    dest = out_root / Path(*safe.parts)
    dest.parent.mkdir(parents=True, exist_ok=True)
    digest, crc, total = hashlib.sha256(), 0, 0
    with source.open("rb") as src, dest.open("wb") as dst:
        for block in iter(lambda: src.read(1024 * 1024), b""):
            dst.write(block); digest.update(block); crc = zlib.crc32(block, crc); total += len(block)
    expected_size = int(item.get("size_bytes", -1))
    expected_crc = str(entry_index.get(archive_path, {}).get("crc32") or "").lower()
    actual_crc = f"{crc & 0xffffffff:08x}"
    if total != expected_size:
        failures.append({"archive_path": archive_path, "error": f"size mismatch {total} != {expected_size}"})
        continue
    if expected_crc and actual_crc != expected_crc:
        failures.append({"archive_path": archive_path, "error": f"CRC32 mismatch {actual_crc} != {expected_crc}"})
        continue
    ext = safe.suffix.lower()
    kind = ".csv" if ext == ".csv" else ".scindex" if ext == ".scindex" else "assets.scdb" if relative == "assets.scdb" else "fingerprint.json" if relative == "fingerprint.json" else "other"
    records.append({
        "archive_path": archive_path,
        "source_path": relative,
        "stored_path": "structured-source-assets/files/" + relative,
        "source_kind": kind,
        "size_bytes": total,
        "sha256": digest.hexdigest(),
        "crc32": actual_crc,
        "status": "stored_raw_source"
    })

manifest = {
    "game_data_version": root.name,
    "source_apk_name": inventory.get("source", {}).get("apk_name"),
    "source_apk_sha256": source_sha,
    "selected_source_count": len(selected),
    "stored_source_file_count": len(records),
    "stored_payload_bytes": sum(x["size_bytes"] for x in records),
    "failure_count": len(failures),
    "files": records,
    "failures": failures,
    "policy": "Exact ZIP-decompressed bytes for every selected structured APK source (CSV, SCINDEX, assets.scdb and fingerprint.json) are preserved independently of decoded tables/indexes. ZIP source path, size, CRC32 and SHA-256 are recorded."
}
manifest_path = root / "structured-source-assets" / "manifest.json"
manifest_path.parent.mkdir(parents=True, exist_ok=True)
manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({
    "selected_source_count": len(selected),
    "stored_source_file_count": len(records),
    "stored_payload_bytes": manifest["stored_payload_bytes"],
    "failure_count": len(failures),
    "manifest": str(manifest_path)
}, ensure_ascii=False, indent=2))
if failures or len(records) != len(selected):
    raise SystemExit(1)
