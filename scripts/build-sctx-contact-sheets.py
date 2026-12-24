#!/usr/bin/env python3
"""Decode integrity-checked APK SCTX mip-0 textures into preview contact sheets.

This creates derivative previews only. It never modifies source SCTX bytes,
canonical Base/role metadata, artwork approval states, or item-to-asset mappings.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from typing import Any, Callable

from PIL import Image, ImageDraw, ImageFont

MAX_TEXTURE_DIMENSION = 8192
MAX_DECODED_BYTES = 512 * 1024 * 1024
SCTX_MIME = "application/vnd.supercell.sctx"
_AUDIT_MODULE = None


class PreviewError(RuntimeError):
    pass


def require(ok: bool, message: str) -> None:
    if not ok:
        raise PreviewError(message)


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PreviewError(f"Cannot read valid JSON {path}: {exc}") from exc
    require(isinstance(value, dict), f"Expected a JSON object: {path}")
    return value


def safe_storage_path(root: Path, value: Any) -> Path:
    text = str(value or "")
    relative = PurePosixPath(text)
    require(bool(text) and not relative.is_absolute() and ".." not in relative.parts,
            f"Unsafe storage path: {text!r}")
    candidate = (root / Path(*relative.parts)).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as exc:
        raise PreviewError(f"Storage path escapes catalog root: {text}") from exc
    require(candidate.is_file(), f"SCTX candidate file is missing: {text}")
    return candidate


def load_sctx_audit_module():
    global _AUDIT_MODULE
    if _AUDIT_MODULE is None:
        source = Path(__file__).resolve().with_name("audit-sctx-assets.py")
        spec = importlib.util.spec_from_file_location("audit_sctx_assets_for_previews", source)
        require(spec is not None and spec.loader is not None,
                "Cannot load scripts/audit-sctx-assets.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _AUDIT_MODULE = module
    return _AUDIT_MODULE


def load_astc_decoder():
    try:
        import texture2ddecoder
    except ImportError as exc:
        raise PreviewError(
            "texture2ddecoder is required; install pinned preview requirements"
        ) from exc
    return texture2ddecoder.decode_astc


def decode_sctx_mip0(
    binary: bytes,
    *,
    parser: Callable[[bytes], dict[str, Any]],
    astc_decoder: Callable[[bytes, int, int, int, int], bytes],
    zstd_decompressor: Callable[[bytes, int], bytes],
) -> tuple[Image.Image, dict[str, Any]]:
    metadata = parser(binary)
    require(metadata.get("containerStatus") == "STRUCTURE_VALID",
            "SCTX container structure is not valid")
    texture = metadata.get("texture") or {}
    payload_meta = metadata.get("texturePayload") or {}
    main_meta = metadata.get("mainMetadata") or {}

    width = int(texture.get("width") or 0)
    height = int(texture.get("height") or 0)
    pixel_format = int(texture.get("pixelFormatId") or -1)
    require(0 < width <= MAX_TEXTURE_DIMENSION and 0 < height <= MAX_TEXTURE_DIMENSION,
            f"Unsafe or invalid SCTX dimensions: {width}x{height}")

    audit_module = load_sctx_audit_module()
    block = audit_module.ASTC_FORMATS.get(pixel_format)
    require(block is not None,
            f"Unsupported preview pixel format {texture.get('pixelFormatName')} ({pixel_format})")
    format_name, block_width, block_height = block

    payload_offset = int(payload_meta.get("offset") or -1)
    require(0 <= payload_offset <= len(binary),
            f"Invalid SCTX texture payload offset: {payload_offset}")
    stored_payload = binary[payload_offset:]
    compression = str(payload_meta.get("compression") or "")
    expected_decoded = int(payload_meta.get("decodedLength") or texture.get("declaredDataLength") or 0)
    require(0 < expected_decoded <= MAX_DECODED_BYTES,
            f"Unsafe or missing decoded SCTX size: {expected_decoded}")

    if compression == "ZSTD":
        decoded_payload = zstd_decompressor(stored_payload, expected_decoded)
    elif compression == "RAW":
        decoded_payload = stored_payload
    else:
        raise PreviewError(f"Unsupported SCTX payload compression: {compression!r}")
    require(len(decoded_payload) == expected_decoded,
            f"Decoded payload size mismatch: expected {expected_decoded}, got {len(decoded_payload)}")

    mipmaps = main_meta.get("mipmaps")
    require(isinstance(mipmaps, list) and bool(mipmaps),
            "SCTX has no parsed mipmap descriptors")
    mip0 = mipmaps[0]
    require(mip0.get("payloadStatus") == "VALID",
            f"Mipmap 0 payload status is {mip0.get('payloadStatus')!r}")
    require(mip0.get("sizeStatus") == "MATCH",
            f"Mipmap 0 size status is {mip0.get('sizeStatus')!r}")
    require(mip0.get("hashStatus") in {"MATCH", "NOT_PRESENT"},
            f"Mipmap 0 hash status is {mip0.get('hashStatus')!r}")

    mip_width = int(mip0.get("width") or 0)
    mip_height = int(mip0.get("height") or 0)
    offset = int(mip0.get("offset") or 0)
    next_offset = (
        int(mipmaps[1].get("offset"))
        if len(mipmaps) > 1
        else len(decoded_payload)
    )
    require(0 < mip_width <= MAX_TEXTURE_DIMENSION and 0 < mip_height <= MAX_TEXTURE_DIMENSION,
            f"Unsafe mipmap dimensions: {mip_width}x{mip_height}")
    require(0 <= offset <= next_offset <= len(decoded_payload),
            "Mipmap 0 byte range is outside decoded SCTX payload")
    mip_bytes = decoded_payload[offset:next_offset]
    expected_length = int(mip0.get("expectedLength") or 0)
    require(expected_length > 0 and len(mip_bytes) == expected_length,
            f"Mipmap 0 byte length mismatch: expected {expected_length}, got {len(mip_bytes)}")

    bgra = astc_decoder(mip_bytes, mip_width, mip_height, block_width, block_height)
    expected_rgba_bytes = mip_width * mip_height * 4
    require(len(bgra) == expected_rgba_bytes,
            f"ASTC decoder returned {len(bgra)} bytes, expected {expected_rgba_bytes}")
    image = Image.frombytes("RGBA", (mip_width, mip_height), bgra, "raw", "BGRA")
    evidence = {
        "pixelFormatId": pixel_format,
        "pixelFormatName": format_name,
        "blockWidth": block_width,
        "blockHeight": block_height,
        "width": mip_width,
        "height": mip_height,
        "mipmapLevel": 0,
        "mipmapHashStatus": mip0.get("hashStatus"),
        "mipmapSizeStatus": mip0.get("sizeStatus"),
        "decodedPayloadSha256": payload_meta.get("decodedSha256"),
        "previewDecode": "ASTC_MIP0_DECODED",
    }
    return image, evidence


def load_font(size: int) -> ImageFont.ImageFont:
    for candidate in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ):
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            pass
    return ImageFont.load_default()


def build_contact_sheets(
    catalog_root: Path,
    registry_path: Path,
    output_dir: Path,
    *,
    columns: int = 4,
    rows: int = 5,
    namespaces: set[str] | None = None,
    storage_paths: set[str] | None = None,
    parser: Callable[[bytes], dict[str, Any]] | None = None,
    astc_decoder: Callable[[bytes, int, int, int, int], bytes] | None = None,
    zstd_decompressor: Callable[[bytes, int], bytes] | None = None,
) -> dict[str, Any]:
    require(columns >= 1 and rows >= 1, "columns and rows must be positive")
    allowed_namespaces = {"2d-assets", "3d-assets", "attachment-assets"}
    if namespaces is not None:
        require(bool(namespaces), "namespace filter cannot be empty")
        unknown = sorted(namespaces - allowed_namespaces)
        require(not unknown, f"Unsupported namespace filter(s): {', '.join(unknown)}")
    if storage_paths is not None:
        require(bool(storage_paths), "storage path filter cannot be empty")
        for storage_path in storage_paths:
            normalized = str(storage_path).replace("\\", "/")
            parsed = PurePosixPath(normalized)
            require(normalized == storage_path and not parsed.is_absolute()
                    and ".." not in parsed.parts and parsed.suffix.lower() == ".sctx",
                    f"Unsafe or invalid SCTX storage path filter: {storage_path}")
    root = catalog_root.resolve()
    registry = read_json(registry_path)
    assets = registry.get("assets")
    require(isinstance(assets, list), "Canonical registry has no assets array")

    audit_module = load_sctx_audit_module()
    parser = parser or audit_module.parse_sctx
    zstd_decompressor = zstd_decompressor or audit_module.decompress_zstd
    astc_decoder = astc_decoder or load_astc_decoder()

    registry_sctx_assets: list[dict[str, Any]] = []
    for index, asset in enumerate(assets):
        require(isinstance(asset, dict), f"assets[{index}] is not an object")
        storage = str(asset.get("storagePath") or "")
        mime = str(asset.get("mimeType") or "").lower()
        is_sctx = storage.lower().endswith(".sctx") or mime == SCTX_MIME
        if not is_sctx:
            continue
        require(storage.lower().endswith(".sctx") and mime == SCTX_MIME,
                f"assets[{index}]: SCTX extension and MIME must agree")
        registry_sctx_assets.append(asset)

    registry_paths = {str(asset["storagePath"]) for asset in registry_sctx_assets}
    if storage_paths is not None:
        missing_paths = sorted(storage_paths - registry_paths)
        require(not missing_paths,
                f"Requested SCTX storage path(s) missing from canonical registry: {', '.join(missing_paths)}")
    sctx_assets = [
        asset for asset in registry_sctx_assets
        if (namespaces is None or PurePosixPath(str(asset["storagePath"])).parts[0] in namespaces)
        and (storage_paths is None or str(asset["storagePath"]) in storage_paths)
    ]
    if storage_paths is not None:
        require(len(sctx_assets) == len(storage_paths),
                "Exact SCTX storage path filter did not select every requested asset exactly once")
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for asset in sctx_assets:
        namespace = PurePosixPath(str(asset["storagePath"])).parts[0]
        groups[namespace].append(asset)

    output_dir.mkdir(parents=True, exist_ok=True)
    title_font = load_font(13)
    detail_font = load_font(10)
    tile_width, tile_height = 270, 245
    thumb_width, thumb_height = 236, 176
    per_sheet = columns * rows
    sheets: list[dict[str, Any]] = []
    file_results: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()

    for namespace in sorted(groups):
        entries = sorted(groups[namespace], key=lambda item: str(item["storagePath"]))
        namespace_dir = output_dir / namespace
        namespace_dir.mkdir(parents=True, exist_ok=True)
        for batch_start in range(0, len(entries), per_sheet):
            batch = entries[batch_start:batch_start + per_sheet]
            canvas = Image.new("RGB", (columns * tile_width, rows * tile_height), "white")
            draw = ImageDraw.Draw(canvas)
            sheet_index = batch_start // per_sheet + 1

            for tile_index, asset in enumerate(batch):
                storage = str(asset["storagePath"])
                path = safe_storage_path(root, storage)
                binary = path.read_bytes()
                actual_size = len(binary)
                actual_sha = hashlib.sha256(binary).hexdigest()
                require(asset.get("sizeBytes") == actual_size,
                        f"{storage}: size mismatch (registry={asset.get('sizeBytes')}, actual={actual_size})")
                require(str(asset.get("sha256") or "").lower() == actual_sha,
                        f"{storage}: SHA-256 mismatch")
                counts["integrityVerified"] += 1

                try:
                    image, evidence = decode_sctx_mip0(
                        binary, parser=parser, astc_decoder=astc_decoder,
                        zstd_decompressor=zstd_decompressor,
                    )
                    counts["decoded"] += 1
                    image.thumbnail((thumb_width, thumb_height), Image.Resampling.LANCZOS)
                    file_results.append({
                        "assetId": asset.get("assetId"),
                        "storagePath": storage,
                        "sizeBytes": actual_size,
                        "sha256": actual_sha,
                        "assetVerificationStatus": asset.get("assetVerificationStatus"),
                        **evidence,
                    })
                    title = str(asset.get("assetTitle") or PurePosixPath(storage).name)
                    status = "PREVIEW_ONLY"
                except Exception as exc:
                    counts["decodeFailed"] += 1
                    image = Image.new("RGBA", (thumb_width, thumb_height), (238, 238, 238, 255))
                    title = PurePosixPath(storage).name
                    status = f"DECODE_FAILED: {type(exc).__name__}"
                    file_results.append({
                        "assetId": asset.get("assetId"),
                        "storagePath": storage,
                        "sizeBytes": actual_size,
                        "sha256": actual_sha,
                        "assetVerificationStatus": asset.get("assetVerificationStatus"),
                        "previewDecode": "FAILED",
                        "error": f"{type(exc).__name__}: {exc}",
                    })

                x = (tile_index % columns) * tile_width
                y = (tile_index // columns) * tile_height
                px = x + (tile_width - image.width) // 2
                py = y + 4 + (thumb_height - image.height) // 2
                canvas.paste(image.convert("RGB"), (px, py), image.getchannel("A"))
                draw.text((x + 8, y + 184), title[:40], fill="black", font=title_font)
                draw.text((x + 8, y + 205), PurePosixPath(storage).name[:38],
                          fill="black", font=detail_font)
                draw.text((x + 8, y + 222), status[:40], fill="black", font=detail_font)
                image.close()

            filename = f"sctx-contact-sheet-{sheet_index:03d}.png"
            output_path = namespace_dir / filename
            canvas.save(output_path, format="PNG", optimize=True)
            canvas.close()
            sheets.append({
                "namespace": namespace,
                "path": output_path.relative_to(output_dir).as_posix(),
                "assetCount": len(batch),
            })

    decoded = counts["decoded"]
    failed = counts["decodeFailed"]
    return {
        "schemaVersion": 1,
        "catalogFingerprint": registry.get("catalog", {}).get("gameDataVersion"),
        "reportType": "sctx-astc-mipmap-zero-contact-sheets",
        "previewOnly": True,
        "runtimeApprovalChanged": False,
        "artworkMappingsCreated": 0,
        "counts": {
            "registryAssets": len(assets),
            "registrySctxCandidates": len(registry_sctx_assets),
            "sctxCandidates": len(sctx_assets),
            "namespaceFilters": sorted(namespaces) if namespaces is not None else sorted(allowed_namespaces),
            "storagePathFilters": sorted(storage_paths) if storage_paths is not None else None,
            "integrityVerifiedBinaries": counts["integrityVerified"],
            "decodedMip0Previews": decoded,
            "decodeFailures": failed,
            "contactSheets": len(sheets),
            "assetVerificationStatusCounts": dict(sorted(
                Counter(str(x.get("assetVerificationStatus") or "MISSING_STATUS")
                        for x in sctx_assets).items()
            )),
        },
        "sheets": sheets,
        "assets": file_results,
        "notes": [
            "Only mipmap level 0 is decoded; source SCTX files and all mip levels remain unchanged.",
            "ASTC decoding uses pinned texture2ddecoder 1.0.6; this is an offline preview tool, not an Android runtime renderer.",
            "Every source file is rechecked against canonical size and SHA-256 before decode.",
            "The previews do not prove the texture belongs to a particular model/item/Base/level.",
            "Candidate approval states and artwork mappings are never modified.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--columns", type=int, default=4)
    parser.add_argument("--rows", type=int, default=5)
    parser.add_argument(
        "--namespace",
        action="append",
        choices=("2d-assets", "3d-assets", "attachment-assets"),
        help="Limit previews to this storage namespace; repeat to select multiple.",
    )
    parser.add_argument(
        "--storage-path",
        action="append",
        help="Select an exact canonical SCTX storagePath; repeat for multiple assets.",
    )
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    try:
        report = build_contact_sheets(
            args.catalog_root, args.registry, args.output_dir,
            columns=args.columns, rows=args.rows,
            namespaces=set(args.namespace) if args.namespace else None,
            storage_paths=set(args.storage_path) if args.storage_path else None,
        )
    except PreviewError as exc:
        print(f"SCTX PREVIEW FAILED: {exc}", file=sys.stderr)
        return 1
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["counts"], ensure_ascii=False, indent=2))
    if args.strict and report["counts"]["decodeFailures"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
