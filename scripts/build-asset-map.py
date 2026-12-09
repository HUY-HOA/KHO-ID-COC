#!/usr/bin/env python3
"""Build a versioned, APK-derived mapping between game IDs, asset metadata and stored files."""
import collections
import json
import re
import sys
from pathlib import Path

if len(sys.argv) != 2:
    print("Usage: python scripts/build-asset-map.py <generated-version-root>")
    raise SystemExit(2)

ROOT = Path(sys.argv[1])
OUT = ROOT / "asset-map"
CHUNK = 1000

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def files_under(path, pattern="*.json"):
    return sorted(path.glob(pattern)) if path.is_dir() else []

def norm_path(value):
    if value is None:
        return ""
    v = str(value).strip().replace("\\", "/")
    v = v.split("#", 1)[0].lstrip("/")
    if v.startswith("assets/"):
        v = v[7:]
    while "//" in v:
        v = v.replace("//", "/")
    return v.casefold()

def stem(value):
    p = norm_path(value)
    name = p.rsplit("/", 1)[-1]
    return name.rsplit(".", 1)[0] if "." in name else name

def chunks(records, size=CHUNK):
    return [records[i:i + size] for i in range(0, len(records), size)]

# ---------------------------------------------------------------------------
# 1. Inventory every physical 2D/3D file extracted from this exact APK.
# ---------------------------------------------------------------------------
physical = {}
physical_by_path = {}
for manifest_path, category in [
    (ROOT / "2d-assets" / "manifest.json", "2d"),
    (ROOT / "3d-assets" / "manifest.json", "3d"),
    (ROOT / "registry-assets" / "manifest.json", "registry"),
    (ROOT / "attachment-assets" / "manifest.json", "attachment"),
    (ROOT / "media-assets" / "manifest.json", "media"),
    (ROOT / "media-assets" / "attachments-manifest.json", "media"),
    (ROOT / "support-assets" / "manifest.json", "support"),
    (ROOT / "apk-resource-assets" / "manifest.json", "apk-resource"),
]:
    if not manifest_path.is_file():
        continue
    manifest = read_json(manifest_path)
    items = manifest.get("assets", []) if category in {"2d", "3d", "attachment", "media"} else manifest.get("files", [])
    for item in items:
        source_name = item.get("asset_filename") or item.get("asset_path") or item.get("stored_path")
        source_path = norm_path(source_name)
        if not source_path:
            continue
        if category == "2d":
            storage_path = "2d-assets/files/" + item["stored_path"]
        elif category == "3d":
            storage_path = "3d-assets/" + item["stored_path"]
        else:
            storage_path = item["stored_path"]
        rec = {
            "asset_path": item.get("asset_path") or item.get("asset_filename"),
            "source_archive_path": item.get("archive_path"),
            "extension": item.get("extension"),
            "size_bytes": item.get("size_bytes"),
            "sha256": item.get("sha256"),
            "crc32": item.get("crc32"),
            "category": item.get("category") or category,
            "stored_path": storage_path,
            "stored_in_repository": (ROOT / storage_path).is_file(),
        }
        physical[source_path] = rec
        physical_by_path.setdefault(source_path, []).append(rec)

# Full APK path inventory is used to distinguish absent-from-APK from present
# but not physically extracted (for example audio or app support data).
inventory = {}
apk_manifest_path = ROOT / "apk-assets" / "manifest.json"
apk_manifest = read_json(apk_manifest_path) if apk_manifest_path.is_file() else {}
for category in ("2d", "3d", "other"):
    for chunk_path in files_under(ROOT / "apk-assets" / category):
        payload = read_json(chunk_path)
        for item in payload.get("entries", []):
            p = norm_path(item.get("asset_path"))
            if p:
                inventory.setdefault(p, []).append({
                    "category": category,
                    "archive_path": item.get("archive_path"),
                    "size_bytes": item.get("size_bytes"),
                    "extension": item.get("extension"),
                })

# ---------------------------------------------------------------------------
# 2. Load the authoritative assets.scdb metadata table and join filenames to
#    physical APK assets. Keep ShortID and UUID as different identifier types.
# ---------------------------------------------------------------------------
meta_rows = []
for chunk_path in files_under(ROOT / "assets-scdb" / "tables" / "meta"):
    payload = read_json(chunk_path)
    meta_rows.extend(payload.get("rows", []))

