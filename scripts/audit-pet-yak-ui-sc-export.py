#!/usr/bin/env python3
"""Inspect and preview the exact hero_art_pet_yak symbol in the canonical SC v6 ui.sc."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

TARGET_STORAGE = "attachment-assets/files/sc/ui.sc"
TARGET_EXPORT = "hero_art_pet_yak"
EXPECTED_SIZE = 2_875_580
EXPECTED_SHA256 = "173525eb0fa6110dfc4d8917ec533e21d2b5b3c276e20d07c108862799daefe4"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def load_preview_helper():
    source = Path(__file__).resolve().with_name("build-sc6-export-contact-sheets.py")
    spec = importlib.util.spec_from_file_location("pet_yak_ui_sc_preview_helper", source)
    require(spec is not None and spec.loader is not None, "Cannot load SC6 preview helper")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def find_named_resources(doc_names: dict[Any, list[str]], export_name: str) -> list[dict[str, Any]]:
    matches: list[dict[str, Any]] = []
    for resource_id, names in doc_names.items():
        for index, name in enumerate(names or []):
            if str(name) == export_name:
                matches.append({"resourceId": str(resource_id), "nameIndex": index})
    return matches


def find_ascii_offsets(raw: bytes, token: str) -> list[int]:
    needle = token.encode("ascii")
    offsets: list[int] = []
    start = 0
    while True:
        index = raw.find(needle, start)
        if index < 0:
            break
        offsets.append(index)
        start = index + len(needle)
    return offsets


def run_audit(catalog_root: Path, registry_path: Path, output_dir: Path) -> dict[str, Any]:
    helper = load_preview_helper()
    catalog_root = catalog_root.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    registry = helper.read_json(registry_path)
    assets = registry.get("assets", [])
    target_assets = [x for x in assets if x.get("storagePath") == TARGET_STORAGE]
    require(len(target_assets) == 1, f"Expected one registry entry for {TARGET_STORAGE}")
    asset = target_assets[0]

    sc_path = helper.safe_file(catalog_root, TARGET_STORAGE, "Pet Yak UI SC container")
    raw = sc_path.read_bytes()
    actual_sha = hashlib.sha256(raw).hexdigest()
    require(len(raw) == EXPECTED_SIZE, "ui.sc binary size differs from audited source")
    require(actual_sha == EXPECTED_SHA256, "ui.sc binary SHA-256 differs from audited source")
    require(int(asset.get("sizeBytes") or -1) == len(raw), "ui.sc size differs from registry")
    require(str(asset.get("sha256") or "").lower() == actual_sha, "ui.sc SHA-256 differs from registry")

    header = helper.load_header_auditor().parse_sc_header(raw)
    require(header.get("version") == 6 and header.get("formatStatus") == "SC_V6_CANDIDATE",
            "ui.sc is not a valid SC v6 container")

    Document, Renderer, image_converter, app = helper.load_sc_studio_runtime()
    app.setQuitOnLastWindowClosed(False)
    doc = Document.load(sc_path)
    require(int(getattr(doc, "version", -1)) == 6, "SC-Studio did not load ui.sc as version 6")

    registry_by_storage = {
        str(item.get("storagePath")): item for item in assets if item.get("storagePath")
    }
    dependencies = helper.verify_external_textures(catalog_root, sc_path, doc, registry_by_storage)

    raw_offsets = find_ascii_offsets(raw, TARGET_EXPORT)
    named_matches = find_named_resources(doc.names, TARGET_EXPORT)
    named_evidence = []
    render_failures = []
    preview_files = []
    renderer = Renderer(doc)

    for match in named_matches:
        resource_id: Any = match["resourceId"]
        lookup_id = int(resource_id) if str(resource_id).isdigit() else resource_id
        indexed = doc.index.get(lookup_id)
        kind = indexed[0] if isinstance(indexed, (tuple, list)) and indexed else "UNKNOWN"
        resource_row = {**match, "resourceKind": str(kind), "frameCount": 0, "renderStatus": "NOT_RENDERED"}
        try:
            require(kind in {"movieclips", "shapes", "textfields"},
                    f"Unsupported resource kind for {TARGET_EXPORT}: {kind}")
            resource = doc.resource(lookup_id)
            frame_count = len(resource.get("frames", [])) if kind == "movieclips" else 1
            resource_row["frameCount"] = frame_count
            require(frame_count > 0, f"{TARGET_EXPORT} has no renderable frames")
            frame_indices = helper.sample_frame_indices(frame_count, 3)
            for frame_index in frame_indices:
                qimage, _bounds = renderer.render(lookup_id, frame=frame_index, scale=0.65)
                image = image_converter(qimage)
                target = output_dir / f"hero-art-pet-yak-rid-{resource_id}-f{frame_index:04d}.png"
                image.save(target, format="PNG", optimize=True)
                image.close()
                preview_files.append(target.name)
            resource_row["renderStatus"] = "RENDERED"
            resource_row["previewFiles"] = [
                f"hero-art-pet-yak-rid-{resource_id}-f{i:04d}.png" for i in frame_indices
            ]
        except Exception as exc:
            resource_row["renderStatus"] = "RENDER_FAILED"
            render_failures.append({
                "resourceId": str(resource_id),
                "resourceKind": str(kind),
                "error": f"{type(exc).__name__}: {exc}",
            })
        named_evidence.append(resource_row)

    if named_matches:
        classification = "NAMED_RESOURCE_FOUND"
    elif raw_offsets:
        classification = "BINARY_SYMBOL_TEXT_ONLY_NOT_IN_SC_STUDIO_NAMES"
    else:
        classification = "SYMBOL_NOT_FOUND"

    report = {
        "schemaVersion": 1,
        "reportType": "pet-yak-ui-sc-symbol-and-render-audit",
        "catalogFingerprint": registry.get("catalog", {}).get("gameDataVersion"),
        "source": {
            "storagePath": TARGET_STORAGE,
            "sizeBytes": len(raw),
            "sha256": actual_sha,
            "headerVersion": header.get("version"),
            "containerVersion": doc.version,
            "assetVerification": "EXACT_SIZE_AND_SHA256_MATCH",
        },
        "target": {
            "exportName": TARGET_EXPORT,
            "rawBinaryStringOffsets": raw_offsets,
            "scStudioNamedResourceMatches": named_evidence,
            "classification": classification,
        },
        "dependencies": dependencies,
        "renderedPreviewFiles": preview_files,
        "renderFailures": render_failures,
        "globalIdAssigned": False,
        "canonicalArtworkMappingCreated": False,
        "runtimeApprovalChanged": False,
        "sourceModified": False,
        "interpretation": (
            "An exact SC-Studio named resource exists and was rendered only for visual inspection."
            if any(x["renderStatus"] == "RENDERED" for x in named_evidence)
            else "Raw binary contains the symbol text, but SC-Studio did not expose it as a named resource; it remains unresolved."
            if classification == "BINARY_SYMBOL_TEXT_ONLY_NOT_IN_SC_STUDIO_NAMES"
            else "The symbol was not found in the raw binary or SC-Studio named resources."
        ),
    }
    (output_dir / "pet-yak-ui-sc-symbol-audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "classification": classification,
        "rawStringOffsets": raw_offsets,
        "namedResourceMatches": len(named_matches),
        "renderedPreviews": len(preview_files),
        "renderFailures": len(render_failures),
        "dependenciesReady": dependencies.get("ready"),
    }, ensure_ascii=False, indent=2))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = run_audit(args.catalog_root, args.registry, args.output_dir)
    except Exception as exc:
        print(f"PET YAK UI SC AUDIT FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 1 if report.get("renderFailures") else 0


if __name__ == "__main__":
    raise SystemExit(main())
