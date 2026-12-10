#!/usr/bin/env python3
"""Audit APK-derived SCTX texture containers without modifying source binaries.

The report records the declared pixel layout, main-texture metadata, exact
payload boundaries, Zstandard decompression checks and SHA-256. It does not
publish converted image files or infer any item/Base mapping.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Callable

SCTX_MAGIC = b"SCTX"
ZSTD_MAGIC = b"\x28\xb5\x2f\xfd"

ASTC_FORMATS = {
    186: ("ASTC_SRGBA8_4x4", 4, 4),
    187: ("ASTC_SRGBA8_5x4", 5, 4),
    188: ("ASTC_SRGBA8_5x5", 5, 5),
    189: ("ASTC_SRGBA8_6x5", 6, 5),
    190: ("ASTC_SRGBA8_6x6", 6, 6),
    192: ("ASTC_SRGBA8_8x5", 8, 5),
    193: ("ASTC_SRGBA8_8x6", 8, 6),
    194: ("ASTC_SRGBA8_8x8", 8, 8),
    195: ("ASTC_SRGBA8_10x5", 10, 5),
    196: ("ASTC_SRGBA8_10x6", 10, 6),
    197: ("ASTC_SRGBA8_10x8", 10, 8),
    198: ("ASTC_SRGBA8_10x10", 10, 10),
    199: ("ASTC_SRGBA8_12x10", 12, 10),
    200: ("ASTC_SRGBA8_12x12", 12, 12),
    204: ("ASTC_RGBA8_4x4", 4, 4),
    205: ("ASTC_RGBA8_5x4", 5, 4),
    206: ("ASTC_RGBA8_5x5", 5, 5),
    207: ("ASTC_RGBA8_6x5", 6, 5),
    208: ("ASTC_RGBA8_6x6", 6, 6),
    210: ("ASTC_RGBA8_8x5", 8, 5),
    211: ("ASTC_RGBA8_8x6", 8, 6),
    212: ("ASTC_RGBA8_8x8", 8, 8),
    213: ("ASTC_RGBA8_10x5", 10, 5),
    214: ("ASTC_RGBA8_10x6", 10, 6),
    215: ("ASTC_RGBA8_10x8", 10, 8),
    216: ("ASTC_RGBA8_10x10", 10, 10),
    217: ("ASTC_RGBA8_12x10", 12, 10),
    218: ("ASTC_RGBA8_12x12", 12, 12),
}

PIXEL_FORMAT_NAMES = {
    170: "EAC_R11",
    172: "EAC_SIGNED_R11",
    174: "EAC_RG11",
    176: "EAC_SIGNED_RG11",
    178: "ETC2_EAC_RGBA8",
    179: "ETC2_EAC_SRGBA8",
    180: "ETC2_RGB8",
    181: "ETC2_SRGB8",
    182: "ETC2_RGB8_PUNCHTHROUGH_ALPHA1",
    183: "ETC2_SRGB8_PUNCHTHROUGH_ALPHA1",
    263: "ETC1_RGB8",
    280: "R8",
    281: "R8_SIGNED",
    282: "R16",
    283: "R16_SIGNED",
    284: "R16F",
    285: "R32F",
    286: "RG8",
    287: "RG8_SIGNED",
    288: "RG16",
    289: "RG16_SIGNED",
    290: "RG16F",
    291: "RG32F",
    292: "RGB8",
    293: "RGB8_SIGNED",
    294: "RGB16",
    295: "RGB16_SIGNED",
    296: "RGB16F",
    297: "RGB32F",
    298: "RGBA8",
    299: "RGBA8_SIGNED",
    300: "RGBA16",
    301: "RGBA16_SIGNED",
    302: "RGBA16F",
    303: "RGBA32F",
    304: "BGR8",
    305: "BGRA8",
    306: "BGRA8_SRGB",
    307: "PVRTC1_RGB2",
    308: "PVRTC1_SRGB2",
    309: "PVRTC1_RGB4",
    310: "PVRTC1_SRGB4",
    311: "PVRTC1_RGBA2",
    312: "PVRTC1_SRGBA2",
    313: "PVRTC1_RGBA4",
    314: "PVRTC1_SRGBA4",
    315: "PVRTC2_RGBA2",
    316: "PVRTC2_SRGBA2",
    317: "PVRTC2_RGBA4",
    318: "PVRTC2_SRGBA4",
    319: "RGBA8Unorm",
    320: "RGBA8Unorm_sRGB",
    321: "RGB8Unorm",
    322: "RGB8Unorm_sRGB",
    323: "RG8Unorm",
    324: "R8Unorm",
    325: "BGRA8Unorm",
    326: "BGR8Unorm",
    70: "RGBA8Unorm",
}

UNCOMPRESSED_BYTES_PER_PIXEL = {
    70: 4,
    280: 1, 281: 1,
    282: 2, 283: 2, 284: 2, 285: 4,
    286: 2, 287: 2,
    288: 4, 289: 4, 290: 4, 291: 8,
    292: 3, 293: 3,
    294: 6, 295: 6, 296: 6, 297: 12,
    298: 4, 299: 4,
    300: 8, 301: 8, 302: 8, 303: 16,
    304: 3, 305: 4, 306: 4,
    319: 4, 320: 4, 321: 3, 322: 3,
    323: 2, 324: 1, 325: 4, 326: 3,
}


def u16(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 2 > len(data):
        raise ValueError(f"u16 out of bounds at offset {offset}")
    return struct.unpack_from("<H", data, offset)[0]


def u32(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise ValueError(f"u32 out of bounds at offset {offset}")
    return struct.unpack_from("<I", data, offset)[0]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def expected_texture_size(pixel_format: int, width: int, height: int) -> int | None:
    if width <= 0 or height <= 0:
        return None
    if pixel_format in ASTC_FORMATS:
        _, block_width, block_height = ASTC_FORMATS[pixel_format]
        return (
            ((width + block_width - 1) // block_width)
            * ((height + block_height - 1) // block_height)
            * 16
        )
    if pixel_format in (170, 172):
        return ((width + 3) // 4) * ((height + 3) // 4) * 8
    if pixel_format in (174, 176, 178, 179):
        return ((width + 3) // 4) * ((height + 3) // 4) * 16
    if pixel_format in (180, 181, 182, 183, 263):
        return ((width + 3) // 4) * ((height + 3) // 4) * 8
    if pixel_format in UNCOMPRESSED_BYTES_PER_PIXEL:
        return width * height * UNCOMPRESSED_BYTES_PER_PIXEL[pixel_format]
    return None


def decompress_zstd(payload: bytes, max_output_size: int) -> bytes:
    try:
        import zstandard
    except ImportError as error:
        raise RuntimeError("zstandard is required for compressed SCTX payloads") from error
    decoder = zstandard.ZstdDecompressor()
    return decoder.decompress(payload, max_output_size=max_output_size)


def parse_sctx(
    data: bytes,
    zstd_decompressor: Callable[[bytes, int], bytes] = decompress_zstd,
) -> dict[str, Any]:
    if len(data) < 16:
        raise ValueError("SCTX file is shorter than minimum header")
    streaming_length = u32(data, 0)
    streaming_start = 4
    streaming_end = streaming_start + streaming_length
    if streaming_length < 4 or streaming_end > len(data):
        raise ValueError("Streaming section length is outside file bounds")
    streaming = data[streaming_start:streaming_end]
    if len(streaming) < 12 or streaming[4:8] != SCTX_MAGIC:
        raise ValueError("SCTX magic was not found at the expected header offset")

    inner_header_length = u32(streaming, 0)
    pixel_info_offset = 4 + inner_header_length
    if inner_header_length < 0 or pixel_info_offset + 16 > len(streaming):
        raise ValueError("SCTX inner header length exceeds streaming section")

    pixel_format = u32(streaming, pixel_info_offset)
    width = u16(streaming, pixel_info_offset + 4)
    height = u16(streaming, pixel_info_offset + 6)
    reserved = u32(streaming, pixel_info_offset + 8)
    declared_texture_size = u32(streaming, pixel_info_offset + 12)

    main_length_offset = streaming_end
    if main_length_offset + 4 > len(data):
        raise ValueError("Missing main texture metadata length")
    main_metadata_length = u32(data, main_length_offset)
    main_metadata_start = main_length_offset + 4
    main_metadata_end = main_metadata_start + main_metadata_length
    if main_metadata_end > len(data):
        raise ValueError("Main texture metadata block exceeds file bounds")
    main_metadata = data[main_metadata_start:main_metadata_end]

    main_width = None
    main_height = None
    main_metadata_reserved = None
    metadata_hash_length = None
    metadata_hash = None
    if len(main_metadata) >= 36:
        main_width = u16(main_metadata, 24)
        main_height = u16(main_metadata, 26)
        main_metadata_reserved = u32(main_metadata, 28)
        metadata_hash_length = u32(main_metadata, 32)
        hash_end = 36 + metadata_hash_length
        if hash_end > len(main_metadata):
            raise ValueError("SCTX main metadata hash length exceeds metadata block")
        metadata_hash = main_metadata[36:hash_end]

    payload_offset = main_metadata_end
    payload = data[payload_offset:]
    expected_size = expected_texture_size(pixel_format, width, height)
    if expected_size is None:
        expected_size = declared_texture_size
        expected_size_source = "declared_header_length_only"
    else:
        expected_size_source = "pixel_format_and_dimensions"
    if expected_size and declared_texture_size != expected_size:
        size_status = "DECLARED_SIZE_MISMATCH"
    else:
        size_status = "DECLARED_SIZE_MATCH"

    compressed = payload.startswith(ZSTD_MAGIC)
    decompressed_size = None
    decompressed_sha256 = None
    payload_status = "UNKNOWN_FORMAT_OR_LENGTH"
    trailing_bytes = 0
    error = None

    if compressed:
        try:
            maximum = max(expected_size or declared_texture_size or 0, 1)
            decoded = zstd_decompressor(payload, min(maximum * 4, 512 * 1024 * 1024))
            decompressed_size = len(decoded)
            decompressed_sha256 = sha256_bytes(decoded)
            if expected_size is not None and len(decoded) == expected_size:
                payload_status = "ZSTD_DECOMPRESSED_SIZE_MATCH"
            else:
                payload_status = "ZSTD_DECOMPRESSED_SIZE_MISMATCH"
        except Exception as decode_error:
            payload_status = "ZSTD_DECOMPRESSION_FAILED"
            error = f"{type(decode_error).__name__}: {decode_error}"
    else:
        if expected_size is not None and len(payload) >= expected_size:
            decompressed_size = expected_size
            decompressed_sha256 = sha256_bytes(payload[:expected_size])
            trailing_bytes = len(payload) - expected_size
            payload_status = (
                "RAW_SIZE_MATCH"
                if trailing_bytes == 0 else "RAW_SIZE_MATCH_WITH_TRAILING_BYTES"
            )
        elif expected_size is not None:
            payload_status = "RAW_PAYLOAD_TOO_SHORT"
        elif declared_texture_size and len(payload) >= declared_texture_size:
            decompressed_size = declared_texture_size
            decompressed_sha256 = sha256_bytes(payload[:declared_texture_size])
            trailing_bytes = len(payload) - declared_texture_size
            payload_status = "RAW_DECLARED_LENGTH_MATCH"
        else:
            payload_status = "RAW_SIZE_UNVERIFIED"

    format_name = (
        ASTC_FORMATS[pixel_format][0]
        if pixel_format in ASTC_FORMATS
        else PIXEL_FORMAT_NAMES.get(pixel_format, f"UNKNOWN_{pixel_format}")
    )
    dimensions_match = (
        main_width is None
        or main_height is None
        or (main_width == width and main_height == height)
    )
    return {
        "containerStatus": "STRUCTURE_VALID",
        "fileSizeBytes": len(data),
        "streamingSection": {
            "offset": streaming_start,
            "length": streaming_length,
            "innerHeaderLength": inner_header_length,
            "sctxMagic": SCTX_MAGIC.decode("ascii"),
        },
        "texture": {
            "pixelFormatId": pixel_format,
            "pixelFormatName": format_name,
            "width": width,
            "height": height,
            "reservedValue": reserved,
            "declaredDataLength": declared_texture_size,
            "expectedDataLength": expected_size,
            "expectedDataLengthSource": expected_size_source,
            "declaredSizeStatus": size_status,
        },
        "mainMetadata": {
            "offset": main_metadata_start,
            "length": main_metadata_length,
            "width": main_width,
            "height": main_height,
            "reservedValue": main_metadata_reserved,
            "hashLength": metadata_hash_length,
            "hashSha256": sha256_bytes(metadata_hash) if metadata_hash is not None else None,
            "dimensionsMatchStreamingHeader": dimensions_match,
        },
        "texturePayload": {
            "offset": payload_offset,
            "storedLength": len(payload),
            "compression": "ZSTD" if compressed else "RAW_OR_UNKNOWN",
            "status": payload_status,
            "decodedLength": decompressed_size,
            "decodedSha256": decompressed_sha256,
            "trailingBytesAfterExpectedPayload": trailing_bytes,
            "storedSha256": sha256_bytes(payload),
            "error": error,
        },
    }


def build_report(
    catalog_root: Path,
    manifest_path: Path,
    storage_root: Path | None = None,
) -> dict[str, Any]:
    root = catalog_root.resolve()
    storage = (storage_root or root).resolve()
    try:
        storage_relative = storage.relative_to(root).as_posix()
    except ValueError as error:
        raise SystemExit("Storage root must be inside the catalog root") from error
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assets = manifest.get("assets")
    if not isinstance(assets, list):
        raise SystemExit("Attachment manifest has no assets array")
    entries = [
        entry for entry in assets
        if isinstance(entry, dict)
        and str(entry.get("extension", "")).lower() == ".sctx"
    ]
    results: list[dict[str, Any]] = []
    parse_failures = 0
    integrity_failures = 0
    payload_failures = 0
    format_counts: Counter[str] = Counter()
    compression_counts: Counter[str] = Counter()
    dimension_counts: Counter[str] = Counter()

    for entry in entries:
        stored = str(entry.get("stored_path") or "")
        item: dict[str, Any] = {
            "archivePath": entry.get("archive_path"),
            "storedPath": stored,
            "manifestSizeBytes": entry.get("size_bytes"),
            "manifestSha256": entry.get("sha256"),
            "integrityStatus": "NOT_CHECKED",
            "parseStatus": "NOT_CHECKED",
        }
        try:
            relative = Path(stored)
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError("Unsafe manifest storage path")
            file_path = (storage / relative).resolve()
            file_path.relative_to(storage)
        except Exception as error:
            item["integrityStatus"] = "UNSAFE_PATH"
            item["error"] = str(error)
            integrity_failures += 1
            results.append(item)
            continue
        if not file_path.is_file():
            item["integrityStatus"] = "MISSING_FILE"
            integrity_failures += 1
            results.append(item)
            continue

        binary = file_path.read_bytes()
        actual_hash = sha256_bytes(binary)
        expected_hash = str(entry.get("sha256") or "").lower()
        expected_size = entry.get("size_bytes")
        size_ok = expected_size is None or len(binary) == int(expected_size)
        hash_ok = not expected_hash or actual_hash == expected_hash
        item["actualSizeBytes"] = len(binary)
        item["actualSha256"] = actual_hash
        item["integrityStatus"] = "VERIFIED" if size_ok and hash_ok else "SIZE_OR_HASH_MISMATCH"
        if not (size_ok and hash_ok):
            item["error"] = {"sizeMatches": size_ok, "sha256Matches": hash_ok}
            integrity_failures += 1
            results.append(item)
            continue

        try:
            metadata = parse_sctx(binary)
            item["parseStatus"] = metadata["containerStatus"]
            item["metadata"] = metadata
            format_counts[metadata["texture"]["pixelFormatName"]] += 1
            compression_counts[metadata["texturePayload"]["compression"]] += 1
            dimension_counts[
                f'{metadata["texture"]["width"]}x{metadata["texture"]["height"]}'
            ] += 1
            if metadata["texturePayload"]["status"] in {
                "ZSTD_DECOMPRESSION_FAILED",
                "ZSTD_DECOMPRESSED_SIZE_MISMATCH",
                "RAW_PAYLOAD_TOO_SHORT",
                "DECLARED_SIZE_MISMATCH",
            } or metadata["texture"]["declaredSizeStatus"] == "DECLARED_SIZE_MISMATCH":
                payload_failures += 1
        except Exception as error:
            item["parseStatus"] = "FAILED"
            item["error"] = f"{type(error).__name__}: {error}"
            parse_failures += 1
        results.append(item)

    parsed = sum(item["parseStatus"] == "STRUCTURE_VALID" for item in results)
    payload_matched = sum(
        item.get("metadata", {}).get("texturePayload", {}).get("status")
        in {"ZSTD_DECOMPRESSED_SIZE_MATCH", "RAW_SIZE_MATCH", "RAW_SIZE_MATCH_WITH_TRAILING_BYTES"}
        for item in results
    )
    return {
        "schemaVersion": 1,
        "catalog": {
            "gameDataVersion": manifest.get("game_data_version"),
            "sourceApkName": manifest.get("source_apk_name"),
            "sourceApkSha256": manifest.get("source_apk_sha256"),
        },
        "storageRoot": storage_relative,
        "scope": (
            "SCTX container/header/payload structure, manifest size/SHA-256 and "
            "exact raw or Zstandard decoded payload length/hash. No PNG output, "
            "no inferred item mapping and no claim of runtime renderability."
        ),
        "summary": {
            "manifestSctxCount": len(entries),
            "integrityVerifiedCount": sum(
                item["integrityStatus"] == "VERIFIED" for item in results
            ),
            "structureParsedCount": parsed,
            "parseFailureCount": parse_failures,
            "integrityFailureCount": integrity_failures,
            "payloadSizeMismatchCount": payload_failures,
            "payloadLengthAndHashVerifiedCount": payload_matched,
            "pixelFormatCounts": dict(sorted(format_counts.items())),
            "compressionCounts": dict(sorted(compression_counts.items())),
            "uniqueDimensionCount": len(dimension_counts),
            "status": (
                "SCTX_STRUCTURAL_AUDIT_PASSED"
                if parsed == len(entries) and not parse_failures
                and not integrity_failures and not payload_failures
                and payload_matched == len(entries)
                else "PARTIAL"
            ),
        },
        "models": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit APK-derived SCTX container structure and raw/Zstandard payloads."
    )
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--storage-root", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    root = args.catalog_root.resolve()
    manifest = args.manifest or root / "attachment-assets" / "manifest.json"
    output = args.output or root / "attachment-assets" / "sctx-audit-report.json"
    report = build_report(root, manifest, args.storage_root)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    if args.strict and report["summary"]["status"] != "SCTX_STRUCTURAL_AUDIT_PASSED":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
