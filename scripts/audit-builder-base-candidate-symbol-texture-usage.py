#!/usr/bin/env python3
"""Trace Builder Base alternate-path SC exports to MovieClip, Shape, UV, texture and color-transform evidence."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable

PREVIEW_SCRIPT = Path(__file__).resolve().with_name("build-sc6-export-contact-sheets.py")
IDENTITY = [1, 0, 0, 1, 0, 0]
WHITE = [255, 255, 255, 255, 0, 0, 0]


class DiagnosticError(RuntimeError):
    """Raised when candidate symbol evidence cannot be safely audited."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise DiagnosticError(message)


def load_preview_module():
    spec = importlib.util.spec_from_file_location(
        "build_sc6_export_contact_sheets_for_candidate_texture_audit",
        PREVIEW_SCRIPT,
    )
    require(spec is not None and spec.loader is not None,
            "Cannot load scripts/build-sc6-export-contact-sheets.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def summarize_color_transform(value: Any) -> dict[str, Any]:
    try:
        color = [int(part) for part in value]
    except (TypeError, ValueError) as exc:
        raise DiagnosticError(f"Invalid color transform: {value!r}") from exc
    require(len(color) == 7, f"Color transform must have 7 components: {color!r}")
    return {
        "value": color,
        "is_white_identity": color == WHITE,
        "all_rgb_multipliers_zero": color[0] == 0 and color[1] == 0 and color[2] == 0,
        "any_rgb_multiplier_zero": any(color[i] == 0 for i in range(3)),
        "rgb_multipliers": color[:3],
        "alpha_multiplier": color[3],
        "rgb_add": color[4:7],
    }


def summarize_shape_command(command: dict[str, Any]) -> dict[str, Any]:
    vertices = command.get("vertices") or []
    require(isinstance(vertices, list), "Shape command vertices must be an array")
    uv = []
    for vertex in vertices:
        require(isinstance(vertex, (list, tuple)) and len(vertex) >= 4,
                f"Malformed shape vertex: {vertex!r}")
        uv.append((int(vertex[2]), int(vertex[3])))
    if not uv:
        return {
            "textureIndex": int(command.get("texture_index", -1)),
            "vertexCount": 0,
            "constantUv": False,
            "uvBounds": None,
        }
    u_values = [item[0] for item in uv]
    v_values = [item[1] for item in uv]
    return {
        "textureIndex": int(command.get("texture_index", -1)),
        "vertexCount": len(vertices),
        "constantUv": len(set(uv)) == 1,
        "uvBounds": {
            "u_min_16": min(u_values),
            "u_max_16": max(u_values),
            "v_min_16": min(v_values),
            "v_max_16": max(v_values),
            "u_min_normalized": min(u_values) / 65535.0,
            "u_max_normalized": max(u_values) / 65535.0,
            "v_min_normalized": min(v_values) / 65535.0,
            "v_max_normalized": max(v_values) / 65535.0,
        },
    }


def sample_frame_indices(frame_count: int, max_samples: int) -> list[int]:
    require(frame_count > 0, "MovieClip has no frames")
    require(max_samples >= 1, "Animation sample count must be positive")
    if max_samples <= 1 or frame_count <= max_samples:
        return list(range(frame_count)) if max_samples > 1 else [0]
    return sorted({
        round(i * (frame_count - 1) / (max_samples - 1))
        for i in range(max_samples)
    })


def inspect_export_resource_graph(
    doc: Any,
    resource_id: int,
    export_name: str,
    *,
    frame_resolver: Callable[[Any, dict[str, Any]], list[dict[str, Any]]],
    texture_decoder: Callable[[Any, dict[str, Any]], Any] | None = None,
    max_animation_samples: int = 2,
) -> dict[str, Any]:
    """Walk a candidate MovieClip graph using the same child-frame selection as SC-Studio."""
    require(resource_id in doc.index, f"Resource ID {resource_id} is absent from SC index")
    root_kind = doc.index[resource_id][0]
    require(root_kind == "movieclips",
            f"Candidate export {export_name} resource {resource_id} is {root_kind}, not movieclips")

    resource_cache: dict[int, dict[str, Any]] = {}

    def resource(rid: int) -> dict[str, Any]:
        if rid not in resource_cache:
            resource_cache[rid] = doc.resource(rid)
        return resource_cache[rid]

    root_obj = resource(resource_id)
    root_frames = frame_resolver(doc, root_obj)
    frame_indices = sample_frame_indices(len(root_frames), max_animation_samples)

    movieclip_ids: set[int] = set()
    shape_ids: set[int] = set()
    textfield_ids: set[int] = set()
    shape_commands: dict[tuple[int, int], dict[str, Any]] = {}
    placement_colors: Counter[tuple[int, ...]] = Counter()
    blend_modes: Counter[str] = Counter()
    traversal_cycles: list[list[int]] = []
    traversal_errors: list[str] = []

    def walk(
        rid: int,
        frame_index: int,
        stack: tuple[int, ...],
        color_chain: tuple[dict[str, Any], ...],
        blend_chain: tuple[int, ...],
    ) -> None:
        if rid in stack:
            traversal_cycles.append(list(stack) + [rid])
            return
        if len(stack) >= 64:
            traversal_errors.append(f"Maximum nesting depth reached at resource {rid}")
            return
        if rid not in doc.index:
            traversal_errors.append(f"Missing child resource ID {rid}")
            return

        kind = doc.index[rid][0]
        obj = resource(rid)

        if kind == "shapes":
            shape_ids.add(rid)
            for command_index, command in enumerate(obj.get("commands", [])):
                summary = summarize_shape_command(command)
                texture_index = summary["textureIndex"]
                if texture_index < 0:
                    traversal_errors.append(
                        f"Shape {rid} command {command_index} has invalid texture index {texture_index}"
                    )
                    continue
                shape_commands[(rid, command_index)] = {
                    **summary,
                    "shapeResourceId": rid,
                    "commandIndex": command_index,
                    "colorTransformChain": list(color_chain),
                    "blendModeChain": list(blend_chain),
                }
            return

        if kind == "textfields":
            textfield_ids.add(rid)
            return

        if kind != "movieclips":
            traversal_errors.append(f"Unsupported child kind {kind!r} for resource {rid}")
            return

        movieclip_ids.add(rid)
        frames = frame_resolver(doc, obj)
        if not frames:
            return
        selected = frames[frame_index % len(frames)]
        children = obj.get("children", [])
        for child_index, matrix, color in selected.get("placements", []):
            if child_index < 0 or child_index >= len(children):
                traversal_errors.append(
                    f"MovieClip {rid} child index {child_index} is out of range"
                )
                continue
            child = children[child_index]
            child_id = int(child["id"])
            child_kind = doc.index.get(child_id, (None,))[0]
            if child_kind == "modifiers":
                blend_modes[str(child.get("blend", 0))] += 1
                continue

            color_summary = summarize_color_transform(color)
            placement_colors[tuple(color_summary["value"])] += 1
            blend = int(child.get("blend", 0))
            blend_modes[str(blend)] += 1
            walk(
                child_id,
                frame_index,
                stack + (rid,),
                color_chain + (color_summary,),
                blend_chain + (blend,),
            )

    for frame_index in frame_indices:
        walk(resource_id, frame_index, (), (), ())

    texture_rows = doc.tables.get("Textures", {}).get("textures", [])
    texture_usage: dict[str, dict[str, Any]] = {}
    constant_uv_samples: dict[int, list[dict[str, Any]]] = defaultdict(list)

    for summary in shape_commands.values():
        texture_index = summary["textureIndex"]
        if texture_index >= len(texture_rows):
            traversal_errors.append(
                f"Shape {summary['shapeResourceId']} command {summary['commandIndex']} references texture {texture_index}, "
                f"but SC contains only {len(texture_rows)} texture records"
            )
            continue
        texture = texture_rows[texture_index]
        selected = texture.get("highres") or texture.get("lowres") or {}
        slot = texture_usage.setdefault(str(texture_index), {
            "textureIndex": texture_index,
            "shapeResourceIds": set(),
            "commandCount": 0,
            "vertexCount": 0,
            "constantUvCommandCount": 0,
            "uvBounds16": None,
            "externalTexture": selected.get("external_texture"),
            "width": selected.get("width"),
            "height": selected.get("height"),
            "pixelType": selected.get("pixel_type"),
            "textureFormat": selected.get("texture_format"),
        })
        slot["shapeResourceIds"].add(summary["shapeResourceId"])
        slot["commandCount"] += 1
        slot["vertexCount"] += summary["vertexCount"]
        slot["constantUvCommandCount"] += int(summary["constantUv"])
        bounds = summary["uvBounds"]
        if bounds is not None:
            current = slot["uvBounds16"]
            if current is None:
                slot["uvBounds16"] = {
                    "u_min": bounds["u_min_16"], "u_max": bounds["u_max_16"],
                    "v_min": bounds["v_min_16"], "v_max": bounds["v_max_16"],
                }
            else:
                current["u_min"] = min(current["u_min"], bounds["u_min_16"])
                current["u_max"] = max(current["u_max"], bounds["u_max_16"])
                current["v_min"] = min(current["v_min"], bounds["v_min_16"])
                current["v_max"] = max(current["v_max"], bounds["v_max_16"])
        if summary["constantUv"] and bounds is not None:
            constant_uv_samples[texture_index].append({
                "shapeResourceId": summary["shapeResourceId"],
                "commandIndex": summary["commandIndex"],
                "u16": bounds["u_min_16"],
                "v16": bounds["v_min_16"],
            })

    for key, slot in texture_usage.items():
        slot["shapeResourceIds"] = sorted(slot["shapeResourceIds"])
        if slot["uvBounds16"] is not None:
            bounds = slot["uvBounds16"]
            bounds["u_min_normalized"] = bounds["u_min"] / 65535.0
            bounds["u_max_normalized"] = bounds["u_max"] / 65535.0
            bounds["v_min_normalized"] = bounds["v_min"] / 65535.0
            bounds["v_max_normalized"] = bounds["v_max"] / 65535.0

        slot["constantUvSamplePixels"] = []
        texture_index = int(key)
        if texture_decoder is not None:
            texture = texture_rows[texture_index]
            selected = texture.get("highres") or texture.get("lowres") or {}
            image = texture_decoder(doc, selected).convert("RGBA")
            width, height = image.size
            pixels = list(image.getdata())
            visible = [pixel for pixel in pixels if pixel[3] > 0]
            slot["decodedWidth"] = width
            slot["decodedHeight"] = height
            slot["decodedVisiblePixelCount"] = len(visible)
            slot["decodedTransparentPixelCount"] = len(pixels) - len(visible)
            slot["decodedVisibleNonBlackPixelCount"] = sum(
                1 for red, green, blue, _alpha in visible if red or green or blue
            )
            slot["decodedUniqueVisibleRgbaColors"] = len(set(visible))
            for sample in constant_uv_samples.get(texture_index, []):
                x = min(width - 1, int(sample["u16"] / 65535.0 * width))
                y = min(height - 1, int(sample["v16"] / 65535.0 * height))
                slot["constantUvSamplePixels"].append({
                    **sample,
                    "x": x,
                    "y": y,
                    "rgba": list(image.getpixel((x, y))),
                })
            image.close()

    color_rows = [
        {
            **summarize_color_transform(list(value)),
            "placementCount": count,
        }
        for value, count in placement_colors.items()
    ]
    zero_rgb_count = sum(
        count for value, count in placement_colors.items()
        if value[0] == 0 and value[1] == 0 and value[2] == 0
    )
    return {
        "exportName": export_name,
        "rootResourceId": int(resource_id),
        "rootKind": root_kind,
        "rootFrameCount": len(root_frames),
        "sampledFrameIndices": frame_indices,
        "movieClipResourceIds": sorted(movieclip_ids),
        "shapeResourceIds": sorted(shape_ids),
        "textFieldResourceIds": sorted(textfield_ids),
        "shapeCommandCount": len(shape_commands),
        "shapeVertexCount": sum(row["vertexCount"] for row in shape_commands.values()),
        "placementCount": sum(placement_colors.values()),
        "blendModeCounts": dict(blend_modes),
        "colorTransforms": color_rows,
        "zeroRgbMultiplierPlacementCount": zero_rgb_count,
        "textureUsage": texture_usage,
        "traversalCycles": traversal_cycles,
        "traversalErrors": traversal_errors,
    }


def build_diagnostic_report(
    catalog_root: Path,
    registry_path: Path,
    candidate_crosswalk_path: Path,
    *,
    preview_module: Any,
    document_loader: Callable[[Path], Any],
    frame_resolver: Callable[[Any, dict[str, Any]], list[dict[str, Any]]],
    texture_decoder: Callable[[Any, dict[str, Any]], Any] | None = None,
    expected_candidate_count: int = 51,
    expected_source_pair_count: int = 45,
    expected_container_count: int = 2,
    max_animation_samples: int = 2,
) -> dict[str, Any]:
    registry = preview_module.read_json(registry_path)
    assets = registry.get("assets")
    require(isinstance(assets, list), "Canonical artwork registry has no assets array")
    sc_assets = [
        asset for asset in assets
        if isinstance(asset, dict)
        and str(asset.get("storagePath") or "").lower().endswith(".sc")
    ]
    by_storage = {str(asset["storagePath"]): asset for asset in sc_assets}
    grouped = preview_module.load_builder_base_path_candidate_export_candidates(
        candidate_crosswalk_path,
        sc_assets,
        expected_count=expected_candidate_count,
        expected_source_pair_count=expected_source_pair_count,
        expected_container_count=expected_container_count,
    )

    containers = []
    all_exports = []
    for storage_path in sorted(grouped):
        require(storage_path in by_storage, f"Candidate SC asset is absent from registry: {storage_path}")
        sc_path = preview_module.safe_file(catalog_root, storage_path, "candidate SC container")
        asset = by_storage[storage_path]
        binary = sc_path.read_bytes()
        require(len(binary) == int(asset.get("sizeBytes", -1)),
                f"{storage_path}: canonical registry size mismatch")
        digest = hashlib.sha256(binary).hexdigest()
        require(digest == str(asset.get("sha256") or "").lower(),
                f"{storage_path}: canonical registry SHA-256 mismatch")

        doc = document_loader(sc_path)
        require(int(getattr(doc, "version", -1)) == 6,
                f"{storage_path}: reader did not open SC v6")
        texture_rows = doc.tables.get("Textures", {}).get("textures", [])
        container_exports = []
        for export_name in sorted(grouped[storage_path]):
            evidence_rows = grouped[storage_path][export_name]
            resource_ids = sorted({
                int(resource_id)
                for resource_id, names in doc.names.items()
                if export_name in names
            })
            diagnostics = [
                inspect_export_resource_graph(
                    doc,
                    resource_id,
                    export_name,
                    frame_resolver=frame_resolver,
                    texture_decoder=texture_decoder,
                    max_animation_samples=max_animation_samples,
                )
                for resource_id in resource_ids
            ]
            source_fields = sorted({
                field
                for evidence in evidence_rows
                for field in evidence.get("candidateSourceExportFields", [])
            })
            source_global_ids = sorted({
                global_id
                for evidence in evidence_rows
                for global_id in evidence.get("candidateSourceGlobalIdsContextOnly", [])
            })
            row = {
                "storagePath": storage_path,
                "exportName": export_name,
                "candidateResourceIds": resource_ids,
                "candidateResourceCount": len(resource_ids),
                "sourceFields": source_fields,
                "sourceGlobalIdsContextOnly": source_global_ids,
                "exactPairStatus": "NO_EXACT_PAIR",
                "decisionStatus": "UNREVIEWED_DO_NOT_MAP",
                "resourceDiagnostics": diagnostics,
            }
            container_exports.append(row)
            all_exports.append(row)

        containers.append({
            "storagePath": storage_path,
            "sizeBytes": len(binary),
            "sha256": digest,
            "headerVersion": 6,
            "scResourceCount": len(doc.index),
            "exportNameCount": sum(len(names) for names in doc.names.values()),
            "textureCount": len(texture_rows),
            "candidateExportCount": len(container_exports),
            "exports": container_exports,
        })

    texture_indices = sorted({
        int(index)
        for row in all_exports
        for diagnostic in row["resourceDiagnostics"]
        for index in diagnostic["textureUsage"]
    })
    summary = {
        "candidateExportPairs": len(all_exports),
        "candidateContainers": len(containers),
        "candidateExportsFound": sum(bool(row["candidateResourceIds"]) for row in all_exports),
        "candidateExportsNotFound": sum(not bool(row["candidateResourceIds"]) for row in all_exports),
        "exportsWithShapeCommands": sum(
            any(diag["shapeCommandCount"] > 0 for diag in row["resourceDiagnostics"])
            for row in all_exports
        ),
        "exportsWithZeroRgbMultiplier": sum(
            any(diag["zeroRgbMultiplierPlacementCount"] > 0 for diag in row["resourceDiagnostics"])
            for row in all_exports
        ),
        "exportsWithTraversalErrors": sum(
            any(diag["traversalErrors"] for diag in row["resourceDiagnostics"])
            for row in all_exports
        ),
        "uniqueTextureIndicesUsedByContainer": {
            container["storagePath"]: sorted({
                int(index)
                for row in container["exports"]
                for diagnostic in row["resourceDiagnostics"]
                for index in diagnostic["textureUsage"]
            })
            for container in containers
        },
        "uniqueTextureIndicesOverall": texture_indices,
        "uniqueTextureIndexCount": len(texture_indices),
        "sourceModified": False,
        "artworkMappingsCreated": 0,
        "runtimeApprovalChanged": False,
    }
    return {
        "schemaVersion": 1,
        "reportType": "builder-base-alternate-path-symbol-texture-usage-audit",
        "catalogFingerprint": registry.get("catalog", {}).get("gameDataVersion"),
        "previewOnly": True,
        "sourceModified": False,
        "artworkMappingsCreated": 0,
        "runtimeApprovalChanged": False,
        "summary": summary,
        "containers": containers,
        "notes": [
            "This report traces alternate-path candidate exports through SC v6 MovieClip/Shape dependencies.",
            "Placement color transforms, blend modes, Shape texture indices, UV ranges and decoded texture pixel statistics are included.",
            "Name-only alternate-path candidates remain unapproved and are not promoted to exact source pairs or runtime mappings.",
            "This diagnostic uses SC-Studio 0.6.2 data structures; it does not claim to reproduce Titan Engine lookup or compositing.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--candidate-crosswalk", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-animation-samples", type=int, default=2)
    args = parser.parse_args()

    if not args.catalog_root.is_dir():
        print(f"Catalog root is not a directory: {args.catalog_root}", file=sys.stderr)
        return 1

    try:
        preview_module = load_preview_module()
        Document, _Renderer, _pil_image, _app = preview_module.load_sc_studio_runtime()
        from sc_studio.authoring import resolved_frames
        import sc_studio.rendering as rendering

        report = build_diagnostic_report(
            args.catalog_root,
            args.registry,
            args.candidate_crosswalk,
            preview_module=preview_module,
            document_loader=Document.load,
            frame_resolver=resolved_frames,
            texture_decoder=rendering.decode_texture,
            max_animation_samples=args.max_animation_samples,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except (DiagnosticError, RuntimeError, OSError, ValueError, KeyError) as exc:
        print(f"BUILDER BASE SYMBOL/TEXTURE AUDIT FAILED: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
