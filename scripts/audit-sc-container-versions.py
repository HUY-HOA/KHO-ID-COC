#!/usr/bin/env python3
"""Inventory and verify Supercell .sc container header versions from the APK archive."""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any


SC_MIME = "application/vnd.supercell.sc"
HEADER_BYTES = 10


class ScHeaderAuditError(RuntimeError):
    pass


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ScHeaderAuditError(message)


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ScHeaderAuditError(f"Cannot read valid JSON {path}: {exc}") from exc
    require(isinstance(value, dict), f"Expected a JSON object: {path}")
    return value


def safe_file(root: Path, value: Any) -> Path:
    raw = str(value or "")
    relative = PurePosixPath(raw)
    require(bool(raw) and not relative.is_absolute() and ".." not in relative.parts,
            f"Unsafe storage path: {raw!r}")
    path = (root / Path(*relative.parts)).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError as exc:
        raise ScHeaderAuditError(f"Storage path escapes catalog root: {raw}") from exc
    require(path.is_file(), f"SC candidate file is missing: {raw}")
    return path


def parse_sc_header(data: bytes) -> dict[str, Any]:
    if len(data) < 6:
        return {
            "formatStatus": "TRUNCATED_HEADER",
            "fileSizeBytes": len(data),
            "magic": data[:2].decode("ascii", errors="replace"),
        }
    magic = data[:2]
    if magic != b"SC":
        return {
            "formatStatus": "INVALID_MAGIC",
            "fileSizeBytes": len(data),
            "magic": magic.decode("ascii", errors="replace"),
        }
    version = struct.unpack_from("<I", data, 2)[0]
    v6_flags = None
    if version == 6:
        if len(data) < 12:
            return {
                "formatStatus": "TRUNCATED_HEADER",
                "fileSizeBytes": len(data),
                "magic": "SC",
                "version": version,
            }
        v6_flags = data[6:8].hex()
        size_offset = 8
        descriptor_start = 12
    else:
        if len(data) < HEADER_BYTES:
            return {
                "formatStatus": "TRUNCATED_HEADER",
                "fileSizeBytes": len(data),
                "magic": "SC",
                "version": version,
            }
        size_offset = 6
        descriptor_start = HEADER_BYTES
    descriptor_size = struct.unpack_from("<I", data, size_offset)[0]
    descriptor_end = descriptor_start + descriptor_size
    if descriptor_size <= 0 or descriptor_end > len(data):
        return {
            "formatStatus": "INVALID_DESCRIPTOR_RANGE",
            "fileSizeBytes": len(data),
            "magic": "SC",
            "version": version,
            "v6FlagsHex": v6_flags,
            "descriptorSizeBytes": descriptor_size,
            "descriptorStart": descriptor_start,
        }
    descriptor = data[descriptor_start:descriptor_end]
    candidate_status = (
        "SC_V5_CANDIDATE" if version == 5 else
        "SC_V6_CANDIDATE" if version == 6 else
        "SC_VERSION_IDENTIFIED"
    )
    return {
        "formatStatus": candidate_status,
        "fileSizeBytes": len(data),
        "magic": "SC",
        "version": version,
        "v6FlagsHex": v6_flags,
        "descriptorSizeBytes": descriptor_size,
        "descriptorSha256": hashlib.sha256(descriptor).hexdigest(),
        "descriptorRange": [descriptor_start, descriptor_end],
        "payloadBytesAfterDescriptor": len(data) - descriptor_end,
    }


def audit_sc_headers(catalog_root: Path, registry_path: Path) -> dict[str, Any]:
    root = catalog_root.resolve()
    registry = read_json(registry_path)
    assets = registry.get("assets")
    require(isinstance(assets, list), "Canonical registry has no assets array")
    candidates = []
    for index, asset in enumerate(assets):
        require(isinstance(asset, dict), f"assets[{index}] is not an object")
        storage = str(asset.get("storagePath") or "")
        mime = str(asset.get("mimeType") or "").lower()
        is_sc = storage.lower().endswith(".sc") or mime == SC_MIME
        if not is_sc:
            continue
        require(storage.lower().endswith(".sc") and mime == SC_MIME,
                f"assets[{index}]: SC extension and MIME must agree")
        path = safe_file(root, storage)
        data = path.read_bytes()
        size = len(data)
        digest = hashlib.sha256(data).hexdigest()
        require(asset.get("sizeBytes") == size,
                f"{storage}: size mismatch (registry={asset.get('sizeBytes')}, actual={size})")
        require(str(asset.get("sha256") or "").lower() == digest,
                f"{storage}: SHA-256 mismatch")
        header = parse_sc_header(data)
        candidates.append({
            "assetId": asset.get("assetId"),
            "assetTitle": asset.get("assetTitle"),
            "storagePath": storage,
            "sourceApkPath": asset.get("sourceApkPath"),
            "sizeBytes": size,
            "sha256": digest,
            "assetVerificationStatus": asset.get("assetVerificationStatus"),
            **header,
        })

    version_counts = Counter(
        str(item.get("version")) if item.get("version") is not None else
        str(item.get("formatStatus"))
        for item in candidates
    )
    format_counts = Counter(str(item.get("formatStatus")) for item in candidates)
    v5 = sum(item.get("formatStatus") == "SC_V5_CANDIDATE" for item in candidates)
    v6 = sum(item.get("formatStatus") == "SC_V6_CANDIDATE" for item in candidates)
    unknown_or_invalid = sum(
        item.get("formatStatus") in {
            "TRUNCATED_HEADER", "INVALID_MAGIC", "INVALID_DESCRIPTOR_RANGE"
        }
        for item in candidates
    )
    return {
        "schemaVersion": 1,
        "catalogFingerprint": registry.get("catalog", {}).get("gameDataVersion"),
        "reportType": "apk-sc-container-header-version-audit",
        "sourceModified": False,
        "summary": {
            "registryAssets": len(assets),
            "scCandidates": len(candidates),
            "integrityVerifiedBinaries": len(candidates),
            "scV5Candidates": v5,
            "scV6Candidates": v6,
            "unknownOrInvalidHeaders": unknown_or_invalid,
            "versionCounts": dict(sorted(version_counts.items())),
            "formatStatusCounts": dict(sorted(format_counts.items())),
        },
        "assets": candidates,
        "notes": [
            "Header version is a format classification, not a proof that all exports parse or render.",
            "SC v5 candidate means the exact SC magic, version field and descriptor byte range are structurally present.",
            "No decoder was run and no export names or artwork mappings were inferred.",
            "Source .sc files and canonical registry records remain unchanged.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = audit_sc_headers(args.catalog_root, args.registry)
    except ScHeaderAuditError as exc:
        print(f"SC HEADER AUDIT FAILED: {exc}", file=sys.stderr)
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
