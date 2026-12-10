#!/usr/bin/env python3
"""Build integrity-checked contact sheets for canonical PNG artwork candidates.

This is a preview aid only. It does not approve an asset, infer an item/Base/role,
create a mapping, or make a candidate eligible for runtime rendering.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from typing import Any

from PIL import Image, ImageDraw, ImageFont


class ContactSheetError(RuntimeError):
    pass


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ContactSheetError(message)


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContactSheetError(f"Cannot read valid JSON {path}: {exc}") from exc
    require(isinstance(value, dict), f"Expected a JSON object: {path}")
    return value


def safe_storage_path(root: Path, value: Any) -> Path:
    text = str(value or "")
    pure = PurePosixPath(text)
    require(bool(text) and not pure.is_absolute() and ".." not in pure.parts,
            f"Unsafe storage path: {text!r}")
    path = (root / Path(*pure.parts)).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError as exc:
        raise ContactSheetError(f"Storage path escapes catalog root: {text}") from exc
    require(path.is_file(), f"PNG candidate file is missing: {text}")
    return path


def verify_png(asset: dict[str, Any], root: Path) -> tuple[Path, int, int]:
    storage = str(asset.get("storagePath") or "")
    path = safe_storage_path(root, storage)
    data = path.read_bytes()
    size = len(data)
    digest = hashlib.sha256(data).hexdigest()
    require(asset.get("sizeBytes") == size,
            f"{storage}: size mismatch (registry={asset.get('sizeBytes')}, actual={size})")
    require(str(asset.get("sha256") or "").lower() == digest,
            f"{storage}: SHA-256 mismatch")
    try:
        with Image.open(path) as image:
            require(image.format == "PNG", f"{storage}: MIME/extension says PNG but bytes are {image.format}")
            width, height = image.size
            image.verify()
        with Image.open(path) as image:
            image.load()
    except ContactSheetError:
        raise
    except Exception as exc:
        raise ContactSheetError(f"{storage}: PNG decode failed: {exc}") from exc
    require(width > 0 and height > 0, f"{storage}: invalid PNG dimensions")
    require(asset.get("width") in (None, width) and asset.get("height") in (None, height),
            f"{storage}: dimensions differ from canonical registry")
    return path, width, height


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
    columns: int = 5,
    rows: int = 6,
) -> dict[str, Any]:
    require(columns >= 1 and rows >= 1, "columns and rows must be positive")
    root = catalog_root.resolve()
    registry = read_json(registry_path)
    assets = registry.get("assets")
    require(isinstance(assets, list), "Canonical registry has no assets array")
    png_assets = []
    for index, asset in enumerate(assets):
        require(isinstance(asset, dict), f"assets[{index}] is not an object")
        storage = str(asset.get("storagePath") or "")
        mime = str(asset.get("mimeType") or "").lower()
        if storage.lower().endswith(".png") or mime == "image/png":
            require(storage.lower().endswith(".png") and mime == "image/png",
                    f"assets[{index}]: PNG extension and MIME must agree")
            png_assets.append(asset)

    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for asset in png_assets:
        prefix = PurePosixPath(str(asset["storagePath"])).parts[0]
        groups[prefix].append(asset)

    output_dir.mkdir(parents=True, exist_ok=True)
    font_title = load_font(14)
    font_detail = load_font(11)
    tile_w, tile_h = 260, 235
    thumb_w, thumb_h = 230, 170
    per_sheet = columns * rows
    files: list[dict[str, Any]] = []
    integrity_counts: Counter[str] = Counter()

    for namespace in sorted(groups):
        entries = sorted(groups[namespace], key=lambda x: str(x["storagePath"]))
        namespace_dir = output_dir / namespace
        namespace_dir.mkdir(parents=True, exist_ok=True)
        for sheet_index in range(0, len(entries), per_sheet):
            batch = entries[sheet_index:sheet_index + per_sheet]
            sheet_number = sheet_index // per_sheet + 1
            canvas = Image.new("RGB", (columns * tile_w, rows * tile_h), "white")
            draw = ImageDraw.Draw(canvas)
            for tile_index, asset in enumerate(batch):
                path, width, height = verify_png(asset, root)
                integrity_counts["verified"] += 1
                relative = str(asset["storagePath"])
                with Image.open(path) as source:
                    image = source.convert("RGBA")
                    image.thumbnail((thumb_w, thumb_h), Image.Resampling.LANCZOS)
                x = (tile_index % columns) * tile_w
                y = (tile_index // columns) * tile_h
                image_x = x + (tile_w - image.width) // 2
                image_y = y + 6 + (thumb_h - image.height) // 2
                canvas.paste(image, (image_x, image_y), image)
                title = str(asset.get("assetTitle") or PurePosixPath(relative).name)
                draw.text((x + 8, y + 181), title[:38], fill="black", font=font_title)
                draw.text((x + 8, y + 202), f"{width}x{height}  {PurePosixPath(relative).name[:28]}",
                          fill="black", font=font_detail)
                draw.text((x + 8, y + 218), str(asset.get("assetVerificationStatus") or "MISSING_STATUS"),
                          fill="black", font=font_detail)
            filename = f"contact-sheet-{sheet_number:03d}.png"
            output_path = namespace_dir / filename
            canvas.save(output_path, format="PNG", optimize=True)
            files.append({
                "namespace": namespace,
                "path": str(output_path.relative_to(output_dir)),
                "assets": [str(x["assetId"]) for x in batch],
                "assetCount": len(batch),
            })

    status_counts = Counter(str(x.get("assetVerificationStatus") or "MISSING_STATUS") for x in png_assets)
    return {
        "schemaVersion": 1,
        "catalogFingerprint": registry.get("catalog", {}).get("gameDataVersion"),
        "reportType": "png-artwork-contact-sheets",
        "previewOnly": True,
        "runtimeApprovalChanged": False,
        "artworkMappingsCreated": 0,
        "counts": {
            "registryAssets": len(assets),
            "pngCandidates": len(png_assets),
            "verifiedPngBinaries": integrity_counts["verified"],
            "contactSheets": len(files),
            "pngAssetStatusCounts": dict(sorted(status_counts.items())),
        },
        "sheets": files,
        "notes": [
            "Every PNG was rechecked against canonical sizeBytes and SHA-256 and decoded by Pillow.",
            "Contact sheets are inspection aids only; they do not prove item/Base/role/level identity.",
            "NEEDS_REVIEW candidates remain ineligible for runtime rendering; no mapping or approval was created.",
            "3D PNG companions are grouped under 3d-assets and are not classified as entity artwork.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = build_contact_sheets(
            args.catalog_root, args.registry, args.output_dir
        )
    except ContactSheetError as exc:
        print(f"ARTWORK CONTACT SHEET FAILED: {exc}", file=sys.stderr)
        return 1
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
