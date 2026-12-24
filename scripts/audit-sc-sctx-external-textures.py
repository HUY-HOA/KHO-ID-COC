#!/usr/bin/env python3
"""Trace exact external SCTX sidecar references from every APK SC attachment.

The audit reads each canonical .sc file, checks its manifest size/SHA-256,
classifies its header, and parses SC v6 Texture records. Both highres and
lowres external_texture fields are examined. A sidecar is linked only when
the exact resolved storage path exists in the attachment manifest and its
integrity matches the existing full SCTX audit. No basename or fuzzy matching
is performed. No source bytes, registries, artwork mappings or approvals are
modified.
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import importlib.util
import json
import os
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from typing import Any, Callable


SC_VERSION_AUDITOR = Path(__file__).resolve().with_name("audit-sc-container-versions.py")
SC_EXTENSIONS = {".sc"}
SCTX_EXTENSION = ".sctx"
TEXTURE_QUALITIES = ("highres", "lowres")


class ScSctxAuditError(RuntimeError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ScSctxAuditError(message)


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ScSctxAuditError(f"Cannot read valid JSON {path}: {exc}") from exc
    require(isinstance(value, dict), f"Expected a JSON object: {path}")
    return value


def load_header_auditor():
    spec = importlib.util.spec_from_file_location(
        "audit_sc_headers_for_sctx_dependency_scan", SC_VERSION_AUDITOR
    )
    require(spec is not None and spec.loader is not None,
            "Cannot load scripts/audit-sc-container-versions.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_sc_document_loader() -> tuple[Callable[[Path], Any], Any]:
    """Load the pinned SC-Studio document reader without starting a renderer."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(["apk-sc-sctx-dependency-audit"])
    app.setQuitOnLastWindowClosed(False)
    from sc_studio.document import Document
    return Document.load, app


def safe_file(root: Path, storage_path: Any, label: str) -> Path:
    raw = str(storage_path or "")
    relative = PurePosixPath(raw.replace("\\", "/"))
    require(
        bool(raw)
        and not relative.is_absolute()
        and not re.match(r"^[A-Za-z]:/", raw.replace("\\", "/"))
        and ".." not in relative.parts,
        f"{label}: unsafe relative path {raw!r}",
    )
    path = (root / Path(*relative.parts)).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError as exc:
        raise ScSctxAuditError(f"{label}: path escapes catalog root: {raw}") from exc
    require(path.is_file(), f"{label}: file does not exist: {raw}")
    return path


def load_asset_indexes(catalog_root: Path) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
    dict[str, dict[str, Any]],
    dict[str, dict[str, Any]],
    dict[str, Any],
]:
    manifest = read_json(catalog_root / "attachment-assets/manifest.json")
    assets = manifest.get("assets")
    require(isinstance(assets, list), "Attachment manifest has no assets array")

    sc_assets = []
    sctx_assets = []
    sctx_by_storage: dict[str, dict[str, Any]] = {}
    all_by_storage: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(assets):
        require(isinstance(item, dict), f"attachment manifest assets[{index}] is not an object")
        storage = str(item.get("stored_path") or "")
        asset_path = str(item.get("asset_path") or "")
        extension = str(item.get("extension") or PurePosixPath(asset_path).suffix).lower()
        if storage:
            require(storage not in all_by_storage, f"Duplicate attachment storage path: {storage}")
            all_by_storage[storage] = item
        if extension == ".sc":
            require(storage and asset_path.endswith(".sc"),
                    f"Malformed SC attachment manifest row: {item}")
            sc_assets.append(item)
        elif extension == ".sctx":
            require(storage and asset_path.endswith(".sctx"),
                    f"Malformed SCTX attachment manifest row: {item}")
            sctx_assets.append(item)
            sctx_by_storage[storage] = item

    audit = read_json(catalog_root / "attachment-assets/sctx-audit-report.json")
    models = audit.get("models")
    require(isinstance(models, list), "SCTX structural audit has no models array")
    sctx_audit_by_storage: dict[str, dict[str, Any]] = {}
    for item in models:
        if not isinstance(item, dict):
            continue
        storage = str(item.get("storedPath") or "")
        if storage:
            require(storage not in sctx_audit_by_storage,
                    f"Duplicate SCTX structural audit storage path: {storage}")
            sctx_audit_by_storage[storage] = item

    return sc_assets, sctx_assets, sctx_by_storage, sctx_audit_by_storage, audit


