#!/usr/bin/env python3
"""Build preview contact sheets for verified SC v5 containers with exact texture dependencies.

The script never changes source SC/SCTX files or canonical mapping/approval states.
Only exact SC v5 candidates are handled by the pinned external sc5-parser tool.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any, Callable

from PIL import Image, ImageDraw, ImageFont

SC_MIME = "application/vnd.supercell.sc"
SCTX_MIME = "application/vnd.supercell.sctx"
SAFE_EXPORT_RE = re.compile(r"^[A-Za-z0-9_. -]+$")
INFO_TEXTURE_RE = re.compile(r"^\s*Texture\s+\d+:\s+\d+[×x]\d+.*?\bfile=(.*?)\s*$")
EXPORT_RE = re.compile(r"^\s*(.*?)\s+\(id=\d+,")


class PreviewError(RuntimeError):
    pass


def require(ok: bool, message: str) -> None:
    if not ok:
        raise PreviewError(message)


def read_json(path: Path) -> dict[str, Any]:
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PreviewError(f"Cannot read valid JSON {path}: {exc}") from exc
    require(isinstance(result, dict), f"Expected a JSON object: {path}")
    return result


def load_header_auditor():
    source = Path(__file__).resolve().with_name("audit-sc-container-versions.py")
    spec = importlib.util.spec_from_file_location("audit_sc_headers_for_preview", source)
    require(spec is not None and spec.loader is not None,
            "Cannot load scripts/audit-sc-container-versions.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def safe_relative(value: Any, label: str) -> PurePosixPath:
    raw = str(value or "").replace("\\", "/")
    relative = PurePosixPath(raw)
    require(bool(raw) and not relative.is_absolute() and ".." not in relative.parts,
            f"{label}: unsafe relative path {raw!r}")
    return relative


def safe_file(root: Path, value: Any, label: str) -> Path:
    relative = safe_relative(value, label)
    path = (root / Path(*relative.parts)).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError as exc:
        raise PreviewError(f"{label}: path escapes catalog root: {value}") from exc
    require(path.is_file(), f"{label}: file does not exist: {value}")
    return path


def load_fonts() -> tuple[ImageFont.ImageFont, ImageFont.ImageFont]:
    candidates = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    )
    title = ImageFont.load_default()
    detail = ImageFont.load_default()
    for candidate in candidates:
        try:
            title = ImageFont.truetype(candidate, 14)
            detail = ImageFont.truetype(candidate, 11)
            break
        except OSError:
            continue
    return title, detail


def parse_info_text(text: str) -> list[str]:
    names = []
    for line in text.splitlines():
        match = INFO_TEXTURE_RE.match(line)
        if not match:
            continue
        name = match.group(1).strip().strip('"').strip("'")
        if name and name.lower() not in {"none", "null", "n/a"}:
            names.append(name)
    return list(dict.fromkeys(names))


def parse_export_names(text: str) -> list[str]:
    names = []
    for line in text.splitlines():
        match = EXPORT_RE.match(line)
        if match:
            name = match.group(1).strip()
            if name:
                names.append(name)
    return list(dict.fromkeys(names))


def locate_external_texture(
    root: Path,
    sc_path: Path,
    external_name: str,
    registry_assets_by_storage: dict[str, dict[str, Any]],
) -> tuple[Path, Path] | None:
    relative = safe_relative(external_name, "SC external texture")
    parts = tuple(relative.parts)
    base_candidates = [
        sc_path.parent,
        sc_path.parent.parent,
        root,
        root / "attachment-assets" / "files",
        root / "3d-assets",
        root / "2d-assets" / "files",
    ]
    resolved = []
    for base in base_candidates:
        candidate = (base / Path(*parts)).resolve()
        try:
            candidate.relative_to(root.resolve())
        except ValueError:
            continue
        if candidate.is_file() and candidate not in resolved:
            resolved.append(candidate)
    if len(resolved) != 1:
        return None
    path = resolved[0]
    storage = path.relative_to(root).as_posix()
    asset = registry_assets_by_storage.get(storage)
    if asset is None:
        return None
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if asset.get("sizeBytes") != len(data):
        return None
    if str(asset.get("sha256") or "").lower() != digest:
        return None
    # Compute a common base such that base / external_name is the exact stored file.
    base = path
    for _ in parts:
        base = base.parent
    if (base / Path(*parts)).resolve() != path:
        return None
    return path, base


def run_command(
    command: list[str],
    *,
    timeout: int,
    runner: Callable[..., Any] = subprocess.run,
) -> dict[str, Any]:
    try:
        result = runner(
            command, capture_output=True, text=True,
            timeout=timeout, check=False,
        )
        return {
            "returnCode": int(result.returncode),
            "stdout": str(result.stdout or ""),
            "stderr": str(result.stderr or ""),
            "timedOut": False,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "returnCode": None,
            "stdout": str(exc.stdout or ""),
            "stderr": str(exc.stderr or ""),
            "timedOut": True,
        }


def write_contact_sheets(
    images: list[tuple[Path, str]],
    output_dir: Path,
    *,
    columns: int,
    rows: int,
) -> list[dict[str, Any]]:
    if not images:
        return []
    title_font, detail_font = load_fonts()
    tile_w, tile_h = 260, 230
    thumb_w, thumb_h = 230, 165
    per_sheet = columns * rows
    sheets = []
    for start in range(0, len(images), per_sheet):
        batch = images[start:start + per_sheet]
        canvas = Image.new("RGB", (columns * tile_w, rows * tile_h), "white")
        draw = ImageDraw.Draw(canvas)
        for index, (path, label) in enumerate(batch):
            with Image.open(path) as source:
                image = source.convert("RGBA")
                image.thumbnail((thumb_w, thumb_h), Image.Resampling.LANCZOS)
            x = (index % columns) * tile_w
            y = (index // columns) * tile_h
            px = x + (tile_w - image.width) // 2
            py = y + 4 + (thumb_h - image.height) // 2
            canvas.paste(image.convert("RGB"), (px, py), image.getchannel("A"))
            draw.text((x + 8, y + 174), label[:40], fill="black", font=title_font)
            draw.text((x + 8, y + 198), path.name[:38], fill="black", font=detail_font)
            image.close()
        sheet_num = start // per_sheet + 1
        filename = f"sc-export-contact-sheet-{sheet_num:03d}.png"
        output = output_dir / filename
        output.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(output, format="PNG", optimize=True)
        canvas.close()
        sheets.append({
            "path": output.as_posix(),
            "assetCount": len(batch),
            "sourceImages": [path.name for path, _ in batch],
        })
    return sheets


def build_sc_export_previews(
    catalog_root: Path,
    registry_path: Path,
    output_dir: Path,
    *,
    parser_executable: str = "sc5-parser",
    info_timeout: int = 90,
    extract_timeout: int = 300,
    batch_size: int = 40,
    columns: int = 5,
    rows: int = 6,
    runner: Callable[..., Any] = subprocess.run,
) -> dict[str, Any]:
    require(batch_size >= 1, "batch_size must be positive")
    require(columns >= 1 and rows >= 1, "columns and rows must be positive")
    root = catalog_root.resolve()
    output = output_dir.resolve()
    assets_registry = read_json(registry_path)
    assets = assets_registry.get("assets")
    require(isinstance(assets, list), "Canonical registry has no assets array")
    registry_assets_by_storage = {}
    sc_candidates = []
    for index, asset in enumerate(assets):
        require(isinstance(asset, dict), f"assets[{index}] is not an object")
        storage = str(asset.get("storagePath") or "")
        mime = str(asset.get("mimeType") or "").lower()
        if storage.lower().endswith(".sctx") or mime == SCTX_MIME:
            if storage.lower().endswith(".sctx") and mime == SCTX_MIME:
                registry_assets_by_storage[storage] = asset
        is_sc = storage.lower().endswith(".sc") or mime == SC_MIME
        if is_sc:
            require(storage.lower().endswith(".sc") and mime == SC_MIME,
                    f"assets[{index}]: SC extension and MIME must agree")
            sc_candidates.append(asset)

    parser_path = shutil.which(parser_executable)
    require(parser_path is not None or runner is not subprocess.run,
            f"SC v5 parser executable is not installed: {parser_executable}")
    header_auditor = load_header_auditor()
    output.mkdir(parents=True, exist_ok=True)

    results = []
    contact_sheet_records = []
    counts: Counter[str] = Counter()

    for asset_index, asset in enumerate(sc_candidates):
        storage = str(asset["storagePath"])
        path = safe_file(root, storage, "SC storage path")
        binary = path.read_bytes()
        digest = hashlib.sha256(binary).hexdigest()
        size = len(binary)
        require(asset.get("sizeBytes") == size,
                f"{storage}: size mismatch (registry={asset.get('sizeBytes')}, actual={size})")
        require(str(asset.get("sha256") or "").lower() == digest,
                f"{storage}: SHA-256 mismatch")
        counts["integrityVerified"] += 1
        header = header_auditor.parse_sc_header(binary)
        result: dict[str, Any] = {
            "assetId": asset.get("assetId"),
            "storagePath": storage,
            "sizeBytes": size,
            "sha256": digest,
            "assetVerificationStatus": asset.get("assetVerificationStatus"),
            "scVersion": header.get("version"),
            "headerStatus": header.get("formatStatus"),
            "infoStatus": "NOT_RUN",
            "exportListStatus": "NOT_RUN",
            "dependencyStatus": "NOT_CHECKED",
            "exportCount": 0,
            "safeExportCount": 0,
            "extractedPngCount": 0,
            "contactSheets": [],
        }
        if header.get("version") != 5 or header.get("formatStatus") != "SC_V5_CANDIDATE":
            result["previewStatus"] = "SKIPPED_NON_V5_OR_INVALID_HEADER"
            counts["skippedNonV5OrInvalid"] += 1
            results.append(result)
            continue

        info = run_command(
            [str(parser_path or parser_executable), str(path), "--info"],
            timeout=info_timeout, runner=runner,
        )
        if info["timedOut"] or info["returnCode"] != 0:
            result["infoStatus"] = "FAILED_OR_TIMEOUT"
            result["infoStderr"] = info["stderr"][:2000]
            result["previewStatus"] = "PARSER_INFO_FAILED"
            counts["parserInfoFailures"] += 1
            results.append(result)
            continue
        result["infoStatus"] = "OK"
        external_textures = parse_info_text(info["stdout"])
        result["externalTextures"] = external_textures

        sctx_bases = []
        missing_textures = []
        for external in external_textures:
            found = locate_external_texture(
                root, path, external, registry_assets_by_storage,
            )
            if found is None:
                missing_textures.append(external)
            else:
                _texture_path, base = found
                if base not in sctx_bases:
                    sctx_bases.append(base)
        if missing_textures:
            result["dependencyStatus"] = "MISSING_OR_UNVERIFIED_EXTERNAL_SCTX"
            result["missingExternalTextures"] = missing_textures
            result["previewStatus"] = "SKIPPED_MISSING_TEXTURE_DEPENDENCY"
            counts["missingTextureDependencies"] += 1
            results.append(result)
            continue
        if len(sctx_bases) > 1:
            result["dependencyStatus"] = "MULTIPLE_TEXTURE_ROOTS"
            result["previewStatus"] = "SKIPPED_MULTIPLE_TEXTURE_ROOTS"
            counts["multipleTextureRoots"] += 1
            results.append(result)
            continue
        sctx_base = sctx_bases[0] if sctx_bases else path.parent
        result["dependencyStatus"] = "EXACT_TEXTURES_VERIFIED" if external_textures else "NO_EXTERNAL_TEXTURES"

        listing = run_command(
            [str(parser_path or parser_executable), str(path), "--list"],
            timeout=info_timeout, runner=runner,
        )
        if listing["timedOut"] or listing["returnCode"] != 0:
            result["exportListStatus"] = "FAILED_OR_TIMEOUT"
            result["listStderr"] = listing["stderr"][:2000]
            result["previewStatus"] = "EXPORT_LIST_FAILED"
            counts["exportListFailures"] += 1
            results.append(result)
            continue
        names = parse_export_names(listing["stdout"])
        safe_names = [name for name in names if SAFE_EXPORT_RE.fullmatch(name) and name not in {".", ".."}]
        unsafe_names = [name for name in names if name not in safe_names]
        result["exportListStatus"] = "OK"
        result["exportCount"] = len(names)
        result["safeExportCount"] = len(safe_names)
        result["unsafeExportNamesSkipped"] = unsafe_names
        counts["exportsDiscovered"] += len(names)
        counts["unsafeExportNamesSkipped"] += len(unsafe_names)

        container_out = output / f"sc-{asset_index+1:04d}-{path.stem}"
        container_out.mkdir(parents=True, exist_ok=True)
        extraction_failures = []
        for batch_start in range(0, len(safe_names), batch_size):
            batch = safe_names[batch_start:batch_start + batch_size]
            command = [
                str(parser_path or parser_executable), str(path),
                "--sctx-dir", str(sctx_base),
                "--extract", *batch,
                "-o", str(container_out),
            ]
            extract = run_command(command, timeout=extract_timeout, runner=runner)
            if extract["timedOut"] or extract["returnCode"] != 0:
                extraction_failures.append({
                    "batchStart": batch_start,
                    "batchCount": len(batch),
                    "returnCode": extract["returnCode"],
                    "timedOut": extract["timedOut"],
                    "stderr": extract["stderr"][:2000],
                })
        png_files = sorted(container_out.glob("*.png"))
        extracted_images = []
        for image_path in png_files:
            try:
                with Image.open(image_path) as image:
                    image.verify()
                extracted_images.append((image_path, image_path.stem))
            except Exception as exc:
                extraction_failures.append({
                    "path": image_path.name,
                    "error": f"{type(exc).__name__}: {exc}",
                })
        sheets = write_contact_sheets(
            extracted_images, container_out / "contact-sheets",
            columns=columns, rows=rows,
        )
        result["extractedPngCount"] = len(extracted_images)
        result["contactSheets"] = [
            sheet["path"].replace(output.as_posix() + "/", "")
            for sheet in sheets
        ]
        result["extractionFailures"] = extraction_failures
        if extraction_failures:
            result["previewStatus"] = "PARTIAL_EXTRACTION"
            counts["partialExtractions"] += 1
        elif extracted_images:
            result["previewStatus"] = "PREVIEW_BUILT"
            counts["containersPreviewed"] += 1
        elif safe_names:
            result["previewStatus"] = "NO_VISIBLE_EXPORTS"
            counts["noVisibleExports"] += 1
        else:
            result["previewStatus"] = "NO_SAFE_EXPORT_NAMES"
            counts["noSafeExports"] += 1
        counts["extractedPngs"] += len(extracted_images)
        contact_sheet_records.extend(sheets)
        results.append(result)

    return {
        "schemaVersion": 1,
        "catalogFingerprint": assets_registry.get("catalog", {}).get("gameDataVersion"),
        "reportType": "sc-v5-export-preview-audit",
        "previewOnly": True,
        "sourceModified": False,
        "runtimeApprovalChanged": False,
        "artworkMappingsCreated": 0,
        "parser": {
            "name": "sc5-parser",
            "commit": "9108080256a0df6cd772d81afdbc26047d79d78d",
            "license": "MIT",
        },
        "summary": {
            "scCandidates": len(sc_candidates),
            "integrityVerifiedBinaries": counts["integrityVerified"],
            "scV5PreviewContainers": counts["containersPreviewed"],
            "skippedNonV5OrInvalid": counts["skippedNonV5OrInvalid"],
            "parserInfoFailures": counts["parserInfoFailures"],
            "exportListFailures": counts["exportListFailures"],
            "missingTextureDependencies": counts["missingTextureDependencies"],
            "multipleTextureRoots": counts["multipleTextureRoots"],
            "partialExtractions": counts["partialExtractions"],
            "noVisibleExports": counts["noVisibleExports"],
            "noSafeExports": counts["noSafeExports"],
            "exportsDiscovered": counts["exportsDiscovered"],
            "unsafeExportNamesSkipped": counts["unsafeExportNamesSkipped"],
            "extractedPngs": counts["extractedPngs"],
            "contactSheets": len(contact_sheet_records),
        },
        "contactSheets": contact_sheet_records,
        "assets": results,
        "notes": [
            "Only exact SC v5 header candidates are inspected with the pinned parser.",
            "External SCTX textures are resolved by exact path and registry size/SHA-256; candidates with missing/ambiguous dependencies are not extracted.",
            "Only export names safe as a single filename are passed to the extractor; unsafe names remain recorded.",
            "Generated PNGs/contact sheets are offline preview derivatives. They do not approve item/Base/role/level mappings.",
            "Original SC/SCTX payloads and canonical registry records are never modified.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--parser-executable", default="sc5-parser")
    parser.add_argument("--info-timeout", type=int, default=90)
    parser.add_argument("--extract-timeout", type=int, default=300)
    parser.add_argument("--batch-size", type=int, default=40)
    parser.add_argument("--columns", type=int, default=5)
    parser.add_argument("--rows", type=int, default=6)
    args = parser.parse_args()
    try:
        report = build_sc_export_previews(
            args.catalog_root, args.registry, args.output_dir,
            parser_executable=args.parser_executable,
            info_timeout=args.info_timeout,
            extract_timeout=args.extract_timeout,
            batch_size=args.batch_size,
            columns=args.columns,
            rows=args.rows,
        )
    except PreviewError as exc:
        print(f"SC EXPORT PREVIEW FAILED: {exc}", file=sys.stderr)
        return 1
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
