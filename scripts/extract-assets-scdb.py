#!/usr/bin/env python3
import hashlib
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

if len(sys.argv) != 3:
    print("Usage: python extract-assets-scdb.py <decoded-assets.scdb> <generated-root>")
    raise SystemExit(2)

source_path = Path(sys.argv[1])
generated_root = Path(sys.argv[2])
if not source_path.is_file():
    raise SystemExit("Decoded assets.scdb not found: " + str(source_path))

version_dirs = [p for p in generated_root.iterdir() if p.is_dir() and (p / "source-manifest.json").is_file()]
if not version_dirs:
    raise SystemExit("No generated version folder exists.")
version_root = sorted(version_dirs, key=lambda p: p.name)[-1]
output_root = version_root / "assets-scdb"

EX3D_FIELD = re.compile(
    r"(?:^|[^a-z0-9])3d(?:$|[^a-z0-9])|geometry|normalmap|materialmap|emissionmap|particleeffect3d|abilityeffect3d",
    re.I,
)
EX3D_VALUE = re.compile(
    r"(?:^|[\\/])sc3d(?:[\\/]|$)|(?:^|[\\/])3d(?:[\\/]|$)|(?:^|[_/.-])3d(?:$|[_/.-])|_3d(?:_|\.|$)|\.(?:glb|gltf|fbx|obj)(?:$|[?#])",
    re.I,
)
IDENTIFIER_FIELD = re.compile(
    r"(^id$|id$|^tid$|^name$|asset|export|file|resource|path|icon|sprite|texture|image|effect|deco|skin|object|building|character|projectile|scenery|background|part|variant|layout|model|prefab|visual)",
    re.I,
)
GLOBAL_ID_FIELDS = {"globalid"}
SHORT_ID_FIELDS = {"shortid"}
INCLUDE_3D = os.environ.get("COC_INCLUDE_3D") == "1"
NAME_FIELDS = {"name", "internalname", "exportname", "filename", "objectname", "assetname", "resourcename", "path", "key"}
TID_FIELDS = {"tid", "textid", "nametid", "displaytid"}
CHUNK_SIZE = 1000
ID_CHUNK_SIZE = 5000

def safe_name(name):
    value = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(name)).strip("_.")
    return value or "unnamed"

def normal_key(value):
    return re.sub(r"[^a-z0-9]", "", str(value).lower())

def json_value(value):
    if isinstance(value, bytes):
        return {"__blob_hex": value.hex(), "length": len(value)}
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)

def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def sql_identifier(name):
    return '"' + str(name).replace('"', '""') + '"'

sha = hashlib.sha256(source_path.read_bytes()).hexdigest()
connection = sqlite3.connect("file:" + str(source_path.resolve()) + "?mode=ro", uri=True)
connection.row_factory = sqlite3.Row
db_version = connection.execute("PRAGMA user_version").fetchone()[0]
application_id = connection.execute("PRAGMA application_id").fetchone()[0]
sqlite_version = sqlite3.sqlite_version
objects = connection.execute(
    "SELECT type, name, sql FROM sqlite_master "
    "WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' "
    "ORDER BY type, name"
).fetchall()

table_results = []
id_index_tables = []
total_rows = 0
total_global_id_entries = 0
total_shortid_entries = 0
total_identifier_entries = 0
total_stripped_3d_fields = 0
total_3d_asset_rows = 0
unique_global_ids = set()
unique_shortids = set()
errors = []

