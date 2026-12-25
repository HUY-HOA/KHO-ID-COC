#!/usr/bin/env python3
"""Audit stored Grand Warden SCTX files against the current exact-source crosswalks."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

TARGET_PATHS = (
    "sc3d/grandwarden_default_01.sctx",
    "sc3d/grandwarden_default_01_emission.sctx",
    "sc3d/grandwarden_default_01_material.sctx",
)
UUID_PREFIX = "uuid:"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class AuditError(ValueError):
    """Raised when a strict source or binary integrity check fails."""


def load_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AuditError(f"Cannot read JSON {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise AuditError(f"Expected a JSON object in {path}")
    return data


def exact_source_count(crosswalk: dict[str, Any], target: str, label: str) -> int:
    references = crosswalk.get("references")
    if not isinstance(references, list):
        raise AuditError(f"{label}: references must be a JSON array")
    return sum(
        1 for row in references
        if isinstance(row, dict) and row.get("sourceValue") == target
    )


def audit(
    *,
    catalog_root: Path,
    manifest_path: Path,
    logic_crosswalk_path: Path,
    table_crosswalk_path: Path,
    asset_map_path: Path,
    skins_csv_path: Path,
    target_paths: tuple[str, ...] = TARGET_PATHS,
) -> dict[str, Any]:
    if len(set(target_paths)) != len(target_paths):
        raise AuditError("Target paths must be unique")
    if not target_paths or any(
        not p.startswith("sc3d/") or not p.endswith(".sctx")
        for p in target_paths
    ):
        raise AuditError("Each target must be a full sc3d/*.sctx relative path")

    manifest = load_json(manifest_path)
    logic_crosswalk = load_json(logic_crosswalk_path)
    table_crosswalk = load_json(table_crosswalk_path)
    asset_map = load_json(asset_map_path)

    assets = manifest.get("assets")
    map_items = asset_map.get("items")
    if not isinstance(assets, list):
        raise AuditError("3D manifest assets must be a JSON array")
    if not isinstance(map_items, list):
        raise AuditError("Asset-map items must be a JSON array")

    binary_root = (catalog_root / "3d-assets").resolve()
    target_results: list[dict[str, Any]] = []

    for target in target_paths:
        manifest_rows = [
            row for row in assets
            if isinstance(row, dict) and row.get("asset_path") == target
        ]
        if len(manifest_rows) != 1:
            raise AuditError(
                f"{target}: expected exactly one manifest row, found {len(manifest_rows)}"
            )
        row = manifest_rows[0]
        stored_path = row.get("stored_path")
        if stored_path != target:
            raise AuditError(f"{target}: stored_path does not match asset_path")

        physical_path = (binary_root / Path(stored_path)).resolve()
        if binary_root not in physical_path.parents:
            raise AuditError(f"{target}: stored_path escapes the 3D asset directory")
        if not physical_path.is_file():
            raise AuditError(f"{target}: stored binary is missing at {physical_path}")

        actual_size = physical_path.stat().st_size
        expected_size = row.get("size_bytes")
        if not isinstance(expected_size, int) or actual_size != expected_size:
            raise AuditError(
                f"{target}: size mismatch (manifest={expected_size}, actual={actual_size})"
            )

        expected_sha = row.get("sha256")
        if not isinstance(expected_sha, str) or not SHA256_RE.fullmatch(expected_sha):
            raise AuditError(f"{target}: invalid manifest SHA-256")
        actual_sha = hashlib.sha256(physical_path.read_bytes()).hexdigest()
        if actual_sha != expected_sha:
            raise AuditError(f"{target}: SHA-256 mismatch")

        map_rows = [
            item for item in map_items
            if isinstance(item, dict) and item.get("path") == target
        ]
        if len(map_rows) != 1:
            raise AuditError(
                f"{target}: expected exactly one asset-map path row, found {len(map_rows)}"
            )
        asset_keys = map_rows[0].get("asset_keys")
        if (
            not isinstance(asset_keys, list)
            or len(asset_keys) != 1
            or not isinstance(asset_keys[0], str)
            or not asset_keys[0].startswith(UUID_PREFIX)
        ):
            raise AuditError(f"{target}: expected exactly one UUID asset key")
        asset_uuid = asset_keys[0][len(UUID_PREFIX):]

        logic_count = exact_source_count(logic_crosswalk, target, "logic/skins")
        table_count = exact_source_count(table_crosswalk, target, "csv/3d")
        if logic_count or table_count:
            raise AuditError(
                f"{target}: new exact source reference detected "
                f"(logic/skins={logic_count}, csv/3d={table_count}); review before changing status"
            )

        target_results.append({
            "assetPath": target,
            "storedPath": stored_path,
            "sizeBytes": actual_size,
            "sha256": actual_sha,
            "assetUuid": asset_uuid,
            "logicSkinsExactSourceReferences": logic_count,
            "csv3dExactSourceReferences": table_count,
            "binaryIntegrity": "PASS",
            "sourceLinkStatus": "NO_DIRECT_SOURCE_LINK_IN_CURRENT_CROSSWALKS",
        })

    try:
        with skins_csv_path.open("r", encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
    except OSError as exc:
        raise AuditError(f"Cannot read skins CSV {skins_csv_path}: {exc}") from exc

    default_rows = [row for row in rows if row.get("Name") == "GrandWardenDefault"]
    if len(default_rows) != 1:
        raise AuditError(
            f"Expected one GrandWardenDefault source row, found {len(default_rows)}"
        )
    default_row = default_rows[0]
    if default_row.get("GlobalID") != "52000003":
        raise AuditError("GrandWardenDefault source row does not carry GlobalID 52000003")

    default_fields = ("Geometry", "Texture", "NormalMap", "MaterialMap", "EmissionMap")
    default_assets = {
        field: default_row.get(field, "")
        for field in default_fields
        if default_row.get(field, "")
    }
    collisions = sorted(set(default_assets.values()).intersection(target_paths))
    if collisions:
        raise AuditError(
            "GrandWardenDefault direct source fields now reference target paths: "
            + ", ".join(collisions)
        )

    return {
        "schemaVersion": 1,
        "audit": "grand-warden-unlinked-3d-textures",
        "sourceModified": False,
        "targetCount": len(target_results),
        "checks": {
            "allTargetsHaveOneManifestEntry": True,
            "allStoredBinariesExist": True,
            "allBinarySizesMatch": True,
            "allBinarySha256Match": True,
            "allTargetsHaveOneUuidPathEntry": True,
            "noExactLogicSkinsSourceLinks": True,
            "noExactCsv3dSourceLinks": True,
            "grandWardenDefaultSourceFieldsRemainDistinct": True,
            "sourceUnmodified": True,
        },
        "grandWardenDefault": {
            "globalId": "52000003",
            "name": "GrandWardenDefault",
            "sourceFields": default_assets,
        },
        "targets": target_results,
        "decision": "STORED_BUT_NO_DIRECT_SOURCE_LINK_IN_CURRENT_CROSSWALKS",
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--logic-crosswalk", type=Path, required=True)
    parser.add_argument("--table-crosswalk", type=Path, required=True)
    parser.add_argument("--asset-map", type=Path, required=True)
    parser.add_argument("--skins-csv", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--target", action="append", dest="targets",
        help="Exact sc3d/*.sctx path; may be repeated. Defaults to the three audited files.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        result = audit(
            catalog_root=args.catalog_root,
            manifest_path=args.manifest,
            logic_crosswalk_path=args.logic_crosswalk,
            table_crosswalk_path=args.table_crosswalk,
            asset_map_path=args.asset_map,
            skins_csv_path=args.skins_csv,
            target_paths=tuple(args.targets) if args.targets else TARGET_PATHS,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except AuditError as exc:
        print(f"AUDIT FAILED: {exc}", file=sys.stderr)
        return 1

    print(json.dumps({
        "audit": result["audit"],
        "checks": result["checks"],
        "targetCount": result["targetCount"],
        "decision": result["decision"],
        "output": str(args.output),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