def exact_external_sctx_reference(
    *,
    catalog_root: Path,
    sc_path: Path,
    source_storage_path: str,
    texture_index: int,
    quality: str,
    external_value: Any,
    sctx_by_storage: dict[str, dict[str, Any]],
    sctx_audit_by_storage: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    external = str(external_value or "")
    result: dict[str, Any] = {
        "sourceContainer": source_storage_path,
        "textureIndex": texture_index,
        "quality": quality,
        "externalTexture": external,
        "extension": PurePosixPath(external.replace("\\", "/")).suffix.lower(),
        "resolutionStatus": "UNRESOLVED",
        "storagePath": None,
    }
    relative = PurePosixPath(external.replace("\\", "/"))
    if (
        not external
        or relative.is_absolute()
        or re.match(r"^[A-Za-z]:/", external.replace("\\", "/"))
        or ".." in relative.parts
    ):
        result["resolutionStatus"] = "UNSAFE_EXTERNAL_PATH"
        return result

    if result["extension"] != SCTX_EXTENSION:
        result["resolutionStatus"] = "NOT_SCTX_EXTERNAL_TEXTURE"
        return result

    resolved = (sc_path.parent / Path(*relative.parts)).resolve()
    try:
        resolved.relative_to(catalog_root.resolve())
    except ValueError:
        result["resolutionStatus"] = "PATH_ESCAPES_CATALOG"
        return result
    storage = resolved.relative_to(catalog_root.resolve()).as_posix()
    result["storagePath"] = storage

    asset = sctx_by_storage.get(storage)
    if asset is None:
        result["resolutionStatus"] = (
            "FILE_MISSING" if not resolved.is_file()
            else "NOT_IN_ATTACHMENT_SCTX_MANIFEST"
        )
        return result
    if not resolved.is_file():
        result["resolutionStatus"] = "FILE_MISSING"
        return result

    audit = sctx_audit_by_storage.get(storage)
    if audit is None:
        result["resolutionStatus"] = "NO_SCTX_AUDIT_RECORD"
        return result

    expected_size = int(asset.get("size_bytes") or -1)
    expected_sha = str(asset.get("sha256") or "").lower()
    actual_audit_size = int(audit.get("actualSizeBytes") or -1)
    actual_audit_sha = str(audit.get("actualSha256") or "").lower()
    stat_size = resolved.stat().st_size
    if (
        audit.get("integrityStatus") != "VERIFIED"
        or expected_size != actual_audit_size
        or expected_sha != actual_audit_sha
        or expected_size != stat_size
    ):
        result["resolutionStatus"] = "SCTX_INTEGRITY_NOT_VERIFIED"
        return result

    result.update({
        "resolutionStatus": "EXACT_SCTX_PATH_AND_INTEGRITY_VERIFIED",
        "sizeBytes": expected_size,
        "sha256": expected_sha,
        "sctxParseStatus": audit.get("parseStatus"),
        "sctxPayloadStatus": (
            (audit.get("metadata") or {}).get("texturePayload", {}).get("status")
        ),
    })
    return result


def extract_external_texture_values(texture_rows: Any) -> list[tuple[int, str, str]]:
    if not isinstance(texture_rows, list):
        return []
    references: list[tuple[int, str, str]] = []
    for index, texture in enumerate(texture_rows):
        if not isinstance(texture, dict):
            continue
        for quality in TEXTURE_QUALITIES:
            variant = texture.get(quality)
            if not isinstance(variant, dict):
                continue
            external = variant.get("external_texture")
            if isinstance(external, str) and external.strip():
                references.append((index, quality, external.strip()))
    return references


def extract_textures_table_from_payload(
    payload: bytes,
    resources_offset: int,
    decode_table: Callable[[bytes, str], dict[str, Any]],
) -> dict[str, Any]:
    """Decode only the SC Textures chunk while preserving/skipping DataStorage.

    The chunk layout is length-prefixed. The DataStorage bytes are intentionally
    not decoded: newer producers can append fields unknown to the pinned editor.
    The exact resources_offset from the file Header must land immediately after
    the DataStorage chunk before the remaining chunk sequence is traversed.
    """
    if len(payload) < 4:
        raise ValueError("SC payload is too short to contain DataStorage length")
    data_storage_length = struct.unpack_from("<I", payload, 0)[0]
    cursor = 4 + data_storage_length
    if cursor > len(payload):
        raise ValueError("DataStorage chunk extends beyond the SC payload")
    if cursor != resources_offset:
        raise ValueError(
            f"DataStorage chunk ends at {cursor}, Header resources_offset is {resources_offset}"
        )

    chunk_names = (
        "ExportNames",
        "TextFields",
        "Shapes",
        "MovieClips",
        "MovieClipModifiers",
        "Textures",
    )
    for name in chunk_names:
        if cursor + 4 > len(payload):
            raise ValueError(f"SC payload is truncated before {name} chunk")
        chunk_length = struct.unpack_from("<I", payload, cursor)[0]
        chunk_start = cursor + 4
        chunk_end = chunk_start + chunk_length
        if chunk_end > len(payload):
            raise ValueError(f"{name} chunk extends beyond the SC payload")
        if name == "Textures":
            decoded = decode_table(payload[chunk_start:chunk_end], "Textures")
            if not isinstance(decoded, dict):
                raise ValueError("Textures chunk did not decode to a table object")
            return decoded
        cursor = chunk_end

    raise ValueError("Textures chunk was not found in the SC payload")


def load_sc_v6_textures_table_only(sc_path: Path) -> dict[str, Any]:
    """Read only SC v6 Header + Textures, without decoding DataStorage or edits."""
    try:
        from sc_studio.flatcodec import decode
        import zstandard
    except ImportError as exc:
        raise RuntimeError("SC-Studio flatcodec and zstandard are required for texture-only fallback") from exc

    data = sc_path.read_bytes()
    if len(data) < 12 or data[:2] != b"SC":
        raise ValueError("Invalid SC file header for texture-only fallback")
    version = struct.unpack_from("<I", data, 2)[0]
    if version != 6:
        raise ValueError(f"Texture-only fallback supports SC v6 only, got v{version}")

    descriptor_size = struct.unpack_from("<I", data, 8)[0]
    descriptor_start = 12
    descriptor_end = descriptor_start + descriptor_size
    if descriptor_size <= 0 or descriptor_end > len(data):
        raise ValueError("Invalid SC v6 Header descriptor range")
    header = decode(data[descriptor_start:descriptor_end], "Header")
    if not isinstance(header, dict):
        raise ValueError("SC Header did not decode to a table object")

    compressed_size = int(header.get("compressed_size") or len(data) - descriptor_end)
    if compressed_size <= 0 or compressed_size > len(data) - descriptor_end:
        raise ValueError("SC compressed payload range is invalid")
    payload = data[descriptor_end:descriptor_end + compressed_size]
    if payload.startswith(b"\x28\xb5\x2f\xfd"):
        payload = zstandard.ZstdDecompressor().decompress(
            payload, max_output_size=1024 * 1024 * 1024
        )
    else:
        raise ValueError("SC v6 payload is not the expected Zstandard frame")

    resources_offset = int(header.get("resources_offset") or 0)
    return extract_textures_table_from_payload(payload, resources_offset, decode)


def audit_sc_containers(
    catalog_root: Path,
    *,
    document_loader: Callable[[Path], Any] | None = None,
    header_auditor: Any | None = None,
) -> dict[str, Any]:
    root = catalog_root.resolve()
    sc_assets, sctx_assets, sctx_by_storage, sctx_audit_by_storage, sctx_audit = load_asset_indexes(root)
    require(sc_assets, "No .sc attachment containers found")
    require(sctx_assets, "No .sctx attachment sidecars found")

    if header_auditor is None:
        header_auditor = load_header_auditor()
    app = None
    if document_loader is None:
        document_loader, app = load_sc_document_loader()

    references: list[dict[str, Any]] = []
    non_sctx_references: list[dict[str, Any]] = []
    containers: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()
    refs_by_sctx: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for asset in sorted(sc_assets, key=lambda row: str(row.get("stored_path") or "")):
        storage = str(asset["stored_path"])
        sc_path = safe_file(root, storage, "SC attachment")
        raw = sc_path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        size = len(raw)
        manifest_size = int(asset.get("size_bytes") or -1)
        manifest_sha = str(asset.get("sha256") or "").lower()
        integrity_ok = size == manifest_size and digest == manifest_sha
        if integrity_ok:
            counts["scIntegrityVerifiedCount"] += 1
        else:
            counts["scIntegrityFailureCount"] += 1

        header = header_auditor.parse_sc_header(raw)
        version = header.get("version")
        if header.get("formatStatus") == "SC_V5_CANDIDATE":
            counts["scV5HeaderCount"] += 1
        elif header.get("formatStatus") == "SC_V6_CANDIDATE":
            counts["scV6HeaderCount"] += 1
        else:
            counts["scOtherOrInvalidHeaderCount"] += 1

        container: dict[str, Any] = {
            "storagePath": storage,
            "assetPath": asset.get("asset_path"),
            "archivePath": asset.get("archive_path"),
            "sizeBytes": size,
            "sha256": digest,
            "integrityStatus": "VERIFIED" if integrity_ok else "SIZE_OR_SHA256_MISMATCH",
            "headerVersion": version,
            "headerStatus": header.get("formatStatus"),
            "descriptorSizeBytes": header.get("descriptorSizeBytes"),
            "parseStatus": "NOT_RUN",
            "textureRecordCount": 0,
            "externalTextureReferenceCount": 0,
            "externalSctxReferenceCount": 0,
            "verifiedSctxReferenceCount": 0,
            "unresolvedSctxReferenceCount": 0,
            "nonSctxExternalReferenceCount": 0,
        }

        if version != 6 or header.get("formatStatus") != "SC_V6_CANDIDATE":
            container["parseStatus"] = "SKIPPED_NON_V6_OR_INVALID_HEADER"
            counts["scParseSkippedNonV6OrInvalidCount"] += 1
            containers.append(container)
            continue

        doc = None
        try:
            try:
                doc = document_loader(sc_path)
                if int(getattr(doc, "version", -1)) != 6:
                    raise ValueError(
                        f"SC-Studio reported version {getattr(doc, 'version', None)}, expected 6"
                    )
                tables = getattr(doc, "tables", {})
                texture_table = tables.get("Textures", {}) if isinstance(tables, dict) else {}
                texture_rows = (
                    texture_table.get("textures", [])
                    if isinstance(texture_table, dict) else []
                )
                if not isinstance(texture_rows, list):
                    raise ValueError("SC Textures table does not contain a textures array")
                container["parseStatus"] = "OK"
                container["parseMode"] = "FULL_SC_STUDIO_DOCUMENT"
                counts["scV6ParsedCount"] += 1
            except ValueError as exc:
                # A newer DataStorage schema can block SC-Studio's full document
                # load even when the file header and Textures chunk remain valid.
                # Skip that one unknown chunk and decode Textures only; never edit
                # or round-trip the unsupported fields.
                if "DataStorage contains newer unknown fields" not in str(exc):
                    raise
                texture_table = load_sc_v6_textures_table_only(sc_path)
                texture_rows = texture_table.get("textures", [])
                if not isinstance(texture_rows, list):
                    raise ValueError("Texture-only fallback returned no textures array")
                container["parseStatus"] = "OK_TEXTURES_TABLE_FALLBACK"
                container["parseMode"] = "HEADER_AND_TEXTURES_ONLY_DATASTORAGE_SKIPPED"
                container["fallbackReason"] = str(exc)
                counts["scV6TexturesOnlyFallbackCount"] += 1

            container["textureRecordCount"] = len(texture_rows)
            counts["scTextureRecordCount"] += len(texture_rows)

            for texture_index, quality, external in extract_external_texture_values(texture_rows):
                container["externalTextureReferenceCount"] += 1
                reference = exact_external_sctx_reference(
                    catalog_root=root,
                    sc_path=sc_path,
                    source_storage_path=storage,
                    texture_index=texture_index,
                    quality=quality,
                    external_value=external,
                    sctx_by_storage=sctx_by_storage,
                    sctx_audit_by_storage=sctx_audit_by_storage,
                )
                if reference["extension"] == SCTX_EXTENSION:
                    container["externalSctxReferenceCount"] += 1
                    references.append(reference)
                    if reference["resolutionStatus"] == "EXACT_SCTX_PATH_AND_INTEGRITY_VERIFIED":
                        container["verifiedSctxReferenceCount"] += 1
                        refs_by_sctx[str(reference["storagePath"])].append(reference)
                    else:
                        container["unresolvedSctxReferenceCount"] += 1
                else:
                    container["nonSctxExternalReferenceCount"] += 1
                    non_sctx_references.append({
                        "sourceContainer": storage,
                        "textureIndex": texture_index,
                        "quality": quality,
                        "externalTexture": external,
                        "extension": reference["extension"],
                        "resolutionStatus": reference["resolutionStatus"],
                    })
        except Exception as exc:
            container["parseStatus"] = "SC_V6_PARSE_FAILED"
            container["parseError"] = f"{type(exc).__name__}: {exc}"
            counts["scV6ParseFailureCount"] += 1
        finally:
            doc = None
            del raw
            gc.collect()
        containers.append(container)

    sctx_asset_rows = []
    for asset in sorted(sctx_assets, key=lambda row: str(row.get("stored_path") or "")):
        storage = str(asset["stored_path"])
        integrity = sctx_audit_by_storage.get(storage)
        refs = refs_by_sctx.get(storage, [])
        sctx_asset_rows.append({
            "storagePath": storage,
            "assetPath": asset.get("asset_path"),
            "sizeBytes": asset.get("size_bytes"),
            "sha256": asset.get("sha256"),
            "sctxIntegrityStatus": integrity.get("integrityStatus") if integrity else "NO_AUDIT_RECORD",
            "exactScReferenceCount": len(refs),
            "referencingContainers": sorted({row["sourceContainer"] for row in refs}),
            "referenceStatus": "REFERENCED_BY_SC_TEXTURE_TABLE" if refs else "NO_EXACT_SC_TEXTURE_TABLE_REFERENCE",
        })

    sctx_integrity_verified = sum(
        1 for item in sctx_asset_rows if item["sctxIntegrityStatus"] == "VERIFIED"
    )
    sctx_integrity_mismatch = len(sctx_asset_rows) - sctx_integrity_verified
    unique_referenced = len(refs_by_sctx)
    reference_status_counts = Counter(row["resolutionStatus"] for row in references)
    parsed_containers = sum(row["parseStatus"] == "OK" for row in containers)
    header_classified = sum(row["headerStatus"] in {
        "SC_V5_CANDIDATE", "SC_V6_CANDIDATE", "SC_VERSION_IDENTIFIED",
        "TRUNCATED_HEADER", "INVALID_MAGIC", "INVALID_DESCRIPTOR_RANGE"
    } for row in containers)

    summary = {
        "scCandidates": len(sc_assets),
        "scIntegrityVerifiedCount": counts["scIntegrityVerifiedCount"],
        "scIntegrityFailureCount": counts["scIntegrityFailureCount"],
        "scHeaderClassifiedCount": header_classified,
        "scV5HeaderCount": counts["scV5HeaderCount"],
        "scV6HeaderCount": counts["scV6HeaderCount"],
        "scOtherOrInvalidHeaderCount": counts["scOtherOrInvalidHeaderCount"],
        "scV6ParsedCount": counts["scV6ParsedCount"],
        "scV6TexturesOnlyFallbackCount": counts["scV6TexturesOnlyFallbackCount"],
        "scV6ParseFailureCount": counts["scV6ParseFailureCount"],
        "scParseSkippedNonV6OrInvalidCount": counts["scParseSkippedNonV6OrInvalidCount"],
        "scTextureRecordCount": counts["scTextureRecordCount"],
        "sctxCandidates": len(sctx_assets),
        "sctxIntegrityVerifiedByPriorAuditCount": sctx_integrity_verified,
        "sctxIntegrityAuditMismatchCount": sctx_integrity_mismatch,
        "externalTextureReferenceRows": sum(row["externalTextureReferenceCount"] for row in containers),
        "externalSctxReferenceRows": len(references),
        "exactVerifiedSctxReferenceRows": reference_status_counts["EXACT_SCTX_PATH_AND_INTEGRITY_VERIFIED"],
        "unresolvedSctxReferenceRows": len(references) - reference_status_counts["EXACT_SCTX_PATH_AND_INTEGRITY_VERIFIED"],
        "uniqueSctxSidecarPathsReferenced": unique_referenced,
        "uniqueSctxSidecarPathsUnreferenced": len(sctx_assets) - unique_referenced,
        "containersWithExternalSctxReferences": sum(row["externalSctxReferenceCount"] > 0 for row in containers),
        "containersWithNoExternalSctxReferences": sum(row["externalSctxReferenceCount"] == 0 for row in containers),
        "nonSctxExternalReferenceRows": len(non_sctx_references),
        "sourceBytesModified": False,
        "artworkMappingsCreated": 0,
        "runtimeApprovalsChanged": 0,
    }

    return {
        "schemaVersion": 1,
        "reportType": "apk-sc-container-external-sctx-dependency-audit",
        "catalog": {
            "gameDataVersion": "19.32.2",
            "sourceApkBuildVersion": "19.32.4",
            "sourceApkSha256": "99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0",
        },
        "scope": (
            "All canonical .sc attachment containers. SC v6 Texture highres and "
            "lowres external_texture references are checked against exact resolved "
            "attachment SCTX storage paths and the existing SCTX structural/integrity "
            "audit. This is a container-to-sidecar dependency crosswalk, not an "
            "item-artwork mapping or runtime approval."
        ),
        "matchingPolicy": (
            "Exact relative path resolution from the SC container directory, followed "
            "by exact storagePath lookup in attachment-assets/manifest.json. No "
            "basename, substring, fuzzy, case-folded or visual-similarity matching. "
            "SC v6 files are parsed fully where supported. If only DataStorage contains newer unknown fields, the read-only fallback skips that entire length-delimited chunk and decodes the Textures chunk only; unknown fields are never rewritten. Other headers are classified and preserved."
        ),
        "summary": summary,
        "containers": containers,
        "sctxReferences": references,
        "nonSctxExternalReferences": non_sctx_references,
        "sctxAssets": sctx_asset_rows,
        "unreferencedSctxPaths": [
            row for row in sctx_asset_rows if row["exactScReferenceCount"] == 0
        ],
        "unresolvedSctxReferences": [
            row for row in references
            if row["resolutionStatus"] != "EXACT_SCTX_PATH_AND_INTEGRITY_VERIFIED"
        ],
        "sctxIntegrityAuditSummary": sctx_audit.get("summary", {}),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    try:
        report = audit_sc_containers(args.catalog_root)
    except ScSctxAuditError as exc:
        print(f"SC/SCTX DEPENDENCY AUDIT FAILED: {exc}", file=sys.stderr)
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))

    if args.strict:
        summary = report["summary"]
        if summary["scCandidates"] != 341 or summary["sctxCandidates"] != 781:
            raise SystemExit("Unexpected attachment SC/SCTX inventory counts")
        if summary["scIntegrityVerifiedCount"] != 341 or summary["scIntegrityFailureCount"] != 0:
            raise SystemExit("Not every SC source binary passed size and SHA-256 verification")
        if summary["scHeaderClassifiedCount"] != 341:
            raise SystemExit("SC header classification did not account for every SC file")
        if summary["sctxIntegrityVerifiedByPriorAuditCount"] != 781:
            raise SystemExit("Not every SCTX sidecar is covered by the prior integrity audit")
        if summary["sctxIntegrityAuditMismatchCount"] != 0:
            raise SystemExit("The prior SCTX integrity audit disagrees with the attachment manifest")
        if summary["exactVerifiedSctxReferenceRows"] + summary["unresolvedSctxReferenceRows"] != summary["externalSctxReferenceRows"]:
            raise SystemExit("SCTX reference status totals are inconsistent")
        if summary["sourceBytesModified"] or summary["artworkMappingsCreated"] != 0 or summary["runtimeApprovalsChanged"] != 0:
            raise SystemExit("Read-only audit modified source or mapping approval state")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