for obj in objects:
    obj_type = obj["type"]
    table_name = obj["name"]
    safe = safe_name(table_name)
    table_root = output_root / "tables" / safe
    id_root = output_root / "id-index" / safe
    try:
        if obj_type == "table":
            pragma = connection.execute("PRAGMA table_info(" + sql_identifier(table_name) + ")").fetchall()
            columns = [row["name"] for row in pragma]
            pk_columns = [row["name"] for row in pragma if row["pk"]]
        else:
            columns = []
            pk_columns = []
        cursor = connection.execute("SELECT * FROM " + sql_identifier(table_name))
        if not columns:
            columns = [item[0] for item in cursor.description]
        data_rows = cursor.fetchall()
        chunks = []
        id_chunks = []
        table_stripped = 0
        table_3d_asset_rows = 0
        table_global_ids = 0
        table_identifier_entries = 0
        id_rows = []
        shortid_rows = []
        row_buffer = []
        first_row = 0

        for row_index, source_row in enumerate(data_rows):
            record = {column: json_value(source_row[column]) for column in columns}
            normalized = {normal_key(key): key for key in columns}
            name_value = next((record[normalized[k]] for k in NAME_FIELDS if k in normalized and record[normalized[k]] not in (None, "")), None)
            text_id = next((record[normalized[k]] for k in TID_FIELDS if k in normalized and record[normalized[k]] not in (None, "")), None)
            global_id = next((record[normalized[k]] for k in GLOBAL_ID_FIELDS if k in normalized and record[normalized[k]] not in (None, "")), None)
            shortid = next((record[normalized[k]] for k in SHORT_ID_FIELDS if k in normalized and record[normalized[k]] not in (None, "")), None)
            row_has_3d_asset = any(
                isinstance(record[key], str) and bool(EX3D_VALUE.search(record[key]))
                for key in record
            )

            if row_has_3d_asset:
                table_3d_asset_rows += 1
                total_3d_asset_rows += 1

            for key in list(record.keys()):
                value = record[key]
                norm = normal_key(key)
                is_3d_field = bool(EX3D_FIELD.search(key))
                is_3d_value = isinstance(value, str) and bool(EX3D_VALUE.search(value))
                if ((not INCLUDE_3D) and (is_3d_field or is_3d_value)) or (row_has_3d_asset and key.lower() == "data"):
                    record[key] = ""
                    table_stripped += 1
                    total_stripped_3d_fields += 1

            row_buffer.append({"_row_index": row_index, **record})
            if global_id is not None and global_id != "":
                table_global_ids += 1
                total_global_id_entries += 1
                unique_global_ids.add(str(global_id))
            if shortid is not None and shortid != "" and (INCLUDE_3D or not row_has_3d_asset):
                total_shortid_entries += 1
                unique_shortids.add(str(shortid))
                shortid_rows.append([
                    str(shortid), "shortid", row_index, name_value, text_id,
                    record.get("path"), record.get("assetFilename"),
                    record.get("uuid"), record.get("assetType")
                ])

            for key, value in record.items():
                if value in (None, "") or not IDENTIFIER_FIELD.search(key):
                    continue
                id_rows.append([str(value), key, row_index, name_value, text_id])
                table_identifier_entries += 1
                total_identifier_entries += 1

            if len(row_buffer) >= CHUNK_SIZE:
                chunk_no = len(chunks) + 1
                path = table_root / ("part-" + str(chunk_no).zfill(4) + ".json")
                write_json(path, {
                    "source_table": table_name,
                    "source_type": obj_type,
                    "first_row_index": first_row,
                    "row_count": len(row_buffer),
                    "rows": row_buffer,
                })
                chunks.append({"path": str(path.relative_to(version_root)).replace(os.sep, "/"), "row_count": len(row_buffer)})
                first_row += len(row_buffer)
                row_buffer = []

        if row_buffer:
            chunk_no = len(chunks) + 1
            path = table_root / ("part-" + str(chunk_no).zfill(4) + ".json")
            write_json(path, {
                "source_table": table_name,
                "source_type": obj_type,
                "first_row_index": first_row,
                "row_count": len(row_buffer),
                "rows": row_buffer,
            })
            chunks.append({"path": str(path.relative_to(version_root)).replace(os.sep, "/"), "row_count": len(row_buffer)})

        for offset in range(0, len(id_rows), ID_CHUNK_SIZE):
            chunk_no = offset // ID_CHUNK_SIZE + 1
            part = id_rows[offset:offset + ID_CHUNK_SIZE]
            path = id_root / ("part-" + str(chunk_no).zfill(4) + ".json")
            write_json(path, {
                "source_table": table_name,
                "columns": ["value", "field", "row_index", "name", "text_id"],
                "entry_count": len(part),
                "entries": part,
            })
            id_chunks.append({"path": str(path.relative_to(version_root)).replace(os.sep, "/"), "entry_count": len(part)})

        shortid_root = output_root / "shortid-index" / safe
        shortid_chunks = []
        for offset in range(0, len(shortid_rows), ID_CHUNK_SIZE):
            chunk_no = offset // ID_CHUNK_SIZE + 1
            part = shortid_rows[offset:offset + ID_CHUNK_SIZE]
            path = shortid_root / ("part-" + str(chunk_no).zfill(4) + ".json")
            write_json(path, {
                "source_table": table_name,
                "columns": ["shortid", "field", "row_index", "name", "text_id", "path", "assetFilename", "uuid", "assetType"],
                "entry_count": len(part),
                "entries": part,
            })
            shortid_chunks.append({"path": str(path.relative_to(version_root)).replace(os.sep, "/"), "entry_count": len(part)})

        total_rows += len(data_rows)
        table_results.append({
            "name": table_name,
            "type": obj_type,
            "status": "decoded",
            "columns": columns,
            "primary_key_columns": pk_columns,
            "create_sql": obj["sql"],
            "row_count": len(data_rows),
            "global_id_entries": table_global_ids,
            "shortid_entries": len(shortid_rows),
            "distinct_shortids": len(set(item[0] for item in shortid_rows)),
            "three_d_asset_rows": table_3d_asset_rows,
            "identifier_entries": table_identifier_entries,
            "fields_stripped_3d_asset_refs": table_stripped,
            "row_chunks": chunks,
            "id_index_chunks": id_chunks,
        })
        id_index_tables.append({
            "table": table_name,
            "source_file": "assets.scdb",
            "entry_count": table_identifier_entries,
            "global_id_entry_count": table_global_ids,
            "chunks": id_chunks,
        })
        if shortid_rows:
            id_index_tables[-1]["shortid_entry_count"] = len(shortid_rows)
            id_index_tables[-1]["shortid_chunks"] = shortid_chunks
    except Exception as error:
        errors.append({"table": table_name, "error": str(error)})
        table_results.append({"name": table_name, "type": obj_type, "status": "failed", "error": str(error)})

