#!/usr/bin/env python3
"""Render and audit every named export from the 18 unlinked info SC containers with exact logic-path references."""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import re
import sys
import traceback
from pathlib import Path
from typing import Any

EXPECTED_CONTAINERS = 18
EXPECTED_LOGIC_REFERENCE_ROWS = 38
EXPECTED_UNIQUE_EXPORT_NAMES = 39
PREVIOUSLY_AUDITED_NO_PATH = {
    "attachment-assets/files/sc/info_elprimo.sc",
    "attachment-assets/files/sc/info_jolly_ram_rider.sc",
    "attachment-assets/files/sc/info_pumpkin_barbarian.sc",
    "attachment-assets/files/sc/info_rocketeer.sc",
}
RENDERABLE_KINDS = {"movieclips", "shapes", "textfields"}


def require(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    require(spec is not None and spec.loader is not None, f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def safe_export_name(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(value)).strip("._")
    return (cleaned or "unnamed_export")[:100]


def select_logic_referenced_assets(assets: list[dict[str, Any]],
                                   logic_refs: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    selected = [
        asset for asset in assets
        if isinstance(asset, dict)
        and str(asset.get("storagePath") or "") in logic_refs
        and bool(logic_refs[str(asset.get("storagePath") or "")])
    ]
    selected.sort(key=lambda x: str(x.get("storagePath") or ""))
    return selected


def write_csv(path: Path, rows: list[dict[str, Any]], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            normalized = {
                key: json.dumps(value, ensure_ascii=False, sort_keys=True)
                if isinstance(value, (dict, list)) else value
                for key, value in row.items()
            }
            writer.writerow(normalized)


def run_audit(catalog_root: Path, registry_path: Path, output_dir: Path,
              *, scale: float = 0.6, animation_samples: int = 3) -> dict[str, Any]:
    require(0 < scale <= 2, "scale must be in (0, 2]")
    require(animation_samples >= 1, "animation samples must be positive")
    catalog_root = catalog_root.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    inventory = load_module(
        "inventory_unmapped_info_for_preview",
        Path(__file__).resolve().with_name("inventory-unmapped-info-sc6.py"),
    )
    helper = inventory.load_preview_builder()
    registry = helper.read_json(registry_path)
    assets = registry.get("assets")
    require(isinstance(assets, list), "Canonical artwork registry has no assets array")

    sc_candidates = [
        item for item in assets
        if isinstance(item, dict)
        and (str(item.get("storagePath") or "").lower().endswith(".sc")
             or str(item.get("mimeType") or "").lower() == helper.SC_MIME)
    ]
    all_direct = helper.load_direct_global_id_export_candidates(catalog_root, sc_candidates)
    info_assets = [item for item in sc_candidates if inventory.is_canonical_info_sc(item)]
    direct_paths = {
        str(item.get("storagePath") or "")
        for item in info_assets
        if str(item.get("storagePath") or "") in all_direct
    }
    unmapped_assets = inventory.select_unmapped_info_sc_candidates(
        sc_candidates, direct_paths, expected_count=22
    )
    unmapped_paths = {str(item["storagePath"]) for item in unmapped_assets}
    logic_refs = inventory.collect_logic_reference_evidence(
        catalog_root, unmapped_paths, helper
    )
    selected = select_logic_referenced_assets(unmapped_assets, logic_refs)
    require(len(unmapped_assets) == 22, f"Expected 22 no-direct-GlobalID info containers, found {len(unmapped_assets)}")
    require(len(selected) == EXPECTED_CONTAINERS,
            f"Expected exactly {EXPECTED_CONTAINERS} containers with logic-path references, found {len(selected)}")
    require(not (set(x["storagePath"] for x in selected) & PREVIOUSLY_AUDITED_NO_PATH),
            "Previously audited four no-path containers leaked into this batch")
    logic_rows = [row for storage in sorted(logic_refs) for row in logic_refs[storage]]
    require(len(logic_rows) == EXPECTED_LOGIC_REFERENCE_ROWS,
            f"Expected {EXPECTED_LOGIC_REFERENCE_ROWS} logic reference rows, found {len(logic_rows)}")
    require(all(row.get("identityContextStatus") == "no_direct_global_id" and not row.get("directGlobalId")
                for row in logic_rows),
            "A selected source record unexpectedly has direct GlobalID identity evidence")

    registry_by_storage = {
        str(item.get("storagePath")): item
        for item in assets if isinstance(item, dict) and item.get("storagePath")
    }
    header_auditor = helper.load_header_auditor()
    Document, Renderer, image_converter, app = helper.load_sc_studio_runtime()
    app.setQuitOnLastWindowClosed(False)

    container_rows: list[dict[str, Any]] = []
    export_rows: list[dict[str, Any]] = []
    all_previews: list[tuple[Path, str]] = []
    failures: list[dict[str, Any]] = []
    total_rendered_resources = 0
    total_rendered_frames = 0
    total_expected_exports = 0
    parsed_count = integrity_count = dependency_ready_count = 0
    all_assetdata_exports = 0

    for container_index, asset in enumerate(selected, start=1):
        storage = str(asset["storagePath"])
        path = helper.safe_file(catalog_root, storage, "logic-referenced info SC")
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        require(int(asset.get("sizeBytes") or -1) == len(raw),
                f"{storage}: size mismatch against canonical registry")
        require(str(asset.get("sha256") or "").lower() == digest,
                f"{storage}: SHA-256 mismatch against canonical registry")
        integrity_count += 1

        header = header_auditor.parse_sc_header(raw)
        require(header.get("version") == 6 and header.get("formatStatus") == "SC_V6_CANDIDATE",
                f"{storage}: not a valid SC v6 candidate")
        doc = Document.load(path)
        require(int(getattr(doc, "version", -1)) == 6,
                f"{storage}: SC-Studio did not parse SC v6")
        parsed_count += 1
        dependencies = helper.verify_external_textures(
            catalog_root, path, doc, registry_by_storage
        )
        require(dependencies.get("ready") is True,
                f"{storage}: external texture dependencies failed exact verification")
        dependency_ready_count += 1

        refs = logic_refs.get(storage, [])
        linked_names = sorted({
            str(export.get("exportName"))
            for ref in refs for export in ref.get("assetdataExports") or []
            if export.get("exportName")
        })
        all_assetdata_exports += sum(
            len(ref.get("assetdataExports") or []) for ref in refs
        )

        resources_by_id: dict[Any, list[str]] = {}
        for resource_id, names in doc.names.items():
            for name in names or []:
                resources_by_id.setdefault(resource_id, []).append(str(name))
        all_names = sorted({
            name for names in resources_by_id.values() for name in names
        })
        total_expected_exports += len(all_names)
        container_out = output_dir / f"{container_index:02d}-{safe_export_name(path.stem)}"
        container_out.mkdir(parents=True, exist_ok=True)
        renderer = Renderer(doc)
        row = {
            "storagePath": storage,
            "sourcePath": storage.removeprefix("attachment-assets/files/"),
            "sizeBytes": len(raw),
            "sha256": digest,
            "headerVersion": header.get("version"),
            "parseStatus": "OK",
            "resourceCount": len(doc.index),
            "namedResourceCount": len(resources_by_id),
            "uniqueExportNameCount": len(all_names),
            "logicReferenceCount": len(refs),
            "logicSourceTables": sorted({str(ref.get("sourceTable")) for ref in refs}),
            "logicLinkedExportNames": linked_names,
            "allExportNames": all_names,
            "dependencies": dependencies,
            "renderedResources": 0,
            "renderedFrames": 0,
            "renderFailures": [],
            "globalIdAssigned": False,
            "mappingStatus": "UNMAPPED_NEEDS_REVIEW",
        }

        for resource_id in sorted(resources_by_id, key=lambda x: str(x)):
            names = sorted(set(resources_by_id[resource_id]))
            indexed = doc.index.get(resource_id)
            kind = indexed[0] if isinstance(indexed, (tuple, list)) and indexed else "UNKNOWN"
            resource_row = {
                "storagePath": storage,
                "resourceId": str(resource_id),
                "resourceKind": str(kind),
                "exportNames": names,
                "frameCount": 0,
                "sampledFrameIndices": [],
                "renderStatus": "NOT_RENDERED",
                "previewFiles": [],
                "globalIdAssigned": False,
                "mappingStatus": "UNMAPPED_NEEDS_REVIEW",
            }
            export_rows.append(resource_row)
            if kind not in RENDERABLE_KINDS:
                resource_row["renderStatus"] = "UNSUPPORTED_RESOURCE_KIND"
                failures.append({
                    "storagePath": storage,
                    "resourceId": str(resource_id),
                    "resourceKind": str(kind),
                    "exportNames": names,
                    "error": "UNSUPPORTED_RESOURCE_KIND",
                })
                continue

            stage = "load_resource"
            last_qimage = None
            try:
                resource = doc.resource(resource_id)
                frame_count = len(resource.get("frames", [])) if kind == "movieclips" else 1
                samples = helper.sample_frame_indices(frame_count, animation_samples)
                resource_row["frameCount"] = frame_count
                resource_row["sampledFrameIndices"] = samples
                for frame_index in samples:
                    stage = f"renderer.render frame={frame_index}"
                    qimage, _bounds = renderer.render(
                        resource_id, frame=frame_index, scale=scale
                    )
                    last_qimage = qimage
                    stage = f"image_converter frame={frame_index}"
                    image = image_converter(qimage)
                    base = "__".join(safe_export_name(name) for name in names[:3])
                    filename = f"{base}__rid{safe_export_name(str(resource_id))}__f{frame_index:04d}.png"
                    target = container_out / filename
                    stage = f"write_png frame={frame_index}"
                    image.save(target, format="PNG", optimize=True)
                    image.close()
                    resource_row["previewFiles"].append(target.relative_to(output_dir).as_posix())
                    label = f"{path.stem}: {', '.join(names[:3])} [frame {frame_index}]"
                    all_previews.append((target, label))
                    row["renderedFrames"] += 1
                    total_rendered_frames += 1
                if samples:
                    resource_row["renderStatus"] = "RENDERED"
                    row["renderedResources"] += 1
                    total_rendered_resources += 1
                else:
                    resource_row["renderStatus"] = "NO_FRAMES"
                    failures.append({
                        "storagePath": storage, "resourceId": str(resource_id),
                        "resourceKind": str(kind), "exportNames": names,
                        "error": "NO_FRAMES",
                    })
            except Exception as exc:
                resource_row["renderStatus"] = "FAILED"
                failure = {
                    "storagePath": storage,
                    "resourceId": str(resource_id),
                    "resourceKind": str(kind),
                    "exportNames": names,
                    "failureStage": stage,
                    "error": f"{type(exc).__name__}: {exc}",
                    "traceback": traceback.format_exc(limit=18),
                    "qimageDiagnostics": helper.qimage_diagnostics(last_qimage),
                }
                resource_row["renderError"] = failure["error"]
                row["renderFailures"].append(failure)
                failures.append(failure)
        row["previewImageCount"] = sum(len(x["previewFiles"]) for x in export_rows
                                       if x["storagePath"] == storage)
        container_rows.append(row)

    sheets = helper.write_contact_sheets(
        all_previews, output_dir / "contact-sheets", columns=4, rows=4
    )
    summary = {
        "catalogFingerprint": registry.get("catalog", {}).get("gameDataVersion"),
        "sourceApkBuild": registry.get("catalog", {}).get("sourceApkBuildVersion"),
        "noDirectGlobalIdInfoContainersInBaseline": len(unmapped_assets),
        "previouslyAuditedNoPathContainersExcluded": len(PREVIOUSLY_AUDITED_NO_PATH),
        "targetContainers": len(selected),
        "integrityVerifiedContainers": integrity_count,
        "parsedScV6Containers": parsed_count,
        "containersWithDependenciesReady": dependency_ready_count,
        "logicReferenceRows": len(logic_rows),
        "logicAssetdataExportPairs": all_assetdata_exports,
        "uniqueLogicSourceTables": sorted({str(row.get("sourceTable")) for row in logic_rows}),
        "namedExportNames": total_expected_exports,
        "renderedResources": total_rendered_resources,
        "renderedFrames": total_rendered_frames,
        "renderFailures": len(failures),
        "contactSheets": len(sheets),
        "globalIdsAssigned": 0,
        "artworkMappingsCreated": 0,
        "runtimeApprovalChanged": False,
        "sourceModified": False,
    }
    report = {
        "schemaVersion": 1,
        "reportType": "sc6-logic-referenced-info-containers-visual-evidence-audit",
        "readOnly": True,
        "catalogFingerprint": summary["catalogFingerprint"],
        "sourceApkBuild": summary["sourceApkBuild"],
        "selection": {
            "scope": "exact-18-info-containers-with-logic-path-references-no-direct-global-id",
            "storagePaths": [str(item["storagePath"]) for item in selected],
            "previouslyAuditedNoPathContainersExcluded": sorted(PREVIOUSLY_AUDITED_NO_PATH),
        },
        "summary": summary,
        "containers": container_rows,
        "namedExports": export_rows,
        "logicReferences": logic_rows,
        "renderFailures": failures,
        "contactSheets": [
            {"path": sheet["path"].replace(output_dir.as_posix() + "/", ""),
             "resourceCount": sheet["resourceCount"]}
            for sheet in sheets
        ],
        "notes": [
            "The 18 selected containers are exact members of the 22 no-direct-GlobalID inventory and each has at least one direct logic source path reference.",
            "All 18 SC binaries were validated against canonical registry size and SHA-256 before parsing.",
            "All named exports are rendered; animation samples are frame 0, middle and last (up to configured sample count).",
            "Logic records retain no_direct_global_id status; source TID/name and export matches do not create GlobalIDs.",
            "Assetdata movie-clip matches are exact path plus ExportName tuples; they prove export/bundle evidence, not entity GlobalID ownership.",
            "SC-Studio output is approximate offline rendering, not Titan Engine output.",
            "No GlobalID, artwork mapping, Base/role/level assignment or runtime approval was created.",
            "No SC/SCTX/APK source bytes, canonical registry or source manifests were modified.",
        ],
    }
    (output_dir / "sc6-18-info-visual-evidence-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    write_csv(output_dir / "sc6-18-info-containers.csv", container_rows, [
        "storagePath", "sourcePath", "sizeBytes", "sha256", "headerVersion", "parseStatus",
        "resourceCount", "namedResourceCount", "uniqueExportNameCount", "logicReferenceCount",
        "logicSourceTables", "logicLinkedExportNames", "allExportNames", "renderedResources",
        "renderedFrames", "previewImageCount", "globalIdAssigned", "mappingStatus",
    ])
    write_csv(output_dir / "sc6-18-info-named-exports.csv", export_rows, [
        "storagePath", "resourceId", "resourceKind", "exportNames", "frameCount",
        "sampledFrameIndices", "renderStatus", "previewFiles", "globalIdAssigned", "mappingStatus",
    ])
    write_csv(output_dir / "sc6-18-info-logic-references.csv", logic_rows, [
        "storagePath", "sourceTable", "sourceRowIndex", "identityContextStatus",
        "directGlobalId", "entityName", "entityTID", "sourceField", "sourceValue",
        "referenceOrigin", "assetMapStatus", "assetdataExports", "rawEntityFields",
    ])
    write_csv(output_dir / "sc6-18-info-render-failures.csv", failures, [
        "storagePath", "resourceId", "resourceKind", "exportNames", "failureStage",
        "error", "traceback",
    ])
    readme = [
        "SC v6 visual audit — 18 info containers with direct logic path references but no direct GlobalID.",
        "",
        "Catalog: 19.32.2; source APK: 19.32.4.",
        "All source files are checked against canonical registry byte size and SHA-256 before parsing.",
        "All named exports are rendered with up to 3 animation samples (first, middle, last).",
        "Exact assetdata links and logic source rows are retained in the report and CSV.",
        "No GlobalID is inferred from TID, Name, ExportName or visual appearance.",
        "No GlobalID, canonical artwork mapping, runtime approval, SC/SCTX/APK source bytes or canonical registry changed.",
        "See sc6-18-info-visual-evidence-report.json for detailed evidence and limitations.",
    ]
    (output_dir / "README.txt").write_text("\n".join(readme) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--scale", type=float, default=0.6)
    parser.add_argument("--animation-samples", type=int, default=3)
    args = parser.parse_args()
    try:
        run_audit(args.catalog_root, args.registry, args.output_dir,
                  scale=args.scale, animation_samples=args.animation_samples)
    except Exception as exc:
        print(f"SC6 18-INFO AUDIT FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
