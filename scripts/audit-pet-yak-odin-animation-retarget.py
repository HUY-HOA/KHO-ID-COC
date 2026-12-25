#!/usr/bin/env python3
"""Import the seven Mighty Yak Odin animation clips and retarget them onto the exact PetYakDefault rig."""

from __future__ import annotations
import hashlib
import importlib.util
import json
import os
import sys
import traceback
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(os.environ.get("GITHUB_WORKSPACE", Path.cwd()))
CATALOG = ROOT / "data/generated/19.32.2"
ASSETS = CATALOG / "3d-assets"
OUT = Path(os.environ.get("OUTPUT_DIR", "/tmp/coc-id-lio-pet-yak-animation-audit"))
GEOMETRY = "sc3d/yak_default_geo.glb"
CLIPS = [
    "sc3d/yak_default_attack1.glb",
    "sc3d/yak_default_cheer1.glb",
    "sc3d/yak_default_idle1.glb",
    "sc3d/yak_default_menu1.glb",
    "sc3d/yak_default_sleep1.glb",
    "sc3d/yak_default_stunned1.glb",
    "sc3d/yak_default_walk1.glb",
]

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def load_helper():
    path = ROOT / "scripts/render-supercell-odin-pet-yak.py"
    spec = importlib.util.spec_from_file_location("pet_yak_static_preview_helper", path)
    require(spec is not None and spec.loader is not None, "Cannot import Pet Yak preview helper")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module

def action_curve_count(action):
    count = 0
    try:
        for layer in action.layers:
            for strip in layer.strips:
                for channelbag in strip.channelbags:
                    count += len(channelbag.fcurves)
    except Exception:
        pass
    try:
        count = max(count, len(action.fcurves))
    except Exception:
        pass
    return count

def select_armature(target):
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.context.view_layer.update()

def matrix_delta(a, b):
    return max(abs(float(a[r][c] - b[r][c])) for r in range(4) for c in range(4))

def pose_deltas(target, rest_pose):
    values = []
    moved = 0
    for bone in target.pose.bones:
        baseline = rest_pose.get(bone.name)
        if baseline is None:
            continue
        amount = matrix_delta(bone.matrix_basis, baseline)
        values.append(amount)
        if amount > 1e-5:
            moved += 1
    return {
        "maxBoneMatrixBasisDelta": max(values, default=0.0),
        "movedBoneCount": moved,
        "testedBoneCount": len(values),
    }