connection.close()

write_json(output_root / "tables-manifest.json", {
    "game_version": version_root.name,
    "table_count": len(table_results),
    "decoded_table_count": sum(1 for item in table_results if item["status"] == "decoded"),
    "failed_table_count": sum(1 for item in table_results if item["status"] == "failed"),
    "total_row_count": total_rows,
    "tables": table_results,
})
write_json(output_root / "id-index" / "manifest.json", {
    "game_version": version_root.name,
    "entry_count": total_identifier_entries,
    "global_id_entry_count": total_global_id_entries,
    "distinct_global_id_count": len(unique_global_ids),
    "chunk_size": ID_CHUNK_SIZE,
    "tables": id_index_tables,
})
write_json(output_root / "shortid-index" / "manifest.json", {
    "game_version": version_root.name,
    "description": "Asset short IDs are distinct from GlobalID and are joined to path, assetFilename, UUID, and assetType. In the 3D-inclusive APK catalog, 3D asset rows are indexed too.",
    "entry_count": total_shortid_entries,
    "distinct_shortid_count": len(unique_shortids),
    "tables": [
        {
            "table": item["table"],
            "source_file": item["source_file"],
            "entry_count": item.get("shortid_entry_count", 0),
            "chunks": item.get("shortid_chunks", []),
        }
        for item in id_index_tables if item.get("shortid_entry_count", 0) > 0
    ],
})
manifest = {
    "game_version": version_root.name,
    "status": "decoded" if not errors else "partial",
    "source_file": "assets.scdb",
    "source_sha256": sha,
    "decoded_file_bytes": source_path.stat().st_size,
    "sqlite_version": sqlite_version,
    "sqlite_user_version": db_version,
    "sqlite_application_id": application_id,
    "sqlite_object_count": len(objects),
    "table_count": len(table_results),
    "decoded_table_count": sum(1 for item in table_results if item["status"] == "decoded"),
    "failed_table_count": sum(1 for item in table_results if item["status"] == "failed"),
    "row_count": total_rows,
    "global_id_entry_count": total_global_id_entries,
    "distinct_global_id_count": len(unique_global_ids),
    "shortid_entry_count": total_shortid_entries,
    "distinct_shortid_count": len(unique_shortids),
    "three_d_asset_row_count": total_3d_asset_rows,
    "identifier_entry_count": total_identifier_entries,
    "fields_stripped_3d_asset_refs": total_stripped_3d_fields,
    "errors": errors,
}
write_json(output_root / "manifest.json", manifest)

coverage_path = version_root / "coverage.json"
if coverage_path.is_file():
    coverage = json.loads(coverage_path.read_text(encoding="utf-8"))
    coverage["assets_scdb_status"] = manifest["status"]
    coverage["assets_scdb_table_count"] = manifest["table_count"]
    coverage["assets_scdb_decoded_table_count"] = manifest["decoded_table_count"]
    coverage["assets_scdb_failed_table_count"] = manifest["failed_table_count"]
    coverage["assets_scdb_row_count"] = total_rows
    coverage["assets_scdb_global_id_entry_count"] = total_global_id_entries
    coverage["assets_scdb_distinct_global_id_count"] = len(unique_global_ids)
    coverage["assets_scdb_shortid_entry_count"] = total_shortid_entries
    coverage["assets_scdb_distinct_shortid_count"] = len(unique_shortids)
    coverage["assets_scdb_3d_asset_row_count"] = total_3d_asset_rows
    coverage["assets_scdb_identifier_entry_count"] = total_identifier_entries
    coverage["assets_scdb_fields_stripped_3d_asset_refs"] = total_stripped_3d_fields
    coverage["assets_scdb_errors"] = errors
    write_json(coverage_path, coverage)

print(json.dumps({
    "game_version": version_root.name,
    "status": manifest["status"],
    "tables": manifest["table_count"],
    "decoded_tables": manifest["decoded_table_count"],
    "failed_tables": manifest["failed_table_count"],
    "rows": total_rows,
    "global_id_entries": total_global_id_entries,
    "distinct_global_ids": len(unique_global_ids),
    "shortid_entries": total_shortid_entries,
    "distinct_shortids": len(unique_shortids),
    "three_d_asset_rows": total_3d_asset_rows,
    "identifier_entries": total_identifier_entries,
    "fields_stripped_3d_asset_refs": total_stripped_3d_fields,
    "errors": errors,
}, ensure_ascii=False, indent=2))
