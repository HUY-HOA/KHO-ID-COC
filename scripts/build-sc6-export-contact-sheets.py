#!/usr/bin/env python3
"""Read SC2 v6 containers and generate approximate, dependency-aware export previews.

Uses the pinned external SC-Studio Document reader and Renderer in read-only mode.
The original SC/SCTX files and canonical registry are never modified.
"""
from __future__ import annotations

import argparse
import csv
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



def load_builder_base_level_export_candidates(
    crosswalk_path: Path,
    sc_candidates: list[dict[str, Any]],
    *,
    expected_count: int = 125,
    expected_entity_count: int = 13,
    expected_container_count: int = 2,
) -> dict[str, dict[str, list[dict[str, Any]]]]:
    """Load audited Builder Base levels without borrowing GlobalIDs for continuation rows."""
    require(crosswalk_path.is_file(), f"Builder Base level crosswalk is missing: {crosswalk_path}")
    wanted_assets = {
        str(asset.get("storagePath")): asset
        for asset in sc_candidates
        if isinstance(asset, dict) and asset.get("storagePath")
    }
    grouped: dict[str, dict[str, list[dict[str, Any]]]] = {}
    entity_levels: dict[str, dict[str, Any]] = {}
    seen_exports: set[tuple[str, str]] = set()
    seen_levels: set[tuple[str, int]] = set()
    seen_source_rows: set[tuple[str, int]] = set()
    container_integrity: dict[str, tuple[int, str]] = {}
    total_rows = 0
    try:
        with crosswalk_path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            required_columns = {
                "global_id", "entity_name", "base", "category", "tid", "info_tid",
                "village_type", "building_level", "level_count", "source_file",
                "source_row_index", "source_row_kind",
                "global_id_field_present_on_level_row", "identity_basis",
                "source_export_field", "export_name", "source_container_path",
                "source_reference_index_status", "source_reference_match_method",
                "scindex_table", "scindex_row_index", "scindex_key_hex",
                "scindex_payload_size_bytes", "scindex_payload_sha256",
                "assetdata_source_row_index", "assetdata_source_key_hex",
                "stored_container_path", "stored_container_size_bytes",
                "stored_container_sha256", "scindex_asset_mapping_status",
            }
            require(reader.fieldnames is not None and required_columns.issubset(set(reader.fieldnames)),
                    "Builder Base crosswalk is missing required columns")
            for row_number, row in enumerate(reader, start=2):
                total_rows += 1
                global_id = str(row.get("global_id") or "").strip()
                entity_name = str(row.get("entity_name") or "").strip()
                export_name = str(row.get("export_name") or "").strip()
                source_path = safe_relative(row.get("source_container_path"), "Builder Base source container").as_posix()
                storage = safe_relative(row.get("stored_container_path"), "Builder Base stored container").as_posix()
                try:
                    level = int(row.get("building_level") or "")
                    level_count = int(row.get("level_count") or "")
                    source_row_index = int(row.get("source_row_index") or "")
                    scindex_row_index = int(row.get("scindex_row_index") or "")
                    payload_size = int(row.get("scindex_payload_size_bytes") or "")
                    stored_size = int(row.get("stored_container_size_bytes") or "")
                    village_type = int(row.get("village_type") or "")
                except (TypeError, ValueError) as exc:
                    raise Sc6PreviewError(f"Builder Base crosswalk row {row_number} has an invalid numeric field") from exc

                require(bool(global_id) and bool(entity_name), f"Builder Base row {row_number}: GlobalID/entity name is blank")
                require(row.get("base") == "BUILDER" and row.get("category") == "buildings" and village_type == 1,
                        f"Builder Base row {row_number}: record is not a Builder Base building")
                require(row.get("source_file") == "logic/buildings.csv" and row.get("source_row_kind") == "level",
                        f"Builder Base row {row_number}: unexpected logic source provenance")
                require(row.get("source_export_field") == "ExportName" and row.get("source_reference_index_status") == "matched",
                        f"Builder Base row {row_number}: primary ExportName source reference is not matched")
                require(row.get("source_reference_match_method") == "paired_container_path",
                        f"Builder Base row {row_number}: source reference pairing method changed")
                require(row.get("scindex_table") == "movie-clip" and row.get("scindex_asset_mapping_status") == "matched_exact",
                        f"Builder Base row {row_number}: exact movie-clip SCINDEX mapping is not confirmed")
                require(source_path in {"sc/buildings.sc", "sc/buildings2.sc"},
                        f"Builder Base row {row_number}: unexpected SC source container {source_path}")
                require(storage == "attachment-assets/files/" + source_path,
                        f"Builder Base row {row_number}: stored path does not correspond to source container")
                require(storage in wanted_assets,
                        f"Builder Base row {row_number}: canonical registry has no stored SC asset {storage}")
                require(1 <= level <= level_count and level_count > 0,
                        f"Builder Base row {row_number}: level is outside the declared level count")
                require(SAFE_NAME_RE.fullmatch(export_name) is not None and export_name not in {".", ".."},
                        f"Builder Base row {row_number}: unsafe/blank ExportName")
                require(scindex_row_index >= 0 and source_row_index > 0 and payload_size > 0,
                        f"Builder Base row {row_number}: invalid source/SCINDEX row or payload size")

                direct_flag = str(row.get("global_id_field_present_on_level_row") or "").strip().lower()
                require(direct_flag in {"true", "false"},
                        f"Builder Base row {row_number}: GlobalID field-presence flag is not boolean")
                has_direct_global_id = direct_flag == "true"
                require(has_direct_global_id == (level == 1),
                        f"Builder Base row {row_number}: direct GlobalID must appear only on the anchor level row")
                identity_basis = str(row.get("identity_basis") or "").strip()
                require(bool(identity_basis), f"Builder Base row {row_number}: identity basis is missing")
                source_key_hex = str(row.get("scindex_key_hex") or "").lower()
                assetdata_key_hex = str(row.get("assetdata_source_key_hex") or "").lower()
                require(bool(source_key_hex) and source_key_hex == assetdata_key_hex,
                        f"Builder Base row {row_number}: SCINDEX/assetdata key mismatch")
                require(str(row.get("assetdata_source_row_index") or "") == str(scindex_row_index),
                        f"Builder Base row {row_number}: SCINDEX/assetdata row index mismatch")
                payload_sha = str(row.get("scindex_payload_sha256") or "").lower()
                require(re.fullmatch(r"[0-9a-f]{64}", payload_sha) is not None,
                        f"Builder Base row {row_number}: invalid SCINDEX payload SHA-256")
                stored_sha = str(row.get("stored_container_sha256") or "").lower()
                require(re.fullmatch(r"[0-9a-f]{64}", stored_sha) is not None,
                        f"Builder Base row {row_number}: invalid stored container SHA-256")

                asset = wanted_assets[storage]
                require(int(asset.get("sizeBytes") or -1) == stored_size,
                        f"Builder Base row {row_number}: crosswalk container size differs from canonical registry")
                require(str(asset.get("sha256") or "").lower() == stored_sha,
                        f"Builder Base row {row_number}: crosswalk container SHA-256 differs from canonical registry")
                prior_integrity = container_integrity.setdefault(storage, (stored_size, stored_sha))
                require(prior_integrity == (stored_size, stored_sha),
                        f"Builder Base row {row_number}: inconsistent container integrity across crosswalk rows")

                export_key = (storage, export_name)
                require(export_key not in seen_exports,
                        f"Builder Base row {row_number}: duplicate container+ExportName pair {export_key}")
                seen_exports.add(export_key)
                level_key = (global_id, level)
                require(level_key not in seen_levels,
                        f"Builder Base row {row_number}: duplicate GlobalID+level pair {level_key}")
                seen_levels.add(level_key)
                source_key = (str(row.get("source_file")), source_row_index)
                require(source_key not in seen_source_rows,
                        f"Builder Base row {row_number}: duplicate source row {source_key}")
                seen_source_rows.add(source_key)

                entity = entity_levels.setdefault(global_id, {
                    "name": entity_name, "levelCount": level_count, "sourceContainer": source_path,
                    "directAnchorRows": 0, "levels": [],
                })
                require(entity["name"] == entity_name and entity["levelCount"] == level_count
                        and entity["sourceContainer"] == source_path,
                        f"Builder Base row {row_number}: entity identity/level/container context changed")
                entity["levels"].append(level)
                if has_direct_global_id:
                    entity["directAnchorRows"] += 1

                evidence = {
                    "globalId": global_id if has_direct_global_id else None,
                    "identityContextStatus": "direct_global_id" if has_direct_global_id else "continuation_row",
                    "anchorGlobalIdContextOnly": global_id,
                    "builderBaseLevel": True,
                    "entityName": entity_name,
                    "tid": row.get("tid") or None,
                    "infoTid": row.get("info_tid") or None,
                    "villageType": village_type,
                    "buildingLevel": level,
                    "buildingLevelCount": level_count,
                    "sourceTable": "logic/buildings",
                    "sourceFile": row.get("source_file"),
                    "sourceRowIndex": source_row_index,
                    "sourceRowKind": row.get("source_row_kind"),
                    "sourceField": "ExportName",
                    "sourceValue": export_name,
                    "referenceOrigin": "builder_base_level_crosswalk",
                    "exportField": "ExportName",
                    "exportName": export_name,
                    "swfPath": source_path,
                    "sourceContainerPath": source_path,
                    "assetdataTable": "assetdata.scindex/movie-clip",
                    "assetdataRowIndex": scindex_row_index,
                    "assetdataKeyHex": source_key_hex,
                    "scindexRowIndex": scindex_row_index,
                    "scindexKeyHex": source_key_hex,
                    "scindexPayloadSizeBytes": payload_size,
                    "scindexPayloadSha256": payload_sha,
                    "storagePath": storage,
                    "storedContainerSizeBytes": stored_size,
                    "storedContainerSha256": stored_sha,
                    "identityBasis": identity_basis,
                }
                grouped.setdefault(storage, {}).setdefault(export_name, []).append(evidence)
    except OSError as exc:
        raise Sc6PreviewError(f"Cannot read Builder Base crosswalk {crosswalk_path}: {exc}") from exc

    require(total_rows == expected_count,
            f"Expected exactly {expected_count} Builder Base primary level rows, found {total_rows}")
    require(len(entity_levels) == expected_entity_count,
            f"Expected exactly {expected_entity_count} Builder Base entities, found {len(entity_levels)}")
    require(len(grouped) == expected_container_count,
            f"Expected exactly {expected_container_count} Builder Base SC containers, found {len(grouped)}")
    for global_id, entity in entity_levels.items():
        levels = sorted(entity["levels"])
        expected_levels = list(range(1, int(entity["levelCount"]) + 1))
        require(levels == expected_levels,
                f"Builder Base {entity['name']} ({global_id}): level coverage is {levels}, expected {expected_levels}")
        require(entity["directAnchorRows"] == 1,
                f"Builder Base {entity['name']} ({global_id}): expected one direct GlobalID anchor row")
    return grouped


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



