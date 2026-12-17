#!/usr/bin/env python3
"""Inspect quarantined APK payloads using bounded, non-invasive format checks."""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import zlib
from pathlib import Path

if len(sys.argv) != 2:
    raise SystemExit("Usage: inspect-opaque-apk-assets.py <generated-version-root>")

root = Path(sys.argv[1]).resolve()
manifest_path = root / "opaque-assets" / "manifest.json"
if not manifest_path.is_file():
    raise SystemExit("Opaque asset manifest is missing")

manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
analysis = []
MAX_OUTPUT = 64 * 1024 * 1024

def entropy(data: bytes) -> float:
    if not data:
        return 0.0
    counts = [0] * 256
    for value in data:
        counts[value] += 1
    size = len(data)
    return round(-sum((n / size) * math.log2(n / size) for n in counts if n), 4)

def strings_ascii(data: bytes, minimum: int = 5) -> list[str]:
    values = re.findall(rb"[ -~]{%d,}" % minimum, data)
    return [x.decode("ascii", "replace") for x in values[:40]]

def magic(data: bytes) -> list[str]:
    checks = [
        (b"PK\x03\x04", "ZIP"),
        (b"\x1f\x8b", "GZIP"),
        (b"SQLite format 3\x00", "SQLite"),
        (b"\x89PNG\r\n\x1a\n", "PNG"),
        (b"glTF", "GLB/glTF"),
        (b"SCTX", "SCTX"),
        (b"SC", "SC-prefixed (not sufficient to identify format)"),
        (b"\x7fELF", "ELF"),
        (b"DEX\n", "DEX"),
    ]
    return [label for sig, label in checks if data.startswith(sig)]

def bounded_zlib(data: bytes, wbits: int):
    decoder = zlib.decompressobj(wbits)
    output = decoder.decompress(data, MAX_OUTPUT + 1)
    if len(output) > MAX_OUTPUT or decoder.unconsumed_tail:
        return None
    if not decoder.eof:
        return None
    return output

for entry in manifest.get("files", []):
    relative = str(entry.get("stored_path") or "")
    target = (root / relative).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        raise SystemExit("Opaque payload missing or unsafe path: " + relative)
    data = target.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != int(entry.get("size_bytes", -1)) or digest != entry.get("sha256"):
        raise SystemExit("Opaque payload integrity mismatch: " + relative)

    candidates = []
    seen = set()
    for codec, wbits in (("zlib", zlib.MAX_WBITS), ("gzip", zlib.MAX_WBITS | 16), ("raw-deflate", -zlib.MAX_WBITS)):
        try:
            decoded = bounded_zlib(data, wbits)
        except zlib.error:
            decoded = None
        if decoded and hashlib.sha256(decoded).hexdigest() not in seen:
            decoded_sha = hashlib.sha256(decoded).hexdigest()
            seen.add(decoded_sha)
            output_path = root / "opaque-assets" / "decoded-candidates" / (Path(relative).name + "." + codec + ".bin")
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(decoded)
            candidates.append({
                "codec": codec,
                "status": "decoded_candidate_unclassified",
                "stored_path": output_path.relative_to(root).as_posix(),
                "size_bytes": len(decoded),
                "sha256": decoded_sha,
            })

    analysis.append({
        "asset_path": entry.get("asset_path"),
        "source_archive_path": entry.get("archive_path"),
        "status": "preserved_unparsed" if not candidates else "decompression_candidate_created",
        "input_size_bytes": len(data),
        "input_sha256": digest,
        "entropy_bits_per_byte": entropy(data),
        "prefix_hex": data[:64].hex(),
        "magic_signatures": magic(data[:32]),
        "printable_ascii_samples": strings_ascii(data),
        "standard_deflate_candidates": candidates,
        "semantic_decoding": "not_performed",
        "notes": [
            "A byte signature or compression candidate is not proof of game-data meaning.",
            "No decryption, DRM bypass, authentication-token extraction or proprietary key recovery is attempted.",
            "Any decompressed output remains isolated and is not added to ID indexes or runtime mappings until its format is validated.",
        ],
    })

report = {
    "game_data_version": root.name,
    "source_apk_name": manifest.get("source_apk_name"),
    "file_count": len(analysis),
    "files": analysis,
}
out = root / "opaque-assets" / "analysis.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({
    "opaque_file_count": len(analysis),
    "decompression_candidates": sum(len(x["standard_deflate_candidates"]) for x in analysis),
    "analysis": str(out),
}, ensure_ascii=False, indent=2))
