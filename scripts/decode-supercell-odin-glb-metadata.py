#!/usr/bin/env python3
"""Decode Supercell Odin FLA2 metadata using an externally pinned decoder checkout.

The upstream decoder is loaded at runtime from a separate checkout. No upstream
source files are copied into this repository, and the original APK binaries are
never modified. This script produces an inventory/dependency report only; it
does not claim that custom materials are renderable in an Android runtime.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import posixpath
import re
import struct
import sys
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import unquote, urlsplit

GLB_MAGIC = b"glTF"
UPSTREAM_REPOSITORY = "https://github.com/Daniil-SV/gltf-Supercell-IO"
UPSTREAM_COMMIT = "b72900106865d0dd3b9f55f1cdd3d7cd9e0106c4"
UPSTREAM_LICENSE = "GPL-3.0"

ODIN_ATTRIBUTE_FORMAT_NAMES = {
    1: "UByte2", 2: "UByte3", 3: "UByte4",
    4: "Byte2", 5: "Byte3", 6: "Byte4",
    7: "UByte2Norm", 8: "UByte3Norm", 9: "UByte4Norm",
    10: "Byte2Norm", 11: "Byte3Norm", 12: "Byte4Norm",
    13: "UShort2", 14: "UShort3", 15: "UShort4",
    16: "Short2", 17: "Short3", 18: "Short4",
    19: "UShort2Norm", 20: "UShort3Norm", 21: "UShort4Norm",
    22: "Short2Norm", 23: "Short3Norm", 24: "Short4Norm",
    25: "Half2", 26: "Half3", 27: "Half4",
    28: "Float", 29: "Float2", 30: "Float3", 31: "Float4",
    32: "Int", 33: "Int2", 34: "Int3", 35: "Int4",
    36: "UInt", 37: "UInt2", 38: "UInt3", 39: "UInt4",
    40: "Int1010102Norm", 41: "UInt1010102Norm",
    100: "Float2x2", 101: "Float3x3", 102: "Float4x4",
}


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SystemExit(f"Missing JSON file: {path}") from error
    except json.JSONDecodeError as error:
        raise SystemExit(f"Invalid JSON in {path}: {error}") from error
    if not isinstance(value, dict):
        raise SystemExit(f"Expected JSON object in {path}")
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


def load_upstream_decoder(decoder_root: Path):
    """Load only the upstream flatbuffer subpackage without importing Blender."""
    package_root = decoder_root.resolve() / "gltf_supercell_io"
    flatbuffer_init = package_root / "com" / "flatbuffer" / "__init__.py"
    if not flatbuffer_init.is_file():
        raise SystemExit(
            f"Pinned decoder checkout is missing {flatbuffer_init}; "
            "expected Daniil-SV/gltf-Supercell-IO"
        )
    # The add-on's top-level package imports Blender. Provide a namespace shell
    # so Python can load the data-only com.flatbuffer subpackage without bpy.
    import types

    root_package = types.ModuleType("gltf_supercell_io")
    root_package.__path__ = [str(package_root)]
    root_package.__package__ = "gltf_supercell_io"
    sys.modules["gltf_supercell_io"] = root_package
    module = importlib.import_module("gltf_supercell_io.com.flatbuffer")
    decoder = getattr(module, "deserialize_glb_json", None)
    if not callable(decoder):
        raise SystemExit("Pinned decoder does not expose deserialize_glb_json")
    return decoder


def parse_glb_chunks(data: bytes) -> dict[str, bytes]:
    if len(data) < 12:
        raise ValueError("GLB header shorter than 12 bytes")
    magic, version, declared_length = struct.unpack_from("<4sII", data, 0)
    if magic != GLB_MAGIC:
        raise ValueError("Invalid GLB magic")
    if version != 2:
        raise ValueError(f"Unsupported GLB version: {version}")
    if declared_length != len(data):
        raise ValueError(
            f"GLB declared size {declared_length} differs from actual {len(data)}"
        )

    offset = 12
    chunks: dict[str, bytes] = {}
    chunk_types: list[str] = []
    while offset < len(data):
        if offset + 8 > len(data):
            raise ValueError("Truncated GLB chunk header")
        length = struct.unpack_from("<I", data, offset)[0]
        chunk_type = data[offset + 4:offset + 8]
        start = offset + 8
        end = start + length
        if end > len(data):
            raise ValueError("GLB chunk exceeds file boundary")
        if length % 4:
            raise ValueError("GLB chunk length is not four-byte aligned")
        if chunk_type == b"BIN\x00":
            name = "BIN"
        elif all(32 <= value < 127 for value in chunk_type):
            name = chunk_type.decode("ascii")
        else:
            name = chunk_type.hex()
        if name in chunks:
            raise ValueError(f"Duplicate GLB chunk: {name}")
        chunks[name] = data[start:end]
        chunk_types.append(name)
        offset = end

    if offset != len(data):
        raise ValueError("Trailing bytes after GLB chunks")
    if not chunk_types or chunk_types[0] != "FLA2":
        raise ValueError(f"Expected FLA2 as first chunk, got {chunk_types[:1]}")
    if len(chunk_types) < 2 or chunk_types[1] != "BIN":
        raise ValueError(f"Expected BIN as second chunk, got {chunk_types}")
    return chunks


def as_objects(value: Any, label: str) -> list[dict[str, Any]]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError(f"Decoded glTF {label} is not an array")
    result = []
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            raise ValueError(f"Decoded glTF {label}[{index}] is not an object")
        result.append(item)
    return result


def safe_name(item: dict[str, Any], index: int) -> str:
    value = item.get("name")
    return str(value) if value not in (None, "") else f"#{index}"


def check_buffer_layout(
    document: dict[str, Any],
    bin_length: int,
) -> dict[str, Any]:
    buffers = as_objects(document.get("buffers"), "buffers")
    views = as_objects(document.get("bufferViews"), "bufferViews")
    errors: list[str] = []
    external_buffers: list[dict[str, Any]] = []
    expected_embedded_bytes = 0

    for index, buffer in enumerate(buffers):
        byte_length = int(buffer.get("byteLength", 0))
        uri = buffer.get("uri")
        if uri:
            external_buffers.append({"index": index, "uri": str(uri), "byteLength": byte_length})
        elif index == 0:
            expected_embedded_bytes = max(expected_embedded_bytes, byte_length)
            if byte_length > bin_length:
                errors.append(
                    f"buffer[{index}] declares {byte_length} bytes but BIN has {bin_length}"
                )
        else:
            errors.append(f"buffer[{index}] has no URI and is not the first embedded buffer")

    view_ranges: list[dict[str, Any]] = []
    for index, view in enumerate(views):
        buffer_index = int(view.get("buffer", 0))
        offset = int(view.get("byteOffset", 0))
        length = int(view.get("byteLength", 0))
        end = offset + length
        if buffer_index < 0 or buffer_index >= len(buffers):
            errors.append(f"bufferView[{index}] references invalid buffer {buffer_index}")
        elif buffer_index == 0 and not buffers[buffer_index].get("uri") and end > bin_length:
            errors.append(
                f"bufferView[{index}] range {offset}:{end} exceeds embedded BIN length {bin_length}"
            )
        view_ranges.append({
            "index": index,
            "buffer": buffer_index,
            "byteOffset": offset,
            "byteLength": length,
            "endOffset": end,
        })

    return {
        "bufferCount": len(buffers),
        "bufferViewCount": len(views),
        "binChunkBytes": bin_length,
        "expectedEmbeddedBufferBytes": expected_embedded_bytes,
        "externalBuffers": external_buffers,
        "viewRanges": view_ranges,
        "errors": errors,
        "status": "VALID" if not errors else "INVALID",
    }


def resolve_exact_uri(
    uri: str,
    model_relative: PurePosixPath,
    catalog_root: Path,
) -> dict[str, Any]:
    parsed = urlsplit(uri)
    if parsed.scheme.lower() == "data":
        return {"uri": uri, "status": "embedded_data_uri"}
    if parsed.scheme or parsed.netloc:
        return {"uri": uri, "status": "remote_uri_not_fetched"}
    decoded = unquote(parsed.path)
    try:
        rel = safe_relative_path(decoded)
    except ValueError:
        return {"uri": uri, "status": "unsafe_uri_path"}
    joined = PurePosixPath(posixpath.normpath((model_relative.parent / rel).as_posix()))
    if joined.is_absolute() or ".." in joined.parts:
        return {"uri": uri, "status": "unsafe_uri_path"}
    try:
        target = path_inside(catalog_root, joined)
    except ValueError:
        return {"uri": uri, "status": "unsafe_uri_path"}
    if not target.is_file():
        return {
            "uri": uri,
            "status": "missing_exact_local_uri",
            "resolvedPath": joined.as_posix(),
        }
    binary = target.read_bytes()
    return {
        "uri": uri,
        "status": "resolved_exact_local_uri",
        "resolvedPath": joined.as_posix(),
        "sizeBytes": len(binary),
        "sha256": sha256_bytes(binary),
    }


def collect_model_metadata(
    document: dict[str, Any],
    bin_length: int,
    model_relative: PurePosixPath,
    catalog_root: Path,
) -> dict[str, Any]:
    asset = document.get("asset")
    if not isinstance(asset, dict):
        raise ValueError("Decoded FLA2 document has no asset object")
    version = str(asset.get("version") or "")
    if version != "2.0":
        raise ValueError(f"Decoded glTF asset version must be 2.0, got {version!r}")

    accessors = as_objects(document.get("accessors"), "accessors")
    animations = as_objects(document.get("animations"), "animations")
    buffers = as_objects(document.get("buffers"), "buffers")
    buffer_views = as_objects(document.get("bufferViews"), "bufferViews")
    cameras = as_objects(document.get("cameras"), "cameras")
    images = as_objects(document.get("images"), "images")
    materials = as_objects(document.get("materials"), "materials")
    meshes = as_objects(document.get("meshes"), "meshes")
    nodes = as_objects(document.get("nodes"), "nodes")
    samplers = as_objects(document.get("samplers"), "samplers")
    scenes = as_objects(document.get("scenes"), "scenes")
    skins = as_objects(document.get("skins"), "skins")
    textures = as_objects(document.get("textures"), "textures")

    root_extensions = document.get("extensions")
    if not isinstance(root_extensions, dict):
        root_extensions = {}
    odin_extension = root_extensions.get("SC_odin_format")
    if not isinstance(odin_extension, dict):
        odin_extension = {}
    mesh_data_infos_raw = odin_extension.get("meshDataInfos")
    mesh_data_infos = mesh_data_infos_raw if isinstance(mesh_data_infos_raw, list) else []
    odin_materials = odin_extension.get("materials")
    if not isinstance(odin_materials, list):
        odin_materials = []
    odin_animation = odin_extension.get("animation")
    root_buffer_view_index = odin_extension.get("bufferView")

    odin_mesh_data_info_records: list[dict[str, Any]] = []
    odin_validation_errors: list[str] = []
    vertex_descriptor_count = 0
    vertex_attribute_count = 0
    for info_index, info in enumerate(mesh_data_infos):
        if not isinstance(info, dict):
            odin_validation_errors.append(f"meshDataInfos[{info_index}] is not an object")
            continue
        vertex_descriptors = info.get("vertexDescriptors")
        if not isinstance(vertex_descriptors, list):
            vertex_descriptors = []
        descriptor_records = []
        vertex_descriptor_count += len(vertex_descriptors)
        for descriptor_index, descriptor in enumerate(vertex_descriptors):
            if not isinstance(descriptor, dict):
                odin_validation_errors.append(
                    f"meshDataInfos[{info_index}].vertexDescriptors[{descriptor_index}] is not an object"
                )
                continue
            stride = int(descriptor.get("stride", 0) or 0)
            descriptor_offset = int(descriptor.get("offset", 0) or 0)
            attributes = descriptor.get("attributes")
            if not isinstance(attributes, list):
                attributes = []
            vertex_attribute_count += len(attributes)
            descriptor_status = "NOT_BOUNDS_CHECKED"
            root_view = (
                buffer_views[root_buffer_view_index]
                if isinstance(root_buffer_view_index, int)
                and 0 <= root_buffer_view_index < len(buffer_views)
                else None
            )
            root_view_length = (
                int(root_view.get("byteLength", 0) or 0)
                if isinstance(root_view, dict) else None
            )
            if stride <= 0 and attributes:
                odin_validation_errors.append(
                    f"meshDataInfos[{info_index}].vertexDescriptors[{descriptor_index}] has non-positive stride"
                )
                descriptor_status = "INVALID_STRIDE"
            elif descriptor_offset < 0:
                odin_validation_errors.append(
                    f"meshDataInfos[{info_index}].vertexDescriptors[{descriptor_index}] has negative offset"
                )
                descriptor_status = "INVALID_OFFSET"
            elif root_view_length is not None:
                if descriptor_offset + stride > root_view_length:
                    odin_validation_errors.append(
                        f"meshDataInfos[{info_index}].vertexDescriptors[{descriptor_index}] first vertex range exceeds root bufferView"
                    )
                    descriptor_status = "OUT_OF_BUFFER_VIEW"
                else:
                    descriptor_status = "FIRST_VERTEX_WITHIN_BUFFER_VIEW"
            attribute_records = []
            for attribute_index, attribute in enumerate(attributes):
                if not isinstance(attribute, dict):
                    odin_validation_errors.append(
                        f"meshDataInfos[{info_index}].vertexDescriptors[{descriptor_index}].attributes[{attribute_index}] is not an object"
                    )
                    continue
                attribute_offset = int(attribute.get("offset", 0) or 0)
                if attribute_offset < 0 or (stride > 0 and attribute_offset >= stride):
                    odin_validation_errors.append(
                        f"meshDataInfos[{info_index}].vertexDescriptors[{descriptor_index}].attributes[{attribute_index}] offset is outside stride"
                    )
                attribute_records.append({
                    "name": attribute.get("name"),
                    "format": attribute.get("format"),
                    "formatName": ODIN_ATTRIBUTE_FORMAT_NAMES.get(attribute.get("format")),
                    "index": attribute.get("index"),
                    "offset": attribute_offset,
                })
            descriptor_records.append({
                "descriptorIndex": descriptor_index,
                "offset": descriptor_offset,
                "stride": stride,
                "firstVertexRangeStatus": descriptor_status,
                "rootBufferViewLength": root_view_length,
                "attributes": attribute_records,
            })
        odin_mesh_data_info_records.append({
            "index": info_index,
            "vertexDescriptorCount": len(vertex_descriptors),
            "vertexDescriptors": descriptor_records,
        })

    if root_buffer_view_index is not None:
        if not isinstance(root_buffer_view_index, int) or not (0 <= root_buffer_view_index < len(buffer_views)):
            odin_validation_errors.append(
                f"root Odin bufferView index {root_buffer_view_index!r} is out of range"
            )
        else:
            root_view_for_validation = buffer_views[root_buffer_view_index]
            view_buffer_index = int(root_view_for_validation.get("buffer", 0) or 0)
            view_offset = int(root_view_for_validation.get("byteOffset", 0) or 0)
            view_length = int(root_view_for_validation.get("byteLength", 0) or 0)
            if view_buffer_index < 0 or view_buffer_index >= len(buffers):
                odin_validation_errors.append(
                    f"root Odin bufferView references invalid buffer {view_buffer_index}"
                )
            elif view_buffer_index == 0 and not buffers[view_buffer_index].get("uri"):
                if view_offset < 0 or view_length < 0 or view_offset + view_length > bin_length:
                    odin_validation_errors.append(
                        f"root Odin bufferView range {view_offset}:{view_offset + view_length} exceeds BIN chunk length {bin_length}"
                    )
    elif mesh_data_infos:
        odin_validation_errors.append("meshDataInfos exists but root Odin bufferView is missing")

    primitive_records: list[dict[str, Any]] = []
    primitive_count = 0
    odin_primitive_reference_count = 0
    odin_primitive_reference_errors = 0
    mesh_info_indexes_by_mesh: dict[int, list[int]] = {}
    for mesh_index, mesh in enumerate(meshes):
        primitives = as_objects(mesh.get("primitives"), f"meshes[{mesh_index}].primitives")
        primitive_count += len(primitives)
        mesh_info_indexes_by_mesh[mesh_index] = []
        for primitive_index, primitive in enumerate(primitives):
            attrs = primitive.get("attributes")
            if not isinstance(attrs, dict):
                attrs = {}
            primitive_extensions = primitive.get("extensions")
            if not isinstance(primitive_extensions, dict):
                primitive_extensions = {}
            primitive_odin = primitive_extensions.get("SC_odin_format")
            if not isinstance(primitive_odin, dict):
                primitive_odin = {}
            mesh_info_index = primitive_odin.get("meshDataInfoIndex")
            reference_status = "NO_ODIN_MESH_INFO_REFERENCE"
            if mesh_info_index is not None:
                odin_primitive_reference_count += 1
                if isinstance(mesh_info_index, int) and 0 <= mesh_info_index < len(mesh_data_infos):
                    reference_status = "EXACT_MESH_DATA_INFO_INDEX"
                    mesh_info_indexes_by_mesh[mesh_index].append(mesh_info_index)
                else:
                    reference_status = "INVALID_MESH_DATA_INFO_INDEX"
                    odin_primitive_reference_errors += 1
                    odin_validation_errors.append(
                        f"mesh[{mesh_index}].primitive[{primitive_index}] references invalid meshDataInfoIndex {mesh_info_index!r}"
                    )
            primitive_records.append({
                "meshIndex": mesh_index,
                "meshName": safe_name(mesh, mesh_index),
                "primitiveIndex": primitive_index,
                "materialIndex": primitive.get("material"),
                "indexAccessor": primitive.get("indices"),
                "mode": primitive.get("mode", 4),
                "attributes": sorted(str(key) for key in attrs.keys()),
                "targetsPresent": primitive.get("targets") is not None,
                "odinExtensionKeys": sorted(str(key) for key in primitive_odin.keys()),
                "meshDataInfoIndex": mesh_info_index,
                "meshDataInfoReferenceStatus": reference_status,
            })

    image_records: list[dict[str, Any]] = []
    uri_dependencies: list[dict[str, Any]] = []
    for index, image in enumerate(images):
        record = {
            "index": index,
            "name": safe_name(image, index),
            "mimeType": image.get("mimeType"),
            "bufferView": image.get("bufferView"),
            "uri": image.get("uri"),
        }
        if isinstance(image.get("uri"), str):
            dependency = resolve_exact_uri(image["uri"], model_relative, catalog_root)
            dependency["kind"] = "image"
            dependency["index"] = index
            uri_dependencies.append(dependency)
        image_records.append(record)

    buffer_records: list[dict[str, Any]] = []
    for index, buffer in enumerate(buffers):
        record = {
            "index": index,
            "name": safe_name(buffer, index),
            "byteLength": buffer.get("byteLength"),
            "uri": buffer.get("uri"),
        }
        if isinstance(buffer.get("uri"), str):
            dependency = resolve_exact_uri(buffer["uri"], model_relative, catalog_root)
            dependency["kind"] = "buffer"
            dependency["index"] = index
            uri_dependencies.append(dependency)
        buffer_records.append(record)

    extension_values = {
        "extensionsUsed": document.get("extensionsUsed", []),
        "extensionsRequired": document.get("extensionsRequired", []),
    }
    for key, value in extension_values.items():
        if not isinstance(value, list):
            raise ValueError(f"{key} must be an array")
        extension_values[key] = [str(v) for v in value]

    texture_records = [
        {
            "index": index,
            "name": safe_name(texture, index),
            "sampler": texture.get("sampler"),
            "source": texture.get("source"),
            "extensionKeys": sorted((texture.get("extensions") or {}).keys())
            if isinstance(texture.get("extensions"), dict) else [],
        }
        for index, texture in enumerate(textures)
    ]
    material_records = [
        {
            "index": index,
            "name": safe_name(material, index),
            "extensionKeys": sorted((material.get("extensions") or {}).keys())
            if isinstance(material.get("extensions"), dict) else [],
            "extrasKeys": sorted((material.get("extras") or {}).keys())
            if isinstance(material.get("extras"), dict) else [],
        }
        for index, material in enumerate(materials)
    ]
    node_records = []
    for index, node in enumerate(nodes):
        node_extensions = node.get("extensions")
        if not isinstance(node_extensions, dict):
            node_extensions = {}
        node_odin = node_extensions.get("SC_odin_format")
        if not isinstance(node_odin, dict):
            node_odin = {}
        node_records.append({
            "index": index,
            "name": safe_name(node, index),
            "mesh": node.get("mesh"),
            "skin": node.get("skin"),
            "camera": node.get("camera"),
            "children": node.get("children") or [],
            "odinParent": node_odin.get("parent"),
            "odinExtensionKeys": sorted(str(key) for key in node_odin.keys()),
        })
    animation_records = [
        {
            "index": index,
            "name": safe_name(animation, index),
            "channelCount": len(as_objects(animation.get("channels"), f"animations[{index}].channels")),
            "samplerCount": len(as_objects(animation.get("samplers"), f"animations[{index}].samplers")),
        }
        for index, animation in enumerate(animations)
    ]
    skin_records = [
        {
            "index": index,
            "name": safe_name(skin, index),
            "jointCount": len(skin.get("joints") or []),
            "skeleton": skin.get("skeleton"),
            "inverseBindMatrices": skin.get("inverseBindMatrices"),
        }
        for index, skin in enumerate(skins)
    ]

    buffer_layout = check_buffer_layout(document, bin_length)
    return {
        "asset": {
            "version": version,
            "minVersion": asset.get("minVersion"),
            "generator": asset.get("generator"),
            "copyright": asset.get("copyright"),
        },
        "scene": document.get("scene"),
        "counts": {
            "accessors": len(accessors),
            "animations": len(animations),
            "buffers": len(buffers),
            "bufferViews": len(buffer_views),
            "cameras": len(cameras),
            "images": len(images),
            "materials": len(materials),
            "meshes": len(meshes),
            "primitives": primitive_count,
            "nodes": len(nodes),
            "samplers": len(samplers),
            "scenes": len(scenes),
            "skins": len(skins),
            "textures": len(textures),
        },
        "extensions": extension_values,
        "odin": {
            "rootExtensionKeys": sorted(str(key) for key in root_extensions.keys()),
            "extensionKeys": sorted(str(key) for key in odin_extension.keys()),
            "bufferViewIndex": root_buffer_view_index,
            "bufferView": (
                {
                    "index": root_buffer_view_index,
                    "byteOffset": buffer_views[root_buffer_view_index].get("byteOffset", 0),
                    "byteLength": buffer_views[root_buffer_view_index].get("byteLength"),
                    "buffer": buffer_views[root_buffer_view_index].get("buffer", 0),
                }
                if isinstance(root_buffer_view_index, int)
                and 0 <= root_buffer_view_index < len(buffer_views)
                else None
            ),
            "meshDataInfoCount": len(mesh_data_infos),
            "vertexDescriptorCount": vertex_descriptor_count,
            "vertexAttributeCount": vertex_attribute_count,
            "meshDataInfos": odin_mesh_data_info_records,
            "primitiveMeshDataInfoReferenceCount": odin_primitive_reference_count,
            "invalidPrimitiveMeshDataInfoReferenceCount": odin_primitive_reference_errors,
            "materialCount": len(odin_materials),
            "materials": [
                {
                    "index": index,
                    "name": material.get("name"),
                    "shader": material.get("shader"),
                    "blendMode": material.get("blendMode"),
                    "constantsType": type(material.get("constants")).__name__,
                    "constantCount": (
                        len(material.get("constants"))
                        if isinstance(material.get("constants"), (dict, list, tuple)) else 0
                    ),
                    "constantKeys": sorted(str(key) for key in material.get("constants", {}).keys())
                    if isinstance(material.get("constants"), dict) else [],
                    "constantNames": [
                        str(value.get("name"))
                        for value in (material.get("constants") or [])
                        if isinstance(value, dict) and value.get("name") is not None
                    ] if isinstance(material.get("constants"), list) else [],
                    "variablesType": type(material.get("variables")).__name__,
                    "variableCount": len(material.get("variables") or [])
                    if isinstance(material.get("variables"), (list, dict)) else 0,
                    "variableNames": (
                        [str(variable.get("name")) for variable in material.get("variables", [])
                         if isinstance(variable, dict) and variable.get("name") is not None]
                        if isinstance(material.get("variables"), list)
                        else sorted(str(key) for key in material.get("variables", {}).keys())
                        if isinstance(material.get("variables"), dict)
                        else []
                    ),
                }
                for index, material in enumerate(odin_materials)
                if isinstance(material, dict)
            ],
            "materialKeys": sorted(str(key) for key in odin_materials[0].keys())
            if odin_materials and isinstance(odin_materials[0], dict) else [],
            "animationPresent": odin_animation is not None,
            "animationKeys": sorted(str(key) for key in odin_animation.keys())
            if isinstance(odin_animation, dict) else [],
            "animationSummary": (
                {
                    "firstFrame": odin_animation.get("firstFrame"),
                    "lastFrame": odin_animation.get("lastFrame"),
                    "frameRate": odin_animation.get("frameRate"),
                    "keyframeCount": odin_animation.get("keyframeCount"),
                    "packedValueType": type(odin_animation.get("packed")).__name__,
                    "packedKeys": sorted(str(key) for key in odin_animation.get("packed", {}).keys())
                    if isinstance(odin_animation.get("packed"), dict) else [],
                    "packedStride": odin_animation.get("packed", {}).get("stride")
                    if isinstance(odin_animation.get("packed"), dict) else None,
                    "packedNodeCount": len(odin_animation.get("packed", {}).get("nodes") or [])
                    if isinstance(odin_animation.get("packed"), dict)
                    and isinstance(odin_animation.get("packed", {}).get("nodes"), list) else 0,
                    "packedNodeSamples": [
                        {
                            "dataSize": node.get("dataSize"),
                            "flags": node.get("flags"),
                            "frameCount": node.get("frameCount"),
                            "nodeIndex": node.get("nodeIndex"),
                        }
                        for node in (odin_animation.get("packed", {}).get("nodes") or [])[:5]
                        if isinstance(node, dict)
                    ] if isinstance(odin_animation.get("packed"), dict) else [],
                    "packedItemCount": (
                        len(odin_animation.get("packed"))
                        if isinstance(odin_animation.get("packed"), (list, tuple, bytes, bytearray))
                        else None
                    ),
                    "packedSha256": (
                        sha256_bytes(bytes(odin_animation.get("packed")))
                        if isinstance(odin_animation.get("packed"), (list, tuple, bytes, bytearray))
                        and all(isinstance(value, int) and 0 <= value <= 255 for value in odin_animation.get("packed"))
                        else None
                    ),
                }
                if isinstance(odin_animation, dict) else None
            ),
            "validationErrors": odin_validation_errors,
            "status": "VALID" if not odin_validation_errors else "INVALID",
        },
        "bufferLayout": buffer_layout,
        "buffers": buffer_records,
        "images": image_records,
        "textures": texture_records,
        "materials": material_records,
        "meshes": [
            {
                "index": i,
                "name": safe_name(mesh, i),
                "primitiveCount": len(as_objects(mesh.get("primitives"), f"meshes[{i}].primitives")),
                "meshDataInfoIndexes": mesh_info_indexes_by_mesh.get(i, []),
            }
            for i, mesh in enumerate(meshes)
        ],
        "primitives": primitive_records,
        "nodes": node_records,
        "animations": animation_records,
        "skins": skin_records,
        "uriDependencies": uri_dependencies,
    }


def build_report(
    catalog_root: Path,
    manifest_path: Path,
    decode_fla2,
) -> dict[str, Any]:
    root = catalog_root.resolve()
    manifest = read_json(manifest_path)
    stored_directory = safe_relative_path(str(manifest.get("stored_directory") or ""))
    stored_root_relative = stored_directory.parent
    assets = manifest.get("assets")
    if not isinstance(assets, list):
        raise SystemExit("3D manifest has no assets array")

    glb_entries = [
        entry for entry in assets
        if isinstance(entry, dict)
        and str(entry.get("extension", "")).lower() == ".glb"
    ]
    models: list[dict[str, Any]] = []
    failure_count = 0
    integrity_failure_count = 0
    buffer_layout_failure_count = 0
    external_uri_count = 0
    unresolved_uri_count = 0
    totals: dict[str, int] = {
        key: 0 for key in (
            "accessors", "animations", "buffers", "bufferViews", "cameras",
            "images", "materials", "meshes", "primitives", "nodes",
            "samplers", "scenes", "skins", "textures",
            "odinMeshDataInfos", "odinVertexDescriptors", "odinVertexAttributes",
            "odinMaterialRecords", "odinModelsWithAnimation",
            "odinPrimitiveMeshDataInfoReferences", "odinInvalidPrimitiveReferences",
        )
    }
    odin_validation_failure_count = 0
    odin_vertex_format_counts: dict[str, int] = {}
    odin_vertex_attribute_type_counts: dict[str, int] = {}
    odin_shader_counts: dict[str, int] = {}
    odin_animation_keyframe_total = 0
    odin_animation_node_total = 0

    for entry in glb_entries:
        stored_value = str(entry.get("stored_path") or "")
        model: dict[str, Any] = {
            "archivePath": entry.get("archive_path"),
            "storedPath": stored_value,
            "manifestSizeBytes": entry.get("size_bytes"),
            "manifestSha256": entry.get("sha256"),
            "integrityStatus": "NOT_CHECKED",
            "decodeStatus": "NOT_CHECKED",
        }
        try:
            relative = safe_relative_path(stored_value)
            full_relative = stored_root_relative / relative
            file_path = path_inside(root, full_relative)
        except ValueError as error:
            model["integrityStatus"] = "UNSAFE_MANIFEST_PATH"
            model["error"] = str(error)
            failure_count += 1
            integrity_failure_count += 1
            models.append(model)
            continue

        if not file_path.is_file():
            model["integrityStatus"] = "MISSING_FILE"
            failure_count += 1
            integrity_failure_count += 1
            models.append(model)
            continue

        binary = file_path.read_bytes()
        actual_hash = sha256_bytes(binary)
        expected_size = entry.get("size_bytes")
        expected_hash = str(entry.get("sha256") or "").lower()
        size_ok = expected_size is None or len(binary) == int(expected_size)
        hash_ok = not expected_hash or actual_hash == expected_hash
        model["actualSizeBytes"] = len(binary)
        model["actualSha256"] = actual_hash
        if size_ok and hash_ok:
            model["integrityStatus"] = "VERIFIED"
        else:
            model["integrityStatus"] = "SIZE_OR_HASH_MISMATCH"
            model["error"] = {"sizeMatches": size_ok, "sha256Matches": hash_ok}
            integrity_failure_count += 1
            failure_count += 1
            models.append(model)
            continue

        try:
            chunks = parse_glb_chunks(binary)
            model["chunkHashes"] = {
                name: {"sizeBytes": len(payload), "sha256": sha256_bytes(payload)}
                for name, payload in chunks.items()
            }
            document = decode_fla2(chunks["FLA2"])
            if not isinstance(document, dict):
                raise ValueError("FLA2 decoder did not return a JSON object")
            metadata = collect_model_metadata(
                document,
                len(chunks["BIN"]),
                full_relative,
                root,
            )
            model["decodeStatus"] = "DECODED_METADATA"
            model["metadata"] = metadata
            if metadata["bufferLayout"]["status"] != "VALID":
                buffer_layout_failure_count += 1
            for key, value in metadata["counts"].items():
                totals[key] = totals.get(key, 0) + int(value)
            odin = metadata["odin"]
            totals["odinMeshDataInfos"] += int(odin["meshDataInfoCount"])
            totals["odinVertexDescriptors"] += int(odin["vertexDescriptorCount"])
            totals["odinVertexAttributes"] += int(odin["vertexAttributeCount"])
            totals["odinMaterialRecords"] += int(odin["materialCount"])
            totals["odinModelsWithAnimation"] += int(bool(odin["animationPresent"]))
            totals["odinPrimitiveMeshDataInfoReferences"] += int(odin["primitiveMeshDataInfoReferenceCount"])
            totals["odinInvalidPrimitiveReferences"] += int(odin["invalidPrimitiveMeshDataInfoReferenceCount"])
            if odin["status"] != "VALID":
                odin_validation_failure_count += 1
            for info in odin["meshDataInfos"]:
                for descriptor in info["vertexDescriptors"]:
                    for attribute in descriptor["attributes"]:
                        format_name = attribute.get("formatName") or f"UNKNOWN_{attribute.get('format')}"
                        attribute_name = str(attribute.get("name") or "UNKNOWN")
                        odin_vertex_format_counts[format_name] = odin_vertex_format_counts.get(format_name, 0) + 1
                        odin_vertex_attribute_type_counts[attribute_name] = odin_vertex_attribute_type_counts.get(attribute_name, 0) + 1
            for material in odin["materials"]:
                shader = str(material.get("shader") or "UNKNOWN")
                odin_shader_counts[shader] = odin_shader_counts.get(shader, 0) + 1
            animation_summary = odin.get("animationSummary")
            if isinstance(animation_summary, dict):
                odin_animation_keyframe_total += int(animation_summary.get("keyframeCount") or 0)
                odin_animation_node_total += int(animation_summary.get("packedNodeCount") or 0)
            for dependency in metadata["uriDependencies"]:
                external_uri_count += 1
                if dependency["status"] not in {
                    "embedded_data_uri", "resolved_exact_local_uri"
                }:
                    unresolved_uri_count += 1
        except Exception as error:
            model["decodeStatus"] = "FAILED"
            model["error"] = f"{type(error).__name__}: {error}"
            failure_count += 1
        models.append(model)

    decoded_count = sum(
        model["decodeStatus"] == "DECODED_METADATA" for model in models
    )
    return {
        "schemaVersion": 1,
        "catalog": {
            "gameDataVersion": manifest.get("game_data_version"),
            "sourceApkBuildVersion": manifest.get("source_apk_build_version"),
            "sourceApkSha256": manifest.get("source_apk_sha256"),
        },
        "decoder": {
            "repository": UPSTREAM_REPOSITORY,
            "commit": UPSTREAM_COMMIT,
            "license": UPSTREAM_LICENSE,
            "integration": "transient CI checkout; source not vendored in this repository",
        },
        "scope": (
            "FLA2 FlatBuffer metadata decode and exact URI/buffer-layout audit. "
            "Original GLB files are unchanged. This is not an Android render test "
            "and does not establish item/Base/level artwork mappings."
        ),
        "summary": {
            "manifestGlbCount": len(glb_entries),
            "integrityVerifiedCount": sum(
                model["integrityStatus"] == "VERIFIED" for model in models
            ),
            "decodedMetadataCount": decoded_count,
            "decodeFailureCount": sum(
                model["decodeStatus"] == "FAILED" for model in models
            ),
            "integrityFailureCount": integrity_failure_count,
            "bufferLayoutFailureCount": buffer_layout_failure_count,
            "odinValidationFailureCount": odin_validation_failure_count,
            "externalUriCount": external_uri_count,
            "unresolvedOrRemoteUriCount": unresolved_uri_count,
            "odinVertexFormatCounts": dict(sorted(odin_vertex_format_counts.items())),
            "odinVertexAttributeTypeCounts": dict(sorted(odin_vertex_attribute_type_counts.items())),
            "odinShaderCounts": dict(sorted(odin_shader_counts.items())),
            "odinAnimationKeyframeTotal": odin_animation_keyframe_total,
            "odinAnimationPackedNodeTotal": odin_animation_node_total,
            "totals": totals,
            "status": (
                "DECODED_METADATA"
                if decoded_count == len(glb_entries)
                and not integrity_failure_count
                and not buffer_layout_failure_count
                and not odin_validation_failure_count
                else "PARTIAL"
            ),
        },
        "models": models,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Decode APK-derived Supercell Odin FLA2 metadata without modifying source GLB files."
    )
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--decoder-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    root = args.catalog_root.resolve()
    manifest = args.manifest or root / "3d-assets" / "manifest.json"
    output = args.output or root / "3d-assets" / "odin-model-decode-report.json"
    decode_fla2 = load_upstream_decoder(args.decoder_root)

    report = build_report(root, manifest, decode_fla2)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    if args.strict and report["summary"]["status"] != "DECODED_METADATA":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
