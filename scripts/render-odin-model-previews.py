#!/usr/bin/env python3
"""Render integrity-checked APK-derived Supercell Odin geometry previews in Blender.

This is a preview-only workflow. It never edits source GLB/SCTX payloads,
canonical artwork approvals, or item-to-artwork mappings. Only exact direct
GlobalID -> logic/skins Geometry references are considered.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.util
import json
import os
import sys
import traceback
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from types import ModuleType
from typing import Any

DEPENDENCY_FIELDS = ("Texture", "NormalMap", "MaterialMap", "EmissionMap")
STORED_STATUS = "STORED_SIZE_SHA256_VERIFIED"


class PreviewError(RuntimeError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise PreviewError(message)


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PreviewError(f"Cannot read valid JSON {path}: {exc}") from exc
    require(isinstance(value, dict), f"Expected JSON object: {path}")
    return value


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def safe_catalog_path(root: Path, storage_path: str) -> Path:
    raw = str(storage_path or "").replace("\\", "/")
    relative = PurePosixPath(raw)
    require(bool(raw) and not relative.is_absolute() and ".." not in relative.parts,
            f"Unsafe catalog storage path: {raw!r}")
    candidate = (root / Path(*relative.parts)).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as exc:
        raise PreviewError(f"Catalog path escapes version root: {raw}") from exc
    return candidate


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_linked_binary(root: Path, reference: dict[str, Any]) -> dict[str, Any]:
    storage_path = str(reference.get("storagePath") or "")
    result = {
        "sourceField": reference.get("sourceField"),
        "sourceValue": reference.get("sourceValue"),
        "storagePath": storage_path or None,
        "assetUuid": reference.get("assetUuid"),
        "binaryStatus": reference.get("binaryStatus"),
        "verificationStatus": "METADATA_ONLY",
        "actualSizeBytes": None,
        "actualSha256": None,
    }
    if reference.get("binaryStatus") != STORED_STATUS or not storage_path:
        return result
    path = safe_catalog_path(root, storage_path)
    if not path.is_file():
        result["verificationStatus"] = "MISSING_FILE"
        return result
    actual_size = path.stat().st_size
    actual_sha = sha256_file(path)
    expected_size = reference.get("manifestSizeBytes")
    expected_sha = str(reference.get("manifestSha256") or "").lower()
    if expected_size is not None and actual_size != int(expected_size):
        raise PreviewError(
            f"Size mismatch for {storage_path}: expected {expected_size}, got {actual_size}"
        )
    if expected_sha and actual_sha != expected_sha:
        raise PreviewError(f"SHA-256 mismatch for {storage_path}")
    result.update({
        "verificationStatus": "STORED_SIZE_SHA256_VERIFIED",
        "actualSizeBytes": actual_size,
        "actualSha256": actual_sha,
    })
    return result


def validate_catalog_provenance(
    catalog_root: Path,
    odin_report: dict[str, Any],
    logic_links: dict[str, Any],
) -> dict[str, str]:
    """Bind both generated reports to the active APK pointer and exact 3D manifest."""
    try:
        repository_root = catalog_root.parents[2]
    except IndexError as exc:
        raise PreviewError("Catalog root must be data/generated/<fingerprint>") from exc
    latest = read_json(repository_root / "data/latest.json")
    active = latest.get("active_catalog") or {}
    expected_version = str(active.get("game_data_version") or "")
    expected_build = str(active.get("source_apk_build_version") or "")
    expected_apk_sha = str(active.get("source_apk_sha256") or "").lower()
    require(expected_version and expected_build and expected_apk_sha,
            "data/latest.json is missing active APK provenance")
    require(catalog_root.name == expected_version,
            f"Catalog path fingerprint {catalog_root.name} differs from active fingerprint {expected_version}")

    link_catalog = logic_links.get("catalog") or {}
    require(str(link_catalog.get("gameDataVersion") or "") == expected_version,
            f"Fingerprint mismatch: active {expected_version}, logic links {link_catalog.get('gameDataVersion')}")
    require(str(link_catalog.get("sourceApkBuildVersion") or "") == expected_build,
            "Logic 3D links belong to a different APK build")
    require(str(link_catalog.get("sourceApkSha256") or "").lower() == expected_apk_sha,
            "Logic 3D links belong to a different source APK SHA-256")

    manifest = read_json(catalog_root / "3d-assets/manifest.json")
    manifest_models: dict[str, tuple[int, str]] = {}
    for asset in manifest.get("assets", []):
        stored = str(asset.get("stored_path") or "").replace("\\", "/")
        if not stored.lower().endswith(".glb"):
            continue
        key = "3d-assets/" + stored
        require(key not in manifest_models, f"Duplicate GLB path in 3D manifest: {key}")
        manifest_models[key] = (
            int(asset.get("size_bytes") or 0),
            str(asset.get("sha256") or "").lower(),
        )

    report_models: dict[str, tuple[int, str]] = {}
    for model in odin_report.get("models", []):
        stored = str(model.get("storedPath") or "").replace("\\", "/")
        if not stored:
            continue
        key = "3d-assets/" + stored
        require(key not in report_models, f"Duplicate model path in Odin report: {key}")
        report_models[key] = (
            int(model.get("manifestSizeBytes") or 0),
            str(model.get("manifestSha256") or "").lower(),
        )

    require(bool(manifest_models), "3D manifest contains no GLB models")
    require(set(report_models) == set(manifest_models),
            "Odin report GLB path inventory differs from the active 3D manifest")
    for path, expected in manifest_models.items():
        require(report_models[path] == expected,
                f"Odin report size/SHA-256 differs from active 3D manifest: {path}")

    return {
        "gameDataVersion": expected_version,
        "sourceApkBuildVersion": expected_build,
        "sourceApkSha256": expected_apk_sha,
        "verifiedGlbCount": str(len(manifest_models)),
    }


def build_candidates(
    catalog_root: Path,
    odin_report: dict[str, Any],
    logic_links: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    provenance = validate_catalog_provenance(catalog_root, odin_report, logic_links)

    models_by_storage = {
        "3d-assets/" + str(model.get("storedPath") or "").replace("\\", "/"): model
        for model in odin_report.get("models", [])
        if model.get("storedPath")
    }
    row_groups: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for reference in logic_links.get("references", []):
        if reference.get("identityStatus") != "DIRECT_GLOBAL_ID":
            continue
        global_id = str(reference.get("globalId") or "")
        if not global_id:
            continue
        try:
            row_index = int(reference.get("sourceRowIndex"))
        except (TypeError, ValueError):
            continue
        row_groups[(global_id, row_index)].append(reference)

    by_geometry: dict[str, dict[str, Any]] = {}
    counts: Counter[str] = Counter()
    for (global_id, row_index), references in sorted(row_groups.items()):
        geometry_refs = [ref for ref in references if ref.get("sourceField") == "Geometry"]
        if not geometry_refs:
            continue
        for geometry in geometry_refs:
            counts["directGeometryReferences"] += 1
            if geometry.get("binaryStatus") != STORED_STATUS:
                counts["geometryMetadataOnly"] += 1
                continue
            storage_path = str(geometry.get("storagePath") or "")
            model_key = storage_path
            model = models_by_storage.get(model_key)
            if model is None:
                counts["geometryMissingOdinReport"] += 1
                continue
            odin = model.get("metadata", {}).get("odin", {})
            mesh_info_count = int(odin.get("meshDataInfoCount") or 0)
            if mesh_info_count <= 0:
                counts["geometryWithoutMeshDataInfo"] += 1
                continue

            binary = verify_linked_binary(catalog_root, geometry)
            require(binary["verificationStatus"] == STORED_STATUS,
                    f"Geometry binary is not stored/verified: {storage_path}")

            candidate = by_geometry.setdefault(storage_path, {
                "storagePath": storage_path,
                "archivePath": model.get("archivePath"),
                "assetUuid": geometry.get("assetUuid"),
                "sizeBytes": binary["actualSizeBytes"],
                "sha256": binary["actualSha256"],
                "odinMeshDataInfoCount": mesh_info_count,
                "odinMaterialCount": int(odin.get("materialCount") or 0),
                "metadataPrimitiveCount": int(model.get("metadata", {}).get("counts", {}).get("primitives") or 0),
                "globalIds": [],
                "sourceRows": [],
                "linkedDependencies": [],
                "renderStatus": "PENDING",
            })
            if global_id not in candidate["globalIds"]:
                candidate["globalIds"].append(global_id)

            row_record = {
                "globalId": global_id,
                "entityName": geometry.get("entityName"),
                "tid": geometry.get("tid"),
                "sourceTable": geometry.get("sourceTable"),
                "sourceFile": geometry.get("sourceFile"),
                "sourceRowIndex": row_index,
                "dependencies": [],
            }
            for dependency in references:
                field = str(dependency.get("sourceField") or "")
                if field not in DEPENDENCY_FIELDS:
                    continue
                verified = verify_linked_binary(catalog_root, dependency)
                row_record["dependencies"].append(verified)
            candidate["sourceRows"].append(row_record)

    candidates = list(by_geometry.values())
    for candidate in candidates:
        candidate["globalIds"] = sorted(candidate["globalIds"], key=lambda value: (len(value), value))
        unique: dict[tuple[str, str | None], dict[str, Any]] = {}
        for row in candidate["sourceRows"]:
            for dependency in row["dependencies"]:
                key = (str(dependency.get("sourceField")), dependency.get("storagePath"))
                unique[key] = dependency
        candidate["linkedDependencies"] = list(unique.values())
        candidate["dependencyCounts"] = dict(Counter(
            str(item["verificationStatus"]) for item in candidate["linkedDependencies"]
        ))
        candidate["sourceRows"].sort(key=lambda row: (row["globalId"], row["sourceRowIndex"]))

    candidates.sort(key=lambda row: row["storagePath"])
    summary = {
        "catalogProvenance": provenance,
        "directGeometryReferences": counts["directGeometryReferences"],
        "geometryMetadataOnly": counts["geometryMetadataOnly"],
        "geometryMissingOdinReport": counts["geometryMissingOdinReport"],
        "geometryWithoutMeshDataInfo": counts["geometryWithoutMeshDataInfo"],
        "uniqueStoredGeometryModels": len(candidates),
        "uniqueGlobalIds": len({gid for candidate in candidates for gid in candidate["globalIds"]}),
        "sourceRows": sum(len(candidate["sourceRows"]) for candidate in candidates),
    }
    return candidates, summary


def load_sctx_preview_decoder(catalog_root: Path):
    """Load the archive's pinned SCTX parser and ASTC mip-zero decoder."""
    source = Path(__file__).resolve().with_name("build-sctx-contact-sheets.py")
    spec = importlib.util.spec_from_file_location("coc_sctx_preview_helper", source)
    require(spec is not None and spec.loader is not None,
            f"Cannot load archive SCTX preview helper: {source}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    audit = module.load_sctx_audit_module()
    astc = module.load_astc_decoder()
    decoded: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []

    def decode_sctx(path: Path):
        target = Path(path)
        try:
            raw = target.read_bytes()
            image, evidence = module.decode_sctx_mip0(
                raw,
                parser=audit.parse_sctx,
                astc_decoder=astc,
                zstd_decompressor=audit.decompress_zstd,
            )
            decoded.append({
                "path": str(target.resolve()),
                "width": image.width,
                "height": image.height,
                "pixelFormat": evidence.get("pixelFormatName"),
                "sha256": hashlib.sha256(raw).hexdigest(),
            })
            return image.tobytes(), image.width, image.height
        except Exception as exc:
            failures.append({
                "path": str(target),
                "error": f"{type(exc).__name__}: {exc}",
            })
            raise

    return decode_sctx, decoded, failures


def install_offline_neko_api_stubs() -> None:
    """Satisfy optional add-on imports without installing or calling its network client."""
    package = ModuleType("neko_web_api_client")
    package.__path__ = []

    class Client:
        def __init__(self, *args, **kwargs):
            self.disabled = True

    class AssetDescribeType:
        DATABASE = "DATABASE"
        USER_FILES = "USER_FILES"

    class ImageConverterLoaders:
        AUTO = "AUTO"

    class AssetsInputBody(list):
        pass

    class AssetsReferenceResponse:
        pass

    class ErrorResponse:
        pass

    class File:
        pass

    package.Client = Client

    api_package = ModuleType("neko_web_api_client.api")
    api_package.__path__ = []
    assets_module = ModuleType("neko_web_api_client.api.assets")
    assets_module.post_v1_texture_png = type(
        "OfflineEndpoint", (), {"sync": staticmethod(lambda **_kwargs: None)}
    )
    default_module = ModuleType("neko_web_api_client.api.default")
    default_module.post_v1_cdn = type(
        "OfflineEndpoint", (), {"sync": staticmethod(lambda **_kwargs: None)}
    )
    models_module = ModuleType("neko_web_api_client.models")
    models_module.AssetDescribeType = AssetDescribeType
    models_module.AssetsInputBody = AssetsInputBody
    models_module.AssetsReferenceResponse = AssetsReferenceResponse
    models_module.ErrorResponse = ErrorResponse
    models_module.ImageConverterLoaders = ImageConverterLoaders
    types_module = ModuleType("neko_web_api_client.types")
    types_module.File = File

    sys.modules.update({
        "neko_web_api_client": package,
        "neko_web_api_client.api": api_package,
        "neko_web_api_client.api.assets": assets_module,
        "neko_web_api_client.api.default": default_module,
        "neko_web_api_client.models": models_module,
        "neko_web_api_client.types": types_module,
    })


def setup_supercell_addon(addon_root: Path, decode_sctx):
    import bpy
    import addon_utils

    """Enable the pinned Supercell extension from Blender's user_default repository."""
    image_converter = ModuleType("gltf_image_converter")
    image_converter.decode_sctx = decode_sctx
    image_converter.SUPPORTED_CONVERTER_EXTENSIONS = [".sctx"]
    sys.modules["gltf_image_converter"] = image_converter
    install_offline_neko_api_stubs()

    addon_utils.enable("io_scene_gltf2", default_set=False, persistent=False)
    require("io_scene_gltf2" in bpy.context.preferences.addons,
            "Khronos io_scene_gltf2 is not enabled in Blender preferences")

    # The workflow installs the pinned package as a real Blender extension.
    # Its namespace must match the add-on key used by get_prefs() and by the
    # Khronos importer's automatic glTF2ImportUserExtension discovery.
    extension_module_name = "bl_ext.user_default.gltf_supercell_io"
    addon = importlib.import_module(extension_module_name)
    addon.start_asset_worker = lambda: None

    texture_loader = importlib.import_module(
        extension_module_name + ".com.net.texture_loader"
    )
    texture_loader.download_raw_texture = lambda *args, **kwargs: None
    texture_loader.convert_texture = lambda *args, **kwargs: None
    texture_loader.convert_user_texture = lambda *args, **kwargs: None

    # The upstream converter loader only accepts an enabled Blender
    # extension namespace. In this offline preview job we inject a small
    # in-memory adapter backed by the archive's pinned SCTX/ASTC decoder;
    # make the upstream loader return that exact adapter instead of silently
    # treating every .sctx file as unsupported and creating 1x1 fallbacks.
    image_converter_loader = importlib.import_module(
        extension_module_name + ".com.external.image_converter"
    )
    image_converter_loader.load_image_converter = lambda: image_converter

    texture_module = importlib.import_module(
        extension_module_name + ".com.shader.importer"
    )
    texture_module.load_image_converter = lambda: image_converter
    texture_requests: list[str] = []
    original_load_texture = texture_module.ShaderImporter.load_texture_image

    def tracked_load_texture(self, prop, preserve_path=False):
        path = str(getattr(prop, "path", "") or "")
        if path and path not in texture_requests:
            texture_requests.append(path)
        return original_load_texture(self, prop, preserve_path)

    texture_module.ShaderImporter.load_texture_image = tracked_load_texture

    # Enable only after replacing the worker and every network texture entry
    # point. Blender now registers AddonPreferences and exposes local texture
    # lookup preferences, while io_scene_gltf2 discovers the import extension.
    # default_set=True creates the transient AddonPreferences entry used by
    # get_prefs() and by the glTF import extension registry. The runner uses a
    # fresh --factory-startup profile, so this cannot change a user's settings.
    addon_utils.enable(extension_module_name, default_set=True, persistent=False)
    loaded, enabled = addon_utils.check(extension_module_name)
    require(loaded and enabled,
            "Pinned Supercell extension did not become active in Blender")
    require(extension_module_name in bpy.context.preferences.addons,
            "Pinned Supercell extension is not enabled in Blender preferences")

    addon_preferences = bpy.context.preferences.addons[extension_module_name]
    require(addon_preferences.preferences is not None,
            "Supercell AddonPreferences were not registered")
    extension_instance = addon.glTF2ImportUserExtension()
    extension_names = {
        item.name for item in getattr(extension_instance, "extensions", [])
    }
    require("SC_odin_format" in extension_names,
            "Supercell import extension does not declare SC_odin_format")
    return addon, texture_requests


def clear_scene(bpy):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection_name in (
        "materials", "images", "meshes", "curves", "cameras", "lights",
        "armatures", "actions",
    ):
        collection = getattr(bpy.data, collection_name, None)
        if collection is None:
            continue
        for datablock in list(collection):
            if getattr(datablock, "users", 0) == 0:
                collection.remove(datablock)


def create_camera_and_lighting(bpy, mesh_objects):
    from mathutils import Vector

    scene = bpy.context.scene
    corners = [
        obj.matrix_world @ Vector(corner)
        for obj in mesh_objects
        for corner in obj.bound_box
    ]
    require(bool(corners), "Imported mesh objects have no bounding-box corners")
    minimum = Vector((
        min(point.x for point in corners),
        min(point.y for point in corners),
        min(point.z for point in corners),
    ))
    maximum = Vector((
        max(point.x for point in corners),
        max(point.y for point in corners),
        max(point.z for point in corners),
    ))
    center = (minimum + maximum) * 0.5
    dimensions = maximum - minimum
    extent = max(float(dimensions.x), float(dimensions.y), float(dimensions.z), 0.001)

    camera_data = bpy.data.cameras.new("COC Archive Preview Camera")
    camera = bpy.data.objects.new("COC Archive Preview Camera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = center + Vector((extent * 2.6, -extent * 3.2, extent * 2.0))
    direction = center - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = extent * 1.55
    camera_data.lens = 50
    scene.camera = camera

    lights = (
        (Vector((extent * 2.5, -extent * 2.5, extent * 3.0)), 1100.0, extent * 2.0),
        (Vector((-extent * 2.5, -extent, extent * 1.2)), 650.0, extent * 2.5),
        (Vector((extent * 0.5, extent * 2.5, extent * 2.0)), 850.0, extent * 2.0),
    )
    for index, (offset, energy, size) in enumerate(lights):
        data = bpy.data.lights.new(f"COC Archive Preview Area {index + 1}", type="AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = size
        obj = bpy.data.objects.new(data.name, data)
        scene.collection.objects.link(obj)
        obj.location = center + offset
        obj.rotation_euler = (center - obj.location).to_track_quat("-Z", "Y").to_euler()

    if scene.world is None:
        scene.world = bpy.data.worlds.new("COC Archive Preview World")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    if background:
        background.inputs["Color"].default_value = (0.42, 0.45, 0.5, 1.0)
        background.inputs["Strength"].default_value = 0.45
    scene.render.film_transparent = True
    return {
        "boundsMin": [float(minimum.x), float(minimum.y), float(minimum.z)],
        "boundsMax": [float(maximum.x), float(maximum.y), float(maximum.z)],
        "dimensions": [float(dimensions.x), float(dimensions.y), float(dimensions.z)],
    }


def render_candidate(
    bpy,
    candidate: dict[str, Any],
    model_path: Path,
    output_path: Path,
    *,
    render_size: int,
    texture_requests: list[str],
    decode_sctx,
    decoded_textures: list[dict[str, Any]],
    texture_failures: list[dict[str, Any]],
    catalog_root: Path,
) -> dict[str, Any]:
    source_sha_before = sha256_file(model_path)
    dependency_paths = sorted({
        str(item["storagePath"])
        for item in candidate.get("linkedDependencies", [])
        if item.get("verificationStatus") == STORED_STATUS and item.get("storagePath")
    })
    source_snapshot_before = {
        storage_path: sha256_file(safe_catalog_path(catalog_root, storage_path))
        for storage_path in dependency_paths
    }
    request_start = len(texture_requests)
    decoded_start = len(decoded_textures)
    failure_start = len(texture_failures)
    clear_scene(bpy)

    try:
        result = bpy.ops.import_scene.gltf(filepath=str(model_path))
        require("FINISHED" in result, f"Blender glTF import returned {result}")
        bpy.context.view_layer.update()
        mesh_objects = [
            obj for obj in bpy.context.scene.objects
            if obj.type == "MESH" and obj.data is not None and len(obj.data.vertices) > 0
        ]
        require(bool(mesh_objects), "Imported Odin model contains no renderable mesh objects")

        bounds = create_camera_and_lighting(bpy, mesh_objects)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 8
        scene.render.resolution_x = int(render_size)
        scene.render.resolution_y = int(render_size)
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGBA"
        scene.render.image_settings.color_depth = "8"
        scene.render.image_settings.compression = 15
        scene.view_settings.view_transform = "Standard"
        scene.render.filepath = str(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.render.render(write_still=True)
        require(output_path.is_file() and output_path.stat().st_size > 100,
                "Blender did not produce a non-empty preview PNG")

        source_sha_after = sha256_file(model_path)
        require(source_sha_before == source_sha_after,
                f"Source GLB changed during preview: {candidate['storagePath']}")
        source_snapshot_after = {
            storage_path: sha256_file(safe_catalog_path(catalog_root, storage_path))
            for storage_path in dependency_paths
        }
        require(source_snapshot_before == source_snapshot_after,
                f"Source texture/material dependency changed during preview: {candidate['storagePath']}")
        mesh_count = len(mesh_objects)
        vertex_count = sum(len(obj.data.vertices) for obj in mesh_objects)
        polygon_count = sum(len(obj.data.polygons) for obj in mesh_objects)
        loaded_images = [
            {
                "name": image.name,
                "width": int(image.size[0]),
                "height": int(image.size[1]),
                "packed": bool(image.packed_file),
            }
            for image in bpy.data.images
        ]
        requested = texture_requests[request_start:]
        decoded = decoded_textures[decoded_start:]
        decode_errors = texture_failures[failure_start:]
        if decode_errors:
            texture_status = "PARTIAL_TEXTURE_DECODE"
        elif decoded:
            texture_status = "LOCAL_SCTX_TEXTURES_DECODED"
        elif candidate.get("odinMaterialCount", 0) <= 0:
            texture_status = "NO_ODIN_MATERIALS"
        else:
            texture_status = "NO_LOCAL_SCTX_USED_OR_TEXTURE_LOOKUP_MISSED"

        return {
            "renderStatus": "RENDERED",
            "previewPath": output_path.as_posix(),
            "previewSizeBytes": output_path.stat().st_size,
            "previewSha256": sha256_file(output_path),
            "sourceSha256Before": source_sha_before,
            "sourceSha256After": source_sha_after,
            "dependencySourceSha256": source_snapshot_after,
            "meshCount": mesh_count,
            "vertexCount": vertex_count,
            "polygonCount": polygon_count,
            "bounds": bounds,
            "materialCount": len(bpy.data.materials),
            "textureStatus": texture_status,
            "textureRequests": requested,
            "decodedLocalSctx": decoded,
            "textureDecodeFailures": decode_errors,
            "loadedImages": loaded_images,
        }
    except Exception as exc:
        return {
            "renderStatus": "FAILED",
            "error": f"{type(exc).__name__}: {exc}",
            "traceback": traceback.format_exc(limit=8),
            "textureRequests": texture_requests[request_start:],
            "decodedLocalSctx": decoded_textures[decoded_start:],
            "textureDecodeFailures": texture_failures[failure_start:],
        }
    finally:
        clear_scene(bpy)


def build_contact_sheets(results: list[dict[str, Any]], output_dir: Path) -> list[dict[str, Any]]:
    from PIL import Image, ImageDraw, ImageFont

    rendered = [row for row in results if row.get("renderStatus") == "RENDERED"]
    if not rendered:
        return []
    output_dir.mkdir(parents=True, exist_ok=True)
    columns, rows = 4, 4
    tile_w, tile_h = 300, 330
    per_sheet = columns * rows
    font = ImageFont.load_default()
    sheets = []
    for start in range(0, len(rendered), per_sheet):
        batch = rendered[start:start + per_sheet]
        canvas = Image.new("RGB", (columns * tile_w, rows * tile_h), (236, 238, 242))
        draw = ImageDraw.Draw(canvas)
        for index, record in enumerate(batch):
            x = (index % columns) * tile_w
            y = (index // columns) * tile_h
            with Image.open(record["previewPath"]) as source:
                image = source.convert("RGBA")
                image.thumbnail((tile_w - 20, tile_h - 82), Image.Resampling.LANCZOS)
            px = x + (tile_w - image.width) // 2
            py = y + 6 + (tile_h - 82 - image.height) // 2
            canvas.paste(image, (px, py), image.getchannel("A"))
            ids = ", ".join(record.get("globalIds", []))
            draw.text((x + 8, y + tile_h - 70), record["storagePath"][-40:], fill=(25, 28, 35), font=font)
            draw.text((x + 8, y + tile_h - 48), ("ID " + ids)[:52], fill=(25, 28, 35), font=font)
            draw.text((x + 8, y + tile_h - 26), record.get("textureStatus", "UNKNOWN"), fill=(60, 65, 74), font=font)
            image.close()
        number = start // per_sheet + 1
        target = output_dir / f"odin-3d-contact-sheet-{number:03d}.png"
        canvas.save(target, format="PNG", optimize=True)
        canvas.close()
        sheets.append({
            "path": target.as_posix(),
            "sizeBytes": target.stat().st_size,
            "sha256": sha256_file(target),
            "modelCount": len(batch),
        })
    return sheets


def build_preview_index(report: dict[str, Any]) -> dict[str, Any]:
    """Build a compact, app-consumable GlobalID -> preview index.

    These are exact source-derived preview candidates, not canonical or
    approved artwork mappings. The image paths are relative to this index.
    """
    require(report.get("previewOnly") is True,
            "Preview index may only be built from a preview-only report")
    require(report.get("sourceModified") is False,
            "Preview index source must be read-only")
    require(report.get("artworkMappingsCreated") == 0,
            "Preview index cannot publish newly approved artwork mappings")

    models: list[dict[str, Any]] = []
    lookup: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in report.get("models", []):
        if row.get("renderStatus") != "RENDERED":
            continue
        relative = str(row.get("previewRelativePath") or "").replace("\\", "/")
        path = PurePosixPath(relative)
        require(bool(relative) and not path.is_absolute() and ".." not in path.parts,
                f"Unsafe relative preview path: {relative!r}")
        preview_sha = str(row.get("previewSha256") or "").lower()
        require(len(preview_sha) == 64 and all(ch in "0123456789abcdef" for ch in preview_sha),
                f"Rendered preview has no valid SHA-256: {row.get('storagePath')}")

        model_record = {
            "modelPath": row.get("storagePath"),
            "previewImage": path.as_posix(),
            "previewSha256": preview_sha,
            "globalIds": sorted(set(str(gid) for gid in row.get("globalIds", []) if gid)),
            "textureStatus": row.get("textureStatus"),
            "meshCount": row.get("meshCount"),
            "vertexCount": row.get("vertexCount"),
            "polygonCount": row.get("polygonCount"),
            "sourceRows": [
                {
                    "globalId": source.get("globalId"),
                    "entityName": source.get("entityName"),
                    "tid": source.get("tid"),
                    "sourceTable": source.get("sourceTable"),
                    "sourceFile": source.get("sourceFile"),
                    "sourceRowIndex": source.get("sourceRowIndex"),
                }
                for source in row.get("sourceRows", [])
            ],
            "linkedDependencies": [
                {
                    "sourceField": dependency.get("sourceField"),
                    "storagePath": dependency.get("storagePath"),
                    "assetUuid": dependency.get("assetUuid"),
                    "verificationStatus": dependency.get("verificationStatus"),
                    "sha256": dependency.get("actualSha256"),
                }
                for dependency in row.get("linkedDependencies", [])
            ],
            "approvalStatus": "UNREVIEWED_PREVIEW_CANDIDATE",
            "evidenceType": "EXACT_DIRECT_LOGIC_SKINS_GEOMETRY_SOURCE_LINK",
        }
        models.append(model_record)
        for source in model_record["sourceRows"]:
            gid = str(source.get("globalId") or "")
            if not gid:
                continue
            lookup[gid].append({
                "modelPath": model_record["modelPath"],
                "previewImage": model_record["previewImage"],
                "previewSha256": model_record["previewSha256"],
                "entityName": source.get("entityName"),
                "tid": source.get("tid"),
                "sourceRowIndex": source.get("sourceRowIndex"),
                "textureStatus": model_record["textureStatus"],
                "approvalStatus": model_record["approvalStatus"],
            })

    for gid in lookup:
        lookup[gid].sort(key=lambda item: (str(item.get("modelPath")), int(item.get("sourceRowIndex") or 0)))

    return {
        "schemaVersion": 1,
        "indexType": "APK_ODIN_3D_PREVIEW_INDEX",
        "catalog": {
            "gameDataVersion": report.get("catalogFingerprint"),
            "sourceApkBuildVersion": report.get("sourceApkBuildVersion"),
            "sourceApkSha256": report.get("sourceApkSha256"),
        },
        "previewOnly": True,
        "sourceModified": False,
        "runtimeApprovalChanged": False,
        "artworkMappingsCreated": 0,
        "approvalStatus": "UNREVIEWED_PREVIEW_CANDIDATES",
        "lookupByGlobalId": dict(sorted(lookup.items())),
        "models": models,
        "summary": {
            "renderedModelCount": len(models),
            "globalIdCount": len(lookup),
            "localTextureModelCount": sum(
                model.get("textureStatus") == "LOCAL_SCTX_TEXTURES_DECODED"
                for model in models
            ),
            "unreviewedModelCount": len(models),
        },
    }


def run_blender(args) -> dict[str, Any]:
    import bpy

    catalog_root = Path(args.catalog_root).resolve()
    odin_path = Path(args.odin_report).resolve()
    links_path = Path(args.logic_links).resolve()
    output_dir = Path(args.output_dir).resolve()
    report_path = Path(args.report).resolve()
    odin = read_json(odin_path)
    links = read_json(links_path)
    candidates, candidate_summary = build_candidates(catalog_root, odin, links)
    selected = candidates[:args.max_models] if args.max_models > 0 else candidates

    decode_sctx, decoded_textures, texture_failures = load_sctx_preview_decoder(catalog_root)
    # SC shader paths are authored relative to the 3d-assets root (for example
    # sc3d/name.sctx); the add-on also checks each model's own directory.
    os.chdir(catalog_root / "3d-assets")
    addon, texture_requests = setup_supercell_addon(Path(args.addon_root), decode_sctx)
    bpy.context.scene.render.engine = "CYCLES"

    results = []
    for index, candidate in enumerate(selected, start=1):
        model_path = safe_catalog_path(catalog_root, candidate["storagePath"])
        slug = Path(candidate["storagePath"]).stem
        output_path = output_dir / "models" / f"{index:04d}-{slug}.png"
        rendered = render_candidate(
            bpy,
            candidate,
            model_path,
            output_path,
            render_size=args.render_size,
            texture_requests=texture_requests,
            decode_sctx=decode_sctx,
            decoded_textures=decoded_textures,
            texture_failures=texture_failures,
            catalog_root=catalog_root,
        )
        candidate.update(rendered)
        if candidate.get("renderStatus") == "RENDERED":
            candidate["previewRelativePath"] = output_path.relative_to(output_dir).as_posix()
        results.append(candidate)
        write_json(report_path, {
            "schemaVersion": 1,
            "reportType": "APK_ODIN_3D_PREVIEW",
            "catalogFingerprint": links.get("catalog", {}).get("gameDataVersion"),
            "sourceApkBuildVersion": links.get("catalog", {}).get("sourceApkBuildVersion"),
            "sourceApkSha256": links.get("catalog", {}).get("sourceApkSha256"),
            "previewOnly": True,
            "sourceModified": False,
            "runtimeApprovalChanged": False,
            "artworkMappingsCreated": 0,
            "renderer": {
                "blenderVersion": list(bpy.app.version),
                "upstreamRepository": "https://github.com/Daniil-SV/gltf-Supercell-IO",
                "upstreamCommit": "b72900106865d0dd3b9f55f1cdd3d7cd9e0106c4",
                "upstreamLicense": "GPL-3.0-or-later",
                "renderEngine": "CYCLES_CPU",
                "renderSize": [args.render_size, args.render_size],
                "samples": 8,
                "networkTextureFallbacks": "DISABLED",
                "imageConverter": "ARCHIVE_SCTX_PARSER_AND_ASTC_DECODER",
            },
            "candidateSummary": candidate_summary,
            "selection": {"eligibleCandidates": len(candidates), "selectedCandidates": len(selected)},
            "summary": {
                "renderedModels": sum(row.get("renderStatus") == "RENDERED" for row in results),
                "renderFailures": sum(row.get("renderStatus") == "FAILED" for row in results),
                "models": len(results),
            },
            "models": results,
        })

    sheets = build_contact_sheets(results, output_dir / "contact-sheets")
    report = {
        "schemaVersion": 1,
        "reportType": "APK_ODIN_3D_PREVIEW",
        "catalogFingerprint": links.get("catalog", {}).get("gameDataVersion"),
        "sourceApkBuildVersion": links.get("catalog", {}).get("sourceApkBuildVersion"),
        "sourceApkSha256": links.get("catalog", {}).get("sourceApkSha256"),
        "previewOnly": True,
        "sourceModified": False,
        "runtimeApprovalChanged": False,
        "artworkMappingsCreated": 0,
        "renderer": {
            "blenderVersion": list(bpy.app.version),
            "upstreamRepository": "https://github.com/Daniil-SV/gltf-Supercell-IO",
            "upstreamCommit": "b72900106865d0dd3b9f55f1cdd3d7cd9e0106c4",
            "upstreamLicense": "GPL-3.0-or-later",
            "renderEngine": "CYCLES_CPU",
            "renderSize": [args.render_size, args.render_size],
            "samples": 8,
            "networkTextureFallbacks": "DISABLED",
            "imageConverter": "ARCHIVE_SCTX_PARSER_AND_ASTC_DECODER",
        },
        "candidateSummary": candidate_summary,
        "selection": {"eligibleCandidates": len(candidates), "selectedCandidates": len(selected)},
        "summary": {
            "renderedModels": sum(row.get("renderStatus") == "RENDERED" for row in results),
            "renderFailures": sum(row.get("renderStatus") == "FAILED" for row in results),
            "contactSheets": len(sheets),
            "localSctxDecodes": len(decoded_textures),
            "localSctxDecodeFailures": len(texture_failures),
            "modelsWithLocalTextures": sum(row.get("textureStatus") == "LOCAL_SCTX_TEXTURES_DECODED" for row in results),
            "modelsWithPartialTextureDecode": sum(row.get("textureStatus") == "PARTIAL_TEXTURE_DECODE" for row in results),
        },
        "contactSheets": sheets,
        "models": results,
        "notes": [
            "Preview images are derived outputs; original APK-derived GLB and SCTX files are read-only.",
            "GlobalID links are exact logic/skins Geometry source-row candidates, not approved artwork mappings.",
            "A preview does not prove HOME/BUILDER Base, role, level, skin/form, or Android renderer parity.",
            "Texture lookup is offline-only. Missing local dependencies are not fetched from third-party services.",
            "No canonical artwork registry mapping or runtime approval is created.",
        ],
    }
    preview_index = build_preview_index(report)
    write_json(output_dir / "index.json", preview_index)
    report["previewIndexPath"] = "index.json"
    write_json(report_path, report)
    return report


def parse_args(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", required=True)
    parser.add_argument("--odin-report", required=True)
    parser.add_argument("--logic-links", required=True)
    parser.add_argument("--addon-root", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--report", required=True)
    parser.add_argument("--max-models", type=int, default=0, help="0 renders all exact stored geometry candidates")
    parser.add_argument("--render-size", type=int, default=320)
    parser.add_argument("--min-rendered", type=int, default=1)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    report = run_blender(args)
    summary = report["summary"]
    print(json.dumps({
        "candidateSummary": report["candidateSummary"],
        "selection": report["selection"],
        "summary": summary,
        "report": str(Path(args.report).resolve()),
    }, indent=2))
    if summary["renderedModels"] < args.min_rendered:
        print(f"ERROR: rendered {summary['renderedModels']} models; required {args.min_rendered}")
        return 2
    return 0


if __name__ == "__main__":
    # Blender preserves its own flags before -- and passes the remainder to this script.
    separator = sys.argv.index("--") if "--" in sys.argv else len(sys.argv)
    raise SystemExit(main(sys.argv[separator + 1:]))
