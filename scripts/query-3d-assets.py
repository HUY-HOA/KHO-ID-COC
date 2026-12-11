#!/usr/bin/env python3
"""Query exact APK-derived GlobalID-to-3D model/texture dependency links.

The report is a source crosswalk, not an artwork approval registry. Metadata-only
references remain visible unless --stored-only is explicitly requested.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")


def read_json(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SystemExit("Missing 3D dependency report: " + str(path)) from error
    except json.JSONDecodeError as error:
        raise SystemExit(f"Invalid JSON in {path}: {error}") from error
    if not isinstance(payload, dict):
        raise SystemExit("Expected a JSON object in " + str(path))
    return payload


def catalog_root(explicit: str | None) -> Path:
    if explicit:
        root = Path(explicit).resolve()
    else:
        latest = read_json(Path("data/latest.json"))
        version = latest.get("active_catalog", {}).get("game_data_version")
        if not isinstance(version, str) or not VERSION_RE.fullmatch(version):
            raise SystemExit("data/latest.json has an invalid active game-data version.")
        root = (Path("data/generated") / version).resolve()
    if not root.is_dir():
        raise SystemExit("Catalog version directory does not exist: " + str(root))
    return root


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Query exact APK logic-field links from GlobalID to GLB geometry, "
            "SCTX textures, material maps, normal maps and emission maps."
        )
    )
    parser.add_argument("--version-root", help="Catalog directory; defaults to data/latest.json.")
    parser.add_argument("--summary", action="store_true", help="Show 3D dependency coverage.")
    parser.add_argument("--global-id", help="Exact direct GlobalID from the APK logic row.")
    parser.add_argument("--name", help="Exact source entity name.")
    parser.add_argument("--tid", help="Exact source TID.")
    parser.add_argument("--path", help="Exact source asset path, e.g. sc3d/archerqueen_default_geo.glb.")
    parser.add_argument("--field", help="Exact source field, e.g. Geometry, Texture or NormalMap.")
    parser.add_argument("--search", help="Case-insensitive substring search across source and asset metadata.")
    parser.add_argument(
        "--stored-only",
        action="store_true",
        help="Return only binaries present in the repository and verified by size/SHA-256.",
    )
    parser.add_argument("--limit", type=int, default=200, help="Maximum references to return (1–500).")
    args = parser.parse_args()

    filters = ("global_id", "name", "tid", "path", "field", "search")
    has_filter = any(getattr(args, field) is not None for field in filters)
    if args.summary and (has_filter or args.stored_only):
        parser.error("--summary cannot be combined with query filters.")
    if not args.summary and not has_filter:
        parser.error("Choose --summary or at least one query filter.")
    if args.limit < 1 or args.limit > 500:
        parser.error("--limit must be between 1 and 500.")
    return args


def matches(record: dict[str, Any], args: argparse.Namespace) -> bool:
    exact_checks = (
        ("globalId", args.global_id),
        ("entityName", args.name),
        ("tid", args.tid),
        ("sourceValue", args.path),
        ("sourceField", args.field),
    )
    for key, expected in exact_checks:
        if expected is not None and str(record.get(key) or "") != expected:
            return False

    if args.stored_only and record.get("binaryStatus") != "STORED_SIZE_SHA256_VERIFIED":
        return False

    if args.search is not None:
        values = (
            record.get("globalId"),
            record.get("entityName"),
            record.get("tid"),
            record.get("sourceTable"),
            record.get("sourceFile"),
            record.get("sourceField"),
            record.get("sourceValue"),
            record.get("assetUuid"),
            record.get("assetFilename"),
            record.get("storagePath"),
            record.get("binaryStatus"),
            record.get("linkStatus"),
        )
        haystack = " ".join(str(value) for value in values if value not in (None, ""))
        if args.search.casefold() not in haystack.casefold():
            return False
    return True


def build_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    stored = [
        item for item in records
        if item.get("binaryStatus") == "STORED_SIZE_SHA256_VERIFIED"
    ]
    metadata_only = [
        item for item in records
        if item.get("binaryStatus") == "EXACT_METADATA_ONLY"
    ]
    return {
        "reference_count": len(records),
        "unique_direct_global_ids": len({
            str(item.get("globalId")) for item in records if item.get("globalId")
        }),
        "unique_source_paths": len({
            str(item.get("sourceValue")) for item in records if item.get("sourceValue")
        }),
        "unique_stored_binary_paths": len({
            str(item.get("storagePath")) for item in stored if item.get("storagePath")
        }),
        "stored_size_sha256_verified": len(stored),
        "exact_metadata_only": len(metadata_only),
        "link_status_counts": dict(sorted(Counter(
            str(item.get("linkStatus") or "UNKNOWN") for item in records
        ).items())),
        "binary_status_counts": dict(sorted(Counter(
            str(item.get("binaryStatus") or "UNKNOWN") for item in records
        ).items())),
        "source_field_counts": dict(sorted(Counter(
            str(item.get("sourceField") or "UNKNOWN") for item in records
        ).items())),
    }


def main() -> int:
    args = parse_args()
    root = catalog_root(args.version_root)
    report_path = root / "3d-assets" / "logic-3d-asset-links.json"
    report = read_json(report_path)
    records = report.get("references")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise SystemExit("3D dependency report has no valid references array.")

    payload = {
        "schema_version": report.get("schemaVersion"),
        "catalog": report.get("catalog", {}),
        "report_scope": report.get("scope"),
    }
    if args.summary:
        payload["summary"] = build_summary(records)
        payload["source_summary"] = report.get("summary", {})
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    matches_list = [item for item in records if matches(item, args)]
    results = matches_list[:args.limit]
    payload.update({
        "query": {
            "global_id": args.global_id,
            "name": args.name,
            "tid": args.tid,
            "path": args.path,
            "field": args.field,
            "search": args.search,
            "stored_only": args.stored_only,
        },
        "matched_references": len(matches_list),
        "returned_references": len(results),
        "truncated": len(matches_list) > len(results),
        "summary": build_summary(matches_list),
        "references": results,
    })
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if matches_list else 1


if __name__ == "__main__":
    raise SystemExit(main())
