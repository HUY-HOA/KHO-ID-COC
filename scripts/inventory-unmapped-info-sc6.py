#!/usr/bin/env python3
"""Read-only inventory for SC v6 info containers without direct GlobalID export evidence."""
from __future__ import annotations
import argparse, csv, importlib.util, json, sys
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any

def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)

def load_preview_builder():
    source = Path(__file__).resolve().with_name("build-sc6-export-contact-sheets.py")
    spec = importlib.util.spec_from_file_location("sc6_preview_builder", source)
    require(spec is not None and spec.loader is not None, "Cannot load SC6 preview builder")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module

def is_canonical_info_sc(asset: dict[str, Any]) -> bool:
    storage = str(asset.get("storagePath") or "")
    path = PurePosixPath(storage)
    return (len(path.parts) == 4
            and path.parts[:3] == ("attachment-assets", "files", "sc")
            and path.name.startswith("info_") and path.suffix.lower() == ".sc")

def select_unmapped_info_sc_candidates(assets, direct_export_paths, *, expected_count=22):
    selected = [asset for asset in assets
                if is_canonical_info_sc(asset)
                and str(asset.get("storagePath") or "") not in direct_export_paths]
    selected.sort(key=lambda item: str(item.get("storagePath") or ""))
    require(len(selected) == expected_count,
            f"Expected {expected_count} unmapped info SC containers, found {len(selected)}")
    return selected

def export_rows_for_document(storage_path: str, doc: Any, logic_export_names: set[str]):
    rows = []
    for resource_id, names in sorted(doc.names.items(), key=lambda item: str(item[0])):
        indexed = doc.index.get(resource_id)
        kind = indexed[0] if isinstance(indexed, (tuple, list)) and indexed else "UNKNOWN"
        for name_index, name in enumerate(names or []):
            export_name = str(name)
            rows.append({
                "storagePath": storage_path,
                "resourceId": int(resource_id) if str(resource_id).isdigit() else str(resource_id),
                "resourceKind": str(kind),
                "nameIndex": name_index,
                "exportName": export_name,
                "hasExactLogicAssetDataExportReference": export_name in logic_export_names,
                "globalIdAssigned": False,
                "mappingStatus": "UNMAPPED_NEEDS_REVIEW",
            })
    return rows

def _reference_storage_paths(reference):
    paths = set()
    resolution = reference.get("asset_path_resolution") or {}
    asset_map = resolution.get("asset_map") or {}
    if asset_map.get("storage_path"):
        paths.add(str(asset_map["storage_path"]))
    for export in reference.get("movie_clip_exports") or []:
        if isinstance(export, dict):
            bundle = export.get("bundle_asset") or {}
            if bundle.get("storage_path"):
                paths.add(str(bundle["storage_path"]))
    return paths

def collect_logic_reference_evidence(catalog_root: Path, target_paths: set[str], helper):
    links_root = catalog_root / "logic-asset-links"
    manifest_path = links_root / "manifest.json"
    require(manifest_path.is_file(), "logic-asset-links/manifest.json is missing")
    manifest = helper.read_json(manifest_path)
    tables = manifest.get("tables")
    require(isinstance(tables, list), "logic-asset-links manifest has no tables array")
    collected = {path: [] for path in target_paths}
    for table in tables:
        require(isinstance(table, dict), "Invalid logic-asset-links table descriptor")
        for chunk in table.get("chunks", []):
            relative = str(chunk.get("path") or "")
            require(bool(relative), "logic-asset-links chunk path is missing")
            payload = helper.read_json(helper.safe_file(links_root, relative, "logic link chunk"))
            records = payload.get("records")
            require(isinstance(records, list), f"{relative}: records array is missing")
            require(len(records) == int(chunk.get("record_count", -1)),
                    f"{relative}: record count differs from manifest")
            for record in records:
                if not isinstance(record, dict):
                    continue
                identity = record.get("identity_context") or {}
                raw_fields = record.get("raw_entity_fields") or {}
                for reference in record.get("asset_references") or []:
                    if not isinstance(reference, dict):
                        continue
                    for storage in sorted(_reference_storage_paths(reference) & target_paths):
                        exports = []
                        for export in reference.get("movie_clip_exports") or []:
                            if not isinstance(export, dict):
                                continue
                            bundle = export.get("bundle_asset") or {}
                            if str(bundle.get("storage_path") or "") != storage:
                                continue
                            exports.append({
                                "exportField": export.get("export_field"),
                                "mappingStatus": export.get("mapping_status"),
                                "sourceTable": export.get("source_table"),
                                "sourceRowIndex": export.get("source_row_index"),
                                "exportName": export.get("export_name"),
                                "swfPath": export.get("swf_path"),
                                "assetdataKeyHex": export.get("assetdata_key_hex"),
                                "bundleStoragePath": bundle.get("storage_path"),
                            })
                        anchor = identity.get("anchor") or {}
                        status = str(identity.get("status") or "UNKNOWN")
                        direct_id = (str(anchor.get("global_id"))
                                     if status == "direct_global_id" and anchor.get("global_id") is not None
                                     else None)
                        collected[storage].append({
                            "storagePath": storage,
                            "sourceTable": record.get("source_table"),
                            "sourceRowIndex": record.get("source_row_index"),
                            "identityContextStatus": status,
                            "directGlobalId": direct_id,
                            "entityName": raw_fields.get("Name"),
                            "entityTID": raw_fields.get("TID"),
                            "sourceField": reference.get("source_field"),
                            "sourceValue": reference.get("source_value"),
                            "referenceOrigin": reference.get("reference_origin"),
                            "assetMapStatus": (reference.get("asset_path_resolution") or {}).get("mapping_status"),
                            "assetdataExports": exports,
                            "rawEntityFields": raw_fields,
                        })
    for storage in collected:
        collected[storage].sort(key=lambda row: (
            str(row.get("sourceTable") or ""),
            str(row.get("sourceRowIndex") or ""),
            str(row.get("sourceField") or ""),
        ))
    return collected

