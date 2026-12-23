#!/usr/bin/env python3
"""Read SC2 v6 containers and generate approximate, dependency-aware export previews.

Uses the pinned external SC-Studio Document reader and Renderer in read-only mode.
The original SC/SCTX files and canonical registry are never modified.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
import traceback
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any, Callable

from PIL import Image, ImageDraw, ImageFont

SC_MIME = "application/vnd.supercell.sc"
SCTX_MIME = "application/vnd.supercell.sctx"
SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9_. -]+$")


class Sc6PreviewError(RuntimeError):
    pass


def require(ok: bool, message: str) -> None:
    if not ok:
        raise Sc6PreviewError(message)


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Sc6PreviewError(f"Cannot read valid JSON {path}: {exc}") from exc
    require(isinstance(value, dict), f"Expected JSON object: {path}")
    return value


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
        raise Sc6PreviewError(f"{label}: path escapes catalog root: {value}") from exc
    require(path.is_file(), f"{label}: file does not exist: {value}")
    return path


def load_header_auditor():
    source = Path(__file__).resolve().with_name("audit-sc-container-versions.py")
    spec = importlib.util.spec_from_file_location("audit_sc_headers_for_sc6", source)
    require(spec is not None and spec.loader is not None,
            "Cannot load scripts/audit-sc-container-versions.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_sctx_preview_helper():
    source = Path(__file__).resolve().with_name("build-sctx-contact-sheets.py")
    spec = importlib.util.spec_from_file_location("sctx_preview_for_sc6", source)
    require(spec is not None and spec.loader is not None,
            "Cannot load scripts/build-sctx-contact-sheets.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def has_size_prefixed_sctx_header(raw: bytes) -> bool:
    """Recognize a size-prefixed FlatBuffer carrying the SCTX file identifier."""
    if len(raw) < 12 or raw[8:12] != b"SCTX":
        return False
    header_length = int.from_bytes(raw[0:4], "little")
    root_offset = int.from_bytes(raw[4:8], "little")
    return (
        8 <= header_length <= len(raw) - 8
        and 4 <= root_offset < header_length
    )


def select_info_sc_candidates(
    candidates: list[dict[str, Any]],
    *,
    eligible_storage_paths: set[str],
    expected_count: int = 115,
) -> list[dict[str, Any]]:
    """Select exact info_*.sc assets that have direct GlobalID export evidence."""
    selected = []
    for asset in candidates:
        storage = str(asset.get("storagePath") or "")
        path = PurePosixPath(storage)
        if (
            len(path.parts) == 4
            and path.parts[:3] == ("attachment-assets", "files", "sc")
            and path.name.startswith("info_")
            and path.suffix.lower() == ".sc"
            and storage in eligible_storage_paths
        ):
            selected.append(asset)
    selected.sort(key=lambda asset: str(asset.get("storagePath") or ""))
    require(
        len(selected) == expected_count,
        f"Expected exactly {expected_count} canonical info_*.sc containers, found {len(selected)}",
    )
    return selected


def raw_texture_buffer_diagnostics(texture_data: dict[str, Any], raw: bytes) -> dict[str, Any]:
    """Describe an embedded raw texture buffer without copying its pixel data."""
    pixel_types = {
        0: ("RGBA", 4),
        1: ("RGBA", 4),
        2: ("RGBA;4B", 2),
        3: ("RGBA;15", 2),
        4: ("BGR;16", 2),
        6: ("LA", 2),
        10: ("L", 1),
    }
    result: dict[str, Any] = {}
    for key in ("texture_format", "pixel_type", "width", "height"):
        try:
            if texture_data.get(key) is not None:
                result[key] = int(texture_data[key])
        except (TypeError, ValueError):
            result[key] = str(texture_data.get(key))
    stored = texture_data.get("data")
    try:
        result["storedPayloadBytes"] = len(stored) if stored is not None else None
    except TypeError:
        result["storedPayloadBytes"] = None
    result["decodedPixelBufferBytes"] = len(raw)
    result["decodedPixelBufferSha256"] = hashlib.sha256(raw).hexdigest()
    result["rawPrefixHex32"] = raw[:32].hex()
    signatures = {
        "ktx1": b"\\xabKTX 11\\xbb\\r\\n\\x1a\\n",
        "ktx2": b"\\xabKTX 20\\xbb\\r\\n\\x1a\\n",
        "zstd": b"\\x28\\xb5\\x2f\\xfd",
        "astc": b"\\x13\\xab\\xa1\\x5c",
    }
    result["signatureChecks"] = {
        name: {"atStart": raw.startswith(magic), "firstOffsetWithin256": raw.find(magic, 0, 256)}
        for name, magic in signatures.items()
    }
    pixel_type = texture_data.get("pixel_type")
    width, height = texture_data.get("width"), texture_data.get("height")
    try:
        pixel_type, width, height = int(pixel_type), int(width), int(height)
        mode = pixel_types.get(pixel_type)
        if mode is not None and width >= 0 and height >= 0:
            result["pillowRawMode"] = mode[0]
            result["expectedPixelBufferBytes"] = width * height * mode[1]
            result["pixelBufferLengthMatchesExpected"] = (
                len(raw) == width * height * mode[1]
            )
        else:
            result["pillowRawMode"] = None
            result["expectedPixelBufferBytes"] = None
    except (TypeError, ValueError):
        result["expectedPixelBufferBytes"] = None
    external = texture_data.get("external_texture")
    result["externalTexture"] = str(external) if external else None
    return result


def load_sc_studio_runtime():
    # Qt must select its offscreen backend before any PyQt module is imported.
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    from sc_studio.document import Document
    import sc_studio.rendering as rendering

    app = QApplication.instance() or QApplication(["sc6-archive-preview"])
    app.setQuitOnLastWindowClosed(False)
    original_decode_texture = rendering.decode_texture
    from sc_studio import textures as sc_studio_textures

    sctx_helper = load_sctx_preview_helper()
    sctx_audit = sctx_helper.load_sctx_audit_module()
    astc_decoder = sctx_helper.load_astc_decoder()

    def decode_texture_with_sctx(doc, texture_data):
        external = str(texture_data.get("external_texture") or "")
        if external.lower().endswith(".sctx"):
            relative = safe_relative(external, "SC SCTX sidecar")
            sidecar = (doc.path.parent / Path(*relative.parts)).resolve()
            try:
                sidecar.relative_to(doc.path.parent.resolve())
            except ValueError as exc:
                raise Sc6PreviewError(
                    f"SC SCTX sidecar escapes container directory: {external}"
                ) from exc
            require(sidecar.is_file(), f"SC SCTX sidecar missing: {external}")
            image, _evidence = sctx_helper.decode_sctx_mip0(
                sidecar.read_bytes(),
                parser=sctx_audit.parse_sctx,
                astc_decoder=astc_decoder,
                zstd_decompressor=sctx_audit.decompress_zstd,
            )
            return image
        if not external:
            raw = sc_studio_textures.texture_bytes(
                texture_data, doc.path.parent if doc.path else Path(".")
            )
            if has_size_prefixed_sctx_header(raw):
                image, evidence = sctx_helper.decode_sctx_mip0(
                    raw,
                    parser=sctx_audit.parse_sctx,
                    astc_decoder=astc_decoder,
                    zstd_decompressor=sctx_audit.decompress_zstd,
                )
                expected_size = (
                    int(texture_data.get("width") or 0),
                    int(texture_data.get("height") or 0),
                )
                require(
                    image.size == expected_size,
                    "Embedded SCTX dimensions disagree with the SC TextureData record: "
                    f"SCTX={image.size}, SC={expected_size}",
                )
                return image
        try:
            return original_decode_texture(doc, texture_data)
        except Exception as exc:
            if not external:
                try:
                    raw = sc_studio_textures.texture_bytes(
                        texture_data, doc.path.parent if doc.path else Path(".")
                    )
                    diagnostics = raw_texture_buffer_diagnostics(texture_data, raw)
                except Exception as diagnostic_exc:
                    diagnostics = {
                        "diagnosticError": f"{type(diagnostic_exc).__name__}: {diagnostic_exc}"
                    }
                raise ValueError(
                    f"{type(exc).__name__}: {exc}; embedded_texture_diagnostics="
                    + json.dumps(diagnostics, ensure_ascii=False, sort_keys=True)
                ) from exc
            raise

    # Renderer.atlas calls this module-level function. Only external SCTX is
    # overridden; embedded/KTX textures continue through SC-Studio's decoder.
    rendering.decode_texture = decode_texture_with_sctx
    return Document, rendering.Renderer, rendering.pil_image, app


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


def write_contact_sheets(
    images: list[tuple[Path, str]],
    output_dir: Path,
    *,
    columns: int = 5,
    rows: int = 6,
) -> list[dict[str, Any]]:
    if not images:
        return []
    title_font, detail_font = load_fonts()
    tile_w, tile_h = 260, 230
    thumb_w, thumb_h = 230, 165
    per_sheet = columns * rows
    sheets = []
    output_dir.mkdir(parents=True, exist_ok=True)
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
            draw.text((x + 8, y + 174), label[:38], fill="black", font=title_font)
            draw.text((x + 8, y + 198), path.name[:36], fill="black", font=detail_font)
            image.close()
        number = start // per_sheet + 1
        target = output_dir / f"sc6-contact-sheet-{number:03d}.png"
        canvas.save(target, format="PNG", optimize=True)
        canvas.close()
        sheets.append({
            "path": target.as_posix(),
            "resourceCount": len(batch),
            "sourceImages": [path.name for path, _label in batch],
        })
    return sheets


def verify_external_textures(
    root: Path,
    sc_path: Path,
    doc: Any,
    registry_assets_by_storage: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    missing = []
    unsupported = []
    verified = []
    texture_rows = doc.tables.get("Textures", {}).get("textures", [])
    for index, texture in enumerate(texture_rows):
        selected = texture.get("highres") or texture.get("lowres") or {}
        external = str(selected.get("external_texture") or "")
        if not external:
            continue
        relative = safe_relative(external, f"SC texture {index}")
        path = (sc_path.parent / Path(*relative.parts)).resolve()
        try:
            path.relative_to(root.resolve())
        except ValueError:
            missing.append({"textureIndex": index, "external": external, "reason": "PATH_ESCAPES_CATALOG"})
            continue
        if not path.is_file():
            missing.append({"textureIndex": index, "external": external, "reason": "FILE_MISSING"})
            continue
        storage = path.relative_to(root).as_posix()
        registered = registry_assets_by_storage.get(storage)
        if registered is None:
            missing.append({"textureIndex": index, "external": external, "reason": "NOT_IN_CANONICAL_ASSET_INVENTORY"})
            continue
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if registered.get("sizeBytes") != len(data) or str(registered.get("sha256") or "").lower() != digest:
            missing.append({"textureIndex": index, "external": external, "reason": "SIZE_OR_SHA256_MISMATCH"})
            continue
        extension = path.suffix.lower()
        if extension not in {".sctx", ".ktx"}:
            unsupported.append({"textureIndex": index, "external": external, "reason": "UNSUPPORTED_EXTERNAL_TEXTURE_EXTENSION"})
            continue
        verified.append({
            "textureIndex": index,
            "external": external,
            "storagePath": storage,
            "sizeBytes": len(data),
            "sha256": digest,
            "format": "SCTX" if extension == ".sctx" else "KTX",
        })
    return {
        "totalTextureRecords": len(texture_rows),
        "externalTextureRecords": len(verified) + len(missing) + len(unsupported),
        "verifiedExternalTextures": verified,
        "missingOrUnverifiedExternalTextures": missing,
        "unsupportedExternalTextures": unsupported,
        "ready": not missing and not unsupported,
    }


def sample_frame_indices(frame_count: int, max_samples: int) -> list[int]:
    if frame_count <= 0:
        return [0]
    if max_samples <= 1 or frame_count <= max_samples:
        return list(range(frame_count)) if max_samples > 1 else [0]
    if max_samples == 2:
        return [0, frame_count - 1]
    indices = {
        round(i * (frame_count - 1) / (max_samples - 1))
        for i in range(max_samples)
    }
    return sorted(indices)


def load_direct_global_id_export_candidates(
    catalog_root: Path,
    sc_candidates: list[dict[str, Any]],
    *,
    include_no_global_id_source_rows: bool = False,
) -> dict[str, dict[str, list[dict[str, Any]]]]:
    """Load exact SC export links without inventing a GlobalID.

    Optional no-GlobalID rows are accepted only when identity_context is
    no_direct_global_id and the asset reference is a direct source field.
    Continuation candidates remain excluded; TID/Name/source-row provenance
    is retained and globalId remains null.
    """
    links_root = catalog_root / "logic-asset-links"
    manifest_path = links_root / "manifest.json"
    require(manifest_path.is_file(), "logic-asset-links/manifest.json is missing")
    manifest = read_json(manifest_path)
    tables = manifest.get("tables")
    require(isinstance(tables, list), "logic-asset-links manifest has no tables array")
    wanted_storage = {
        str(asset.get("storagePath"))
        for asset in sc_candidates
        if isinstance(asset, dict) and asset.get("storagePath")
    }
    by_storage: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for table in tables:
        require(isinstance(table, dict), "logic-asset-links table descriptor is invalid")
        for chunk in table.get("chunks", []):
            relative = str(chunk.get("path") or "")
            require(bool(relative), "logic-asset-links chunk path is missing")
            payload = read_json(safe_file(links_root, relative, "logic link chunk"))
            records = payload.get("records")
            require(isinstance(records, list), f"{relative} has no records array")
            require(len(records) == int(chunk.get("record_count", -1)),
                    f"{relative}: record count differs from manifest")
            for record in records:
                if not isinstance(record, dict):
                    continue
                identity = record.get("identity_context") or {}
                identity_status = str(identity.get("status") or "")
                fields = record.get("raw_entity_fields") or {}
                anchor = identity.get("anchor") or {}
                if identity_status == "direct_global_id":
                    global_id = str(anchor.get("global_id") or fields.get("GlobalID") or "").strip()
                    if not global_id:
                        continue
                elif include_no_global_id_source_rows and identity_status == "no_direct_global_id":
                    global_id = ""
                else:
                    # Continuation rows never become identities.
                    continue
                for reference in record.get("asset_references", []):
                    if not isinstance(reference, dict):
                        continue
                    if not global_id and reference.get("reference_origin") != "direct_source_field":
                        continue
                    for export in reference.get("movie_clip_exports", []):
                        if not isinstance(export, dict) or export.get("mapping_status") != "matched_exact":
                            continue
                        name = str(export.get("export_name") or "").strip()
                        swf_path = str(export.get("swf_path") or "").strip()
                        bundle = export.get("bundle_asset") or {}
                        storage = str(bundle.get("storage_path") or "")
                        if not name or not storage or storage not in wanted_storage:
                            continue
                        if not SAFE_NAME_RE.fullmatch(name) or name in {".", ".."}:
                            continue
                        by_storage.setdefault(storage, {}).setdefault(name, []).append({
                            "globalId": global_id or None,
                            "identityContextStatus": identity_status,
                            "entityName": anchor.get("name") or fields.get("Name"),
                            "tid": fields.get("TID"),
                            "infoTid": fields.get("InfoTID"),
                            "sourceTable": record.get("source_table"),
                            "sourceRowIndex": record.get("source_row_index"),
                            "sourceField": reference.get("source_field"),
                            "sourceValue": reference.get("source_value"),
                            "referenceOrigin": reference.get("reference_origin"),
                            "exportField": export.get("export_field"),
                            "exportName": name,
                            "swfPath": swf_path,
                            "assetdataTable": export.get("source_table"),
                            "assetdataRowIndex": export.get("source_row_index"),
                            "assetdataKeyHex": export.get("assetdata_key_hex"),
                            "assetKey": bundle.get("asset_key"),
                            "storagePath": storage,
                        })
    return by_storage


def qimage_diagnostics(image: Any | None) -> dict[str, Any]:
    """Capture safe QImage metadata when Pillow rejects the rendered pixel buffer."""
    if image is None:
        return {}
    details: dict[str, Any] = {}
    for name in ("width", "height", "bytesPerLine", "sizeInBytes", "format"):
        try:
            value = getattr(image, name)
            value = value() if callable(value) else value
            details[name] = str(value) if name == "format" else int(value)
        except Exception:
            continue
    try:
        bits = image.constBits()
        size = getattr(bits, "size", None)
        if callable(size):
            details["constBitsSizeBytes"] = int(size())
    except Exception:
        pass
    return details


def build_sc6_previews(
    catalog_root: Path,
    registry_path: Path,
    output_dir: Path,
    *,
    scale: float = 0.5,
    max_animation_samples: int = 3,
    document_loader: Callable[[Path], Any] | None = None,
    renderer_factory: Callable[[Any], Any] | None = None,
    image_converter: Callable[[Any], Image.Image] | None = None,
    app_factory: Callable[[], Any] | None = None,
    columns: int = 5,
    rows: int = 6,
    only_storage_path: str | None = None,
    all_info_containers: bool = False,
    no_global_id_source_links: bool = False,
) -> dict[str, Any]:
    require(not (only_storage_path is not None and all_info_containers),
            "single-container and all-info-container filters cannot be combined")
    require(not (all_info_containers and no_global_id_source_links),
            "info-container and no-GlobalID source-link modes cannot be combined")
    require(not no_global_id_source_links or only_storage_path is not None,
            "no-GlobalID source-link preview must target exactly one SC container")
    require(0 < scale <= 2, "scale must be in (0, 2]")
    require(max_animation_samples >= 1, "max_animation_samples must be positive")
    require(columns >= 1 and rows >= 1, "contact sheet columns/rows must be positive")
    root = catalog_root.resolve()
    output = output_dir.resolve()
    registry = read_json(registry_path)
    assets = registry.get("assets")
    require(isinstance(assets, list), "Canonical artwork registry has no assets array")
    registry_assets_by_storage = {
        str(item.get("storagePath")): item
        for item in assets
        if isinstance(item, dict) and item.get("storagePath")
    }
    sc_candidates = [
        item for item in assets
        if isinstance(item, dict)
        and (str(item.get("storagePath") or "").lower().endswith(".sc")
             or str(item.get("mimeType") or "").lower() == SC_MIME)
    ]

    header_auditor = load_header_auditor()
    if all_info_containers:
        all_direct_exports = load_direct_global_id_export_candidates(root, sc_candidates)
        eligible_storage_paths = set(all_direct_exports)
        sc_candidates = select_info_sc_candidates(
            sc_candidates,
            eligible_storage_paths=eligible_storage_paths,
        )
        exports_by_storage = {
            str(asset["storagePath"]): all_direct_exports[str(asset["storagePath"])]
            for asset in sc_candidates
        }
    else:
        if only_storage_path is not None:
            selected_storage = safe_relative(
                only_storage_path, "single-container SC filter"
            ).as_posix()
            selected_candidates = [
                item for item in sc_candidates
                if str(item.get("storagePath") or "") == selected_storage
            ]
            require(
                len(selected_candidates) == 1,
                f"Single-container filter must match exactly one canonical SC asset: {selected_storage}",
            )
            sc_candidates = selected_candidates
        exports_by_storage = load_direct_global_id_export_candidates(
            root,
            sc_candidates,
            include_no_global_id_source_rows=no_global_id_source_links,
        )
    if document_loader is None or renderer_factory is None or image_converter is None:
        Document, Renderer, pil_image, _app = load_sc_studio_runtime()
        document_loader = document_loader or Document.load
        renderer_factory = renderer_factory or Renderer
        image_converter = image_converter or pil_image
    if app_factory is not None:
        app_factory()
    output.mkdir(parents=True, exist_ok=True)

    result_rows = []
    all_sheets = []
    counts: Counter[str] = Counter()

    for container_index, asset in enumerate(sc_candidates):
        storage = str(asset.get("storagePath") or "")
        sc_path = safe_file(root, storage, "SC candidate")
        binary = sc_path.read_bytes()
        digest = hashlib.sha256(binary).hexdigest()
        size = len(binary)
        require(asset.get("sizeBytes") == size,
                f"{storage}: registry size mismatch (expected {asset.get('sizeBytes')}, got {size})")
        require(str(asset.get("sha256") or "").lower() == digest,
                f"{storage}: registry SHA-256 mismatch")
        counts["integrityVerifiedBinaries"] += 1
        requested_exports = exports_by_storage.get(storage, {})
        direct_export_names = {
            name for name, rows_for_name in requested_exports.items()
            if any(item.get("globalId") for item in rows_for_name)
        }
        no_global_id_export_names = {
            name for name, rows_for_name in requested_exports.items()
            if any(item.get("identityContextStatus") == "no_direct_global_id"
                   for item in rows_for_name)
        }
        header = header_auditor.parse_sc_header(binary)
        row: dict[str, Any] = {
            "assetId": asset.get("assetId"),
            "storagePath": storage,
            "sizeBytes": size,
            "sha256": digest,
            "headerVersion": header.get("version"),
            "headerStatus": header.get("formatStatus"),
            "assetVerificationStatus": asset.get("assetVerificationStatus"),
            "parseStatus": "NOT_RUN",
            "dependencyStatus": "NOT_CHECKED",
            "resourceCount": 0,
            "exportNameCount": 0,
            "requestedDirectGlobalIdExportCount": len(direct_export_names),
            "requestedNoGlobalIdSourceExportCount": len(no_global_id_export_names),
            "requestedSourceLinkedExportCount": len(requested_exports),
            "matchedRequestedExportCount": 0,
            "missingRequestedExportNames": [],
            "renderedResourceCount": 0,
            "renderFailures": [],
            "contactSheets": [],
        }
        if header.get("version") != 6 or header.get("formatStatus") != "SC_V6_CANDIDATE":
            row["parseStatus"] = "SKIPPED_NON_V6_OR_INVALID_HEADER"
            row["previewStatus"] = "NOT_APPLICABLE"
            counts["skippedNonV6OrInvalid"] += 1
            result_rows.append(row)
            continue
        counts["scV6Candidates"] += 1
        if not requested_exports:
            row["parseStatus"] = (
                "SKIPPED_NO_SOURCE_LINKED_EXPORT_CANDIDATES"
                if no_global_id_source_links else
                "SKIPPED_NO_DIRECT_GLOBAL_ID_EXPORT_CANDIDATES"
            )
            row["previewStatus"] = (
                "NO_NO_GLOBAL_ID_SOURCE_EXPORTS"
                if no_global_id_source_links else
                "NO_DIRECT_ITEM_EXPORTS"
            )
            counts["noDirectItemExportCandidates"] += 1
            result_rows.append(row)
            continue
        row["requestedExportEvidence"] = [
            evidence
            for name in sorted(requested_exports)
            for evidence in requested_exports[name]
        ]

        try:
            doc = document_loader(sc_path)
            if int(getattr(doc, "version", -1)) != 6:
                raise ValueError(f"Reader opened SC version {getattr(doc, 'version', None)}, not v6")
            row["parseStatus"] = "OK"
            counts["parsedV6Containers"] += 1
            tables = doc.tables
            table_counts = {}
            for name, table in tables.items():
                if isinstance(table, dict):
                    table_counts[name] = sum(
                        len(value) for value in table.values()
                        if isinstance(value, (list, tuple))
                    )
            row["tableRecordCounts"] = table_counts
            row["resourceCount"] = len(doc.index)
            row["exportNameCount"] = sum(len(v) for v in doc.names.values())
            row["uniqueExportNameCount"] = len({
                name for names in doc.names.values() for name in names
            })
            textures = verify_external_textures(root, sc_path, doc, registry_assets_by_storage)
            row["dependencies"] = textures
            row["dependencyStatus"] = (
                "EXACT_EXTERNAL_TEXTURES_VERIFIED"
                if textures["ready"] else
                "MISSING_OR_UNSUPPORTED_EXTERNAL_TEXTURES"
            )
            if not textures["ready"]:
                row["previewStatus"] = "SKIPPED_MISSING_OR_UNSUPPORTED_TEXTURES"
                counts["dependencyBlockedContainers"] += 1
                result_rows.append(row)
                continue

            container_dir_name = f"sc6-{container_index+1:04d}-{re.sub(r'[^A-Za-z0-9_.-]+','_',sc_path.stem)[:70]}"
            container_out = output / container_dir_name
            container_out.mkdir(parents=True, exist_ok=True)
            renderer = renderer_factory(doc)
            previews: list[tuple[Path, str]] = []
            resource_ids_by_export: dict[str, list[Any]] = {}
            for resource_id, names in doc.names.items():
                for name in names:
                    if name in requested_exports:
                        resource_ids_by_export.setdefault(name, []).append(resource_id)
            matched_requested_names = set(resource_ids_by_export)
            row["matchedRequestedExportCount"] = len(matched_requested_names)
            row["missingRequestedExportNames"] = sorted(set(requested_exports) - matched_requested_names)
            matched_direct_names = matched_requested_names & direct_export_names
            missing_direct_names = direct_export_names - matched_requested_names
            matched_no_global_id_names = matched_requested_names & no_global_id_export_names
            missing_no_global_id_names = no_global_id_export_names - matched_requested_names
            row["missingDirectGlobalIdExportNames"] = sorted(missing_direct_names)
            row["missingNoGlobalIdSourceExportNames"] = sorted(missing_no_global_id_names)
            counts["matchedDirectItemExports"] += len(matched_direct_names)
            counts["missingDirectItemExports"] += len(missing_direct_names)
            counts["matchedNoGlobalIdSourceExports"] += len(matched_no_global_id_names)
            counts["missingNoGlobalIdSourceExports"] += len(missing_no_global_id_names)
            for resource_id in sorted(doc.index):
                kind, _raw = doc.index[resource_id]
                if kind not in {"movieclips", "shapes", "textfields"}:
                    continue
                export_names = list(doc.names.get(resource_id, []))
                matched_names = [name for name in export_names if name in requested_exports]
                if not matched_names:
                    continue
                primary_name = matched_names[0].strip()
                stage = "load_resource"
                last_qimage = None
                try:
                    resource = doc.resource(resource_id)
                    frame_count = (
                        len(resource.get("frames", []))
                        if kind == "movieclips" else 1
                    )
                    frame_indices = sample_frame_indices(frame_count, max_animation_samples)
                    rendered = 0
                    for frame_index in frame_indices:
                        last_qimage = None
                        stage = f"renderer.render frame={frame_index}"
                        qimage, _bounds = renderer.render(
                            resource_id, frame=frame_index, scale=scale,
                        )
                        last_qimage = qimage
                        stage = f"image_converter frame={frame_index}"
                        image = image_converter(qimage)
                        stage = f"write_png frame={frame_index}"
                        filename = f"{primary_name[:90]}__id{resource_id}__f{frame_index:04d}.png"
                        image_path = container_out / filename
                        image.save(image_path, format="PNG", optimize=True)
                        previews.append((image_path, f"{primary_name} [{frame_index}]"))
                        image.close()
                        rendered += 1
                    row["renderedResourceCount"] += 1
                    counts["renderedResources"] += 1
                    counts["renderedFrames"] += rendered
                except Exception as exc:
                    failure = {
                        "resourceId": int(resource_id),
                        "kind": kind,
                        "exportNames": export_names,
                        "failureStage": stage,
                        "error": f"{type(exc).__name__}: {exc}",
                        "traceback": traceback.format_exc(limit=20),
                    }
                    if last_qimage is not None:
                        failure["qimageDiagnostics"] = qimage_diagnostics(last_qimage)
                    row["renderFailures"].append(failure)
                    counts["resourceRenderFailures"] += 1

            sheets = write_contact_sheets(
                previews, container_out / "contact-sheets",
                columns=columns, rows=rows,
            )
            row["previewImageCount"] = len(previews)
            row["contactSheets"] = [
                sheet["path"].replace(output.as_posix() + "/", "")
                for sheet in sheets
            ]
            all_sheets.extend(sheets)
            if row["renderFailures"]:
                row["previewStatus"] = "PARTIAL_RENDER"
                counts["partialRenderContainers"] += 1
            elif previews:
                row["previewStatus"] = "PREVIEW_BUILT"
                counts["previewBuiltContainers"] += 1
            else:
                row["previewStatus"] = "NO_EXPORTS_RENDERED"
                counts["noExportsRendered"] += 1
        except Exception as exc:
            row["parseStatus"] = "FAILED"
            row["parseError"] = f"{type(exc).__name__}: {exc}"
            row["previewStatus"] = "PARSE_FAILED"
            counts["v6ParseFailures"] += 1
        result_rows.append(row)

    return {
        "schemaVersion": 1,
        "catalogFingerprint": registry.get("catalog", {}).get("gameDataVersion"),
        "reportType": "sc2-v6-container-read-and-export-preview-audit",
        "previewOnly": True,
        "sourceModified": False,
        "selection": {
            "scope": (
                "info-containers-batch" if all_info_containers
                else "single-container-no-global-id-source-links" if no_global_id_source_links
                else "single-container" if only_storage_path is not None
                else "all-eligible-containers"
            ),
            "storagePath": only_storage_path,
            "storagePathPattern": (
                "attachment-assets/files/sc/info_*.sc" if all_info_containers else None
            ),
            "selectionRequiresDirectGlobalIdExportEvidence": all_info_containers,
            "selectionRequiresExactDirectSourceFieldEvidence": no_global_id_source_links,
        },
        "runtimeApprovalChanged": False,
        "artworkMappingsCreated": 0,
        "parser": {
            "name": "rawnullbyte/SC-Studio",
            "version": "0.6.2",
            "commit": "be656dcd12ac88d1ca7986c8985dacb812bf9506",
            "license": "GPL-3.0-or-later",
            "rendering": "SC-Studio approximate offline renderer; not Titan Engine",
        },
        "summary": {
            "scCandidates": len(sc_candidates),
            "integrityVerifiedBinaries": counts["integrityVerifiedBinaries"],
            "scV6Candidates": counts["scV6Candidates"],
            "directItemExportCandidateContainers": sum(
                any(item.get("globalId") for rows_for_name in
                    exports_by_storage.get(str(asset.get("storagePath") or ""), {}).values()
                    for item in rows_for_name)
                for asset in sc_candidates
            ),
            "noGlobalIdSourceExportCandidateContainers": sum(
                any(item.get("identityContextStatus") == "no_direct_global_id"
                    for rows_for_name in
                    exports_by_storage.get(str(asset.get("storagePath") or ""), {}).values()
                    for item in rows_for_name)
                for asset in sc_candidates
            ),
            "noDirectItemExportCandidates": counts["noDirectItemExportCandidates"],
            "matchedDirectItemExports": counts["matchedDirectItemExports"],
            "missingDirectItemExports": counts["missingDirectItemExports"],
            "matchedNoGlobalIdSourceExports": counts["matchedNoGlobalIdSourceExports"],
            "missingNoGlobalIdSourceExports": counts["missingNoGlobalIdSourceExports"],
            "parsedV6Containers": counts["parsedV6Containers"],
            "v6ParseFailures": counts["v6ParseFailures"],
            "dependencyBlockedContainers": counts["dependencyBlockedContainers"],
            "skippedNonV6OrInvalid": counts["skippedNonV6OrInvalid"],
            "previewBuiltContainers": counts["previewBuiltContainers"],
            "partialRenderContainers": counts["partialRenderContainers"],
            "noExportsRendered": counts["noExportsRendered"],
            "renderedResources": counts["renderedResources"],
            "renderedFrames": counts["renderedFrames"],
            "resourceRenderFailures": counts["resourceRenderFailures"],
            "contactSheets": len(all_sheets),
        },
        "contactSheets": [
            {
                "path": sheet["path"].replace(output.as_posix() + "/", ""),
                "resourceCount": sheet["resourceCount"],
            }
            for sheet in all_sheets
        ],
        "containers": result_rows,
        "notes": [
            (
                "No-GlobalID mode includes only identity_context.status=no_direct_global_id and "
                "reference_origin=direct_source_field; globalId remains null and no anchor ID is borrowed."
                if no_global_id_source_links else
                "Only exact SC v6 header candidates with direct GlobalID-to-SWF ExportName references are opened for visual preview."
            ),
            "The preview set is restricted to exact movie-clip tuples already recorded in logic-asset-links; unreferenced bundle exports are not exhaustively rendered.",
            "External textures must have exact catalog paths and matching size/SHA-256; external SCTX is decoded only after SCTX container/mipmap checks.",
            "The offline renderer samples frame 0, middle and last for animated exports by default; it does not render every animation frame.",
            "SC-Studio describes its output as approximate preview rather than Titan Engine rendering.",
            "This process is read-only: no SC/SCTX bytes, registry, mapping approvals or source manifests are changed.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--scale", type=float, default=0.5)
    parser.add_argument("--max-animation-samples", type=int, default=3)
    parser.add_argument("--columns", type=int, default=5)
    parser.add_argument("--rows", type=int, default=6)
    parser.add_argument(
        "--only-storage-path",
        default=None,
        help="Process exactly one canonical SC storagePath for focused diagnosis.",
    )
    parser.add_argument(
        "--all-info-containers",
        action="store_true",
        help="Process canonical attachment-assets/files/sc/info_*.sc containers.",
    )
    parser.add_argument(
        "--no-global-id-source-links",
        action="store_true",
        help="Preview exact direct-source-field exports from rows without direct GlobalID, preserving TID/Name without inferring an ID; requires one --only-storage-path.",
    )
    args = parser.parse_args()
    try:
        report = build_sc6_previews(
            args.catalog_root, args.registry, args.output_dir,
            scale=args.scale,
            max_animation_samples=args.max_animation_samples,
            columns=args.columns,
            rows=args.rows,
            only_storage_path=args.only_storage_path,
            all_info_containers=args.all_info_containers,
            no_global_id_source_links=args.no_global_id_source_links,
        )
    except Sc6PreviewError as exc:
        print(f"SC6 PREVIEW AUDIT FAILED: {exc}", file=sys.stderr)
        return 1
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
