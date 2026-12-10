#!/usr/bin/env python3
"""Audit GLB container integrity and exact external dependencies in the APK archive.

This is a structural audit only. It does not decode Supercell SCTX/SC formats,
infer item identity, or claim that a model is render-ready.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import posixpath
import struct
import sys
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import unquote, urlsplit

GLB_MAGIC = b"glTF"
GLB_JSON_CHUNK = 0x4E4F534A
GLB_BIN_CHUNK = 0x004E4942


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SystemExit(f"Missing JSON file: {path}") from error
    except json.JSONDecodeError as error:
        raise SystemExit(f"Invalid JSON in {path}: {error}") from error
    if not isinstance(value, dict):
        raise SystemExit(f"Expected a JSON object in {path}")
    return value


def safe_relative_path(value: str) -> PurePosixPath:
    path = PurePosixPath(str(value).replace("\\", "/"))
    if not value or path.is_absolute() or ".." in path.parts:
        raise ValueError(f"Unsafe relative path: {value!r}")
    return path


def path_inside(root: Path, relative: PurePosixPath) -> Path:
    base = root.resolve()
    candidate = (base / Path(*relative.parts)).resolve()
    try:
        candidate.relative_to(base)
    except ValueError as error:
        raise ValueError(f"Path escapes catalog root: {relative.as_posix()}") from error
    return candidate


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_glb(data: bytes) -> tuple[dict[str, Any] | None, int, dict[str, Any]]:
    """Parse the GLB envelope and distinguish standard JSON from Supercell Odin FLA2.

    Supercell Odin models retain the GLB v2 header but put a FlatBuffer in a
    custom FLA2 chunk instead of a glTF JSON chunk. That payload is preserved
    and hashed here; this tool does not pretend to decode the FlatBuffer.
    """
    if len(data) < 12:
        raise ValueError("GLB header is shorter than 12 bytes")
    magic, version, declared_length = struct.unpack_from("<4sII", data, 0)
    if magic != GLB_MAGIC:
        raise ValueError("Invalid GLB magic; expected glTF")
    if version != 2:
        raise ValueError(f"Unsupported GLB version {version}; expected version 2")
    if declared_length != len(data):
        raise ValueError(
            f"GLB length mismatch: header={declared_length}, actual={len(data)}"
        )

    offset = 12
    json_document: dict[str, Any] | None = None
    bin_length = 0
    chunks: list[dict[str, Any]] = []
    first_chunk_type: bytes | None = None
    has_fla2 = False
    while offset < len(data):
        if offset + 8 > len(data):
            raise ValueError("Truncated GLB chunk header")
        chunk_length = struct.unpack_from("<I", data, offset)[0]
        chunk_type_bytes = data[offset + 4:offset + 8]
        chunk_data_offset = offset + 8
        chunk_end = chunk_data_offset + chunk_length
        if chunk_end > len(data):
            raise ValueError("GLB chunk exceeds declared file length")
        if chunk_length % 4:
            raise ValueError("GLB chunk length is not aligned to a four-byte boundary")
        chunk = data[chunk_data_offset:chunk_end]
        if first_chunk_type is None:
            first_chunk_type = chunk_type_bytes
            if first_chunk_type not in {b"JSON", b"FLA2"}:
                raise ValueError(
                    f"Unsupported first GLB chunk type: {first_chunk_type!r}"
                )
        if chunk_type_bytes == b"JSON":
            if json_document is not None:
                raise ValueError("GLB contains more than one JSON chunk")
            try:
                decoded = json.loads(chunk.rstrip(b"\x00 \t\r\n").decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise ValueError(f"Invalid GLB JSON chunk: {error}") from error
            if not isinstance(decoded, dict):
                raise ValueError("GLB JSON root must be an object")
            json_document = decoded
        elif chunk_type_bytes == b"BIN\x00":
            bin_length += chunk_length
        elif chunk_type_bytes == b"FLA2":
            has_fla2 = True

        if chunk_type_bytes == b"BIN\x00":
            chunk_name = "BIN"
        elif all(32 <= value < 127 for value in chunk_type_bytes):
            chunk_name = chunk_type_bytes.decode("ascii")
        else:
            chunk_name = chunk_type_bytes.hex()
        chunks.append({
            "type": chunk_name,
            "offset": offset,
            "data_offset": chunk_data_offset,
            "length": chunk_length,
            "sha256": sha256_bytes(chunk),
        })
        offset = chunk_end

    if offset != len(data):
        raise ValueError("Unexpected trailing bytes after GLB chunks")

    if json_document is not None:
        asset = json_document.get("asset")
        if not isinstance(asset, dict) or str(asset.get("version", "")) != "2.0":
            raise ValueError("GLB JSON does not declare glTF asset version 2.0")
        format_kind = "supercell_odin_fla2_with_json" if has_fla2 else "standard_gltf_json"
        container_status = "PARSED"
    elif has_fla2 and first_chunk_type == b"FLA2":
        format_kind = "supercell_odin_fla2"
        container_status = "PRESERVED_UNPARSED"
    else:
        raise ValueError("GLB has neither a JSON chunk nor a recognized Supercell FLA2 chunk")

    return json_document, bin_length, {
        "format": format_kind,
        "status": container_status,
        "chunks": chunks,
    }


def resolve_uri(
    uri: str,
    model_relative_path: PurePosixPath,
    catalog_root: Path,
) -> dict[str, Any]:
    parsed = urlsplit(uri)
    if parsed.scheme.lower() == "data":
        return {"status": "embedded_data_uri", "uri": uri}
    if parsed.scheme or parsed.netloc:
        return {"status": "non_local_uri_not_fetched", "uri": uri}
    decoded_path = unquote(parsed.path)
    try:
        rel = safe_relative_path(decoded_path)
    except ValueError:
        return {"status": "unsafe_uri_path", "uri": uri}
    joined = PurePosixPath(
        posixpath.normpath(
            (model_relative_path.parent / rel).as_posix()
        )
    )
    if joined.is_absolute() or ".." in joined.parts:
        return {"status": "unsafe_uri_path", "uri": uri}
    try:
        target = path_inside(catalog_root, joined)
    except ValueError:
        return {"status": "unsafe_uri_path", "uri": uri}
    if not target.is_file():
        return {
            "status": "missing_local_dependency",
            "uri": uri,
            "resolved_path": joined.as_posix(),
        }
    dependency_bytes = target.read_bytes()
    return {
        "status": "resolved_local_dependency",
        "uri": uri,
        "resolved_path": joined.as_posix(),
        "size_bytes": len(dependency_bytes),
        "sha256": sha256_bytes(dependency_bytes),
    }


def collect_dependencies(
    document: dict[str, Any],
    bin_length: int,
    model_relative_path: PurePosixPath,
    catalog_root: Path,
) -> list[dict[str, Any]]:
    dependencies: list[dict[str, Any]] = []

    buffers = document.get("buffers", [])
    if not isinstance(buffers, list):
        raise ValueError("GLB buffers member must be an array")
    for index, buffer in enumerate(buffers):
        if not isinstance(buffer, dict):
            raise ValueError(f"GLB buffer {index} must be an object")
        uri = buffer.get("uri")
        if isinstance(uri, str):
            dependency = resolve_uri(uri, model_relative_path, catalog_root)
            dependency.update({"kind": "buffer", "index": index})
            dependencies.append(dependency)
        else:
            expected = int(buffer.get("byteLength", 0))
            dependencies.append({
                "kind": "buffer",
                "index": index,
                "status": (
                    "embedded_glb_bin_chunk"
                    if bin_length >= expected
                    else "embedded_bin_chunk_too_short"
                ),
                "expected_bytes": expected,
                "bin_chunk_bytes": bin_length,
            })

    images = document.get("images", [])
    if not isinstance(images, list):
        raise ValueError("GLB images member must be an array")
    buffer_views = document.get("bufferViews", [])
    if not isinstance(buffer_views, list):
        raise ValueError("GLB bufferViews member must be an array")
    for index, image in enumerate(images):
        if not isinstance(image, dict):
            raise ValueError(f"GLB image {index} must be an object")
        uri = image.get("uri")
        if isinstance(uri, str):
            dependency = resolve_uri(uri, model_relative_path, catalog_root)
            dependency.update({"kind": "image", "index": index})
            dependencies.append(dependency)
        elif isinstance(image.get("bufferView"), int):
            view_index = image["bufferView"]
            dependencies.append({
                "kind": "image",
                "index": index,
                "status": (
                    "embedded_buffer_view"
                    if 0 <= view_index < len(buffer_views)
                    else "invalid_buffer_view_reference"
                ),
                "buffer_view": view_index,
                "mime_type": image.get("mimeType"),
            })
        else:
            dependencies.append({
                "kind": "image",
                "index": index,
                "status": "image_has_no_uri_or_buffer_view",
            })
    return dependencies


def count_array(document: dict[str, Any], name: str) -> int:
    value = document.get(name, [])
    return len(value) if isinstance(value, list) else -1


def audit_catalog(catalog_root: Path, manifest_path: Path) -> dict[str, Any]:
    root = catalog_root.resolve()
    manifest = read_json(manifest_path)
    stored_directory = safe_relative_path(str(manifest.get("stored_directory", "")))
    stored_root_relative = stored_directory.parent
    assets = manifest.get("assets")
    if not isinstance(assets, list):
        raise SystemExit("3D manifest has no assets array")

    model_entries = [
        entry for entry in assets
        if isinstance(entry, dict)
        and str(entry.get("extension", "")).lower() == ".glb"
    ]
    results: list[dict[str, Any]] = []
    integrity_failures = 0
    parse_failures = 0
    missing_dependencies = 0
    non_local_dependencies = 0

    for entry in model_entries:
        stored_value = str(entry.get("stored_path") or "")
        result: dict[str, Any] = {
            "archive_path": entry.get("archive_path"),
            "stored_path": stored_value,
            "expected_size_bytes": entry.get("size_bytes"),
            "expected_sha256": entry.get("sha256"),
            "integrity_status": "NOT_CHECKED",
            "parse_status": "NOT_CHECKED",
            "dependencies": [],
        }
        try:
            relative = safe_relative_path(stored_value)
            full_relative = stored_root_relative / relative
            file_path = path_inside(root, full_relative)
        except ValueError as error:
            result["integrity_status"] = "UNSAFE_MANIFEST_PATH"
            result["error"] = str(error)
            integrity_failures += 1
            results.append(result)
            continue

        if not file_path.is_file():
            result["integrity_status"] = "MISSING_FILE"
            integrity_failures += 1
            results.append(result)
            continue

        binary = file_path.read_bytes()
        actual_size = len(binary)
        actual_hash = sha256_bytes(binary)
        result["actual_size_bytes"] = actual_size
        result["actual_sha256"] = actual_hash
        expected_size = entry.get("size_bytes")
        expected_hash = str(entry.get("sha256") or "").lower()
        size_ok = expected_size is None or actual_size == int(expected_size)
        hash_ok = not expected_hash or actual_hash == expected_hash
        if size_ok and hash_ok:
            result["integrity_status"] = "VERIFIED"
        else:
            result["integrity_status"] = "SIZE_OR_HASH_MISMATCH"
            result["error"] = {
                "size_matches": size_ok,
                "sha256_matches": hash_ok,
            }
            integrity_failures += 1

        try:
            document, bin_length, container = parse_glb(binary)
            result["container_format"] = container["format"]
            result["chunks"] = container["chunks"]
            result["parse_status"] = container["status"]
            if document is None:
                result["preservation_status"] = "preserved_unparsed"
                result["dependency_inspection_status"] = "not_inspected_custom_flatbuffer"
            else:
                dependencies = collect_dependencies(
                    document, bin_length, full_relative, root
                )
                result["dependencies"] = dependencies
                result["dependency_inspection_status"] = "glb_json_uris_inspected"
                result["structure"] = {
                    "nodes": count_array(document, "nodes"),
                    "meshes": count_array(document, "meshes"),
                    "materials": count_array(document, "materials"),
                    "textures": count_array(document, "textures"),
                    "images": count_array(document, "images"),
                    "animations": count_array(document, "animations"),
                    "skins": count_array(document, "skins"),
                    "scenes": count_array(document, "scenes"),
                    "buffers": count_array(document, "buffers"),
                    "buffer_views": count_array(document, "bufferViews"),
                    "accessors": count_array(document, "accessors"),
                    "extensions_used": document.get("extensionsUsed", []),
                    "extensions_required": document.get("extensionsRequired", []),
                }
                for dependency in dependencies:
                    if dependency["status"] == "missing_local_dependency":
                        missing_dependencies += 1
                    elif dependency["status"] in {
                        "non_local_uri_not_fetched",
                        "unsafe_uri_path",
                        "image_has_no_uri_or_buffer_view",
                        "invalid_buffer_view_reference",
                        "embedded_bin_chunk_too_short",
                    }:
                        non_local_dependencies += 1
        except (ValueError, TypeError, KeyError) as error:
            result["parse_status"] = "FAILED"
            result["error"] = str(error)
            parse_failures += 1
        results.append(result)

    verified = sum(item["integrity_status"] == "VERIFIED" for item in results)
    parsed = sum(item["parse_status"] in {"PARSED", "PRESERVED_UNPARSED"} for item in results)
    standard_json = sum(item.get("container_format") == "standard_gltf_json" for item in results)
    odin_fla2 = sum(item.get("container_format") == "supercell_odin_fla2" for item in results)
    return {
        "schemaVersion": 1,
        "catalog": {
            "gameDataVersion": manifest.get("game_data_version"),
            "sourceApkBuildVersion": manifest.get("source_apk_build_version"),
            "sourceApkSha256": manifest.get("source_apk_sha256"),
        },
        "scope": (
            "GLB v2 envelope, chunk boundaries/hashes, manifest size/SHA-256 and "
            "exact local URI dependency audit when a JSON chunk exists. Supercell "
            "Odin FLA2 FlatBuffers are preserved_unparsed, not decoded. This does "
            "not prove item mapping, Base, SC/SCTX decoding or runtime renderability."
        ),
        "summary": {
            "manifestGlbCount": len(model_entries),
            "integrityVerifiedCount": verified,
            "integrityFailureCount": integrity_failures,
            "containerValidatedCount": parsed,
            "standardGltfJsonParsedCount": standard_json,
            "supercellOdinFla2PreservedCount": odin_fla2,
            "parseFailureCount": parse_failures,
            "missingLocalDependencyCount": missing_dependencies,
            "nonLocalOrInvalidDependencyCount": non_local_dependencies,
            "status": (
                "STRUCTURAL_AUDIT_PASSED"
                if integrity_failures == 0 and parse_failures == 0
                else "PARTIAL"
            ),
        },
        "models": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit APK-derived GLB files and their exact external dependencies."
    )
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument(
        "--manifest",
        type=Path,
        help="3D manifest path; defaults to <catalog-root>/3d-assets/manifest.json",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Output JSON path; defaults to <catalog-root>/3d-assets/gltf-dependency-audit.json",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero when any GLB is missing, hash-invalid or structurally invalid.",
    )
    args = parser.parse_args()
    root = args.catalog_root.resolve()
    manifest_path = args.manifest or root / "3d-assets" / "manifest.json"
    output_path = args.output or root / "3d-assets" / "gltf-dependency-audit.json"

    report = audit_catalog(root, manifest_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    if args.strict and report["summary"]["status"] != "STRUCTURAL_AUDIT_PASSED":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
