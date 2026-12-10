#!/usr/bin/env python3
"""Create the canonical artwork item registry from direct APK GlobalID candidates.

This stage records item identity/provenance only. It deliberately creates no binary
assets or item-to-artwork mappings; those require independent exact evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
ITEM_FIELDS = (
    "dataId", "name", "base", "category", "catalogFingerprint",
    "coverageStatus", "reviewStatus", "reviewNotes", "sourceNames",
    "sourceTables", "tids", "infoTids", "sourceReferences",
)


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SystemExit(f"Missing JSON file: {path}") from error
    except json.JSONDecodeError as error:
        raise SystemExit(f"Invalid JSON in {path}: {error}") from error
    if not isinstance(value, dict):
        raise SystemExit(f"Expected a JSON object in {path}")
    return value


def relative_to_catalog(path: Path, catalog_root: Path) -> str:
    try:
        return path.resolve().relative_to(catalog_root.resolve()).as_posix()
    except ValueError as error:
        raise SystemExit("Candidate inventory must be stored inside the versioned catalog") from error


def build_registry(
    candidate_path: Path,
    catalog_root: Path,
    existing_registry_path: Path | None = None,
) -> dict[str, Any]:
    candidate_path = candidate_path.resolve()
    catalog_root = catalog_root.resolve()
    if not candidate_path.is_file():
        raise SystemExit(f"Candidate inventory not found: {candidate_path}")
    try:
        candidate_path.relative_to(catalog_root)
    except ValueError as error:
        raise SystemExit("Candidate inventory must be inside catalog_root") from error

    candidate = read_json(candidate_path)
    if candidate.get("schemaVersion") != 1:
        raise SystemExit("Unsupported candidate inventory schemaVersion")
    if candidate.get("inventoryType") != "direct-apk-csv-global-id-artwork-item-candidates":
        raise SystemExit("Candidate inventory must contain direct APK CSV GlobalID records")

    catalog = candidate.get("catalog")
    if not isinstance(catalog, dict):
        raise SystemExit("Candidate inventory catalog block is missing")
    game_version = str(catalog.get("gameDataVersion") or "")
    build_version = str(catalog.get("sourceApkBuildVersion") or "")
    apk_sha256 = str(catalog.get("sourceApkSha256") or "")
    if not game_version or not build_version:
        raise SystemExit("Candidate inventory must identify game-data and source APK build versions")
    if not SHA256_RE.fullmatch(apk_sha256):
        raise SystemExit("Candidate inventory must identify a 64-character source APK SHA-256")
    if game_version != catalog_root.name:
        raise SystemExit("Candidate inventory gameDataVersion does not match catalog_root")

    candidates = candidate.get("items")
    if not isinstance(candidates, list) or not candidates:
        raise SystemExit("Candidate inventory has no items")

    items = []
    seen_ids: set[str] = set()
    for index, item in enumerate(candidates):
        label = f"items[{index}]"
        if not isinstance(item, dict):
            raise SystemExit(f"{label}: expected object")
        data_id = str(item.get("dataId") or "").strip()
        if not data_id:
            raise SystemExit(f"{label}: dataId is required")
        if data_id in seen_ids:
            raise SystemExit(f"{label}: duplicate dataId {data_id}")
        seen_ids.add(data_id)
        if str(item.get("catalogFingerprint") or "") != game_version:
            raise SystemExit(f"{label}: candidate fingerprint does not match catalog version")
        refs = item.get("sourceReferences")
        if not isinstance(refs, list) or not refs:
            raise SystemExit(f"{label}: at least one direct source reference is required")
        for ref_index, ref in enumerate(refs):
            ref_label = f"{label}.sourceReferences[{ref_index}]"
            if not isinstance(ref, dict):
                raise SystemExit(f"{ref_label}: expected object")
            if ref.get("sourceType") != "csv" or ref.get("identityStatus") != "direct_source_global_id":
                raise SystemExit(f"{ref_label}: only direct source CSV GlobalID rows can seed registry items")
            if ref.get("globalIdField") != "GlobalID" or str(ref.get("globalIdValue") or "") != data_id:
                raise SystemExit(f"{ref_label}: direct source GlobalID does not match item dataId")
            if ref.get("nameField") != "Name" or not str(ref.get("nameValue") or "").strip():
                raise SystemExit(f"{ref_label}: exact source Name is required")
            if not str(ref.get("table") or "").startswith("logic/"):
                raise SystemExit(f"{ref_label}: expected logic source table")

        canonical_item = {field: item[field] for field in ITEM_FIELDS if field in item}
        canonical_item["reviewStatus"] = item.get("reviewStatus") or "NOT_REVIEWED"
        canonical_item["coverageStatus"] = "UNKNOWN"
        canonical_item["base"] = item.get("base") or "UNKNOWN"
        items.append(canonical_item)

    items.sort(key=lambda item: (len(item["dataId"]), item["dataId"]))

    # Preserve all existing reviewed/candidate assets and mappings. Seeding item
    # identities must never reset the binary inventory to empty arrays.
    prior_path = existing_registry_path or (
        catalog_root / "artwork-registry" / "registry.json"
    )
    prior_assets: list[dict[str, Any]] = []
    prior_mappings: list[dict[str, Any]] = []
    if prior_path.is_file() and prior_path.resolve() != candidate_path.resolve():
        prior = read_json(prior_path)
        if prior.get("schemaVersion") != 1:
            raise SystemExit("Existing artwork registry schemaVersion is unsupported")
        prior_catalog = prior.get("catalog") or {}
        for field, expected in (
            ("gameDataVersion", game_version),
            ("sourceApkBuildVersion", build_version),
            ("sourceApkSha256", apk_sha256),
        ):
            if prior_catalog.get(field) != expected:
                raise SystemExit(
                    f"Existing artwork registry {field} differs from candidate inventory"
                )
        assets_value = prior.get("assets", [])
        mappings_value = prior.get("mappings", [])
        if not isinstance(assets_value, list) or not isinstance(mappings_value, list):
            raise SystemExit("Existing artwork registry assets/mappings must be arrays")
        prior_assets = assets_value
        prior_mappings = mappings_value

    return {
        "schemaVersion": 1,
        "catalog": {
            "gameDataVersion": game_version,
            "sourceApkBuildVersion": build_version,
            "sourceApkSha256": apk_sha256,
        },
        "sourceInventory": {
            "path": relative_to_catalog(candidate_path, catalog_root),
            "sha256": hashlib.sha256(candidate_path.read_bytes()).hexdigest(),
        },
        "items": items,
        "assets": prior_assets,
        "mappings": prior_mappings,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Seed canonical item identities/provenance; never guesses artwork assets or mappings."
    )
    parser.add_argument("--catalog-root", help="Versioned catalog root; defaults to data/latest.json.")
    parser.add_argument("--candidates", help="Direct GlobalID candidate inventory JSON.")
    parser.add_argument("--output", help="Canonical registry JSON output path.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.catalog_root:
        catalog_root = Path(args.catalog_root).resolve()
    else:
        latest = read_json(Path("data/latest.json"))
        active = latest.get("active_catalog") or {}
        version = active.get("game_data_version")
        if not version:
            raise SystemExit("data/latest.json has no active_catalog.game_data_version")
        catalog_root = Path("data/generated") / str(version)

    candidate_path = (
        Path(args.candidates).resolve()
        if args.candidates
        else catalog_root / "artwork-registry" / "item-inventory.candidates.json"
    )
    output_path = (
        Path(args.output).resolve()
        if args.output
        else catalog_root / "artwork-registry" / "registry.json"
    )
    registry = build_registry(candidate_path, catalog_root)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(output_path),
        "sourceInventory": registry["sourceInventory"],
        "items": len(registry["items"]),
        "assets": len(registry["assets"]),
        "mappings": len(registry["mappings"]),
        "preservedExistingAssetsAndMappings": True,
        "baseCounts": {
            base: sum(1 for item in registry["items"] if item["base"] == base)
            for base in ("HOME", "BUILDER", "GLOBAL", "UNKNOWN")
        },
        "coverageCounts": {
            status: sum(1 for item in registry["items"] if item["coverageStatus"] == status)
            for status in ("COMPLETE", "PARTIAL", "PORTRAIT_ONLY", "NOT_AVAILABLE", "UNRESOLVED", "UNKNOWN")
        },
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