db_by_filename = collections.defaultdict(list)
db_by_path = collections.defaultdict(list)
db_by_stem = collections.defaultdict(list)
assets = []
for row in meta_rows:
    asset_filename = row.get("assetFilename")
    asset_path = row.get("path")
    filename_key = norm_path(asset_filename)
    path_key = norm_path(asset_path)
    actual = physical.get(filename_key)
    in_apk = inventory.get(filename_key, [])
    # The database path is usually extensionless; retain it independently.
    asset = {
        "asset_key": "uuid:" + str(row.get("uuid")) if row.get("uuid") else (
            "shortid:" + str(row.get("shortid")) if row.get("shortid") is not None else
            "scdb-row:" + str(row.get("_row_index"))
        ),
        "source": "assets.scdb",
        "source_table": "meta",
        "source_row_index": row.get("_row_index"),
        "asset_path": asset_path,
        "asset_filename": asset_filename,
        "asset_type": row.get("assetType"),
        "short_id": str(row.get("shortid")) if row.get("shortid") is not None else None,
        "uuid": row.get("uuid"),
        "parent": row.get("parent"),
        "format": row.get("format"),
        "is_bundle": bool(row.get("isbundle")) if row.get("isbundle") is not None else None,
        "present_in_apk": bool(in_apk or actual),
        "apk_inventory_category": actual.get("category") if actual else (in_apk[0]["category"] if in_apk else None),
        "asset_dimension": ("3d" if str(actual.get("category", "")).startswith("3d") else "2d" if str(actual.get("category", "")).startswith("2d") else None) if actual else None,
        "stored_in_repository": bool(actual and actual.get("stored_in_repository")),
        "storage_path": actual.get("stored_path") if actual else None,
        "sha256": actual.get("sha256") if actual else None,
    }
    assets.append(asset)
    if filename_key:
        db_by_filename[filename_key].append(asset)
    if path_key:
        db_by_path[path_key].append(asset)
    if asset_filename:
        db_by_stem[stem(asset_filename)].append(asset)

# Add extracted APK assets and media that have no matching assets.scdb metadata row.
meta_filenames = set(db_by_filename)
apk_only_assets = []
for asset_path, physical_rec in physical.items():
    if asset_path in meta_filenames:
        continue
    apk_only_assets.append({
        "asset_key": "apk-path:" + asset_path,
        "source": "apk_inventory",
        "source_table": None,
        "source_row_index": None,
        "asset_path": physical_rec.get("asset_path"),
        "asset_filename": physical_rec.get("asset_path"),
        "asset_type": None,
        "asset_category": physical_rec.get("category"),
        "asset_dimension": ("3d" if str(physical_rec.get("category", "")).startswith("3d") else "2d" if str(physical_rec.get("category", "")).startswith("2d") else None),
        "short_id": None,
        "uuid": None,
        "present_in_apk": True,
        "apk_inventory_category": physical_rec.get("category"),
        "stored_in_repository": physical_rec.get("stored_in_repository"),
        "storage_path": physical_rec.get("stored_path"),
        "sha256": physical_rec.get("sha256"),
    })
assets.extend(apk_only_assets)

# Build a stable asset-path lookup. Duplicate paths are preserved as arrays.
by_path = collections.defaultdict(list)
by_short_id = collections.defaultdict(list)
by_uuid = collections.defaultdict(list)
by_stem = collections.defaultdict(list)
for asset in assets:
    for candidate in (asset.get("asset_filename"), asset.get("asset_path")):
        key = norm_path(candidate)
        if key and asset not in by_path[key]:
            by_path[key].append(asset)
    if asset.get("short_id") is not None:
        by_short_id[asset["short_id"]].append(asset)
    if asset.get("uuid"):
        by_uuid[str(asset["uuid"]).casefold()].append(asset)
    for candidate in (asset.get("asset_filename"), asset.get("asset_path")):
        if candidate:
            k = stem(candidate)
            if k:
                by_stem[k].append(asset)

