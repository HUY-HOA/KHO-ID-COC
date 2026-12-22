#!/usr/bin/env python3
"""Build an exact logic-table → movie-clip/SWF/SCDB/file cross-reference.

This produces additive derived records. It never writes into source tables, source
assets, the SCINDEX binary, the APK, or existing asset-map records.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

CHUNK_SIZE = 1000
ASSET_EXTENSIONS = {
    ".sc", ".sc3d", ".glb", ".gltf", ".sctx", ".png", ".jpg", ".jpeg",
    ".webp", ".si", ".ogg", ".mp3", ".wav", ".json", ".atlas", ".mp4",
}


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SystemExit("Missing input file: " + str(path)) from error
    except json.JSONDecodeError as error:
        raise SystemExit(f"Invalid JSON in {path}: {error}") from error
    if not isinstance(value, dict):
        raise SystemExit("Expected JSON object in " + str(path))
    return value


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def safe_path(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise SystemExit("Unsafe relative path in manifest: " + relative) from error
    return candidate


def read_chunks(root: Path, specs: list[dict[str, Any]], list_key: str) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for spec in specs:
        rel = str(spec.get("path", ""))
        if not rel:
            raise SystemExit(f"Chunk path missing: {spec}")
        payload = read_json(safe_path(root, rel))
        rows = payload.get(list_key)
        if not isinstance(rows, list):
            raise SystemExit(f"{rel} has no {list_key} list.")
        output.extend(rows)
    return output


def is_asset_path(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    value = value.strip()
    if not value or "/" not in value:
        return False
    suffix = Path(value).suffix.casefold()
    return suffix in ASSET_EXTENSIONS


def export_fields_for_swf(field: str, headers: list[str]) -> list[str]:
    """Return only explicit schema-linked export fields; keep their source field names."""
    normalized = field.casefold()
    if not normalized.endswith("swf"):
        return []
    prefix = field[:-3]
    candidates: list[str] = []
    if prefix:
        candidates.append(prefix + "ExportName")
    else:
        candidates.append("ExportName")
    special = {
        # Heroes store the large ability portrait in the same row as BigPictureSWF.
        # The ability export is a sibling of BigPictureExportName, not a separate
        # SWF-path field; retain the same-row source evidence and exact assetdata
        # lookup status rather than treating it as an inferred or approved mapping.
        "bigpicture": ["BigPicture", "AbilityBigPictureExportName"],
        "icon": ["IconExportName"],
        "wardrobebackground": ["WardrobeBackgroundExportName"],
        "heroflag": ["HeroFlagExportName", "HeroFlagBaseExportName"],
        "shadow": ["ShadowExportName"],
    }
    candidates.extend(special.get(prefix.casefold(), []))
    if prefix.casefold() == "":
        candidates.append("SWFTextureExportName")
    return [candidate for candidate in dict.fromkeys(candidates) if candidate in headers]


def compact_asset(record: dict[str, Any]) -> dict[str, Any]:
    fields = (
        "asset_key", "source", "source_table", "source_row_index",
        "asset_path", "asset_filename", "asset_type", "short_id", "uuid",
        "parent", "present_in_apk", "apk_inventory_category", "asset_dimension",
        "stored_in_repository", "storage_path", "sha256",
    )
    return {field: record.get(field) for field in fields}


def load_asset_map_record(
    asset_map_root: Path,
    index_items: dict[str, Any],
    key: str,
    cache: dict[str, list[dict[str, Any]]],
) -> dict[str, Any] | None:
    pointer = index_items.get(key)
    if not isinstance(pointer, dict):
        return None
    rel = str(pointer.get("chunk_path", ""))
    if not rel:
        raise SystemExit(f"Asset-map pointer missing chunk_path: {key}")
    if rel not in cache:
        payload = read_json(safe_path(asset_map_root, rel))
        if not isinstance(payload.get("assets"), list):
            raise SystemExit(f"{rel} has no assets list.")
        cache[rel] = payload["assets"]
    index = int(pointer.get("record_index", -1))
    records = cache[rel]
    if index < 0 or index >= len(records):
        raise SystemExit(f"Asset-map record index out of bounds: {key}")
    record = records[index]
    if record.get("asset_key") != key:
        raise SystemExit(f"Asset-map key mismatch: requested {key}, found {record.get('asset_key')}")
    return record


def resolve_direct_path(
    path: str,
    meta_by_filename: dict[str, list[dict[str, Any]]],
    asset_map_root: Path,
    asset_index: dict[str, Any],
    asset_cache: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    candidates = meta_by_filename.get(path, [])
    if len(candidates) > 1:
        return {"mapping_status": "ambiguous_scdb_filename", "candidate_count": len(candidates)}
    if len(candidates) == 1:
        meta = candidates[0]
        uuid = meta.get("uuid")
        map_record = load_asset_map_record(
            asset_map_root, asset_index, "uuid:" + str(uuid), asset_cache
        ) if uuid else None
        base = {
            "assets_scdb": {
                "source_row_index": meta.get("_row_index"),
                "path": meta.get("path"),
                "asset_filename": meta.get("assetFilename"),
                "asset_type": meta.get("assetType"),
                "short_id": meta.get("shortid"),
                "uuid": uuid,
            },
        }
        if map_record and map_record.get("uuid") == uuid and map_record.get("asset_filename") == path:
            base.update({"mapping_status": "matched_exact", "asset_map": compact_asset(map_record)})
        else:
            base.update({"mapping_status": "metadata_only", "asset_map": None})
        return base

    map_record = load_asset_map_record(
        asset_map_root, asset_index, "apk-path:" + path, asset_cache
    )
    if map_record and map_record.get("asset_filename") == path:
        return {"mapping_status": "matched_exact", "assets_scdb": None, "asset_map": compact_asset(map_record)}
    return {"mapping_status": "not_found_exact", "assets_scdb": None, "asset_map": None}


def load_movie_clip_index(root: Path) -> dict[tuple[str, str], list[dict[str, Any]]]:
    links_root = safe_path(root, "assetdata-links")
    manifest_path = links_root / "manifest.json"
    if not manifest_path.is_file():
        return {}
    manifest = read_json(manifest_path)
    table = next((t for t in manifest.get("tables", []) if t.get("table_name") == "movie-clip"), None)
    if not table:
        return {}
    index: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in read_chunks(links_root, table.get("chunks", []), "records"):
        path, export_name = row.get("swf_path"), row.get("export_name")
        if path and export_name:
            index[(str(path), str(export_name))].append(row)
    return index


def resolve_movie_exports(
    path: str,
    row: dict[str, Any],
    swf_field: str,
    headers: list[str],
    movie_clip_index: dict[tuple[str, str], list[dict[str, Any]]],
    aggregate: dict[str, int],
) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    for export_field in export_fields_for_swf(swf_field, headers):
        export_name = str(row.get(export_field) or "").strip()
        if not export_name:
            continue
        candidates = movie_clip_index.get((path, export_name), [])
        if len(candidates) == 1:
            movie = candidates[0]
            movie_asset = (movie.get("swf_asset") or {}).get("asset_map")
            aggregate["swf_export_matched_exact"] += 1
            if movie_asset and movie_asset.get("stored_in_repository"):
                aggregate["swf_export_bundle_stored"] += 1
            else:
                aggregate["swf_export_bundle_not_stored"] += 1
            linked = {
                "mapping_status": "matched_exact",
                "source_table": "assetdata.scindex/movie-clip",
                "source_row_index": movie.get("source_row_index"),
                "export_name": export_name,
                "swf_path": path,
                "assetdata_key_hex": movie.get("source_key_hex"),
                "bundle_asset": movie_asset,
            }
        elif len(candidates) > 1:
            aggregate["swf_export_ambiguous"] += 1
            linked = {
                "mapping_status": "ambiguous_movie_clip",
                "candidate_count": len(candidates),
                "export_name": export_name,
                "swf_path": path,
            }
        else:
            aggregate["swf_export_not_found"] += 1
            linked = {
                "mapping_status": "export_not_found_exact",
                "export_name": export_name,
                "swf_path": path,
            }
        refs.append({"export_field": export_field, **linked})
    return refs


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create exact GlobalID/Name/TID → SWF ExportName or 2D/3D asset cross-references."
    )
    parser.add_argument("version_root", type=Path, help="Existing data/generated/<version> directory.")
    args = parser.parse_args()
    root = args.version_root.resolve()
    if not root.is_dir():
        raise SystemExit("Version directory does not exist: " + str(root))

    id_manifest = read_json(root / "id-index" / "manifest.json")
    logic_tables = [
        t for t in id_manifest.get("tables", [])
        if str(t.get("table", "")).startswith("logic/") and int(t.get("record_count", 0)) > 0
    ]
    if not logic_tables:
        raise SystemExit("id-index/manifest.json has no populated logic tables.")

    scdb_manifest = read_json(root / "assets-scdb" / "tables-manifest.json")
    meta_table = next((t for t in scdb_manifest.get("tables", []) if t.get("name") == "meta"), None)
    if not meta_table:
        raise SystemExit("assets-scdb/tables-manifest.json has no meta table.")
    meta_rows = read_chunks(root, meta_table.get("row_chunks", []), "rows")
    meta_by_filename: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for meta in meta_rows:
        filename = meta.get("assetFilename")
        if filename:
            meta_by_filename[str(filename)].append(meta)

    asset_map_root = root / "asset-map"
    asset_map_index = read_json(asset_map_root / "asset-key-index.json").get("items", {})
    if not isinstance(asset_map_index, dict):
        raise SystemExit("asset-map/asset-key-index.json has no items object.")
    asset_cache: dict[str, list[dict[str, Any]]] = {}
    movie_clip_index = load_movie_clip_index(root)

    output_root = root / "logic-asset-links"
    all_table_manifests = []
    total_rows = 0
    total_refs = 0
    aggregate: dict[str, int] = defaultdict(int)
    inventory: list[dict[str, Any]] = []

    for table_info in logic_tables:
        table = str(table_info.get("table", ""))
        table_file = safe_path(root, "tables/" + table + ".json")
        if not table_file.is_file():
            inventory.append({"table": table, "status": "source_rows_not_found", "expected_rows": table_info.get("record_count", 0)})
            aggregate["logic_tables_source_rows_missing"] += 1
            continue

        source_payload = read_json(table_file)
        headers = [str(x) for x in source_payload.get("headers", [])]
        rows = source_payload.get("rows", [])
        table_records = []
        current_anchor: dict[str, Any] | None = None
        current_swf_paths: dict[str, str] = {}

        for row in rows:
            total_rows += 1
            row_global_id = str(row.get("GlobalID") or "").strip()
            row_name = str(row.get("Name") or "").strip()
            level_fields = {
                key: row.get(key)
                for key in ("BuildingLevel", "VisualLevel", "Level", "LevelIndex")
                if row.get(key) not in (None, "")
            }
            if row_global_id:
                current_anchor = {
                    "global_id": row_global_id,
                    "name": row_name or None,
                    "tid": row.get("TID") or None,
                    "info_tid": row.get("InfoTID") or None,
                    "source_row_index": row.get("_row_index"),
                }
                current_swf_paths = {
                    field: str(row.get(field)).strip()
                    for field in headers
                    if field.casefold().endswith("swf") and is_asset_path(row.get(field))
                }
                identity = {"status": "direct_global_id", "anchor": current_anchor}
            elif current_anchor and not row_name and level_fields:
                identity = {"status": "continuation_row_candidate", "anchor": current_anchor}
            else:
                identity = {"status": "no_direct_global_id", "anchor": None}
                if row_name:
                    current_anchor = None
                    current_swf_paths = {}

            row_refs = []
            for field in headers:
                raw_value = row.get(field)
                if not is_asset_path(raw_value):
                    continue
                path = str(raw_value).strip()
                direct = resolve_direct_path(
                    path, meta_by_filename, asset_map_root, asset_map_index, asset_cache
                )
                refs_for_path = (
                    resolve_movie_exports(path, row, field, headers, movie_clip_index, aggregate)
                    if path.casefold().endswith(".sc") else []
                )

                ref = {
                    "source_field": field,
                    "source_value": path,
                    "reference_origin": "direct_source_field",
                    "asset_path_resolution": direct,
                    "movie_clip_exports": refs_for_path,
                }
                row_refs.append(ref)
                total_refs += 1
                aggregate["direct_asset_path_references"] += 1
                status = direct.get("mapping_status", "unknown")
                aggregate["direct_path_" + status] += 1
                inventory.append({
                    "table": table,
                    "source_row_index": row.get("_row_index"),
                    "field": field,
                    "path": path,
                    "global_id": row_global_id or None,
                    "identity_context_status": identity.get("status"),
                    "reference_origin": "direct_source_field",
                    "direct_path_status": status,
                    "export_count": len(refs_for_path),
                    "export_match_count": sum(1 for x in refs_for_path if x.get("mapping_status") == "matched_exact"),
                })

            # Some logic tables store the SWF path only on the base entity row and
            # leave it blank on later level rows. Preserve this as a continuation
            # candidate, and emit it only when an exact movie-clip export exists.
            if identity.get("status") == "continuation_row_candidate":
                for swf_field, inherited_path in current_swf_paths.items():
                    if str(row.get(swf_field) or "").strip():
                        continue
                    inferred_exports = resolve_movie_exports(
                        inherited_path, row, swf_field, headers, movie_clip_index, aggregate
                    )
                    confirmed = [
                        item for item in inferred_exports
                        if item.get("mapping_status") == "matched_exact"
                    ]
                    ambiguous = [
                        item for item in inferred_exports
                        if item.get("mapping_status") == "ambiguous_movie_clip"
                    ]
                    if not confirmed and not ambiguous:
                        continue
                    direct = resolve_direct_path(
                        inherited_path, meta_by_filename, asset_map_root,
                        asset_map_index, asset_cache
                    )
                    ref = {
                        "source_field": swf_field,
                        "source_value": inherited_path,
                        "reference_origin": "continuation_row_path_candidate",
                        "path_origin_source_row_index": current_anchor.get("source_row_index") if current_anchor else None,
                        "asset_path_resolution": direct,
                        "movie_clip_exports": inferred_exports,
                        "path_evidence": "Path is blank on this row; taken from the immediately active GlobalID group anchor, then validated only when an exact assetdata movie-clip (SWF path, ExportName) tuple exists.",
                    }
                    row_refs.append(ref)
                    total_refs += 1
                    aggregate["continuation_context_path_references"] += 1
                    aggregate["continuation_context_export_matched_exact"] += len(confirmed)
                    inventory.append({
                        "table": table,
                        "source_row_index": row.get("_row_index"),
                        "field": swf_field,
                        "path": inherited_path,
                        "global_id": None,
                        "identity_context_status": identity.get("status"),
                        "reference_origin": "continuation_row_path_candidate",
                        "path_origin_source_row_index": ref["path_origin_source_row_index"],
                        "direct_path_status": direct.get("mapping_status"),
                        "export_count": len(inferred_exports),
                        "export_match_count": len(confirmed),
                    })

            if row_refs:
                table_records.append({
                    "source_table": table,
                    "source_file": source_payload.get("source_file"),
                    "source_row_index": row.get("_row_index"),
                    "identity_context": identity,
                    "raw_entity_fields": {
                        key: row.get(key)
                        for key in ("Name", "GlobalID", "TID", "InfoTID", "BuildingLevel", "VisualLevel", "Level")
                        if key in row
                    },
                    "asset_references": row_refs,
                })

        chunks = []
        for offset in range(0, len(table_records), CHUNK_SIZE):
            part = table_records[offset:offset + CHUNK_SIZE]
            number = offset // CHUNK_SIZE + 1
            rel = f"tables/{table.replace('/', '_')}/part-{number:04d}.json"
            write_json(output_root / rel, {
                "source_table": table,
                "first_record_index": offset,
                "record_count": len(part),
                "records": part,
            })
            chunks.append({"path": rel, "record_count": len(part)})
        all_table_manifests.append({
            "table": table,
            "source_file": source_payload.get("source_file"),
            "expected_index_records": table_info.get("record_count"),
            "source_row_count": len(rows),
            "rows_with_asset_refs": len(table_records),
            "chunk_count": len(chunks),
            "chunks": chunks,
        })

    inventory_counts: dict[str, int] = defaultdict(int)
    for item in inventory:
        if isinstance(item, dict):
            inventory_counts[str(item.get("direct_path_status", item.get("status", "unknown")))] += 1

    # Write an audit inventory as chunks so no candidate/reference is lost from the report.
    inv_chunks = []
    for offset in range(0, len(inventory), CHUNK_SIZE):
        part = inventory[offset:offset + CHUNK_SIZE]
        number = offset // CHUNK_SIZE + 1
        rel = f"inventory/part-{number:04d}.json"
        write_json(output_root / rel, {"first_record_index": offset, "record_count": len(part), "records": part})
        inv_chunks.append({"path": rel, "record_count": len(part)})

    manifest = {
        "schema_version": 1,
        "game_data_version": root.name,
        "source": {
            "logic_index_manifest": "id-index/manifest.json",
            "logic_tables_root": "tables/logic",
            "assetdata_links_manifest": "assetdata-links/manifest.json",
            "assets_scdb_manifest": "assets-scdb/tables-manifest.json",
            "asset_map_index": "asset-map/asset-key-index.json",
        },
        "logic_table_count": len(logic_tables),
        "logic_tables_with_rows_files": len(all_table_manifests),
        "logic_tables_missing_rows_files": aggregate.get("logic_tables_source_rows_missing", 0),
        "source_rows_scanned": total_rows,
        "rows_with_asset_references": sum(t["rows_with_asset_refs"] for t in all_table_manifests),
        "asset_reference_count": total_refs,
        "reference_status_counts": dict(aggregate),
        "inventory_status_counts": dict(inventory_counts),
        "tables": all_table_manifests,
        "inventory_chunks": inv_chunks,
        "identity_policy": "GlobalID is assigned only when the source row itself contains GlobalID. Contiguous level rows without GlobalID keep their own raw row and expose the nearest preceding entity as continuation_row_candidate, not as a verified inherited GlobalID.",
        "match_policy": "Exact field path / assetFilename / UUID / movie-clip SWF path + ExportName joins only. No fuzzy, basename-only, substring, or inferred ID mapping.",
    }
    write_json(output_root / "manifest.json", manifest)
    print(json.dumps({
        "status": "built",
        "game_data_version": root.name,
        "output": str(output_root),
        "logic_table_count": len(logic_tables),
        "source_rows_scanned": total_rows,
        "rows_with_asset_references": manifest["rows_with_asset_references"],
        "asset_reference_count": total_refs,
        "reference_status_counts": dict(aggregate),
        "inventory_status_counts": dict(inventory_counts),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
