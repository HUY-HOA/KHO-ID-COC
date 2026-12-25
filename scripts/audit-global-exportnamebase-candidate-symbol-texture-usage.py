#!/usr/bin/env python3
"""Trace all global ExportNameBase alternate-path candidates through SC v6 resources."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path, PurePosixPath
from typing import Any, Callable

CANDIDATE_COLUMNS = {
    "catalog_fingerprint", "source_container_path", "export_name",
    "source_path_exact_pair_status", "candidate_swf_path",
    "candidate_path_evidence_matches", "candidate_swf_asset_mapping_status",
    "candidate_stored_container_path", "candidate_stored_container_sha256",
    "candidate_status", "decision_status", "runtime_mapping_status",
    "asset_role_status",
}

class AuditError(RuntimeError):
    pass

def require(ok: bool, message: str) -> None:
    if not ok:
        raise AuditError(message)

def safe_file(root: Path, relative: str, label: str) -> Path:
    raw = str(relative or "").replace("\\", "/")
    pure = PurePosixPath(raw)
    require(bool(raw) and not pure.is_absolute() and ".." not in pure.parts,
            f"{label}: unsafe relative path {raw!r}")
    path = (root / Path(*pure.parts)).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError as exc:
        raise AuditError(f"{label}: path escapes catalog root: {raw}") from exc
    require(path.is_file(), f"{label}: missing file {raw}")
    return path

def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AuditError(f"Cannot read JSON {path}: {exc}") from exc
    require(isinstance(value, dict), f"Expected JSON object at {path}")
    return value

def read_candidate_rows(path: Path) -> list[dict[str, str]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            require(reader.fieldnames is not None, "Candidate CSV has no header")
            missing = sorted(CANDIDATE_COLUMNS - set(reader.fieldnames))
            require(not missing, f"Candidate CSV is missing columns: {missing}")
            return [{key: (value or "") for key, value in row.items()}
                    for row in reader]
    except OSError as exc:
        raise AuditError(f"Cannot read candidate CSV {path}: {exc}") from exc

def build_candidate_groups(
    rows: list[dict[str, str]],
    *,
    expected_source_pair_count: int = 93,
    expected_container_count: int = 1,
) -> dict[str, dict[str, list[dict[str, str]]]]:
    require(len(rows) == expected_source_pair_count,
            f"Expected {expected_source_pair_count} global source pairs, found {len(rows)}")
    source_pairs: set[tuple[str, str]] = set()
    groups: dict[str, dict[str, list[dict[str, str]]]] = defaultdict(lambda: defaultdict(list))
    containers: set[str] = set()
    for number, row in enumerate(rows, start=2):
        source_path = row["source_container_path"]
        export_name = row["export_name"]
        candidate_path = row["candidate_swf_path"]
        storage_path = row["candidate_stored_container_path"]
        pair = (source_path, export_name)
        require(bool(source_path) and bool(export_name),
                f"Candidate CSV row {number}: empty source path/export name")
        require(pair not in source_pairs,
                f"Candidate CSV row {number}: duplicate source pair {pair!r}")
        source_pairs.add(pair)
        require(candidate_path == "sc/building_bases.sc",
                f"Candidate CSV row {number}: unexpected candidate SC path {candidate_path!r}")
        require(storage_path == "attachment-assets/files/sc/building_bases.sc",
                f"Candidate CSV row {number}: unexpected stored path {storage_path!r}")
        require(row["source_path_exact_pair_status"] == "NO_EXACT_PAIR",
                f"Candidate CSV row {number}: source path unexpectedly has exact pair")
        require(row["candidate_path_evidence_matches"].lower() == "true",
                f"Candidate CSV row {number}: candidate path evidence is not exact")
        require(row["candidate_swf_asset_mapping_status"] == "matched_exact",
                f"Candidate CSV row {number}: candidate SWF asset mapping is not exact")
        require(row["candidate_status"] == "EXACT_NAME_MATCH_IN_FIELD_SPECIFIC_CONTAINER_CANDIDATE",
                f"Candidate CSV row {number}: unexpected candidate status")
        require(row["decision_status"] == "UNREVIEWED_DO_NOT_MAP",
                f"Candidate CSV row {number}: candidate was promoted without review")
        require(row["runtime_mapping_status"] == "NOT_CREATED",
                f"Candidate CSV row {number}: unexpected runtime mapping status")
        require(row["asset_role_status"] == "UNKNOWN",
                f"Candidate CSV row {number}: asset role was promoted")
        digest = row["candidate_stored_container_sha256"].lower()
        require(len(digest) == 64 and all(ch in "0123456789abcdef" for ch in digest),
                f"Candidate CSV row {number}: invalid stored-container SHA-256")
        containers.add(storage_path)
        groups[storage_path][export_name].append(row)
    require(len(containers) == expected_container_count,
            f"Expected {expected_container_count} candidate container(s), found {len(containers)}")
    require(len(source_pairs) == expected_source_pair_count,
            "Not every source pair is represented exactly once")
    return {path: dict(names) for path, names in groups.items()}

def load_symbol_audit_helper():
    import importlib.util
    helper_path = Path(__file__).resolve().with_name(
        "audit-builder-base-candidate-symbol-texture-usage.py"
    )
    spec = importlib.util.spec_from_file_location(
        "audit_builder_base_candidate_symbol_texture_usage_helper", helper_path
    )
    require(spec is not None and spec.loader is not None,
            "Cannot load shared SC v6 symbol/texture diagnostic helpers")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module

def build_diagnostic_report(
    catalog_root: Path,
    registry_path: Path,
    candidate_crosswalk_path: Path,
    *,
    preview_module: Any,
    document_loader: Callable[[Path], Any],
    frame_resolver: Callable[[Any, dict[str, Any]], list[dict[str, Any]]],
    texture_decoder: Callable[[Any, dict[str, Any]], Any] | None = None,
    expected_source_pair_count: int = 93,
    expected_container_count: int = 1,
    max_animation_samples: int = 2,
    resource_graph_inspector: Callable[..., dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if resource_graph_inspector is None:
        resource_graph_inspector = load_symbol_audit_helper().inspect_export_resource_graph
    registry = read_json(registry_path)
    require(registry.get("catalog", {}).get("gameDataVersion") == "19.32.2",
            "Canonical artwork registry is not for fingerprint 19.32.2")
    assets = registry.get("assets")
    require(isinstance(assets, list), "Canonical artwork registry has no assets array")
    sc_assets = [
        asset for asset in assets
        if isinstance(asset, dict)
        and str(asset.get("storagePath") or "").lower().endswith(".sc")
    ]
    by_storage: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for asset in sc_assets:
        by_storage[str(asset.get("storagePath") or "")].append(asset)

    rows = read_candidate_rows(candidate_crosswalk_path)
    grouped = build_candidate_groups(
        rows,
        expected_source_pair_count=expected_source_pair_count,
        expected_container_count=expected_container_count,
    )

    containers = []
    all_exports = []
    for storage_path in sorted(grouped):
        registered_assets = by_storage.get(storage_path, [])
        require(len(registered_assets) == 1,
                f"Candidate SC path must have exactly one canonical registry asset: {storage_path}")
        asset = registered_assets[0]
        sc_path = safe_file(catalog_root, storage_path, "candidate SC container")
        binary = sc_path.read_bytes()
        digest = hashlib.sha256(binary).hexdigest()
        require(len(binary) == int(asset.get("sizeBytes", -1)),
                f"{storage_path}: canonical registry size mismatch")
        require(digest == str(asset.get("sha256") or "").lower(),
                f"{storage_path}: canonical registry SHA-256 mismatch")
        for export_name, evidence_rows in grouped[storage_path].items():
            require(all(row["candidate_stored_container_sha256"].lower() == digest
                        for row in evidence_rows),
                    f"{storage_path}/{export_name}: crosswalk container hash mismatch")

        doc = document_loader(sc_path)
        require(int(getattr(doc, "version", -1)) == 6,
                f"{storage_path}: reader did not open SC v6")
        texture_rows = doc.tables.get("Textures", {}).get("textures", [])
        name_to_resource_ids: dict[str, set[int]] = defaultdict(set)
        for resource_id, names in doc.names.items():
            for name in names:
                name_to_resource_ids[str(name)].add(int(resource_id))

        container_exports = []
        for export_name in sorted(grouped[storage_path]):
            evidence_rows = grouped[storage_path][export_name]
            resource_ids = sorted(name_to_resource_ids.get(export_name, set()))
            diagnostics = [
                resource_graph_inspector(
                    doc,
                    resource_id,
                    export_name,
                    frame_resolver=frame_resolver,
                    texture_decoder=texture_decoder,
                    max_animation_samples=max_animation_samples,
                )
                for resource_id in resource_ids
            ]
            source_fields = ["ExportNameBase"]
            source_global_ids = sorted({
                value for evidence in evidence_rows
                for value in (evidence.get("source_global_ids") or "").split(";") if value
            })
            row = {
                "storagePath": storage_path,
                "exportName": export_name,
                "sourceCandidatePairCount": len(evidence_rows),
                "sourceContainerPaths": sorted({r["source_container_path"] for r in evidence_rows}),
                "sourceGlobalIdsContextOnly": source_global_ids,
                "sourceExportFields": source_fields,
                "candidateResourceIds": resource_ids,
                "candidateResourceCount": len(resource_ids),
                "candidateResourceFound": bool(resource_ids),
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
            "candidateExportNameCount": len(container_exports),
            "exports": container_exports,
        })

    texture_indices = sorted({
        int(index)
        for row in all_exports
        for diagnostic in row["resourceDiagnostics"]
        for index in diagnostic["textureUsage"]
    })
    candidate_pairs = sum(len(evidence) for names in grouped.values()
                          for evidence in names.values())
    summary = {
        "candidateSourcePairs": candidate_pairs,
        "uniqueCandidateExportSymbols": len(all_exports),
        "candidateContainers": len(containers),
        "candidateExportSymbolsFound": sum(row["candidateResourceFound"] for row in all_exports),
        "candidateExportSymbolsMissing": sum(not row["candidateResourceFound"] for row in all_exports),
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
        "reportType": "global-exportnamebase-alternate-path-symbol-texture-usage-audit",
        "catalogFingerprint": registry["catalog"]["gameDataVersion"],
        "previewOnly": True,
        "sourceModified": False,
        "artworkMappingsCreated": 0,
        "runtimeApprovalChanged": False,
        "summary": summary,
        "containers": containers,
        "notes": [
            "This report traces every global ExportNameBase candidate name through SC v6 MovieClip/Shape dependencies in sc/building_bases.sc.",
            "Source SWF paths remain distinct from candidate base-container paths; a name-only alternate path is not an exact source pair.",
            "Placement color transforms, blend modes, Shape texture indices, UV ranges and decoded texture pixel statistics are diagnostic evidence only.",
            "SC-Studio 0.6.2 data structures do not reproduce or prove the Titan Engine runtime lookup/compositing contract.",
            "No artwork mapping, runtime resolver rule, asset role, or approval is created by this audit.",
        ],
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--candidate-crosswalk", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-source-pair-count", type=int, default=93)
    parser.add_argument("--max-animation-samples", type=int, default=2)
    args = parser.parse_args()
    if not args.catalog_root.is_dir():
        print(f"Catalog root is not a directory: {args.catalog_root}", file=sys.stderr)
        return 1
    try:
        helper = load_symbol_audit_helper()
        preview_module = helper.load_preview_module()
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
            resource_graph_inspector=helper.inspect_export_resource_graph,
            expected_source_pair_count=args.expected_source_pair_count,
            max_animation_samples=args.max_animation_samples,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8")
    except (AuditError, RuntimeError, OSError, ValueError, KeyError) as exc:
        print(f"GLOBAL EXPORTNAMEBASE CANDIDATE SYMBOL/TEXTURE AUDIT FAILED: {exc}",
              file=sys.stderr)
        return 1
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
