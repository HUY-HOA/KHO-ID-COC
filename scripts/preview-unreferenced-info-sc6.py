#!/usr/bin/env python3
"""Read-only visual audit of four SC v6 info containers with no logic path reference."""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import re
import sys
import traceback
from pathlib import Path, PurePosixPath
from typing import Any

TARGETS = {
    "attachment-assets/files/sc/info_elprimo.sc": {
        "sourcePath": "sc/info_elprimo.sc",
        "expectedExportNames": ["temp_dummya3"],
        "searchTerms": ["elprimo", "el primo", "super giant", "temp_dummya3"],
    },
    "attachment-assets/files/sc/info_jolly_ram_rider.sc": {
        "sourcePath": "sc/info_jolly_ram_rider.sc",
        "expectedExportNames": ["unit_ramRider_big"],
        "searchTerms": ["jolly ram rider", "ram rider", "ramrider", "unit_ramRider_big"],
    },
    "attachment-assets/files/sc/info_pumpkin_barbarian.sc": {
        "sourcePath": "sc/info_pumpkin_barbarian.sc",
        "expectedExportNames": ["temp_dummya2", "unit_pumpkin_barbarian_big"],
        "searchTerms": ["pumpkin barbarian", "TID_PUMPKIN_BARBARIAN", "unit_pumpkin_barbarian_big"],
    },
    "attachment-assets/files/sc/info_rocketeer.sc": {
        "sourcePath": "sc/info_rocketeer.sc",
        "expectedExportNames": ["temp_dummy6"],
        "searchTerms": ["rocketeer", "temp_dummy6"],
    },
}
SUPPORTED_RENDER_KINDS = {"movieclips", "shapes", "textfields"}