def write_csv(path: Path, rows, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            normalized = {}
            for field in fieldnames:
                value = row.get(field)
                if isinstance(value, (dict, list)):
                    value = json.dumps(value, ensure_ascii=False, sort_keys=True)
                normalized[field] = value
            writer.writerow(normalized)

def run_inventory(catalog_root: Path, registry_path: Path, output_dir: Path, *, expected_count=22):
    helper = load_preview_builder()
    catalog_root = catalog_root.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    registry = helper.read_json(registry_path)
    assets = registry.get("assets")
    require(isinstance(assets, list), "Canonical artwork registry has no assets array")
    registry_by_storage = {str(x.get("storagePath")): x for x in assets
                           if isinstance(x, dict) and x.get("storagePath")}
    sc_candidates = [x for x in assets if isinstance(x, dict)
                     and (str(x.get("storagePath") or "").lower().endswith(".sc")
                          or str(x.get("mimeType") or "").lower() == helper.SC_MIME)]
    all_direct = helper.load_direct_global_id_export_candidates(catalog_root, sc_candidates)
    info_assets = [x for x in sc_candidates if is_canonical_info_sc(x)]
    direct_info_paths = {str(x.get("storagePath") or "") for x in info_assets
                         if str(x.get("storagePath") or "") in all_direct}
    unmapped_assets = select_unmapped_info_sc_candidates(
        sc_candidates, direct_info_paths, expected_count=expected_count)
    target_paths = {str(x["storagePath"]) for x in unmapped_assets}
    logic_refs = collect_logic_reference_evidence(catalog_root, target_paths, helper)
    header_auditor = helper.load_header_auditor()
    Document, _Renderer, _pil_image, _app = helper.load_sc_studio_runtime()
    container_rows, export_rows, dependency_rows, logic_rows = [], [], [], []
    identity_counts = Counter()
    parsed_count = parse_failures = integrity_verified = dependency_ready = 0
    direct_global_id_logic_records = 0

    for asset in unmapped_assets:
        storage = str(asset["storagePath"])
        path = helper.safe_file(catalog_root, storage, "unmapped info SC")
        raw = path.read_bytes()
        digest = helper.hashlib.sha256(raw).hexdigest()
        require(int(asset.get("sizeBytes") or -1) == len(raw)
                and str(asset.get("sha256") or "").lower() == digest,
                f"{storage}: source size or SHA-256 mismatch")
        integrity_verified += 1
        header = header_auditor.parse_sc_header(raw)
        refs = logic_refs.get(storage, [])
        for ref in refs:
            identity_counts[str(ref.get("identityContextStatus") or "UNKNOWN")] += 1
            if ref.get("directGlobalId"):
                direct_global_id_logic_records += 1
            logic_rows.append(ref)
        linked_names = {str(ex.get("exportName")) for ref in refs
                        for ex in ref.get("assetdataExports") or [] if ex.get("exportName")}
        row = {
            "storagePath": storage, "sizeBytes": len(raw), "sha256": digest,
            "headerVersion": header.get("version"), "headerStatus": header.get("formatStatus"),
            "assetVerificationStatus": asset.get("assetVerificationStatus"),
            "integrityStatus": "PASS", "logicReferenceCount": len(refs),
            "logicIdentityStatuses": sorted({str(ref.get("identityContextStatus") or "UNKNOWN") for ref in refs}),
            "directGlobalIdLogicReferenceCount": sum(1 for ref in refs if ref.get("directGlobalId")),
            "directGlobalIdExportCandidateCount": 0, "parseStatus": "NOT_RUN",
            "resourceCount": 0, "exportNameCount": 0, "uniqueExportNameCount": 0,
            "logicLinkedExportNameCount": len(linked_names), "dependencyStatus": "NOT_CHECKED",
            "externalTextureCount": 0, "verifiedExternalTextureCount": 0,
            "missingOrUnverifiedExternalTextureCount": 0, "unsupportedExternalTextureCount": 0,
            "globalIdAssigned": False, "mappingStatus": "UNMAPPED_NEEDS_REVIEW",
        }
        try:
            require(header.get("version") == 6 and header.get("formatStatus") == "SC_V6_CANDIDATE",
                    f"{storage}: not a valid SC v6 candidate")
            doc = Document.load(path)
            require(int(getattr(doc, "version", -1)) == 6,
                    f"{storage}: parser opened version {getattr(doc, 'version', None)}")
            parsed_count += 1
            row["parseStatus"] = "OK"
            row["resourceCount"] = len(doc.index)
            table_counts = {}
            for table_name, table in doc.tables.items():
                if isinstance(table, dict):
                    table_counts[table_name] = sum(len(v) for v in table.values()
                                                   if isinstance(v, (list, tuple)))
            row["tableRecordCounts"] = table_counts
            these_exports = export_rows_for_document(storage, doc, linked_names)
            export_rows.extend(these_exports)
            row["exportNameCount"] = len(these_exports)
            row["uniqueExportNameCount"] = len({x["exportName"] for x in these_exports})
            sc_names = {x["exportName"] for x in these_exports}
            row["scExportNames"] = sorted(sc_names)
            row["logicLinkedExportNames"] = sorted(linked_names)
            row["scExportsWithoutExactLogicAssetDataReference"] = sorted(sc_names - linked_names)
            row["exactLogicAssetDataExportsNotFoundInScContainer"] = sorted(linked_names - sc_names)
            deps = helper.verify_external_textures(catalog_root, path, doc, registry_by_storage)
            row["dependencies"] = deps
            row["externalTextureCount"] = deps["externalTextureRecords"]
            row["verifiedExternalTextureCount"] = len(deps["verifiedExternalTextures"])
            row["missingOrUnverifiedExternalTextureCount"] = len(deps["missingOrUnverifiedExternalTextures"])
            row["unsupportedExternalTextureCount"] = len(deps["unsupportedExternalTextures"])
            if deps["ready"]:
                row["dependencyStatus"] = ("NO_EXTERNAL_TEXTURES" if deps["externalTextureRecords"] == 0
                                           else "EXACT_EXTERNAL_TEXTURES_VERIFIED")
                dependency_ready += 1
            else:
                row["dependencyStatus"] = "MISSING_OR_UNSUPPORTED_EXTERNAL_TEXTURES"
            for dep in deps["verifiedExternalTextures"]:
                dependency_rows.append({"containerStoragePath": storage, "dependencyStatus": "VERIFIED", **dep})
            for dep in deps["missingOrUnverifiedExternalTextures"]:
                dependency_rows.append({"containerStoragePath": storage, "dependencyStatus": "MISSING_OR_UNVERIFIED", **dep})
            for dep in deps["unsupportedExternalTextures"]:
                dependency_rows.append({"containerStoragePath": storage, "dependencyStatus": "UNSUPPORTED", **dep})
        except Exception as exc:
            parse_failures += 1
            row["parseStatus"] = "FAILED"
            row["parseError"] = f"{type(exc).__name__}: {exc}"
        container_rows.append(row)

    summary = {
        "catalogFingerprint": registry.get("catalog", {}).get("gameDataVersion"),
        "allInfoScCandidates": len(info_assets),
        "infoContainersWithDirectGlobalIdExportEvidence": len(direct_info_paths),
        "infoContainersWithoutDirectGlobalIdExportEvidence": len(unmapped_assets),
        "integrityVerifiedContainers": integrity_verified,
        "parsedScV6Containers": parsed_count,
        "parseFailures": parse_failures,
        "containersWithDependenciesReady": dependency_ready,
        "scExportNameRows": len(export_rows),
        "uniqueScExportNames": len({(x["storagePath"], x["exportName"]) for x in export_rows}),
        "logicReferenceRows": len(logic_rows),
        "logicIdentityStatusCounts": dict(sorted(identity_counts.items())),
        "logicRecordsWithDirectGlobalId": direct_global_id_logic_records,
        "globalIdsAssigned": 0, "artworkMappingsCreated": 0,
        "runtimeApprovalChanged": False, "sourceModified": False,
    }
    report = {
        "schemaVersion": 1,
        "reportType": "sc6-info-containers-without-direct-globalid-export-evidence",
        "readOnly": True, "catalogFingerprint": summary["catalogFingerprint"],
        "selection": {
            "storagePathPattern": "attachment-assets/files/sc/info_*.sc",
            "selectionRule": "Canonical info SC files absent from the exact direct GlobalID-to-SWF ExportName evidence map.",
            "expectedContainerCount": expected_count, "selectedStoragePaths": sorted(target_paths),
        },
        "summary": summary, "containers": container_rows, "exports": export_rows,
        "logicReferences": logic_rows, "dependencies": dependency_rows,
        "evidenceLimitations": [
            "Logic-table Name or TID is context and is not treated as a GlobalID.",
            "Only identity_context.status=direct_global_id with an explicit anchor.global_id is reported as direct GlobalID evidence.",
            "SC export names are recorded exactly as parsed; no semantic or fuzzy mapping is generated.",
            "Exact assetdata ExportName references do not independently authorize an artwork mapping.",
            "No canonical artwork mapping, runtime approval, source SC/SCTX file, or APK is modified.",
        ],
    }
    (output_dir / "sc6-unmapped-info-inventory.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_csv(output_dir / "sc6-unmapped-info-containers.csv", container_rows, [
        "storagePath","sizeBytes","sha256","headerVersion","headerStatus","integrityStatus",
        "logicReferenceCount","logicIdentityStatuses","directGlobalIdLogicReferenceCount",
        "directGlobalIdExportCandidateCount","parseStatus","parseError","resourceCount",
        "exportNameCount","uniqueExportNameCount","logicLinkedExportNameCount","dependencyStatus",
        "externalTextureCount","verifiedExternalTextureCount",
        "missingOrUnverifiedExternalTextureCount","unsupportedExternalTextureCount",
        "globalIdAssigned","mappingStatus"])
    write_csv(output_dir / "sc6-unmapped-info-export-names.csv", export_rows, [
        "storagePath","resourceId","resourceKind","nameIndex","exportName",
        "hasExactLogicAssetDataExportReference","globalIdAssigned","mappingStatus"])
    write_csv(output_dir / "sc6-unmapped-info-logic-references.csv", logic_rows, [
        "storagePath","sourceTable","sourceRowIndex","identityContextStatus","directGlobalId",
        "entityName","entityTID","sourceField","sourceValue","referenceOrigin","assetMapStatus",
        "assetdataExports","rawEntityFields"])
    write_csv(output_dir / "sc6-unmapped-info-dependencies.csv", dependency_rows, [
        "containerStoragePath","dependencyStatus","textureIndex","external","storagePath",
        "sizeBytes","sha256","format","reason"])
    readme = [
        "SC v6 info-container inventory — read-only report", "",
        "Source: APK-derived catalog already committed to HUY-HOA/KHO-ID-COC.",
        "Scope: info_*.sc files without an exact direct GlobalID-to-SWF ExportName candidate.",
        "Source size and SHA-256 are verified before parsing. ExportName values are copied exactly from SC v6.",
        "Logic-table Name/TID values remain context only; no GlobalID is inferred.",
        "External SCTX/KTX dependencies are checked by exact path, size and SHA-256.",
        "No artwork mapping or runtime approval is created; source bytes remain unchanged.",
        "See sc6-unmapped-info-inventory.json for full evidence and limitations.",
    ]
    (output_dir / "README.txt").write_text("\n".join(readme) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--expected-count", type=int, default=22)
    args = parser.parse_args()
    try:
        report = run_inventory(args.catalog_root, args.registry, args.output_dir,
                               expected_count=args.expected_count)
    except Exception as exc:
        print(f"UNMAPPED INFO SC INVENTORY FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0 if report["summary"]["integrityVerifiedContainers"] == args.expected_count else 1

if __name__ == "__main__":
    raise SystemExit(main())