def setup_camera_and_lights(meshes):
    scene = bpy.context.scene
    corners = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    lo = Vector((min(p.x for p in corners), min(p.y for p in corners), min(p.z for p in corners)))
    hi = Vector((max(p.x for p in corners), max(p.y for p in corners), max(p.z for p in corners)))
    center = (lo + hi) * 0.5
    extent = max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z)
    require(extent > 1e-6, "Imported Yak mesh has a degenerate bounding box")

    camera_data = bpy.data.cameras.new("PetYak_Animation_Audit_Camera")
    camera = bpy.data.objects.new("PetYak_Animation_Audit_Camera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = extent * 1.8
    direction = Vector((1.4, -2.1, 1.1)).normalized()
    camera.location = center + direction * extent * 3.3
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    if scene.world is None:
        scene.world = bpy.data.worlds.new("PetYak_Animation_Audit_World")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    if background is not None:
        background.inputs["Color"].default_value = (0.055, 0.065, 0.085, 1.0)
        background.inputs["Strength"].default_value = 0.48

    def add_light(name, offset, energy, size):
        data = bpy.data.lights.new(name, type="AREA")
        data.energy = energy * max(extent, 1.0) ** 2 * 0.03
        data.shape = "DISK"
        data.size = size
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(offset) * extent
        obj.rotation_euler = (center - obj.location).to_track_quat("-Z", "Y").to_euler()

    add_light("PetYak_Key", (1.0, -2.0, 2.5), 4500, extent * 1.8)
    add_light("PetYak_Fill", (-2.0, -1.0, 0.8), 2000, extent * 2.4)
    add_light("PetYak_Rim", (0.4, 1.8, 2.0), 3800, extent * 1.6)

def create_contact_sheet(rendered):
    from PIL import Image, ImageDraw
    tile_size, label_height, columns = 256, 34, 3
    rows = (len(rendered) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * tile_size, rows * (tile_size + label_height)), (24, 28, 35))
    draw = ImageDraw.Draw(sheet)
    for index, item in enumerate(rendered):
        source = Image.open(OUT / item["previewFile"]).convert("RGB")
        source.thumbnail((tile_size, tile_size))
        x = (index % columns) * tile_size
        y = (index // columns) * (tile_size + label_height)
        sheet.paste(source, (x + (tile_size - source.width) // 2, y + (tile_size - source.height) // 2))
        draw.text((x + 8, y + tile_size + 8), item["clipName"], fill=(245, 245, 245))
        source.close()
    target = OUT / "pet-yak-animation-contact-sheet.png"
    sheet.save(target, format="PNG", optimize=True)
    sheet.close()
    return target.name

def run():
    OUT.mkdir(parents=True, exist_ok=True)
    helper = load_helper()
    manifest = json.loads((ASSETS / "manifest.json").read_text("utf-8"))
    odin = json.loads((ASSETS / "odin-model-decode-report.json").read_text("utf-8"))
    manifest_by_path = {x["asset_path"]: x for x in manifest.get("assets", [])}
    odin_by_path = {x["storedPath"]: x for x in odin.get("models", [])}
    source_files = []
    for rel in [GEOMETRY, *CLIPS]:
        path = ASSETS / rel
        entry = manifest_by_path.get(rel)
        require(entry is not None and path.is_file(), f"Missing exact 3D source: {rel}")
        actual_sha = sha256(path)
        require(path.stat().st_size == int(entry["size_bytes"]), f"3D size mismatch: {rel}")
        require(actual_sha == entry["sha256"], f"3D SHA-256 mismatch: {rel}")
        row = {"path": rel, "sizeBytes": path.stat().st_size, "sha256": actual_sha, "manifestStatus": "PASS"}
        if rel in CLIPS:
            decoded = odin_by_path.get(rel)
            require(decoded is not None, f"Missing Odin metadata row: {rel}")
            require(decoded.get("decodeStatus") == "DECODED_METADATA"
                    and decoded.get("integrityStatus") == "VERIFIED"
                    and decoded.get("metadata", {}).get("odin", {}).get("status") == "VALID"
                    and decoded.get("metadata", {}).get("odin", {}).get("animationPresent") is True,
                    f"Invalid Odin animation metadata: {rel}")
            row["animationSummary"] = decoded["metadata"]["odin"]["animationSummary"]
        source_files.append(row)

    sys.path.insert(0, os.environ["ODIN_DEPS_ROOT"])
    sys.path.insert(0, os.environ["ODIN_ADDON_ROOT"])
    import requests
    def deny(*args, **kwargs):
        raise RuntimeError("External network calls disabled for this offline audit")
    requests.get = deny
    requests.post = deny

    helper.install_offline_stubs()
    helper.ensure_gltf_importer()
    bpy.ops.preferences.addon_enable(module="gltf_supercell_io")
    import gltf_supercell_io  # noqa: F401
    require("gltf_supercell_io" in bpy.context.preferences.addons, "Supercell Odin importer did not enable")

    geometry, _animation, direct_sources, texture_paths, shader_evidence = helper.verify_inputs()
    props = bpy.context.scene.glTFSupercellImporterProperties
    props.shader_preset = "None"
    props.fps_source = "SEQUENCE"
    props.apply_animation = False
    props.setup_timeline = False
    props.single_skeleton = True
    props.better_settings = True

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    imported = bpy.ops.import_scene.gltf(filepath=str(geometry))
    require("FINISHED" in imported, f"Pet Yak geometry import failed: {imported}")
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    armatures = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
    require(meshes, "Pet Yak geometry import produced no meshes")
    require(len(armatures) == 1, f"Expected one base rig, found {len(armatures)}")
    target = armatures[0]
    require(len(target.data.bones) >= 20, f"Pet Yak rig has too few bones: {len(target.data.bones)}")

    helper.apply_preview_material(meshes, texture_paths, shader_evidence)
    setup_camera_and_lights(meshes)
    results = []

    for rel in CLIPS:
        clip_path = ASSETS / rel
        clip_name = Path(rel).stem
        if target.animation_data is not None:
            target.animation_data.action = None
            try:
                target.animation_data.action_slot = None
            except Exception:
                pass
        select_armature(target)
        props.apply_animation = True
        props.setup_timeline = False
        props.fps_source = "SEQUENCE"

        imported = bpy.ops.import_scene.gltf(filepath=str(clip_path))
        require("FINISHED" in imported, f"Odin animation import failed for {rel}: {imported}")
        bpy.context.view_layer.update()

        animation_data = target.animation_data
        require(animation_data is not None and animation_data.action is not None,
                f"Odin clip did not retarget onto the base rig: {rel}")
        action = animation_data.action
        curves = action_curve_count(action)
        require(curves > 0, f"Retargeted action has no animation curves: {rel}")
        start_float, end_float = action.frame_range
        start = int(round(start_float))
        end = int(round(end_float))
        require(end > start, f"Invalid retargeted action frame range: {rel}")

        rest_pose = {bone.name: bone.matrix_basis.copy() for bone in target.pose.bones}
        sample_frames = sorted(set([start, int(round((start_float + end_float) / 2.0)), end]))
        pose_samples, vertex_samples = [], []
        for frame in sample_frames:
            bpy.context.scene.frame_set(frame)
            bpy.context.view_layer.update()
            pose_samples.append({"frame": frame, **pose_deltas(target, rest_pose)})
            vertex_samples.append({"frame": frame, "positions": helper.positions(meshes, frame)})

        max_pose_delta = max(x["maxBoneMatrixBasisDelta"] for x in pose_samples)
        moved_bones = max(x["movedBoneCount"] for x in pose_samples)
        start_positions = vertex_samples[0]["positions"]
        vertex_deltas = [
            {"frame": sample["frame"], "averageVertexDisplacement": helper.delta(start_positions, sample["positions"])}
            for sample in vertex_samples[1:]
        ]
        max_vertex_displacement = max(
            (x["averageVertexDisplacement"] or 0.0 for x in vertex_deltas), default=0.0
        )
        require(max_pose_delta > 1e-5 and moved_bones > 0,
                f"Retargeted action has no measurable bone motion: {rel}")

        midpoint = sample_frames[len(sample_frames) // 2]
        bpy.context.scene.frame_set(midpoint)
        bpy.context.view_layer.update()
        preview = OUT / f"{clip_name}-mid-frame.png"
        bpy.context.scene.render.filepath = str(preview)
        bpy.ops.render.render(write_still=True)
        require(preview.is_file() and preview.stat().st_size > 1024, f"Invalid render for {rel}")

        results.append({
            "clipPath": rel,
            "clipName": clip_name,
            "actionName": action.name,
            "frameRange": [start_float, end_float],
            "sampleFrames": sample_frames,
            "fps": bpy.context.scene.render.fps,
            "fcurveCount": curves,
            "poseSamples": pose_samples,
            "maxBonePoseDelta": max_pose_delta,
            "movedBoneCount": moved_bones,
            "vertexDisplacementSamples": vertex_deltas,
            "maxAverageVertexDisplacement": max_vertex_displacement,
            "previewFile": preview.name,
            "retargetStatus": "PASS",
        })

    contact_sheet = create_contact_sheet(results)
    report = {
        "schemaVersion": 1,
        "reportType": "pet-yak-odin-animation-retarget-audit",
        "catalogFingerprint": "19.32.2",
        "skinGlobalId": "52000082",
        "animationLogic": {
            "globalId": "5000452",
            "name": "PetYakDefault",
            "sourceRowIndex": 452,
            "sourceIndex": 4508,
            "stateNames": ["walk", "idle", "attack", "celebrate", "die", "sleep", "menu", "upgrade", "wardrobe"],
        },
        "runtime": {
            "blenderVersion": bpy.app.version_string,
            "odinImporterRepository": "https://github.com/Daniil-SV/gltf-Supercell-IO",
            "odinImporterCommit": os.environ.get("ODIN_PLUGIN_COMMIT"),
            "externalNetworkCallsAllowed": False,
            "baseGeometry": GEOMETRY,
            "baseArmature": target.name,
            "baseBoneCount": len(target.data.bones),
            "meshObjectCount": len(meshes),
            "directSourceFiles": direct_sources,
        },
        "sourceFiles": source_files,
        "clips": results,
        "summary": {
            "clipCount": len(results),
            "retargetedPassCount": sum(1 for x in results if x["retargetStatus"] == "PASS"),
            "renderedPreviewCount": len(results),
            "clipsWithMeasuredBoneMotion": sum(1 for x in results if x["maxBonePoseDelta"] > 1e-5),
            "clipsWithMeasuredVertexMotion": sum(1 for x in results if x["maxAverageVertexDisplacement"] > 1e-7),
            "contactSheet": contact_sheet,
        },
        "limitations": [
            "Offline Blender retarget/render test; not the original Android/Titan game runtime.",
            "The seven paths are exact tokens in the same PetYakDefault SCINDEX record; per-state semantic mapping is not inferred from filenames alone.",
            "Pet TID identity, Skin GlobalID 52000082 and animations_logic GlobalID 5000452 remain separate namespaces.",
        ],
    }
    require(report["summary"]["clipCount"] == 7 and report["summary"]["retargetedPassCount"] == 7,
            "Not all seven Odin animation clips retargeted successfully")
    (OUT / "pet-yak-odin-animation-retarget-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    return report

if __name__ == "__main__":
    try:
        run()
    except Exception:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "fatal-error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        traceback.print_exc()
        raise
