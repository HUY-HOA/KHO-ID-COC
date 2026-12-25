#!/usr/bin/env python3
"""Validate the versioned GlobalID-to-2D/3D candidate crosswalk.

This validator checks provenance and index integrity only. It intentionally does
not approve artwork semantics or runtime mappings.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path, PurePosixPath
from typing import Any

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
BINARY_STATUSES = {
    "HASH_MATCHED_BY_CANDIDATE_GENERATOR",
    "EXACT_PATH_AND_STORED_BINARY",
    "METADATA_ONLY",
    "NOT_FULLY_STORED",
    "UNRESOLVED",
    "EXPORT_NOT_FOUND_EXACT",
}


class CrosswalkError(ValueError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise CrosswalkError(message)


def safe_file(root: Path, relative: str) -> Path:
    rel = PurePosixPath(str(relative).replace("\\", "/"))
    require(bool(str(relative)) and not rel.is_absolute() and ".." not in rel.parts,
            f"Unsafe relative path: {relative!r}")
    target = (root / Path(*rel.parts)).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError as exc:
        raise CrosswalkError(f"Path escapes crosswalk directory: {relative}") from exc
    return target


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CrosswalkError(f"Cannot read valid JSON {path}: {exc}") from exc
    require(isinstance(value, dict), f"Expected JSON object: {path}")
    return value


def validate_payload(
    manifest: dict[str, Any],
    chunks: list[dict[str, Any]],
    unbound: dict[str, Any],
) -> dict[str, int]:
    require(manifest.get("schemaVersion") == 1, "Unsupported crosswalk schemaVersion")
    require(manifest.get("reportType") == "canonical-item-id-visual-crosswalk",
            "Unexpected reportType")
    catalog = manifest.get("catalog") or {}
    require(catalog.get("gameDataVersion") == "19.32.2", "Unexpected game data version")
    require(catalog.get("sourceApkBuildVersion") == "19.32.4", "Unexpected APK build version")
    require(SHA256_RE.fullmatch(str(catalog.get("sourceApkSha256") or "")) is not None,
            "Invalid catalog APK SHA-256")
    require(catalog.get("coverageStatus") == "partial",
            "Crosswalk must not claim complete source coverage")

    chunk_specs = manifest.get("chunks")
    require(isinstance(chunk_specs, list) and len(chunk_specs) == len(chunks),
            "Chunk list differs from the loaded chunk files")
    records: list[dict[str, Any]] = []
    for index, (spec, payload) in enumerate(zip(chunk_specs, chunks), start=1):
        expected_name = f"part-{index:04d}.json"
        require(spec.get("path") == expected_name, f"Unexpected chunk name: {spec.get('path')}")
        items = payload.get("items")
        require(isinstance(items, list), f"{expected_name}: items must be an array")
        require(payload.get("part") == index, f"{expected_name}: part number mismatch")
        require(payload.get("recordCount") == len(items), f"{expected_name}: recordCount mismatch")
        require(spec.get("recordCount") == len(items), f"{expected_name}: manifest count mismatch")
        records.extend(items)

    canonical = [x for x in records if x.get("identityType") == "CANONICAL_LOGIC_ITEM"]
    supplemental = [x for x in records if x.get("identityType") == "DIRECT_CSV_3D_ENTITY_NOT_IN_CANONICAL_ITEM_REGISTRY"]
    require(len(canonical) + len(supplemental) == len(records), "Unknown identityType found")
    ids = [str(x.get("globalId") or "") for x in records]
    require(all(ids), "A record has an empty GlobalID")
    require(len(ids) == len(set(ids)), "Duplicate GlobalID in crosswalk")
    require(len({str(x.get("globalId")) for x in canonical}) == len(canonical),
            "Duplicate canonical item ID")

    count_2d = count_3d = count_hash = count_metadata = total_canonical_links = 0
    ids_2d = ids_3d = ids_both = ids_none = ids_any = 0
    all_link_count = 0

    for item in records:
        links = item.get("candidateLinks")
        require(isinstance(links, list), f"{item.get('globalId')}: candidateLinks must be an array")
        n2 = n3 = 0
        for link in links:
            all_link_count += 1
            require(link.get("class") in {"2D", "3D"}, "Unknown visual resource class")
            source = link.get("source") or {}
            require(source.get("table") and source.get("file") and source.get("field") and source.get("value"),
                    f"{item['globalId']}: missing source provenance")
            require(isinstance(source.get("row"), int) and source["row"] > 0,
                    f"{item['globalId']}: invalid source row")
            asset = link.get("asset") or {}
            status = asset.get("binaryStatus")
            require(status in BINARY_STATUSES,
                    f"{item['globalId']}: unknown binaryStatus {status!r}")
            if status in {"HASH_MATCHED_BY_CANDIDATE_GENERATOR", "EXACT_PATH_AND_STORED_BINARY"}:
                require(SHA256_RE.fullmatch(str(asset.get("sha256") or "")) is not None,
                        f"{item['globalId']}: stored binary has invalid SHA-256")
                require(isinstance(asset.get("sizeBytes"), int) and asset["sizeBytes"] > 0,
                        f"{item['globalId']}: stored binary has invalid size")
            require(link.get("semanticReviewStatus") == "NEEDS_VISUAL_REVIEW",
                    f"{item['globalId']}: semantic review status must remain pending")
            require(link.get("mappingStatus") == "NOT_VERIFIED",
                    f"{item['globalId']}: unreviewed mapping must not be VERIFIED")
            if link["class"] == "2D":
                n2 += 1
            else:
                n3 += 1
            if status == "HASH_MATCHED_BY_CANDIDATE_GENERATOR":
                count_hash += 1
            elif status == "METADATA_ONLY":
                count_metadata += 1

        if item["identityType"] == "CANONICAL_LOGIC_ITEM":
            total_canonical_links += len(links)
            require(item.get("name") and item.get("category"), "Canonical item missing name/category")
            require(item.get("base") == "UNKNOWN" or item.get("base") in {"HOME", "BUILDER", "GLOBAL"},
                    "Unexpected canonical Base status")
            require(item.get("twoDReferenceCount") == n2, f"{item['globalId']}: 2D count mismatch")
            require(item.get("threeDReferenceCount") == n3, f"{item['globalId']}: 3D count mismatch")
            if n2 and n3:
                ids_both += 1
                coverage = "HAS_2D_AND_3D_CANDIDATES"
            elif n2:
                coverage = "HAS_2D_CANDIDATE_ONLY"
            elif n3:
                coverage = "HAS_3D_CANDIDATE_ONLY"
            else:
                ids_none += 1
                coverage = "NO_DIRECT_VISUAL_CANDIDATE"
            if n2:
                ids_2d += 1
            if n3:
                ids_3d += 1
            if n2 or n3:
                ids_any += 1
            require(item.get("coverageStatus") == coverage,
                    f"{item['globalId']}: coverageStatus mismatch")
        else:
            require(item.get("category") is None and item.get("base") == "UNKNOWN",
                    "Supplemental CSV/3D identity must remain explicitly unclassified")
            require(all(link.get("class") == "3D" for link in links),
                    "Supplemental CSV/3D identity contains a non-3D link")

    unbound_records = unbound.get("records")
    require(isinstance(unbound_records, list), "unbound records must be an array")
    require(unbound.get("recordCount") == len(unbound_records), "unbound recordCount mismatch")
    require(all(x.get("globalId") is None for x in unbound_records),
            "A no-GlobalID source reference was assigned a GlobalID")
    require(all(x.get("runtimeApproved") is False for x in unbound_records),
            "Unbound references must not be runtime-approved")

    summary = manifest.get("summary") or {}
    checks = {
        "canonicalItems": len(canonical),
        "idsWithAnyVisualCandidates": ids_any,
        "idsWith2dCandidates": ids_2d,
        "idsWith3dCandidates": ids_3d,
        "idsWithBoth2dAnd3dCandidates": ids_both,
        "idsWithoutDirectVisualCandidates": ids_none,
        "directCandidateLinks": total_canonical_links,
        "linksClassified2d": count_link_class(records=canonical, resource_class="2D"),
        "linksClassified3d": count_link_class(records=canonical, resource_class="3D"),
        "hashMatchedCandidateLinks": count_hash,
        "metadataOnlyCandidateLinks": count_metadata,
        "supplementalCsv3dEntities": len(supplemental),
        "supplementalCsv3dReferences": sum(len(x["candidateLinks"]) for x in supplemental),
        "noGlobalIdSceneryReferences": sum(x.get("referenceType") == "SCENERY_SOURCE_REFERENCE" for x in unbound_records),
    }
    for key, actual in checks.items():
        require(summary.get(key) == actual,
                f"Manifest summary mismatch for {key}: expected {actual}, found {summary.get(key)}")
    require(summary.get("verifiedItemArtworkMappings") == 0,
            "Crosswalk must not create verified artwork mappings")
    require(summary.get("runtimeApprovedMappings") == 0,
            "Crosswalk must not create runtime-approved mappings")
    return {
        "records": len(records),
        "canonicalItems": len(canonical),
        "supplementalEntities": len(supplemental),
        "candidateLinks": all_link_count,
        "unboundReferences": len(unbound_records),
    }


def count_link_class(records: list[dict[str, Any]], resource_class: str) -> int:
    return sum(
        1
        for item in records
        for link in item.get("candidateLinks", [])
        if link.get("class") == resource_class
    )


def validate_directory(crosswalk_root: Path) -> dict[str, int]:
    root = crosswalk_root.resolve()
    manifest = load_json(root / "manifest.json")
    chunks = []
    for spec in manifest.get("chunks", []):
        chunks.append(load_json(safe_file(root, spec.get("path", ""))))
    unbound = load_json(root / "unbound-visual-references.json")
    return validate_payload(manifest, chunks, unbound)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--crosswalk-root", type=Path,
                        default=Path("data/generated/19.32.2/visual-crosswalk-items"))
    args = parser.parse_args()
    try:
        summary = validate_directory(args.crosswalk_root)
    except CrosswalkError as exc:
        parser.error(str(exc))
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
