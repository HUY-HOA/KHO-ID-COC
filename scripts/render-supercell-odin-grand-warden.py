#!/usr/bin/env python3
from __future__ import annotations
import hashlib, json, math, os, struct, sys, traceback, types
from enum import Enum
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(os.environ.get("GITHUB_WORKSPACE", Path.cwd()))
CAT = ROOT / "data/generated/19.32.2"
ASSETS = CAT / "3d-assets"
OUT = Path(os.environ.get("OUTPUT_DIR", "/tmp/coc-id-lio-grand-warden-3d-sample"))
GLOBAL_ID = "52000003"
ADDON_COMMIT = os.environ.get("ODIN_PLUGIN_COMMIT", "unknown")
EXPECTED = {
    "Geometry": "sc3d/rig_gw_default_26_ig.glb",
    "MaterialMap": "sc3d/tex_gw_default_26_ig_m.sctx",
    "NormalMap": "sc3d/tex_gw_default_26_ig_n.sctx",
    "Texture": "sc3d/tex_gw_default_26_ig_d.sctx",
    "EmissionMap": "sc3d/tex_gw_default_26_ig_e.sctx",
}
SUPPORT_SHADER_EVIDENCE = {
    "object3d_default_fragment": {
        "path": "support-assets/files/shaders/object3d_default.frag.shader",
        "sizeBytes": 3296748,
        "gitBlobSha": "327c4925c0a5e886a1eeb430922c106dc8198484",
        "materialSampler": "materialTexMaterial",
        "fragmentVariantsChecked": 64,
        "channelUseCounts": {"R": 64, "G": 64, "B": 0, "A": 64},
        "channelSemantics": {"R": "ambient_occlusion", "G": "roughness",
                             "B": "not_read", "A": "metallic"},
    },
    "object3d_wind_fragment": {
        "path": "support-assets/files/shaders/object3d_wind.frag.shader",
        "sizeBytes": 3313836,
        "gitBlobSha": "d4bfe097481e6a539d2554ef28b622ff13d01999",
        "materialSampler": "materialTexMaterial",
        "fragmentVariantsChecked": 64,
        "channelUseCounts": {"R": 64, "G": 64, "B": 0, "A": 64},
        "channelSemantics": {"R": "ambient_occlusion", "G": "roughness",
                             "B": "not_read", "A": "metallic"},
    },
    "object3d_default_vertex": {
        "path": "support-assets/files/shaders/object3d_default.vert.shader",
        "sizeBytes": 246924,
        "gitBlobSha": "68bc2a0f559d6deccbda02ac6a49053d04bfa059",
        "features": ["GPU_SKINNED", "boneTexture"],
        "purpose": "skinned 3D vertex path is present in the APK shader asset",
    },
}

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for part in iter(lambda: f.read(1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()

def git_blob_sha1(path):
    data = path.read_bytes()
    payload = b"blob " + str(len(data)).encode("ascii") + b"\x00" + data
    return hashlib.sha1(payload).hexdigest()

def verify_inputs():
    links = json.loads((ASSETS / "logic-3d-asset-links.json").read_text("utf-8"))
    manifest = json.loads((ASSETS / "manifest.json").read_text("utf-8"))
    rows = {r.get("sourceField"): r for r in links["references"]
            if str(r.get("globalId")) == GLOBAL_ID}
    entries = {x["stored_path"]: x for x in manifest["assets"]}
    verified = []
    for field, path_name in EXPECTED.items():
        row = rows.get(field)
        if not row or row.get("sourceValue") != path_name:
            raise RuntimeError("Missing source crosswalk: " + field)
        if row.get("binaryStatus") != "STORED_SIZE_SHA256_VERIFIED":
            raise RuntimeError("Binary not verified: " + field)
        entry = entries.get(path_name)
        if not entry:
            raise RuntimeError("Missing 3D manifest entry: " + path_name)
        path = CAT / row["storagePath"]
        if not path.is_file():
            raise RuntimeError("Missing file: " + str(path))
        size, sha = path.stat().st_size, digest(path)
        if size != int(row["manifestSizeBytes"]) or sha != row["manifestSha256"]:
            raise RuntimeError("Source crosswalk size/SHA mismatch: " + field)
        if size != int(entry["size_bytes"]) or sha != entry["sha256"]:
            raise RuntimeError("Catalog manifest size/SHA mismatch: " + field)
        verified.append({"field": field, "path": row["storagePath"],
                         "sizeBytes": size, "sha256": sha, "status": "PASS"})
    texture_paths = {
        field: CAT / rows[field]["storagePath"]
        for field in ("Texture", "NormalMap", "MaterialMap", "EmissionMap")
    }
    shader_evidence = []
    for label, expected in SUPPORT_SHADER_EVIDENCE.items():
        shader_path = CAT / expected["path"]
        if not shader_path.is_file():
            raise RuntimeError("Missing APK support shader: " + str(shader_path))
        size = shader_path.stat().st_size
        blob_sha = git_blob_sha1(shader_path)
        if size != expected["sizeBytes"] or blob_sha != expected["gitBlobSha"]:
            raise RuntimeError("APK support shader Git blob integrity mismatch: " + label)
        shader_evidence.append({
            "id": label, "path": expected["path"], "sizeBytes": size,
            "gitBlobSha": blob_sha, "status": "PASS",
            **{key: value for key, value in expected.items()
               if key not in ("path", "sizeBytes", "gitBlobSha")},
        })
    return CAT / rows["Geometry"]["storagePath"], verified, texture_paths, shader_evidence

def install_offline_stubs():
    def package(name):
        mod = types.ModuleType(name); mod.__path__ = []; sys.modules[name] = mod; return mod
    class NoNetworkClient:
        def __init__(self, *args, **kwargs): pass
    class ForbiddenEndpoint:
        @staticmethod
        def sync(*args, **kwargs):
            raise RuntimeError("External texture API blocked by offline preview policy")
    class AssetDescribeType(Enum):
        DATABASE = "database"
        USER_FILES = "user_files"
    class ImageConverterLoaders(Enum):
        AUTO = "auto"
    root = package("neko_web_api_client"); root.Client = NoNetworkClient
    api = package("neko_web_api_client.api"); root.api = api
    assets = types.ModuleType("neko_web_api_client.api.assets")
    assets.post_v1_texture_png = ForbiddenEndpoint()
    default = types.ModuleType("neko_web_api_client.api.default")
    default.post_v1_cdn = ForbiddenEndpoint()
    api.assets, api.default = assets, default
    sys.modules[assets.__name__] = assets; sys.modules[default.__name__] = default
    models = types.ModuleType("neko_web_api_client.models")
    models.AssetDescribeType = AssetDescribeType
    models.AssetsInputBody = type("AssetsInputBody", (), {})
    models.AssetsReferenceResponse = type("AssetsReferenceResponse", (), {})
    models.ErrorResponse = type("ErrorResponse", (), {})
    models.ImageConverterLoaders = ImageConverterLoaders
    sys.modules[models.__name__] = models
    file_types = types.ModuleType("neko_web_api_client.types")
    file_types.File = type("File", (), {})
    sys.modules[file_types.__name__] = file_types

def ensure_gltf_importer():
    roots = [Path(bpy.utils.resource_path("SYSTEM")), Path(bpy.app.binary_path).resolve().parent]
    for root in roots:
        for rel in ("scripts/addons_core", "scripts/addons", "extensions/blender_org", "extensions/system"):
            candidate = root / rel
            if (candidate / "io_scene_gltf2" / "__init__.py").is_file():
                sys.path.insert(0, str(candidate))
    import io_scene_gltf2
    if not hasattr(bpy.ops.import_scene, "gltf"):
        io_scene_gltf2.register()
    if not hasattr(bpy.ops.import_scene, "gltf"):
        raise RuntimeError("Official Blender glTF importer is unavailable")

def positions(meshes, frame):
    bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); result = []
    for obj in meshes:
        evaluated = obj.evaluated_get(dg); mesh = evaluated.to_mesh()
        try:
            for vertex in mesh.vertices:
                p = evaluated.matrix_world @ vertex.co
                result.append((float(p.x), float(p.y), float(p.z)))
        finally:
            evaluated.to_mesh_clear()
    return result

def delta(a, b):
    if not a or len(a) != len(b): return None
    return sum(math.sqrt(sum((x[i] - y[i]) ** 2 for i in range(3)))
               for x, y in zip(a, b)) / len(a)

def json_safe(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if isinstance(value, bytes):
        return {"byteLength": len(value), "sha256": hashlib.sha256(value).hexdigest()}
    if hasattr(value, "tolist"):
        return json_safe(value.tolist())
    return str(value)


def extract_odin_materials(geometry_path):
    data = geometry_path.read_bytes()
    if len(data) < 20 or data[:4] != b"glTF":
        raise RuntimeError("Geometry file is not a valid GLB")
    offset = 12
    fla2 = None
    while offset + 8 <= len(data):
        length = struct.unpack_from("<I", data, offset)[0]
        chunk_type = data[offset + 4:offset + 8]
        start, end = offset + 8, offset + 8 + length
        if end > len(data):
            raise RuntimeError("GLB chunk exceeds geometry file")
        if chunk_type == b"FLA2":
            fla2 = data[start:end]
            break
        offset = end
    if fla2 is None:
        raise RuntimeError("GLB has no FLA2 chunk")
    from gltf_supercell_io.com.flatbuffer import deserialize_glb_json
    document = deserialize_glb_json(fla2, clean=True)
    odin = (document.get("extensions") or {}).get("SC_odin_format") or {}
    materials = odin.get("materials") or []
    records = []
    references = []
    def collect_strings(value):
        if isinstance(value, str):
            if value.lower().endswith(".sctx"):
                references.append(value)
        elif isinstance(value, dict):
            for item in value.values():
                collect_strings(item)
        elif isinstance(value, (list, tuple)):
            for item in value:
                collect_strings(item)
    for index, material in enumerate(materials):
        if not isinstance(material, dict):
            continue
        collect_strings(material)
        records.append({
            "index": index,
            "name": material.get("name"),
            "shader": material.get("shader"),
            "blendMode": material.get("blendMode"),
            "constants": json_safe(material.get("constants")),
            "variables": json_safe(material.get("variables")),
        })
    return {"status": "DECODED", "materials": records,
            "sctxReferences": sorted(set(references))}


def apply_preview_material(meshes, texture_paths, shader_evidence):
    preview_dir = Path(os.environ["TEXTURE_PREVIEW_DIR"])
    sctx_report_path = OUT / "sctx-preview-report.json"
    sctx_report = json.loads(sctx_report_path.read_text("utf-8"))
    if sctx_report.get("status") != "PASS" or len(sctx_report.get("textures", [])) != 4:
        raise RuntimeError("Four source-linked SCTX maps were not decoded successfully")
    report_by_field = {item["sourceField"]: item for item in sctx_report["textures"]}
    images = {}
    for field in ("Texture", "NormalMap", "MaterialMap"):
        evidence = report_by_field.get(field)
        if evidence is None or evidence.get("status") != "PASS":
            raise RuntimeError("Missing SCTX decode evidence for " + field)
        png_path = preview_dir / (texture_paths[field].stem + ".png")
        if not png_path.is_file():
            raise RuntimeError("Decoded texture PNG is missing: " + str(png_path))
        if hashlib.sha256(png_path.read_bytes()).hexdigest() != evidence["previewPngSha256"]:
            raise RuntimeError("Decoded texture PNG SHA-256 mismatch: " + field)
        image = bpy.data.images.load(str(png_path), check_existing=True)
        image.colorspace_settings.name = "sRGB" if field == "Texture" else "Non-Color"
        image.pack()
        images[field] = image

    emission_evidence = report_by_field.get("EmissionMap")
    if emission_evidence is None or emission_evidence.get("status") != "PASS":
        raise RuntimeError("Missing SCTX decode evidence for EmissionMap")
    emission_png = preview_dir / (texture_paths["EmissionMap"].stem + ".png")
    if not emission_png.is_file():
        raise RuntimeError("Decoded EmissionMap PNG is missing: " + str(emission_png))
    if hashlib.sha256(emission_png.read_bytes()).hexdigest() != emission_evidence["previewPngSha256"]:
        raise RuntimeError("Decoded EmissionMap PNG SHA-256 mismatch")
    emission_image = bpy.data.images.load(str(emission_png), check_existing=True)
    emission_image.colorspace_settings.name = "Non-Color"
    emission_image.pack()
    images["EmissionMap"] = emission_image

    material = bpy.data.materials.new("GrandWardenDefault_PBR_Preview")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    output.location = (560, 80)
    principled = tree.nodes.new("ShaderNodeBsdfPrincipled")
    principled.location = (280, 80)
    principled.inputs["Roughness"].default_value = 0.62
    principled.inputs["Metallic"].default_value = 0.0
    tree.links.new(principled.outputs["BSDF"], output.inputs["Surface"])

    emission_node = tree.nodes.new("ShaderNodeTexImage")
    emission_node.name = "CoC_ID_LIO_EmissionMap"
    emission_node.label = "Source-linked EmissionMap (decoded, intentionally unconnected)"
    emission_node.image = images["EmissionMap"]
    emission_node.location = (-560, -700)

    base_node = tree.nodes.new("ShaderNodeTexImage")
    base_node.name = "CoC_ID_LIO_BaseColor"
    base_node.label = "Odin base color atlas"
    base_node.image = images["Texture"]
    base_node.location = (-560, 220)
    tree.links.new(base_node.outputs["Color"], principled.inputs["Base Color"])

    normal_node = tree.nodes.new("ShaderNodeTexImage")
    normal_node.name = "CoC_ID_LIO_NormalMap"
    normal_node.label = "Odin normal map"
    normal_node.image = images["NormalMap"]
    normal_node.location = (-560, -80)
    normal_map = tree.nodes.new("ShaderNodeNormalMap")
    normal_map.location = (-120, -80)
    tree.links.new(normal_node.outputs["Color"], normal_map.inputs["Color"])
    tree.links.new(normal_map.outputs["Normal"], principled.inputs["Normal"])

    material_node = tree.nodes.new("ShaderNodeTexImage")
    material_node.name = "CoC_ID_LIO_MaterialMap"
    material_node.label = "APK 3D map: R=AO, G=roughness, A=metallic"
    material_node.image = images["MaterialMap"]
    material_node.location = (-560, -380)

    # Native APK 3D fragment shaders read materialTexMaterial as:
    # R = AO, G = roughness, A = metallic; B is not read in the audited variants.
    # The MaterialMap is directly linked to Odin specularTex2D, but the APK does
    # not expose a separate binding table equating the character tag to this sampler.
    material_channels = tree.nodes.new("ShaderNodeSeparateColor")
    material_channels.mode = "RGB"
    material_channels.name = "CoC_ID_LIO_MaterialChannels"
    material_channels.label = "APK shader channels (engine-informed preview)"
    material_channels.location = (-250, -380)
    tree.links.new(material_node.outputs["Color"], material_channels.inputs["Color"])
    tree.links.new(material_channels.outputs["Green"], principled.inputs["Roughness"])
    tree.links.new(material_node.outputs["Alpha"], principled.inputs["Metallic"])

    for mesh in meshes:
        mesh.data.materials.clear()
        mesh.data.materials.append(material)
    uv_meshes = sum(1 for mesh in meshes if len(mesh.data.uv_layers) > 0)
    if uv_meshes == 0:
        raise RuntimeError("Imported Grand Warden meshes have no UV layers")

    return {
        "method": "Principled BSDF approximation",
        "baseColor": {"sourceField": "Texture", "sourcePath": texture_paths["Texture"].relative_to(CAT).as_posix(),
                      "image": images["Texture"].name},
        "normal": {"sourceField": "NormalMap", "sourcePath": texture_paths["NormalMap"].relative_to(CAT).as_posix(),
                   "image": images["NormalMap"].name},
        "materialMap": {"sourceField": "MaterialMap", "sourcePath": texture_paths["MaterialMap"].relative_to(CAT).as_posix(),
                        "image": images["MaterialMap"].name,
                        "role": "specularTex2D",
                        "status": "CHANNELS_APPLIED_TO_PBR_PREVIEW_WITH_BINDING_CAVEAT",
                        "channelMapping": {
                            "R": {"semantic": "ambient_occlusion", "status": "PRESERVED_UNCONNECTED",
                                  "reason": "Principled BSDF has no dedicated AO input; multiplying base color would be an additional approximation."},
                            "G": {"semantic": "roughness", "blenderSocket": "Principled Roughness",
                                  "status": "CONNECTED"},
                            "B": {"semantic": "not_read_by_audited_default_or_wind_variants",
                                  "status": "PRESERVED"},
                            "A": {"semantic": "metallic", "blenderSocket": "Principled Metallic",
                                  "status": "CONNECTED"},
                        },
                        "shaderEvidence": shader_evidence,
                        "bindingCaveat": "APK support shaders expose materialTexMaterial, while the Odin material exposes character.specularTex2D. The one-to-one MaterialMap role is consistent, but no explicit character-to-sampler binding table was found; this remains an engine-informed PBR approximation."},
        "emissionMap": {"sourceField": "EmissionMap", "sourcePath": texture_paths["EmissionMap"].relative_to(CAT).as_posix(),
                        "image": images["EmissionMap"].name,
                        "status": "DECODED_PRESERVED_UNCONNECTED",
                        "reason": "The exact Odin-to-runtime emission sampler binding is not established by the audited source evidence."},
        "uvMeshObjects": uv_meshes,
        "materialAssignedMeshObjects": len(meshes),
        "textureImagesLoaded": len(images),
        "approximation": "Base color + tangent-space normal + engine-shader-derived roughness/metallic channels; AO is preserved but not applied; EmissionMap is decoded but unconnected; the exact character sampler binding, Supercell custom shader and in-game lighting are not reproduced.",
    }


def render(meshes):
    scene = bpy.context.scene
    corners = [obj.matrix_world @ Vector(c) for obj in meshes for c in obj.bound_box]
    lo = Vector((min(p.x for p in corners), min(p.y for p in corners), min(p.z for p in corners)))
    hi = Vector((max(p.x for p in corners), max(p.y for p in corners), max(p.z for p in corners)))
    center = (lo + hi) * 0.5
    extent = max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z)
    if extent <= 1e-6:
        raise RuntimeError("Model bounding box is degenerate")
    data = bpy.data.cameras.new("CoC_ID_LIO_Sample_Camera")
    camera = bpy.data.objects.new("CoC_ID_LIO_Sample_Camera", data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    data.type = "ORTHO"
    data.ortho_scale = extent * 1.8
    direction = Vector((1.4, -2.1, 1.1)).normalized()
    camera.location = center + direction * extent * 3.3
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 1024
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.0
    if scene.world is None:
        scene.world = bpy.data.worlds.new("CoC_ID_LIO_World")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    if background is not None:
        background.inputs["Color"].default_value = (0.055, 0.065, 0.085, 1.0)
        background.inputs["Strength"].default_value = 0.48

    def add_area_light(name, offset, energy, size):
        light_data = bpy.data.lights.new(name, type="AREA")
        light_data.energy = energy * max(extent, 1.0) ** 2 * 0.03
        light_data.shape = "DISK"
        light_data.size = size
        light = bpy.data.objects.new(name, light_data)
        scene.collection.objects.link(light)
        light.location = center + Vector(offset) * extent
        light.rotation_euler = (center - light.location).to_track_quat("-Z", "Y").to_euler()
    add_area_light("CoC_ID_LIO_Key", (1.0, -2.0, 2.5), 4500, extent * 1.8)
    add_area_light("CoC_ID_LIO_Fill", (-2.0, -1.0, 0.8), 2000, extent * 2.4)
    add_area_light("CoC_ID_LIO_Rim", (0.4, 1.8, 2.0), 3800, extent * 1.6)

    out = []
    for frame in (0,):
        scene.frame_set(frame)
        path = OUT / ("grand-warden-default-static-frame-%03d.png" % frame)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        if not path.is_file() or path.stat().st_size < 1024:
            raise RuntimeError("Render output missing/invalid: " + str(path))
        out.append({"frame": frame, "file": path.name, "sizeBytes": path.stat().st_size})
    return out

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    geometry, verified, texture_paths, shader_evidence = verify_inputs()
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    sys.path.insert(0, os.environ["ODIN_DEPS_ROOT"])
    sys.path.insert(0, os.environ["ODIN_ADDON_ROOT"])
    import requests
    def deny(*args, **kwargs): raise RuntimeError("HTTP disabled for offline preview")
    requests.get = deny; requests.post = deny
    install_offline_stubs(); ensure_gltf_importer()
    bpy.ops.preferences.addon_enable(module="gltf_supercell_io")
    import gltf_supercell_io
    if "gltf_supercell_io" not in bpy.context.preferences.addons:
        raise RuntimeError("Supercell Odin add-on was not enabled in Blender preferences")
    props = bpy.context.scene.glTFSupercellImporterProperties
    props.shader_preset = "None"; props.fps_source = "SEQUENCE"
    props.apply_animation = False; props.setup_timeline = False
    props.single_skeleton = True; props.better_settings = True
    result = bpy.ops.import_scene.gltf(filepath=str(geometry))
    if "FINISHED" not in result: raise RuntimeError("Odin geometry import failed: " + str(result))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    armatures = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    if not meshes or not armatures: raise RuntimeError("No mesh/armature imported")
    target = armatures[0]
    bpy.context.view_layer.objects.active = target
    bpy.context.view_layer.update()
    action = target.animation_data.action if target.animation_data else None
    try: bpy.ops.preferences.addon_disable(module="gltf_supercell_io")
    except Exception as exc: print("Addon cleanup warning:", exc)
    warnings = []
    try:
        odin_material_evidence = extract_odin_materials(geometry)
    except Exception as exc:
        odin_material_evidence = {"status": "UNAVAILABLE", "error": str(exc)}
        warnings.append("Could not extract raw Odin material metadata: " + str(exc))
    material_preview = apply_preview_material(meshes, texture_paths, shader_evidence)
    vertex_count = sum(len(o.data.vertices) for o in meshes)
    polygon_count = sum(len(o.data.polygons) for o in meshes)
    bone_count = sum(len(o.data.bones) for o in armatures)
    pose_delta = None
    frames = render(meshes)
    errors = []
    if vertex_count == 0 or polygon_count == 0: errors.append("Empty mesh geometry")
    if bone_count == 0: errors.append("No skeletal bones")
    if action is not None: warnings.append("A native action exists on the geometry; no external animation file was imported.")
    if pose_delta is not None and pose_delta <= 1e-7: warnings.append("No visible mesh displacement between frames 0 and 24")
    report = {
        "status": "PASS" if not errors else "FAIL",
        "sample": {"name": "Grand Warden default", "globalId": GLOBAL_ID,
                   "geometry": str(geometry.relative_to(ROOT)),
                   "animationStatus": "NOT_IMPORTED_NO_EXACT_SOURCE_PATH_FIELD"},
        "verifiedSourceFiles": verified,
        "runtime": {"blenderVersion": bpy.app.version_string,
                    "addonRepository": "https://github.com/Daniil-SV/gltf-Supercell-IO",
                    "addonCommit": ADDON_COMMIT,
                    "meshObjects": len(meshes), "vertices": vertex_count,
                    "polygons": polygon_count, "armatures": len(armatures),
                    "bones": bone_count, "actions": [a.name for a in bpy.data.actions],
                    "targetArmature": target.name, "targetHasAction": action is not None,
                    "targetAction": action.name if action else None,
                    "averageVertexDisplacementFrame0To24": pose_delta,
                    "textureImagesLoaded": len(bpy.data.images),
                    "renderedFrames": frames,
                    "renderMode": "Eevee Principled PBR preview using source-linked base color and normal plus APK shader-derived roughness (G) and metallic (A) channels"},
        "odinMaterialEvidence": odin_material_evidence,
        "materialPreview": material_preview,
        "warnings": warnings, "validationErrors": errors,
        "limitations": ["Original GLB/SCTX files are unchanged.",
                        "No external Neko/CDN/asset API is called.",
                        "MaterialMap roughness (G) and metallic (A) are connected using channel semantics read from the APK object3d_default and object3d_wind shaders; the Odin character.specularTex2D to runtime materialTexMaterial binding is not explicitly recorded in the APK.",
                        "MaterialMap AO (R) is preserved unconnected because Principled BSDF has no dedicated AO input; blue (B) is not read by the audited shader variants.",
                        "EmissionMap was decoded but retained unconnected because the exact runtime shader binding is not established.",
        "No animation file was imported because the logic source row carries animation names, not an exact GLB path relation.",
        "This is an engine-informed approximate PBR preview, not an exact Supercell character runtime shader/material render.",
                        "A sample render does not mark artwork mapping VERIFIED."]
    }
    (OUT / "render-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if not errors else 2

if __name__ == "__main__":
    try: raise SystemExit(main())
    except SystemExit: raise
    except Exception:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "fatal-error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        traceback.print_exc()
        raise