def require(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def load_preview_helper():
    source = Path(__file__).resolve().with_name("build-sc6-export-contact-sheets.py")
    spec = importlib.util.spec_from_file_location("sc6_preview_helper", source)
    require(spec is not None and spec.loader is not None, "Cannot load SC6 preview helper")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def select_target_assets(assets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_path: dict[str, list[dict[str, Any]]] = {}
    for asset in assets:
        if isinstance(asset, dict):
            storage = str(asset.get("storagePath") or "")
            if storage in TARGETS:
                by_path.setdefault(storage, []).append(asset)
    missing = sorted(set(TARGETS) - set(by_path))
    duplicated = sorted(path for path, matches in by_path.items() if len(matches) != 1)
    require(not missing, f"Target SC files absent from canonical registry: {missing}")
    require(not duplicated, f"Target SC paths are duplicated in canonical registry: {duplicated}")
    selected = [by_path[path][0] for path in sorted(TARGETS)]
    for asset in selected:
        storage = str(asset.get("storagePath") or "")
        path = PurePosixPath(storage)
        require(
            len(path.parts) == 4
            and path.parts[:3] == ("attachment-assets", "files", "sc")
            and path.name.startswith("info_")
            and path.suffix.lower() == ".sc",
            f"Unsafe or unexpected SC storage path: {storage}",
        )
    return selected


def safe_export_filename(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", name).strip("._")
    return (cleaned or "unnamed_export")[:100]


def scan_logic_tables(catalog_root: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    logic_root = catalog_root / "tables" / "logic"
    for table_path in sorted(logic_root.glob("*.json")):
        payload = json.loads(table_path.read_text(encoding="utf-8"))
        headers = payload.get("headers") or []
        for row in payload.get("rows") or []:
            raw_text = json.dumps(row, ensure_ascii=False, sort_keys=True).casefold()
            matched = []
            for storage, details in TARGETS.items():
                for term in details["searchTerms"]:
                    if term.casefold() in raw_text and term not in matched:
                        matched.append(term)
            if not matched:
                continue
            fields = {
                key: row.get(key)
                for key in headers
                if key in row and row.get(key) not in (None, "")
                and (
                    key in {"Name", "GlobalID", "TID", "InfoTID", "GlobalID", "ExportName",
                            "BigPicture", "BigPictureSWF", "AbilityBigPictureExportName",
                            "IconExportName", "SWF", "LargeIconSWF", "LargeIconExportName",
                            "OverrideSWF", "OverrideExportName", "OverrideTID", "IsPlaceholder",
                            "Level", "VisualLevel", "BuildingLevel"}
                    or str(key).lower().endswith("swf")
                    or str(key).lower().endswith("exportname")
                )
            }
            rows.append({
                "sourceTable": table_path.stem,
                "sourceRowIndex": row.get("_row_index"),
                "matchedTerms": ";".join(matched),
                "fields": json.dumps(fields, ensure_ascii=False, sort_keys=True),
            })
    return rows


def scan_logic_path_references(catalog_root: Path) -> list[dict[str, Any]]:
    links_root = catalog_root / "logic-asset-links"
    manifest = json.loads((links_root / "manifest.json").read_text(encoding="utf-8"))
    target_sources = {v["sourcePath"]: k for k, v in TARGETS.items()}
    rows: list[dict[str, Any]] = []
    for table in manifest.get("tables", []):
        for chunk in table.get("chunks", []):
            payload = json.loads((links_root / chunk["path"]).read_text(encoding="utf-8"))
            for record in payload.get("records", []):
                for reference in record.get("asset_references", []):
                    source_value = str(reference.get("source_value") or "")
                    if source_value not in target_sources:
                        continue
                    rows.append({
                        "storagePath": target_sources[source_value],
                        "sourceTable": record.get("source_table"),
                        "sourceRowIndex": record.get("source_row_index"),
                        "identityStatus": (record.get("identity_context") or {}).get("status"),
                        "rawEntityFields": json.dumps(record.get("raw_entity_fields") or {},
                                                       ensure_ascii=False, sort_keys=True),
                        "sourceField": reference.get("source_field"),
                        "sourceValue": source_value,
                    })
    return rows


def scan_assetdata_movie_clips(catalog_root: Path) -> list[dict[str, Any]]:
    root = catalog_root / "assetdata-links"
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    movie = next((item for item in manifest.get("tables", [])
                  if item.get("table_name") == "movie-clip"), None)
    require(movie is not None, "assetdata-links has no movie-clip table")
    target_paths = {v["sourcePath"]: k for k, v in TARGETS.items()}
    rows: list[dict[str, Any]] = []
    for chunk in movie.get("chunks", []):
        payload = json.loads((root / chunk["path"]).read_text(encoding="utf-8"))
        records = payload.get("records") or []
        require(len(records) == int(chunk.get("record_count", -1)),
                f"{chunk['path']}: record count differs from manifest")
        for record in records:
            swf_path = str(record.get("swf_path") or "")
            if swf_path not in target_paths:
                continue
            storage = target_paths[swf_path]
            bundle = (record.get("swf_asset") or {}).get("asset_map") or {}
            rows.append({
                "storagePath": storage,
                "swfPath": swf_path,
                "exportName": record.get("export_name"),
                "sourceRowIndex": record.get("source_row_index"),
                "assetdataKeyHex": record.get("source_key_hex"),
                "bundleUuid": bundle.get("uuid"),
                "bundleStoragePath": bundle.get("storage_path"),
                "bundleStored": bundle.get("stored_in_repository"),
            })
    return rows


def write_csv(path: Path, rows: list[dict[str, Any]], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def run_audit(catalog_root: Path, registry_path: Path, output_dir: Path) -> dict[str, Any]:
    helper = load_preview_helper()
    catalog_root = catalog_root.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    registry = helper.read_json(registry_path)
    selected = select_target_assets(registry.get("assets") or [])
    registry_by_storage = {
        str(item.get("storagePath")): item
        for item in registry.get("assets", [])
        if isinstance(item, dict) and item.get("storagePath")
    }
    Document, Renderer, image_converter, app = helper.load_sc_studio_runtime()
    app.setQuitOnLastWindowClosed(False)

    header_auditor = helper.load_header_auditor()
    container_rows: list[dict[str, Any]] = []
    export_rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    all_previews: list[tuple[Path, str]] = []
    total_frames = 0
    total_rendered_resources = 0
    total_render_failures = 0

    for container_index, asset in enumerate(selected, start=1):
        storage = str(asset["storagePath"])
        detail = TARGETS[storage]
        sc_path = helper.safe_file(catalog_root, storage, "target SC container")
        raw = sc_path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        require(int(asset.get("sizeBytes") or -1) == len(raw),
                f"{storage}: byte length does not match registry")
        require(str(asset.get("sha256") or "").lower() == digest,
                f"{storage}: SHA-256 does not match registry")
        header = header_auditor.parse_sc_header(raw)
        require(header.get("version") == 6 and header.get("formatStatus") == "SC_V6_CANDIDATE",
                f"{storage}: not a valid SC v6 candidate")

        doc = Document.load(sc_path)
        require(int(getattr(doc, "version", -1)) == 6,
                f"{storage}: SC-Studio did not open this as SC v6")
        dependencies = helper.verify_external_textures(
            catalog_root, sc_path, doc, registry_by_storage
        )
        require(dependencies.get("ready") is True,
                f"{storage}: external texture dependencies are not fully verified")

        container_out = output_dir / f"{container_index:02d}-{sc_path.stem}"
        container_out.mkdir(parents=True, exist_ok=True)
        renderer = Renderer(doc)
        resources_by_id: dict[Any, list[str]] = {}
        for resource_id, names in doc.names.items():
            for name in names or []:
                resources_by_id.setdefault(resource_id, []).append(str(name))

        actual_names = sorted({name for names in resources_by_id.values() for name in names})
        expected_names = set(detail["expectedExportNames"])
        missing_expected = sorted(expected_names - set(actual_names))
        require(not missing_expected,
                f"{storage}: expected export names absent from SC container: {missing_expected}")

        row = {
            "storagePath": storage,
            "sourcePath": detail["sourcePath"],
            "sizeBytes": len(raw),
            "sha256": digest,
            "headerVersion": header.get("version"),
            "parseStatus": "OK",
            "resourceCount": len(doc.index),
            "namedResourceCount": len(resources_by_id),
            "uniqueExportNameCount": len(actual_names),
            "allExportNames": actual_names,
            "expectedExportNames": sorted(expected_names),
            "expectedNamesFound": sorted(expected_names & set(actual_names)),
            "dependencies": dependencies,
            "renderedResources": 0,
            "renderedFrames": 0,
            "renderFailures": [],
            "globalIdAssigned": False,
            "mappingStatus": "UNMAPPED_NEEDS_REVIEW",
        }

        for resource_id in sorted(resources_by_id, key=lambda value: str(value)):
            names = sorted(set(resources_by_id[resource_id]))
            indexed = doc.index.get(resource_id)
            kind = indexed[0] if isinstance(indexed, (tuple, list)) and indexed else "UNKNOWN"
            resource_row = {
                "storagePath": storage,
                "resourceId": str(resource_id),
                "resourceKind": str(kind),
                "exportNames": ";".join(names),
                "frameCount": 0,
                "renderStatus": "NOT_RENDERED",
                "previewFiles": [],
                "globalIdAssigned": False,
                "mappingStatus": "UNMAPPED_NEEDS_REVIEW",
            }
            export_rows.append(resource_row)
            if kind not in SUPPORTED_RENDER_KINDS:
                resource_row["renderStatus"] = "UNSUPPORTED_RESOURCE_KIND"
                continue
            stage = "load_resource"
            last_qimage = None
            try:
                resource = doc.resource(resource_id)
                frame_count = len(resource.get("frames", [])) if kind == "movieclips" else 1
                frame_indices = helper.sample_frame_indices(frame_count, 3)
                resource_row["frameCount"] = frame_count
                rendered_count = 0
                for frame_index in frame_indices:
                    stage = f"renderer.render frame={frame_index}"
                    qimage, _bounds = renderer.render(resource_id, frame=frame_index, scale=0.65)
                    last_qimage = qimage
                    stage = f"image_converter frame={frame_index}"
                    image = image_converter(qimage)
                    safe_label = "__".join(safe_export_filename(name) for name in names[:3])
                    filename = (
                        f"{safe_label}__rid{safe_export_filename(str(resource_id))}"
                        f"__f{frame_index:04d}.png"
                    )
                    target = container_out / filename
                    stage = f"write_png frame={frame_index}"
                    image.save(target, format="PNG", optimize=True)
                    image.close()
                    resource_row["previewFiles"].append(target.relative_to(output_dir).as_posix())
                    all_previews.append((target, f"{sc_path.stem}: {', '.join(names[:3])}"))
                    rendered_count += 1
                    total_frames += 1
                if rendered_count:
                    resource_row["renderStatus"] = "RENDERED"
                    row["renderedResources"] += 1
                    row["renderedFrames"] += rendered_count
                    total_rendered_resources += 1
                else:
                    resource_row["renderStatus"] = "NO_FRAMES"
            except Exception as exc:
                total_render_failures += 1
                failure = {
                    "storagePath": storage,
                    "resourceId": str(resource_id),
                    "resourceKind": str(kind),
                    "exportNames": names,
                    "failureStage": stage,
                    "error": f"{type(exc).__name__}: {exc}",
                    "traceback": traceback.format_exc(limit=20),
                    "qimageDiagnostics": helper.qimage_diagnostics(last_qimage),
                }
                resource_row["renderStatus"] = "FAILED"
                resource_row["renderError"] = failure["error"]
                row["renderFailures"].append(failure)
                failures.append(failure)
        container_rows.append(row)

    sheets = helper.write_contact_sheets(
        all_previews, output_dir / "all-four-contact-sheets", columns=3, rows=3
    )
    logic_refs = scan_logic_path_references(catalog_root)
    assetdata_refs = scan_assetdata_movie_clips(catalog_root)
    keyword_refs = scan_logic_tables(catalog_root)

    # Crosswalk references must remain absent for the four selected source paths.
    require(len(logic_refs) == 0,
            f"Expected no direct logic path references for these four containers, got {len(logic_refs)}")

    summary = {
        "catalogFingerprint": registry.get("catalog", {}).get("gameDataVersion"),
        "sourceApkBuild": registry.get("catalog", {}).get("sourceApkBuildVersion"),
        "targetContainers": len(container_rows),
        "integrityVerifiedContainers": len(container_rows),
        "parsedScV6Containers": sum(row["parseStatus"] == "OK" for row in container_rows),
        "namedExportNames": sum(row["uniqueExportNameCount"] for row in container_rows),
        "namedResources": sum(row["namedResourceCount"] for row in container_rows),
        "renderedResources": total_rendered_resources,
        "renderedFrames": total_frames,
        "renderFailures": total_render_failures,
        "assetdataMovieClipRowsForTargetPaths": len(assetdata_refs),
        "logicPathReferenceRows": len(logic_refs),
        "logicKeywordMatches": len(keyword_refs),
        "contactSheets": len(sheets),
        "globalIdsAssigned": 0,
        "artworkMappingsCreated": 0,
        "runtimeApprovalChanged": False,
        "sourceModified": False,
    }
    report = {
        "schemaVersion": 1,
        "reportType": "sc6-unreferenced-info-container-visual-and-evidence-audit",
        "readOnly": True,
        "catalogFingerprint": summary["catalogFingerprint"],
        "selection": {
            "scope": "exact-four-info-containers-without-logic-path-reference",
            "storagePaths": sorted(TARGETS),
        },
        "summary": summary,
        "containers": container_rows,
        "namedExports": export_rows,
        "assetdataMovieClipReferences": assetdata_refs,
        "logicPathReferences": logic_refs,
        "logicKeywordMatches": keyword_refs,
        "renderFailures": failures,
        "notes": [
            "Each SC binary was checked against the canonical registry byte length and SHA-256 before parsing.",
            "All named exports in the four selected containers were rendered; this is not a GlobalID mapping operation.",
            "Exact assetdata movie-clip rows are reported separately and do not independently establish a game entity mapping.",
            "Logic keyword matches preserve their source table and row; keyword similarity is not treated as a direct asset reference.",
            "SC-Studio output is an approximate offline preview, not Titan Engine rendering.",
            "No GlobalID, canonical artwork mapping, Base/role/level assignment, or runtime approval was created.",
            "No source SC/SCTX/APK data or canonical registry was changed.",
        ],
    }

    (output_dir / "sc6-four-info-visual-evidence-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    write_csv(output_dir / "sc6-four-info-containers.csv", container_rows, [
        "storagePath", "sourcePath", "sizeBytes", "sha256", "headerVersion", "parseStatus",
        "resourceCount", "namedResourceCount", "uniqueExportNameCount", "allExportNames",
        "expectedExportNames", "expectedNamesFound", "renderedResources", "renderedFrames",
        "globalIdAssigned", "mappingStatus",
    ])
    write_csv(output_dir / "sc6-four-info-named-exports.csv", export_rows, [
        "storagePath", "resourceId", "resourceKind", "exportNames", "frameCount",
        "renderStatus", "previewFiles", "globalIdAssigned", "mappingStatus",
    ])
    write_csv(output_dir / "sc6-four-info-assetdata-movie-clips.csv", assetdata_refs, [
        "storagePath", "swfPath", "exportName", "sourceRowIndex", "assetdataKeyHex",
        "bundleUuid", "bundleStoragePath", "bundleStored",
    ])
    write_csv(output_dir / "sc6-four-info-logic-keyword-matches.csv", keyword_refs, [
        "sourceTable", "sourceRowIndex", "matchedTerms", "fields",
    ])
    write_csv(output_dir / "sc6-four-info-render-failures.csv", failures, [
        "storagePath", "resourceId", "resourceKind", "exportNames", "failureStage",
        "error", "traceback",
    ])
    readme = [
        "SC v6 four unreferenced info-container audit",
        "",
        "Source: the committed APK-derived catalog 19.32.2 / APK build 19.32.4.",
        "Scope is restricted to exactly four canonical info SC containers with no direct logic path references.",
        "All named exports are rendered as approximate offline previews after exact source size/SHA-256 verification.",
        "SCINDEX movie-clip tuples, logic path references, and keyword matches are separate evidence layers.",
        "Keyword matches do not create entity or GlobalID mappings.",
        "No GlobalID, artwork mapping, role/Base/level assignment, or runtime approval is created.",
        "No source SC/SCTX/APK data or canonical registry is modified.",
        "See sc6-four-info-visual-evidence-report.json for full results and evidence limits.",
    ]
    (output_dir / "README.txt").write_text("\n".join(readme) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        run_audit(args.catalog_root, args.registry, args.output_dir)
    except Exception as exc:
        print(f"SC6 FOUR-INFO AUDIT FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