# ---------------------------------------------------------------------------
# 3. Resolve references from game logic rows to exact asset files or to
#    explicitly named exports inside an exact SWF/container file.
# ---------------------------------------------------------------------------
PATH_FIELD_RE = re.compile(r"(?:swf|sprite|assetpath|iconfile|picturefile|texturefile|modelfile)$", re.I)
EXPORT_FIELD_RE = re.compile(r"(?:exportname|iconexportname|abilityicon|bigpicture|squarepicture|armytrainingpicture|heroflag)", re.I)
REFERENCE_FIELD_RE = re.compile(
    r"(?:icon|picture|sprite|swf|exportname|animation|skin|projectile|effect|"
    r"scenery|background|flag|basegfx|texture|model|visual|assetpath|resource)",
    re.I,
)

PAIR_FIELDS = {
    "iconexportname": ["IconSWF", "SWF"],
    "bigpicture": ["BigPictureSWF", "SWF"],
    "squarepicture": ["SquarePictureSWF", "SWF"],
    "armytrainingpicture": ["ArmyTrainingPictureSWF", "SWF"],
    "abilityicon": ["IconSWF", "SWF"],
    "abilitybigpictureexportname": ["BigPictureSWF", "SWF"],
    "heroflagexportname": ["HeroFlagSWF", "SWF"],
    "heroflagbaseexportname": ["HeroFlagSWF", "SWF"],
}

def unique_assets(items):
    out, seen = [], set()
    for x in items:
        key = x["asset_key"]
        if key not in seen:
            seen.add(key)
            out.append(x)
    return out

def resolve_file_value(value):
    raw = str(value or "").strip()
    if not raw:
        return [], None, None
    path_part, separator, subresource = raw.partition("#")
    key = norm_path(path_part)
    matches = unique_assets(by_path.get(key, [])) if key else []
    if matches:
        return matches, "exact_asset_filename_or_path", subresource or None
    # Some logic references omit the known extension. Resolve only when the
    # extensionless asset path produces a unique candidate.
    if key and "." not in key.rsplit("/", 1)[-1]:
        extended = []
        for suffix in (".sc", ".glb", ".sctx", ".png", ".json", ".sc3d"):
            extended.extend(by_path.get(key + suffix, []))
        extended = unique_assets(extended)
        if len(extended) == 1:
            return extended, "exact_path_with_inferred_extension", subresource or None
    return [], None, subresource or None

def resolve_export_name(value):
    key = stem(value)
    if not key:
        return []
    return unique_assets(by_stem.get(key, []))

def best_paired_container(row, field):
    options = PAIR_FIELDS.get(field.casefold(), [])
    for name in options:
        candidate = row.get(name)
        if candidate:
            matches, method, sub = resolve_file_value(candidate)
            if matches:
                return candidate, matches, method, sub
    # For export-name variants, try likely SWF fields in the same row.
    for name, candidate in row.items():
        if name.casefold().endswith("swf") and candidate:
            matches, method, sub = resolve_file_value(candidate)
            if matches:
                return candidate, matches, method, sub
    return None, [], None, None

