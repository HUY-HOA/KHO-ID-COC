#!/usr/bin/env python3
"""Decode APK-derived Supercell Sig/LZMA CSV resources without changing raw files.

The five-byte trim marker and LZMA header reconstruction are implemented as a
small standalone decoder. Only the APK resources already in this catalog are
inputs; no community CSV contents are imported.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import lzma
import re
import sys
from pathlib import Path, PurePosixPath
from typing import Any

GAME_DATA_VERSION = "19.32.2"
SOURCE_APK_BUILD = "19.32.4"
SOURCE_APK_SHA256 = "99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0"
TRIM_MARKER = b"]\x00\x00\x04\x00"
MAX_DECODED_BYTES = 16 * 1024 * 1024
INPUTS = (
    "apk-resource-assets/files/csv/client_globals.csv",
    "apk-resource-assets/files/logic/globals.csv",
    "apk-resource-assets/files/logic/village_backgrounds.csv",
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_relative(value: str, label: str) -> PurePosixPath:
    normalized = str(value).replace("\\", "/")
    path = PurePosixPath(normalized)
    if not normalized or path.is_absolute() or ".." in path.parts:
        raise SystemExit(f"{label}: unsafe relative path {value!r}")
    return path


def resolve_under(root: Path, relative: PurePosixPath, label: str) -> Path:
    base = root.resolve()
    candidate = (base / Path(*relative.parts)).resolve()
    try:
        candidate.relative_to(base)
    except ValueError as error:
        raise SystemExit(f"{label}: resolved path escapes catalog root") from error
    return candidate


def decode_sig_lzma(
    raw: bytes,
    *,
    max_output_bytes: int = MAX_DECODED_BYTES,
) -> tuple[bytes, int]:
    if not raw.startswith(b"Sig:"):
        raise ValueError("resource does not start with the APK Sig: prefix")
    marker_offset = raw.find(TRIM_MARKER)
    if marker_offset < 0:
        raise ValueError("APK Sig/LZMA trim marker was not found")
    compressed_input = raw[marker_offset:]
    if len(compressed_input) < 16:
        raise ValueError("trimmed LZMA resource is too short")

    # Supercell stores an eight-byte prefix, then omits four zero bytes from
    # the 64-bit LZMA-alone uncompressed-size field. Reinsert them at offset 8.
    lzma_stream = (
        compressed_input[:8]
        + b"\x00\x00\x00\x00"
        + compressed_input[8:]
    )
    decompressor = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)
    try:
        decoded = decompressor.decompress(
            lzma_stream,
            max_length=max_output_bytes + 1,
        )
    except lzma.LZMAError as error:
        raise ValueError(f"LZMA decompression failed: {error}") from error

    if len(decoded) > max_output_bytes:
        raise ValueError(
            f"decoded output exceeds the {max_output_bytes}-byte safety limit"
        )
    if not decompressor.eof:
        raise ValueError(
            "LZMA stream did not reach EOF (truncated input or output limit reached)"
        )
    if decompressor.unused_data:
        raise ValueError(
            f"LZMA stream contains {len(decompressor.unused_data)} trailing bytes"
        )
    return decoded, marker_offset


def inspect_csv(decoded: bytes, label: str) -> dict[str, Any]:
    try:
        text = decoded.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError(f"{label}: decoded CSV is not valid UTF-8: {error}") from error
    if "\x00" in text:
        raise ValueError(f"{label}: decoded CSV still contains NUL bytes")
    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        header = next(reader)
    except StopIteration as error:
        raise ValueError(f"{label}: decoded CSV is empty") from error
    if not header or not any(cell.strip() for cell in header):
        raise ValueError(f"{label}: decoded CSV has no usable header row")
    row_count = sum(1 for _ in reader)
    return {
        "header": header,
        "columnCount": len(header),
        "dataRowCount": row_count,
        "lineCount": text.count("\n") + (0 if text.endswith("\n") else 1),
        "textPreview": "\n".join(text.splitlines()[:5])[:1200],
    }


def decode_catalog_resources(
    catalog_root: Path,
    output_root: Path | None = None,
) -> tuple[dict[str, Any], dict[str, bytes]]:
    root = catalog_root.resolve()
    manifest_path = root / "apk-resource-assets" / "manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError) as error:
        raise SystemExit(f"Invalid APK resource manifest: {error}") from error
    repo_root = root
    while not (repo_root / "data" / "latest.json").is_file():
        if repo_root.parent == repo_root:
            raise SystemExit("Could not locate repository data/latest.json from catalog root")
        repo_root = repo_root.parent
    latest = json.loads((repo_root / "data" / "latest.json").read_text(encoding="utf-8"))
    active = latest.get("active_catalog") or {}
    if active.get("game_data_version") != GAME_DATA_VERSION:
        raise SystemExit("data/latest.json fingerprint mismatch")
    if active.get("source_apk_build_version") != SOURCE_APK_BUILD:
        raise SystemExit("data/latest.json APK build mismatch")
    if active.get("source_apk_sha256") != SOURCE_APK_SHA256:
        raise SystemExit("data/latest.json source APK hash mismatch")

    listed = {str(item.get("stored_path")): item for item in manifest.get("files", [])}
    reports: list[dict[str, Any]] = []
    outputs: dict[str, bytes] = {}

    for relative_text in INPUTS:
        relative = safe_relative(relative_text, "Sig CSV input")
        entry = listed.get(relative.as_posix())
        if not isinstance(entry, dict):
            raise SystemExit(f"APK resource manifest does not list {relative_text}")
        raw_path = resolve_under(root, relative, relative_text)
        if not raw_path.is_file():
            raise SystemExit(f"APK raw resource is missing: {relative_text}")
        raw = raw_path.read_bytes()
        expected_size = entry.get("size_bytes")
        expected_hash = str(entry.get("sha256") or "").lower()
        actual_hash = sha256_bytes(raw)
        if expected_size != len(raw) or expected_hash != actual_hash:
            raise SystemExit(
                f"APK raw resource integrity mismatch before decoding: {relative_text}"
            )

        decoded, marker_offset = decode_sig_lzma(raw)
        csv_info = inspect_csv(decoded, relative_text)
        output_name = PurePosixPath(relative.name).with_suffix(".csv").as_posix()
        outputs[output_name] = decoded
        reports.append({
            "sourceApkPath": str(entry.get("archive_path") or ""),
            "sourceStoragePath": relative.as_posix(),
            "sourceSizeBytes": len(raw),
            "sourceSha256": actual_hash,
            "trimMarker": TRIM_MARKER.hex(),
            "trimMarkerOffset": marker_offset,
            "decodedOutputPath": output_name,
            "decodedSizeBytes": len(decoded),
            "decodedSha256": sha256_bytes(decoded),
            "format": "UTF8_CSV",
            **csv_info,
        })

    return {
        "schemaVersion": 1,
        "catalog": {
            "gameDataVersion": GAME_DATA_VERSION,
            "sourceApkBuildVersion": SOURCE_APK_BUILD,
            "sourceApkSha256": SOURCE_APK_SHA256,
        },
        "decoder": {
            "name": "sig-lzma-csv-decoder",
            "trimMarkerHex": TRIM_MARKER.hex(),
            "lzmaContainer": "LZMA_ALONE",
            "maxDecodedBytes": MAX_DECODED_BYTES,
            "sourceFilesRemainUnmodified": True,
            "sourceOfAlgorithm": "Reimplemented from published Supercell resource decoder behavior; input/output bytes remain APK-derived.",
        },
        "summary": {
            "resourceCount": len(reports),
            "decodedResourceCount": sum(x["format"] == "UTF8_CSV" for x in reports),
            "totalDecodedBytes": sum(int(x["decodedSizeBytes"]) for x in reports),
            "totalDataRows": sum(int(x["dataRowCount"]) for x in reports),
            "status": "DECODED" if reports and all(x["format"] == "UTF8_CSV" for x in reports) else "PARTIAL",
        },
        "resources": reports,
    }, outputs


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Decode the APK's Sig-prefixed LZMA CSV resources into a separate versioned directory."
    )
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Defaults to <catalog-root>/sig-csv-decoded",
    )
    args = parser.parse_args()

    root = args.catalog_root.resolve()
    output_dir = args.output_dir or root / "sig-csv-decoded"
    report, outputs = decode_catalog_resources(root)
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, decoded in outputs.items():
        (output_dir / name).write_bytes(decoded)
    (output_dir / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    for item in report["resources"]:
        print(f"\n## {item['decodedOutputPath']}")
        print(json.dumps({
            "columns": item["columnCount"],
            "dataRows": item["dataRowCount"],
            "header": item["header"],
            "preview": item["textPreview"],
        }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
