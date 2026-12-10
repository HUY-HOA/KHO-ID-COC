#!/usr/bin/env python3
"""Cross-check active APK catalog manifests without hiding known coverage gaps."""
from __future__ import annotations
import argparse, hashlib, json, sys
from collections import Counter
from pathlib import Path, PurePosixPath

class AuditError(RuntimeError):
    pass

def require(ok: bool, message: str) -> None:
    if not ok:
        raise AuditError(message)

def read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AuditError(f"Cannot read valid JSON {path}: {exc}") from exc
    require(isinstance(value, dict), f"Expected JSON object: {path}")
    return value

def chunk_sum(chunks, key: str, label: str) -> int:
    require(isinstance(chunks, list), f"{label}: chunks must be a list")
    total = 0
    for i, chunk in enumerate(chunks):
        require(isinstance(chunk, dict) and isinstance(chunk.get(key), int) and chunk[key] >= 0,
                f"{label}[{i}]: invalid {key}")
        total += chunk[key]
    return total

def audit_catalog(repo: Path, requested_version: str | None = None) -> dict:
    active = read_json(repo / "data/latest.json").get("active_catalog")
    require(isinstance(active, dict), "data/latest.json has no active_catalog")
    version = str(active.get("game_data_version") or "")
    require(bool(version), "Active game_data_version is missing")
    require(requested_version is None or requested_version == version,
            f"Requested fingerprint {requested_version} is not active ({version})")
    root = repo / "data/generated" / version
    require(root.is_dir(), f"Active catalog directory is missing: {root}")
    coverage = read_json(root / "coverage.json")
    gids = read_json(root / "global-id-index/manifest.json")
    ididx = read_json(root / "id-index/manifest.json")
    sci = read_json(root / "scindex-catalog/manifest.json")
    amap = read_json(root / "asset-map/manifest.json")
    registry = read_json(root / "artwork-registry/registry.json")
    regcat = registry.get("catalog") or {}
    layers = {"coverage": coverage.get("game_version"), "global-id-index": gids.get("game_version"),
        "id-index": ididx.get("game_version"), "scindex-catalog": sci.get("game_version"),
        "asset-map": amap.get("game_data_version"), "artwork-registry": regcat.get("gameDataVersion")}
    bad = {k: v for k, v in layers.items() if v != version}
    require(not bad, f"Fingerprint mismatch (active={version}): {bad}")
    require(regcat.get("sourceApkBuildVersion") == active.get("source_apk_build_version"),
            "Artwork registry APK build differs from data/latest.json")
    require(regcat.get("sourceApkSha256") == active.get("source_apk_sha256"),
            "Artwork registry APK SHA-256 differs from data/latest.json")

    csv_source, csv_ok, csv_fail = (coverage.get(k) for k in
        ("source_csv_file_count", "decoded_csv_file_count", "failed_csv_file_count"))
    require(all(isinstance(x, int) for x in (csv_source, csv_ok, csv_fail)) and csv_ok + csv_fail == csv_source,
            "CSV source/decoded/failed counts do not reconcile")

    unique = gids.get("unique_global_id_count")
    id_chunks = chunk_sum(gids.get("chunks"), "id_count", "GlobalID chunks")
    require(isinstance(unique, int) and id_chunks == unique, "GlobalID chunk total differs from manifest")
    source_refs = sum(int(gids.get(k, 0) or 0) for k in (
        "csv_global_id_reference_count", "scindex_global_id_reference_count",
        "assets_scdb_global_id_reference_count"))
    refs = gids.get("reference_count")
    require(source_refs == refs, "GlobalID source-reference subtotals do not reconcile")
    require(unique == coverage.get("global_id_unique_count") and refs == coverage.get("global_id_reference_count"),
            "Coverage and GlobalID index counts disagree")
    require(gids.get("csv_global_id_reference_count") == coverage.get("csv_global_id_reference_count"),
            "CSV GlobalID counts disagree between manifests")
    require(gids.get("scindex_global_id_reference_count") == coverage.get("scindex_global_id_entry_count"),
            "SCINDEX GlobalID counts disagree between manifests")

    tables = ididx.get("tables")
    require(isinstance(tables, list), "ID index has no tables array")
    id_total = 0
    for table in tables:
        require(isinstance(table, dict), "Invalid ID index table entry")
        chunks = table.get("chunks") or []
        require(table.get("chunk_count") == len(chunks), f"ID table chunk count mismatch: {table.get('table')}")
        count = table.get("record_count")
        require(isinstance(count, int) and count >= 0 and chunk_sum(chunks, "count", str(table.get("table"))) == count,
                f"ID table records/chunks mismatch: {table.get('table')}")
        id_total += count
    require(id_total == ididx.get("entry_count"), "ID index per-table subtotal differs from entry_count")

    outcomes = sci.get("outcomes")
    require(isinstance(outcomes, list), "SCINDEX outcomes missing")
    current_bad = [x.get("source_file") for x in outcomes if x.get("status") not in {"decoded", "decoded_multitable"}]
    decoded = sum(x.get("status") in {"decoded", "decoded_multitable"} for x in outcomes)
    rows = sum(int(x.get("row_count", 0) or 0) for x in outcomes)
    src, prepared, done, failed = (sci.get(k) for k in
        ("source_binary_indexes", "prepared_inputs", "decoded_indexes", "failed_indexes"))
    require(src == prepared == done == len(outcomes) and decoded == done,
            "SCINDEX source/prepared/decoded/outcome counts disagree")
    require(failed == 0 and not current_bad, f"SCINDEX current decoder failures: {current_bad}")
    require(rows == sci.get("parsed_row_count"), "SCINDEX outcome row subtotal differs from parsed_row_count")
    require(sci.get("global_id_entry_count") == gids.get("scindex_global_id_reference_count") == coverage.get("scindex_global_id_entry_count"),
            "SCINDEX GlobalID totals disagree across manifests")
    require(src == coverage.get("scindex_source_file_count") and done == coverage.get("scindex_decoded_count")
            and failed == coverage.get("scindex_failed_count"), "SCINDEX and coverage counts disagree")

    chunks = amap.get("chunks") or {}
    assets_total = chunk_sum(chunks.get("assets"), "record_count", "Asset chunks")
    refs_total = chunk_sum(chunks.get("references"), "record_count", "Asset reference chunks")
    matched, unresolved = amap.get("game_asset_reference_matched_count"), amap.get("game_asset_reference_unresolved_count")
    require(assets_total == amap.get("asset_records"), "Asset chunk subtotal differs from asset_records")
    require(refs_total == amap.get("game_asset_reference_count"), "Reference chunk subtotal differs from reference count")
    require(isinstance(matched, int) and isinstance(unresolved, int) and matched + unresolved == refs_total,
            "Matched + unresolved references do not equal total references")
    stored, total = amap.get("asset_records_stored_in_repository"), amap.get("asset_records")
    require(isinstance(stored, int) and isinstance(total, int) and 0 <= stored <= total,
            "Stored asset-record count is outside total")

    source = registry.get("sourceInventory") or {}
    rel = PurePosixPath(str(source.get("path") or ""))
    require(bool(str(rel)) and not rel.is_absolute() and ".." not in rel.parts, "Unsafe artwork source-inventory path")
    inventory_path = (root / Path(*rel.parts)).resolve()
    try:
        inventory_path.relative_to(root.resolve())
    except ValueError as exc:
        raise AuditError("Artwork source-inventory path escapes catalog root") from exc
    require(inventory_path.is_file(), "Artwork source inventory is missing")
    actual_sha = hashlib.sha256(inventory_path.read_bytes()).hexdigest()
    require(actual_sha == str(source.get("sha256") or "").lower(),
            "Artwork source-inventory SHA-256 mismatch")
    inventory = read_json(inventory_path)
    items, assets, mappings = (registry.get(k) for k in ("items", "assets", "mappings"))
    require(all(isinstance(x, list) for x in (items, assets, mappings)),
            "Artwork registry items/assets/mappings must be arrays")
    ids = [str(x.get("dataId") or "") for x in items if isinstance(x, dict)]
    require(len(ids) == len(items) and all(ids) and len(ids) == len(set(ids)),
            "Artwork item IDs are empty, invalid, or duplicated")
    require(all(x.get("catalogFingerprint") == version for x in items),
            "Artwork item fingerprint differs from active catalog")
    require(len(inventory.get("items", [])) == len(items),
            "Artwork candidate inventory and canonical item counts disagree")
    base_counts = Counter(str(x.get("base") or "UNKNOWN") for x in items)
    asset_states = Counter(str(x.get("assetVerificationStatus") or "MISSING_STATUS") for x in assets)
    mapping_states = Counter(str(x.get("mappingStatus") or "MISSING_STATUS") for x in mappings)
    mapped_item_ids = {str(x.get("dataId") or "") for x in mappings if isinstance(x, dict)}
    require(mapped_item_ids.issubset(set(ids)), "Artwork mapping references an item ID absent from the canonical registry")
    unmapped_items = len(set(ids) - mapped_item_ids)

    return {"schemaVersion": 1, "gameDataVersion": version,
        "sourceApkBuildVersion": active.get("source_apk_build_version"),
        "sourceApkSha256": active.get("source_apk_sha256"), "internalConsistency": "PASS",
        "counts": {"csvFilesDecoded": csv_ok, "csvFilesFailed": csv_fail, "idIndexEntries": id_total,
            "uniqueGlobalIds": unique, "globalIdSourceReferences": refs, "scindexSourcesDecoded": done,
            "scindexSourcesFailed": failed, "scindexParsedRows": rows, "assetRecords": total,
            "storedAssetRecords": stored, "assetReferences": refs_total, "matchedAssetReferences": matched,
            "unresolvedAssetReferences": unresolved, "artworkItems": len(items), "artworkAssets": len(assets),
            "artworkMappings": len(mappings), "unmappedArtworkItems": unmapped_items,
            "artworkBaseCounts": dict(sorted(base_counts.items())),
            "artworkAssetStatusCounts": dict(sorted(asset_states.items())),
            "artworkMappingStatusCounts": dict(sorted(mapping_states.items()))},
        "knownGaps": {"catalogCoverageStatus": coverage.get("status"),
            "unresolvedAssetReferences": unresolved, "artworkItemsWithUnknownBase": base_counts.get("UNKNOWN", 0),
            "artworkAssetsNeedingReview": asset_states.get("NEEDS_REVIEW", 0),
            "artworkItemsWithoutMappings": unmapped_items,
            "historicalScindexParserFailures": sci.get("parser_history", [])},
        "notes": ["PASS means manifest/index counts reconcile, not 100% game coverage.",
            "Historical SCINDEX parser failures are provenance only, not current decoder failures.",
            "UNKNOWN Base, unreviewed artwork, unresolved refs and absent APK binaries remain explicit gaps."]}

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--version", help="Require this game-data fingerprint to be active")
    parser.add_argument("--output", help="Write JSON report to this path instead of stdout")
    args = parser.parse_args()
    try:
        report = audit_catalog(Path(args.repo_root).resolve(), args.version)
    except AuditError as exc:
        print(f"CATALOG AUDIT FAILED: {exc}", file=sys.stderr)
        return 1
    data = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        output = Path(args.output); output.parent.mkdir(parents=True, exist_ok=True); output.write_text(data, encoding="utf-8")
    else:
        sys.stdout.write(data)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