def maybe_asset_reference(row, field, value):
    raw = str(value or "").strip()
    if not raw:
        return None
    field_l = field.casefold()

    # Path-like fields and explicit container references.
    if PATH_FIELD_RE.search(field) or "/" in raw or "#" in raw or re.search(r"\.(?:sc|glb|sctx|png|json|ogg|mp3|spe|spg)$", raw, re.I):
        matches, method, sub = resolve_file_value(raw)
        if matches:
            return {
                "field": field, "value": raw, "relation": "asset_file_or_container",
                "match_method": method, "asset_keys": [x["asset_key"] for x in matches],
                "matched_asset_filenames": [x.get("asset_filename") for x in matches],
                "export_name": sub,
                "status": "matched",
            }
        # A path-like explicit reference is kept as unresolved rather than
        # silently discarded or matched to an unrelated basename.
        if PATH_FIELD_RE.search(field) or "/" in raw or "#" in raw:
            return {
                "field": field, "value": raw, "relation": "asset_file_or_container",
                "match_method": None, "asset_keys": [], "matched_asset_filenames": [],
                "export_name": raw.partition("#")[2] or None,
                "status": "unresolved",
            }

    # Export names are resolved either inside their paired container or by an
    # exact basename match to a registered asset file.
    if EXPORT_FIELD_RE.search(field):
        container_value, container_matches, method, sub = best_paired_container(row, field)
        if container_matches:
            return {
                "field": field, "value": raw, "relation": "export_inside_asset_container",
                "container_reference": container_value, "match_method": "paired_container_path",
                "asset_keys": [x["asset_key"] for x in container_matches],
                "matched_asset_filenames": [x.get("asset_filename") for x in container_matches],
                "export_name": raw,
                "status": "matched",
            }
        candidates = resolve_export_name(raw)
        if candidates:
            return {
                "field": field, "value": raw, "relation": "asset_export_or_file_stem",
                "match_method": "exact_basename",
                "asset_keys": [x["asset_key"] for x in candidates],
                "matched_asset_filenames": [x.get("asset_filename") for x in candidates],
                "export_name": raw,
                "status": "matched",
            }
        return {
            "field": field, "value": raw, "relation": "asset_export_or_file_stem",
            "match_method": None, "asset_keys": [], "matched_asset_filenames": [],
            "export_name": raw, "status": "unresolved",
        }

    # Other explicit visual-reference fields are resolved only by exact
    # filename stem; no fuzzy/substring guesses are used.
    if REFERENCE_FIELD_RE.search(field):
        candidates = resolve_export_name(raw)
        if candidates:
            return {
                "field": field, "value": raw, "relation": "asset_reference",
                "match_method": "exact_basename",
                "asset_keys": [x["asset_key"] for x in candidates],
                "matched_asset_filenames": [x.get("asset_filename") for x in candidates],
                "export_name": None, "status": "matched",
            }
    return None

entity_records = []
all_references = []
for table_path in files_under(ROOT / "tables" / "logic"):
    table = read_json(table_path)
    table_name = table.get("table") or table_path.stem
    current = {"global_id": None, "name": None, "tid": None, "info_tid": None, "containers": {}}
    for row in table.get("rows", []):
        row_gid = str(row.get("GlobalID") or "").strip()
        row_name = str(row.get("Name") or "").strip()
        row_tid = str(row.get("TID") or "").strip()
        row_info_tid = str(row.get("InfoTID") or "").strip()

        # Logic CSVs often store one named entity followed by many level rows.
        # The continuation rows omit Name and SWF while retaining only the
        # export symbol. Reset container context only at a new entity boundary.
        if row_gid or row_name:
            current = {
                "global_id": row_gid or None,
                "name": row_name or None,
                "tid": None,
                "info_tid": None,
                "containers": {},
            }
        if row_tid:
            current["tid"] = row_tid
        if row_info_tid:
            current["info_tid"] = row_info_tid

        # Preserve exact file/container references (SWF, BigPictureSWF, etc.)
        # across continuation rows; never inherit export names themselves.
        for field, value in row.items():
            if str(field).casefold().endswith(("swf", "file", "path")) and str(value or "").strip():
                current["containers"][str(field)] = value

        effective_row = dict(current["containers"])
        for field, value in row.items():
            # Blank continuation cells mean "same container as the preceding
            # level row", not "clear the container reference".
            if str(value or "").strip() or field not in effective_row:
                effective_row[field] = value

        refs = []
        for field, value in row.items():
            if str(field).startswith("_"):
                continue
            if not REFERENCE_FIELD_RE.search(str(field)) and not PATH_FIELD_RE.search(str(field)):
                continue
            ref = maybe_asset_reference(effective_row, str(field), value)
            if ref:
                ref.update({
                    "table": table_name,
                    "source_file": table.get("source_file"),
                    "source_row_index": row.get("_row_index"),
                    "global_id": current["global_id"],
                    "entity_name": current["name"],
                    "text_id": current["tid"],
                })
                refs.append(ref)
                all_references.append(ref)
        # Keep every row with a GlobalID, and every continuation row with an
        # asset reference. Blank continuation rows inherit only the preceding
        # GlobalID within this table.
        if current["global_id"] or refs:
            entity_records.append({
                "entity_key": table_name + ":" + str(current["global_id"] or row.get("_row_index")),
                "table": table_name,
                "source_file": table.get("source_file"),
                "source_row_index": row.get("_row_index"),
                "global_id": current["global_id"],
                "name": current["name"],
                "text_id": current["tid"],
                "info_text_id": current["info_tid"],
                "asset_references": refs,
            })

