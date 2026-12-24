#!/usr/bin/env python3
from __future__ import annotations
import hashlib, json, math, os, sys, traceback, types
from enum import Enum
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(os.environ.get("GITHUB_WORKSPACE", Path.cwd()))
CAT = ROOT / "data/generated/19.32.2"
ASSETS = CAT / "3d-assets"
OUT = Path(os.environ.get("OUTPUT_DIR", "/tmp/coc-id-lio-3d-sample"))
GLOBAL_ID = "52000000"
ADDON_COMMIT = os.environ.get("ODIN_PLUGIN_COMMIT", "unknown")
EXPECTED = {
    "Geometry": "sc3d/barbking_default_geo.glb",
    "MaterialMap": "sc3d/barbking_default2_01_material.sctx",
    "NormalMap": "sc3d/barbking_default2_01_normal.sctx",
    "Texture": "sc3d/barbking_default2_01.sctx",
}
ANIMATION = "sc3d/barbking_default_idle1.glb"

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for part in iter(lambda: f.read(1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()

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
    anim_entry = entries.get(ANIMATION)
    if not anim_entry:
        raise RuntimeError("Missing idle animation manifest entry")
    anim_path = ASSETS / anim_entry["stored_path"]
    if not anim_path.is_file() or anim_path.stat().st_size != int(anim_entry["size_bytes"]):
        raise RuntimeError("Idle animation file/size mismatch")
    anim_sha = digest(anim_path)
    if anim_sha != anim_entry["sha256"]:
        raise RuntimeError("Idle animation SHA mismatch")
    verified.append({"field": "AnimationSample", "path": ANIMATION,
                     "sizeBytes": anim_path.stat().st_size, "sha256": anim_sha, "status": "PASS"})
    return CAT / rows["Geometry"]["storagePath"], anim_path, verified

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

def render(meshes):
    scene = bpy.context.scene
    corners = [obj.matrix_world @ Vector(c) for obj in meshes for c in obj.bound_box]
    lo = Vector((min(p.x for p in corners), min(p.y for p in corners), min(p.z for p in corners)))
    hi = Vector((max(p.x for p in corners), max(p.y for p in corners), max(p.z for p in corners)))
    center = (lo + hi) * 0.5
    extent = max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z)
    if extent <= 1e-6: raise RuntimeError("Model bounding box is degenerate")
    data = bpy.data.cameras.new("CoC_ID_LIO_Sample_Camera")
    camera = bpy.data.objects.new("CoC_ID_LIO_Sample_Camera", data)
    scene.collection.objects.link(camera); scene.camera = camera
    data.type = "ORTHO"; data.ortho_scale = extent * 1.8
    direction = Vector((1.4, -2.1, 1.1)).normalized()
    camera.location = center + direction * extent * 3.3
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 1024; scene.render.resolution_y = 1024
    scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    if scene.world is None: scene.world = bpy.data.worlds.new("CoC_ID_LIO_World")
    scene.world.color = (0.025, 0.025, 0.03)
    shade = scene.display.shading
    shade.light = "STUDIO"; shade.color_type = "SINGLE"
    shade.single_color = (0.78, 0.78, 0.82); shade.background_type = "WORLD"
    shade.show_shadows = True; shade.show_cavity = True; shade.cavity_type = "BOTH"
    if hasattr(shade, "show_outline"): shade.show_outline = True
    if hasattr(shade, "show_specular_highlight"): shade.show_specular_highlight = False
    out = []
    for frame in (0, 24, 48):
        scene.frame_set(frame)
        path = OUT / ("barbarian-king-frame-%03d.png" % frame)
        scene.render.filepath = str(path); bpy.ops.render.render(write_still=True)
        if not path.is_file() or path.stat().st_size < 1024:
            raise RuntimeError("Render output missing/invalid: " + str(path))
        out.append({"frame": frame, "file": path.name, "sizeBytes": path.stat().st_size})
    return out

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    geometry, animation, verified = verify_inputs()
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
    props.apply_animation = True; props.setup_timeline = True
    props.single_skeleton = True; props.better_settings = True
    result = bpy.ops.import_scene.gltf(filepath=str(geometry))
    if "FINISHED" not in result: raise RuntimeError("Odin geometry import failed: " + str(result))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    armatures = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    if not meshes or not armatures: raise RuntimeError("No mesh/armature imported")
    target = armatures[0]
    bpy.ops.object.select_all(action="DESELECT"); target.select_set(True)
    bpy.context.view_layer.objects.active = target
    result = bpy.ops.import_scene.gltf(filepath=str(animation))
    if "FINISHED" not in result: raise RuntimeError("Idle animation import failed: " + str(result))
    bpy.context.view_layer.update()
    action = target.animation_data.action if target.animation_data else None
    try: bpy.ops.preferences.addon_disable(module="gltf_supercell_io")
    except Exception as exc: print("Addon cleanup warning:", exc)
    vertex_count = sum(len(o.data.vertices) for o in meshes)
    polygon_count = sum(len(o.data.polygons) for o in meshes)
    bone_count = sum(len(o.data.bones) for o in armatures)
    pose_delta = delta(positions(meshes, 0), positions(meshes, 24))
    frames = render(meshes)
    errors = []
    if vertex_count == 0 or polygon_count == 0: errors.append("Empty mesh geometry")
    if bone_count == 0: errors.append("No skeletal bones")
    warnings = []
    if action is None: warnings.append("Idle animation was not retargeted to the target armature")
    if pose_delta is not None and pose_delta <= 1e-7: warnings.append("No visible mesh displacement between frames 0 and 24")
    report = {
        "status": "PASS" if not errors else "FAIL",
        "sample": {"name": "Barbarian King default", "globalId": GLOBAL_ID,
                   "geometry": str(geometry.relative_to(ROOT)),
                   "animation": str(animation.relative_to(ROOT))},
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
                    "renderMode": "Workbench; SCTX conversion/Supercell shaders disabled"},
        "warnings": warnings, "validationErrors": errors,
        "limitations": ["Original GLB/SCTX files are unchanged.",
                        "No external Neko/CDN/asset API is called.",
                        "Textures and Supercell shader materials are not decoded in this test.",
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
