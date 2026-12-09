#!/usr/bin/env python3
"""Query the versioned Clash of Clans asset map by GlobalID, ShortID, UUID or path."""
import argparse
import json
import sys
from pathlib import Path

def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit("Missing catalog file: " + str(path))
    except json.JSONDecodeError as error:
        raise SystemExit("Invalid JSON in " + str(path) + ": " + str(error))

def normalize_path(value):
    result = str(value or "").strip().replace("\\", "/").lstrip("/")
    if result.startswith("assets/"):
        result = result[7:]
    while "//" in result:
        result = result.replace("//", "/")
    return result.casefold()

def get_version_root(explicit):
    if explicit:
        root = Path(explicit)
        if not root.is_dir():
            raise SystemExit("Version directory does not exist: " + str(root))
        return root
    pointer = read_json(Path("data/latest.json"))
    version = pointer.get("active_catalog", {}).get("game_data_version")
    if not version:
        raise SystemExit("data/latest.json does not contain active_catalog.game_data_version.")
    root = Path("data/generated") / str(version)
    if not root.is_dir():
        raise SystemExit("Active version directory does not exist: " + str(root))
    return root

parser = argparse.ArgumentParser(description="Look up APK-derived Clash of Clans IDs and stored assets.")
parser.add_argument("--version-root", help="Explicit data/generated/<version> directory; defaults to data/latest.json.")
group = parser.add_mutually_exclusive_group(required=True)
group.add_argument("--global-id", dest="global_id", help="Exact game entity GlobalID.")
group.add_argument("--short-id", dest="short_id", help="Exact assets.scdb ShortID.")
group.add_argument("--uuid", dest="uuid", help="Exact asset UUID.")
group.add_argument("--path", dest="asset_path", help="Exact normalized game asset path.")
args = parser.parse_args()

root = get_version_root(args.version_root)
map_root = root / "asset-map"
manifest = read_json(map_root / "manifest.json")
query_type = "global_id" if args.global_id is not None else (
    "short_id" if args.short_id is not None else ("uuid" if args.uuid is not None else "path")
)
query_value = args.global_id if args.global_id is not None else (
    args.short_id if args.short_id is not None else (args.uuid if args.uuid is not None else args.asset_path)
)
section = {
    "global_id": "by_global_id",
    "short_id": "by_short_id",
    "uuid": "by_uuid",
    "path": "by_path",
}[query_type]
lookup_key = {
    "global_id": "global_id",
    "short_id": "short_id",
    "uuid": "uuid",
    "path": "path",
}[query_type]
expected = str(query_value).casefold() if query_type in {"short_id", "uuid"} else str(query_value)
if query_type == "path":
    expected = normalize_path(expected)

matched_items = []
for chunk_info in manifest.get("chunks", {}).get(section, []):
    chunk_path = map_root / chunk_info["path"]
    payload = read_json(chunk_path)
    records = payload.get("items", [])
    for record in records:
        actual = record.get(lookup_key)
        if actual is None:
            continue
        normalized = normalize_path(actual) if query_type == "path" else str(actual).casefold()
        if normalized == expected:
            matched_items.append(record)

asset_keys = set()
references = []
if query_type == "global_id":
    for item in matched_items:
        for entity in item.get("entities", []):
            for reference in entity.get("asset_references", []):
                references.append({
                    "table": entity.get("table"),
                    "source_file": entity.get("source_file"),
                    "source_row_index": entity.get("source_row_index"),
                    "entity_name": entity.get("name"),
                    "field": reference.get("field"),
                    "value": reference.get("value"),
                    "status": reference.get("status"),
                    "match_method": reference.get("match_method"),
                    "export_name": reference.get("export_name"),
                    "container_reference": reference.get("container_reference"),
                    "asset_keys": reference.get("asset_keys", []),
                })
                if reference.get("status") == "matched":
                    asset_keys.update(str(key) for key in reference.get("asset_keys", []))
else:
    for item in matched_items:
        asset_keys.update(str(key) for key in item.get("asset_keys", []))

assets = []
if asset_keys:
    locator_path = manifest.get("asset_key_index_path")
    if locator_path:
        locator = read_json(map_root / locator_path).get("items", {})
        by_chunk = {}
        for key in asset_keys:
            location = locator.get(key)
            if location:
                by_chunk.setdefault(location["chunk_path"], []).append((key, int(location["record_index"])))
        for chunk_path, locations in by_chunk.items():
            records = read_json(map_root / chunk_path).get("assets", [])
            for key, record_index in locations:
                if 0 <= record_index < len(records):
                    asset = records[record_index]
                    if str(asset.get("asset_key")) == key:
                        assets.append(asset)
    else:
        for chunk_info in manifest.get("chunks", {}).get("assets", []):
            payload = read_json(map_root / chunk_info["path"])
            for asset in payload.get("assets", []):
                if str(asset.get("asset_key")) in asset_keys:
                    assets.append(asset)

result = {
    "game_data_version": root.name,
    "source_apk_build_version": manifest.get("source_apk_build_version"),
    "query": {"type": query_type, "value": query_value},
    "matched_index_records": len(matched_items),
    "asset_key_count": len(asset_keys),
    "asset_records_found": len(assets),
    "references": references if query_type == "global_id" else [],
    "assets": assets,
}
print(json.dumps(result, ensure_ascii=False, indent=2))
if not matched_items:
    sys.exit(1)