# Index records by GlobalID. Multiple source rows and references are intentionally retained.
by_global_id = collections.defaultdict(list)
for entity in entity_records:
    gid = entity.get("global_id")
    if gid:
        by_global_id[gid].append(entity)

# ---------------------------------------------------------------------------
# 4. Publish chunked data plus explicit coverage and mapping rules.
# ---------------------------------------------------------------------------
def write_chunk_dir(rel_dir, records, key):
    out_dir = OUT / rel_dir
    chunks_out = []
    for i, part in enumerate(chunks(records), start=1):
        rel = Path(rel_dir) / ("part-" + str(i).zfill(4) + ".json")
        write_json(OUT / rel, {
            "first_record_index": (i - 1) * CHUNK,
            "record_count": len(part),
            key: part,
        })
        chunks_out.append({"path": str(rel).replace("\\", "/"), "record_count": len(part)})
    return chunks_out

asset_chunks = write_chunk_dir("assets", assets, "assets")
apk_only_chunks = write_chunk_dir("apk-only-assets", apk_only_assets, "assets")

# A compact exact-key locator lets clients fetch only the asset chunk they need.
asset_key_locations = {}
for record_index, asset in enumerate(assets):
    asset_key_locations[asset["asset_key"]] = {
        "chunk_path": asset_chunks[record_index // CHUNK]["path"],
        "record_index": record_index % CHUNK,
    }
write_json(OUT / "asset-key-index.json", {
    "schema_version": 1,
    "record_count": len(asset_key_locations),
    "items": asset_key_locations,
})

short_ids = [
    {"short_id": sid, "asset_keys": [x["asset_key"] for x in vals],
     "asset_filenames": [x.get("asset_filename") for x in vals]}
    for sid, vals in sorted(by_short_id.items(), key=lambda x: int(x[0]))
]
short_chunks = write_chunk_dir("by-short-id", short_ids, "items")
path_items = [
    {"path": p, "asset_keys": [x["asset_key"] for x in unique_assets(vals)]}
    for p, vals in sorted(by_path.items())
]
path_chunks = write_chunk_dir("by-path", path_items, "items")
uuid_items = [
    {"uuid": u, "asset_keys": [x["asset_key"] for x in unique_assets(vals)]}
    for u, vals in sorted(by_uuid.items())
]
uuid_chunks = write_chunk_dir("by-uuid", uuid_items, "items")
entity_chunks = write_chunk_dir("game-entities", entity_records, "entities")
gid_items = [
    {"global_id": gid, "entities": vals}
    for gid, vals in sorted(by_global_id.items(), key=lambda x: (int(x[0]) if x[0].isdigit() else 10**30, x[0]))
]
gid_chunks = write_chunk_dir("by-global-id", gid_items, "items")
ref_chunks = write_chunk_dir("references", all_references, "references")

matched_refs = sum(1 for x in all_references if x["status"] == "matched")
unmatched_refs = len(all_references) - matched_refs
stored_meta = sum(1 for x in assets if x.get("stored_in_repository"))
present_meta = sum(1 for x in assets if x.get("present_in_apk"))

def is_visual_asset(record):
    category = str(record.get("asset_category") or record.get("apk_inventory_category") or "").casefold()
    extension = str(record.get("extension") or "").casefold()
    return category.startswith(("2d", "3d")) or extension in {".png", ".jpg", ".jpeg", ".webp", ".glb", ".gltf", ".fbx", ".obj", ".sc", ".sctx", ".si"}

def is_media_asset(record):
    category = str(record.get("asset_category") or record.get("apk_inventory_category") or "").casefold()
    extension = str(record.get("extension") or "").casefold()
    return category in {"audio", "video"} or extension in {".ogg", ".mp3", ".wav", ".m4a", ".aac", ".flac", ".opus", ".mp4", ".webm", ".mov", ".m4v"}

apk_only_visual_count = sum(1 for x in apk_only_assets if is_visual_asset(x))
apk_only_media_count = sum(1 for x in apk_only_assets if is_media_asset(x))
write_json(OUT / "mapping-rules.json", {
    "identifier_policy": {
        "GlobalID": "Game entity identifier from logic tables; never substituted with ShortID or UUID.",
        "ShortID": "Asset ID from assets.scdb meta.shortid; a separate identifier namespace.",
        "UUID": "Asset metadata UUID from assets.scdb; a separate identifier namespace.",
    },
    "matching_policy": [
        "Exact normalized assetFilename/path matches.",
        "Exact paired export references (for example IconExportName paired with IconSWF). Container file references inherit across continuation level rows until the next named entity or GlobalID boundary in the same source table.",
        "Exact basename matches for export names and visual reference fields.",
        "No substring, fuzzy, community, or guessed ID matching is used.",
    ],
    "availability_policy": "present_in_apk is true for exact APK paths or a decoded base-attachment header path; stored_in_repository reports whether the extracted binary is committed in 2d-assets/files, 3d-assets, registry-assets, or attachment-assets.",
    "unresolved_policy": "References that look visual but do not resolve are retained with status=unresolved for audit; no replacement target is invented."
})
write_json(OUT / "manifest.json", {
    "game_data_version": ROOT.name,
    "source_apk_build_version": apk_manifest.get("apk_build_version"),
    "source_apk_sha256": apk_manifest.get("source", {}).get("apk_sha256"),
    "status": "generated_with_unresolved_references" if unmatched_refs else "generated",
    "assets_scdb_meta_rows": len(meta_rows),
    "asset_records": len(assets),
    "asset_records_present_in_apk": present_meta,
    "asset_records_stored_in_repository": stored_meta,
    "asset_key_index_path": "asset-key-index.json",
    "asset_key_index_record_count": len(asset_key_locations),
    "apk_only_asset_records": len(apk_only_assets),
    "apk_only_visual_asset_records": apk_only_visual_count,
    "apk_only_media_asset_records": apk_only_media_count,
    "unique_short_ids": len(by_short_id),
    "unique_asset_uuids": len(by_uuid),
    "game_entity_rows_indexed": len(entity_records),
    "distinct_global_ids_with_entity_rows": len(by_global_id),
    "game_asset_reference_count": len(all_references),
    "game_asset_reference_matched_count": matched_refs,
    "game_asset_reference_unresolved_count": unmatched_refs,
    "chunks": {
        "assets": asset_chunks,
        "apk_only_assets": apk_only_chunks,
        "by_short_id": short_chunks,
        "by_path": path_chunks,
        "by_uuid": uuid_chunks,
        "game_entities": entity_chunks,
        "by_global_id": gid_chunks,
        "references": ref_chunks,
    },
    "notes": [
        "All relations retain source table and row provenance.",
        "Container exports are recorded separately from the container file path.",
        "All assets.scdb metadata entries whose exact assetFilename exists as a standalone file in the APK are extracted into 2D-assets, 3D-assets or registry-assets; availability is not fabricated.",
        "Audio/video attachments and direct media are indexed separately from visual assets.",
        "asset-key-index.json locates each exact asset_key in its chunk without downloading all asset chunks.",
        "Font, shader and exact fingerprint support files are preserved in support-assets/files with source APK paths and checksums.",
        "Useful Flutter, Android, game-logic, CSV and localization resources are preserved under apk-resource-assets/files; authentication config and telemetry bridge files are excluded.",
        "Audio and runtime data resources (OGG, MP3, SPE, SPG, ZFLEX) are kept under registry-assets rather than being mislabeled as image/model files.",
        "2D container/texture attachment payloads are stored separately under attachment-assets/files/ using their embedded source_asset_path, not their hashed .scattachment filename.",
        "The map indexes decoded logic tables, assets.scdb metadata, stored visual files, and extracted audio/video files in this APK-derived package."
    ],
})
print(json.dumps({
    "assets_scdb_meta_rows": len(meta_rows),
    "asset_records": len(assets),
    "asset_records_present_in_apk": present_meta,
    "asset_records_stored_in_repository": stored_meta,
    "apk_only_visual_asset_records": len(apk_only_assets),
    "unique_short_ids": len(by_short_id),
    "unique_asset_uuids": len(by_uuid),
    "game_entity_rows_indexed": len(entity_records),
    "distinct_global_ids_with_entity_rows": len(by_global_id),
    "game_asset_reference_count": len(all_references),
    "game_asset_reference_matched_count": matched_refs,
    "game_asset_reference_unresolved_count": unmatched_refs,
    "output": str(OUT),
}, ensure_ascii=False, indent=2))