def load_builder_base_path_candidate_export_candidates(
    crosswalk_path: Path,
    sc_candidates: list[dict[str, Any]],
    *,
    expected_count: int = 51,
    expected_source_pair_count: int = 45,
    expected_container_count: int = 2,
) -> dict[str, dict[str, list[dict[str, Any]]]]:
    """Load alternate-path name candidates without assigning IDs or approving mappings."""
    require(crosswalk_path.is_file(), f"Builder Base path-candidate crosswalk is missing: {crosswalk_path}")
    wanted_assets = {
        str(asset.get("storagePath")): asset
        for asset in sc_candidates
        if isinstance(asset, dict) and asset.get("storagePath")
    }
    grouped: dict[str, dict[str, list[dict[str, Any]]]] = {}
    seen_candidate_pairs: set[tuple[str, str]] = set()
    source_pairs: set[tuple[str, str]] = set()
    row_count = 0

    required_columns = {
        "source_container_path", "export_name", "source_reference_row_count",
        "source_export_fields", "source_row_indices", "global_ids", "entity_names",
        "building_levels", "candidate_swf_path", "candidate_scindex_source_row_index",
        "candidate_scindex_source_key_hex", "candidate_swf_asset_mapping_status",
        "candidate_stored_container_path", "candidate_container_sha256",
        "candidate_path_evidence_matches", "exact_pair_status", "candidate_status",
        "decision_status", "runtime_mapping_status", "asset_role_status",
    }
    try:
        with crosswalk_path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            require(reader.fieldnames is not None and required_columns.issubset(set(reader.fieldnames)),
                    "Builder Base path-candidate crosswalk is missing required columns")
            for row_number, row in enumerate(reader, start=2):
                row_count += 1
                source_container = safe_relative(
                    row.get("source_container_path"), "candidate source container"
                ).as_posix()
                candidate_path = safe_relative(
                    row.get("candidate_swf_path"), "candidate SWF path"
                ).as_posix()
                storage = safe_relative(
                    row.get("candidate_stored_container_path"), "candidate stored container"
                ).as_posix()
                export_name = str(row.get("export_name") or "").strip()

                require(source_container == "sc/buildings2.sc",
                        f"Candidate row {row_number}: unexpected source container {source_container}")
                require(candidate_path in {"sc/buildings.sc", "sc/building_bases.sc"},
                        f"Candidate row {row_number}: unsupported alternate SWF path {candidate_path}")
                require(storage == "attachment-assets/files/" + candidate_path,
                        f"Candidate row {row_number}: stored path differs from candidate SWF path")
                require(storage in wanted_assets,
                        f"Candidate row {row_number}: candidate container is absent from artwork registry")
                require(bool(export_name) and SAFE_NAME_RE.fullmatch(export_name) is not None
                        and export_name not in {".", ".."},
                        f"Candidate row {row_number}: blank or unsafe export name")
                require(row.get("candidate_swf_asset_mapping_status") == "matched_exact",
                        f"Candidate row {row_number}: candidate SCINDEX-to-asset mapping is not exact")
                require(str(row.get("candidate_path_evidence_matches") or "").strip().lower() == "true",
                        f"Candidate row {row_number}: candidate SCINDEX path evidence is not exact")
                require(row.get("exact_pair_status") == "NO_EXACT_PAIR",
                        f"Candidate row {row_number}: alternate-path candidate must remain a non-exact source pair")
                require(row.get("candidate_status") == "FOUND_OTHER_PATH",
                        f"Candidate row {row_number}: unexpected candidate status")
                require(row.get("decision_status") == "UNREVIEWED_DO_NOT_MAP",
                        f"Candidate row {row_number}: candidate has been promoted or review status changed")
                require(row.get("runtime_mapping_status") == "NOT_CREATED"
                        and row.get("asset_role_status") == "UNKNOWN",
                        f"Candidate row {row_number}: runtime or asset-role approval state changed")

                source_row_indices = [
                    item for item in str(row.get("source_row_indices") or "").split(";") if item
                ]
                global_ids = [
                    item for item in str(row.get("global_ids") or "").split(";") if item
                ]
                entity_names = [
                    item for item in str(row.get("entity_names") or "").split(";") if item
                ]
                source_fields = [
                    item for item in str(row.get("source_export_fields") or "").split(";") if item
                ]
                building_levels = [
                    item for item in str(row.get("building_levels") or "").split(";") if item
                ]
                require(source_row_indices and global_ids and entity_names and source_fields,
                        f"Candidate row {row_number}: source provenance is incomplete")
                try:
                    source_ref_count = int(row.get("source_reference_row_count") or "")
                    for value in source_row_indices:
                        int(value)
                    for value in building_levels:
                        int(value)
                    scindex_row_index = int(row.get("candidate_scindex_source_row_index") or "")
                except ValueError as exc:
                    raise Sc6PreviewError(
                        f"Candidate row {row_number}: source context contains an invalid numeric value"
                    ) from exc
                require(source_ref_count > 0 and scindex_row_index >= 0,
                        f"Candidate row {row_number}: source or SCINDEX row count/index is invalid")

                candidate_key = str(row.get("candidate_scindex_source_key_hex") or "").lower()
                require(re.fullmatch(r"[0-9a-f]{32}", candidate_key) is not None,
                        f"Candidate row {row_number}: invalid 128-bit candidate SCINDEX key")
                candidate_sha = str(row.get("candidate_container_sha256") or "").lower()
                require(re.fullmatch(r"[0-9a-f]{64}", candidate_sha) is not None,
                        f"Candidate row {row_number}: invalid candidate container SHA-256")
                asset = wanted_assets[storage]
                require(str(asset.get("sha256") or "").lower() == candidate_sha,
                        f"Candidate row {row_number}: candidate container SHA-256 differs from registry")

                candidate_pair = (storage, export_name)
                require(candidate_pair not in seen_candidate_pairs,
                        f"Candidate row {row_number}: duplicate candidate path/export pair {candidate_pair}")
                seen_candidate_pairs.add(candidate_pair)
                source_pairs.add((source_container, export_name))

                evidence = {
                    "globalId": None,
                    "identityContextStatus": "name_only_alternate_path_candidate",
                    "nameOnlyPathCandidate": True,
                    "candidateSourceGlobalIdsContextOnly": global_ids,
                    "candidateSourceEntityNames": entity_names,
                    "candidateSourceBuildingLevels": building_levels,
                    "candidateSourceRowIndices": source_row_indices,
                    "candidateSourceExportFields": source_fields,
                    "candidateSourceReferenceRowCount": source_ref_count,
                    "sourceContainerPath": source_container,
                    "candidateSwfPath": candidate_path,
                    "candidateScindexSourceRowIndex": scindex_row_index,
                    "candidateScindexSourceKeyHex": candidate_key,
                    "candidatePathEvidenceMatches": True,
                    "candidateSwfAssetMappingStatus": "matched_exact",
                    "exactPairStatus": "NO_EXACT_PAIR",
                    "candidateStatus": "FOUND_OTHER_PATH",
                    "decisionStatus": "UNREVIEWED_DO_NOT_MAP",
                    "runtimeMappingStatus": "NOT_CREATED",
                    "assetRoleStatus": "UNKNOWN",
                    "referenceOrigin": "name_only_alternate_path_candidate",
                    "exportName": export_name,
                    "storagePath": storage,
                    "storedContainerSha256": candidate_sha,
                }
                grouped.setdefault(storage, {}).setdefault(export_name, []).append(evidence)
    except OSError as exc:
        raise Sc6PreviewError(f"Cannot read Builder Base path-candidate crosswalk {crosswalk_path}: {exc}") from exc

    require(row_count == expected_count,
            f"Expected exactly {expected_count} alternate-path candidate records, found {row_count}")
    require(len(source_pairs) == expected_source_pair_count,
            f"Expected exactly {expected_source_pair_count} distinct missing source pairs, found {len(source_pairs)}")
    require(len(grouped) == expected_container_count,
            f"Expected exactly {expected_container_count} candidate SC containers, found {len(grouped)}")
    return grouped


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
    builder_base_level_crosswalk: Path | None = None,
    builder_base_expected_level_count: int = 125,
    builder_base_expected_entity_count: int = 13,
    builder_base_expected_container_count: int = 2,
    builder_base_path_candidate_crosswalk: Path | None = None,
    builder_base_path_candidate_expected_count: int = 51,
    builder_base_path_candidate_expected_source_pair_count: int = 45,
    builder_base_path_candidate_expected_container_count: int = 2,
) -> dict[str, Any]:
    require(not (only_storage_path is not None and all_info_containers),
            "single-container and all-info-container filters cannot be combined")
    require(not (all_info_containers and no_global_id_source_links),
            "info-container and no-GlobalID source-link modes cannot be combined")
    require(not (builder_base_level_crosswalk is not None and (all_info_containers or no_global_id_source_links or only_storage_path is not None)),
            "Builder Base crosswalk mode cannot be combined with other container filters")
    require(not (builder_base_path_candidate_crosswalk is not None and (
        all_info_containers or no_global_id_source_links or only_storage_path is not None
        or builder_base_level_crosswalk is not None
    )), "Builder Base path-candidate mode cannot be combined with other container filters")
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
    if builder_base_path_candidate_crosswalk is not None:
        exports_by_storage = load_builder_base_path_candidate_export_candidates(
            builder_base_path_candidate_crosswalk,
            sc_candidates,
            expected_count=builder_base_path_candidate_expected_count,
            expected_source_pair_count=builder_base_path_candidate_expected_source_pair_count,
            expected_container_count=builder_base_path_candidate_expected_container_count,
        )
        selected_paths = set(exports_by_storage)
        sc_candidates = [
            asset for asset in sc_candidates
            if str(asset.get("storagePath") or "") in selected_paths
        ]
        require(len(sc_candidates) == builder_base_path_candidate_expected_container_count,
                "Builder Base path-candidate containers do not match canonical SC registry assets")
    elif builder_base_level_crosswalk is not None:
        exports_by_storage = load_builder_base_level_export_candidates(
            builder_base_level_crosswalk,
            sc_candidates,
            expected_count=builder_base_expected_level_count,
            expected_entity_count=builder_base_expected_entity_count,
            expected_container_count=builder_base_expected_container_count,
        )
        selected_paths = set(exports_by_storage)
        sc_candidates = [
            asset for asset in sc_candidates
            if str(asset.get("storagePath") or "") in selected_paths
        ]
        require(len(sc_candidates) == builder_base_expected_container_count,
                "Builder Base crosswalk-selected containers do not match canonical SC registry assets")
    elif all_info_containers:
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
        builder_base_export_names = {
            name for name, rows_for_name in requested_exports.items()
            if any(item.get("builderBaseLevel") is True for item in rows_for_name)
        }
        builder_base_continuation_export_names = {
            name for name, rows_for_name in requested_exports.items()
            if any(item.get("builderBaseLevel") is True and item.get("identityContextStatus") == "continuation_row"
                   for item in rows_for_name)
        }
        builder_base_path_candidate_export_names = {
            name for name, rows_for_name in requested_exports.items()
            if any(item.get("nameOnlyPathCandidate") is True for item in rows_for_name)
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
            "requestedBuilderBaseLevelExportCount": len(builder_base_export_names),
            "requestedBuilderBaseContinuationExportCount": len(builder_base_continuation_export_names),
            "requestedBuilderBasePathCandidateExportCount": len(builder_base_path_candidate_export_names),
            "requestedSourceLinkedExportCount": 0 if builder_base_path_candidate_crosswalk is not None else len(requested_exports),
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
            matched_builder_base_names = matched_requested_names & builder_base_export_names
            missing_builder_base_names = builder_base_export_names - matched_requested_names
            matched_builder_base_path_candidate_names = matched_requested_names & builder_base_path_candidate_export_names
            missing_builder_base_path_candidate_names = builder_base_path_candidate_export_names - matched_requested_names
            row["missingDirectGlobalIdExportNames"] = sorted(missing_direct_names)
            row["missingNoGlobalIdSourceExportNames"] = sorted(missing_no_global_id_names)
            row["missingBuilderBaseLevelExportNames"] = sorted(missing_builder_base_names)
            row["missingBuilderBasePathCandidateExportNames"] = sorted(missing_builder_base_path_candidate_names)
            counts["matchedDirectItemExports"] += len(matched_direct_names)
            counts["missingDirectItemExports"] += len(missing_direct_names)
            counts["matchedNoGlobalIdSourceExports"] += len(matched_no_global_id_names)
            counts["missingNoGlobalIdSourceExports"] += len(missing_no_global_id_names)
            counts["matchedBuilderBaseLevelExports"] += len(matched_builder_base_names)
            counts["missingBuilderBaseLevelExports"] += len(missing_builder_base_names)
            counts["matchedBuilderBasePathCandidateExports"] += len(matched_builder_base_path_candidate_names)
            counts["missingBuilderBasePathCandidateExports"] += len(missing_builder_base_path_candidate_names)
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
                "builder-base-path-candidate-crosswalk" if builder_base_path_candidate_crosswalk is not None
                else "builder-base-level-crosswalk" if builder_base_level_crosswalk is not None
                else "info-containers-batch" if all_info_containers
                else "single-container-no-global-id-source-links" if no_global_id_source_links
                else "single-container" if only_storage_path is not None
                else "all-eligible-containers"
            ),
            "storagePath": only_storage_path,
            "builderBaseLevelCrosswalk": str(builder_base_level_crosswalk) if builder_base_level_crosswalk is not None else None,
            "builderBasePathCandidateCrosswalk": str(builder_base_path_candidate_crosswalk) if builder_base_path_candidate_crosswalk is not None else None,
            "storagePathPattern": (
                "attachment-assets/files/sc/info_*.sc" if all_info_containers else None
            ),
            "selectionRequiresDirectGlobalIdExportEvidence": all_info_containers,
            "selectionRequiresExactDirectSourceFieldEvidence": no_global_id_source_links,
            "selectionRequiresExactBuilderBaseLevelCrosswalkEvidence": builder_base_level_crosswalk is not None,
            "selectionRequiresNameOnlyAlternatePathCandidateEvidence": builder_base_path_candidate_crosswalk is not None,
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
            "builderBaseLevelExportCandidateContainers": sum(
                bool(exports_by_storage.get(str(asset.get("storagePath") or "")))
                for asset in sc_candidates
            ) if builder_base_level_crosswalk is not None else 0,
            "requestedBuilderBaseLevelExports": sum(
                len({name for name, rows_for_name in
                     exports_by_storage.get(str(asset.get("storagePath") or ""), {}).items()
                     if any(item.get("builderBaseLevel") is True for item in rows_for_name)})
                for asset in sc_candidates
            ),
            "builderBasePathCandidateExportCandidateContainers": sum(
                bool(exports_by_storage.get(str(asset.get("storagePath") or "")))
                for asset in sc_candidates
            ) if builder_base_path_candidate_crosswalk is not None else 0,
            "requestedBuilderBasePathCandidateExports": sum(
                len({name for name, rows_for_name in
                     exports_by_storage.get(str(asset.get("storagePath") or ""), {}).items()
                     if any(item.get("nameOnlyPathCandidate") is True for item in rows_for_name)})
                for asset in sc_candidates
            ),
            "matchedBuilderBasePathCandidateExports": counts["matchedBuilderBasePathCandidateExports"],
            "missingBuilderBasePathCandidateExports": counts["missingBuilderBasePathCandidateExports"],
            "matchedBuilderBaseLevelExports": counts["matchedBuilderBaseLevelExports"],
            "missingBuilderBaseLevelExports": counts["missingBuilderBaseLevelExports"],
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
                "Builder Base candidate preview mode uses name-only alternate-path candidates solely for visual inspection; globalId remains null, exactPairStatus stays NO_EXACT_PAIR, and no mapping or approval is created."
                if builder_base_path_candidate_crosswalk is not None else
                "Builder Base mode reads only the audited primary-level crosswalk; direct GlobalID is retained only on the source anchor row and continuation rows keep globalId null with anchorGlobalIdContextOnly as context."
                if builder_base_level_crosswalk is not None else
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
    parser.add_argument(
        "--builder-base-level-crosswalk",
        type=Path,
        default=None,
        help="Render all primary Builder Base level exports from an exact audited CSV crosswalk.",
    )
    parser.add_argument(
        "--builder-base-path-candidate-crosswalk",
        type=Path,
        default=None,
        help="Preview unapproved name-only alternate-path candidates without creating exact mappings.",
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
            builder_base_level_crosswalk=args.builder_base_level_crosswalk,
            builder_base_path_candidate_crosswalk=args.builder_base_path_candidate_crosswalk,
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
