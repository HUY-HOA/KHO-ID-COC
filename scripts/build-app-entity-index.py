#!/usr/bin/env python3
"""Build the app-facing, level-grouped entity index from generated logic tables.

The generated records preserve source values as strings and keep each original
CSV row index. No game statistics are calculated or inferred here.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CHUNK_SIZE = 30
TABLES = (
    ("buildings", "buildings"),
    ("troops", "characters"),
    ("heroes", "heroes"),
    ("spells", "spells"),
    ("traps", "traps"),
    ("pets", "pets"),
    ("hero_equipment", "character_items"),
    ("guardians", "guardians"),
    ("squads", "squads"),
    ("capital_buildings", "capital_buildings"),
    ("capital_troops", "capital_characters"),
    ("capital_spells", "capital_spells"),
    ("capital_traps", "capital_traps"),
    ("capital_districts", "capital_districts"),
    ("capital_squads", "capital_squads"),
    ("obstacles", "obstacles"),
    ("capital_obstacles", "capital_obstacles"),
    ("scenery", "village_backgrounds"),
    ("skins", "skins"),
    ("village_objects", "village_objects"),
    ("capital_village_objects", "capital_village_objects"),
    ("apprentices", "villager_apprentices"),
    ("seasonal_defenses", "seasonal_defense"),
    ("seasonal_defense_archetypes", "seasonal_defense_archetypes"),
    ("mini_levels", "mini_levels"),
)
ALL_CATEGORIES = (
    "buildings", "troops", "heroes", "spells", "traps", "pets", "defenses",
    "hero_equipment", "guardians", "squads",
    "capital_buildings", "capital_troops", "capital_spells", "capital_traps",
    "capital_districts", "capital_squads", "obstacles", "capital_obstacles",
    "scenery", "skins", "village_objects", "capital_village_objects",
    "apprentices", "seasonal_defenses", "seasonal_defense_archetypes", "mini_levels",
)


def read_version(explicit: str | None) -> str:
    if explicit:
        version = explicit
    else:
        pointer_path = ROOT / "data" / "latest.json"
        pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
        active = pointer.get("active_catalog") or {}
        version = str(active.get("game_data_version") or "")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError(f"Invalid active catalog version: {version!r}")
    return version


def grouped_entities(version: str, category: str, table: str) -> list[dict[str, Any]]:
    table_path = ROOT / "data" / "generated" / version / "tables" / "logic" / f"{table}.json"
    payload = json.loads(table_path.read_text(encoding="utf-8"))
    source_file = payload.get("source_file") or f"logic/{table}.csv"
    entities: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    for row_number, row in enumerate(payload.get("rows") or [], start=1):
        name = str(row.get("Name") or "").strip()
        if name:
            raw_index = row.get("_row_index")
            source_row_index = int(raw_index) if raw_index is not None else row_number
            current = {
                "category": category,
                "name": name,
                "global_id": str(row.get("GlobalID") or "").strip(),
                "tid": str(row.get("TID") or "").strip(),
                "info_tid": str(row.get("InfoTID") or "").strip(),
                "village_type": str(row.get("VillageType") or row.get("HomeType") or "").strip(),
                "building_class": str(row.get("BuildingClass") or "").strip(),
                "production_building": str(row.get("ProductionBuilding") or "").strip(),
                "source_table": f"logic/{table}",
                "source_file": source_file,
                "source_row_index": source_row_index,
                "levels": [],
            }
            entities.append(current)

        if current is None:
            continue

        fields = {
            str(key): str(value)
            for key, value in row.items()
            if key != "_row_index" and value is not None and value != ""
        }
        level_field = next(
            (
                field
                for field in ("BuildingLevel", "TroopLevel", "VisualLevel", "Level")
                if row.get(field) not in (None, "")
            ),
            None,
        )
        raw_level = None if level_field is None else str(row[level_field])
        raw_index = row.get("_row_index")
        source_row_index = int(raw_index) if raw_index is not None else row_number
        current["levels"].append(
            {
                "level": raw_level,
                "level_field": level_field,
                "row_kind": "level" if raw_level is not None else "source_row",
                "source_row_index": source_row_index,
                "fields": fields,
            }
        )

    for entity in entities:
        entity["source_row_count"] = len(entity["levels"])
        entity["level_count"] = sum(
            1 for source_row in entity["levels"] if source_row["level"] is not None
        )
    return entities


def compact_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def build_files(version: str, chunk_size: int) -> dict[Path, str]:
    categories: dict[str, list[dict[str, Any]]] = {}
    for category, table in TABLES:
        categories[category] = grouped_entities(version, category, table)

    categories["defenses"] = [
        {**entity, "category": "defenses"}
        for entity in categories["buildings"]
        if entity.get("building_class") == "Defense"
    ]

    table_by_category = {
        category: f"logic/{table}" for category, table in TABLES
    }
    table_by_category["defenses"] = "logic/buildings"
    manifest: dict[str, Any] = {
        "schema_version": 1,
        "game_data_version": version,
        "source": "APK-derived generated logic tables",
        "description": (
            "Grouped entity profiles. Each entity preserves its exact base identity "
            "and ordered source rows/levels; values are raw source CSV strings."
        ),
        "categories": {},
    }
    files: dict[Path, str] = {}
    output_root = ROOT / "data" / "generated" / version / "app-entity-index"

    for category in ALL_CATEGORIES:
        records = categories[category]
        chunks = []
        for offset in range(0, len(records), chunk_size):
            part = offset // chunk_size + 1
            relative = (
                Path(category)
                / f"part-{part:04d}.json"
            )
            items = records[offset : offset + chunk_size]
            chunks.append(
                {
                    "path": f"app-entity-index/{relative.as_posix()}",
                    "count": len(items),
                }
            )
            file_payload = {
                "schema_version": 1,
                "game_data_version": version,
                "category": category,
                "source_tables": [table_by_category[category]],
                "items": items,
            }
            files[output_root / relative] = compact_json(file_payload)

        manifest["categories"][category] = {
            "entity_count": len(records),
            "chunk_count": len(chunks),
            "chunk_size": chunk_size,
            "chunks": chunks,
        }

    files[output_root / "manifest.json"] = (
        json.dumps(manifest, ensure_ascii=False, indent=2)
    )
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", help="Catalog version; defaults to data/latest.json.")
    parser.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Compare generated output with committed files without writing.",
    )
    args = parser.parse_args()
    if args.chunk_size < 1 or args.chunk_size > 100:
        parser.error("--chunk-size must be between 1 and 100")

    version = read_version(args.version)
    files = build_files(version, args.chunk_size)
    mismatches = []
    for path, expected in files.items():
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != expected:
                mismatches.append(path.relative_to(ROOT).as_posix())
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(expected, encoding="utf-8", newline="\n")

    entity_counts = {}
    manifest_path = ROOT / "data" / "generated" / version / "app-entity-index" / "manifest.json"
    manifest = json.loads(files[manifest_path])
    entity_counts = {
        category: details["entity_count"]
        for category, details in manifest["categories"].items()
    }
    if args.check and mismatches:
        print("App entity index is missing or stale:")
        for item in mismatches:
            print(f"  {item}")
        return 1

    mode = "checked" if args.check else "built"
    print(f"{mode} app entity index for game data {version}: {len(files)} files")
    for category, count in entity_counts.items():
        print(f"  {category}: {count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
