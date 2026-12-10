#!/usr/bin/env python3
"""Validate the canonical artwork registry without auto-approving any mappings."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

BASES = {"HOME", "BUILDER", "GLOBAL", "UNKNOWN"}
ROLES = {
    "ENTITY_ICON", "LEVEL_ARTWORK", "SUPERCHARGE_ARTWORK", "TRANSFORMED_FORM",
    "SKIN", "ANIMATION", "MARKETING", "RESOURCE_ICON", "CLAN_BADGE",
    "LEAGUE_BADGE", "CLAN_LABEL", "UNKNOWN",
}
MAPPING_STATUSES = {"VERIFIED", "NEEDS_REVIEW", "UNRESOLVED", "NOT_AVAILABLE", "REJECTED"}
ASSET_STATUSES = {"VERIFIED", "NEEDS_REVIEW", "UNRESOLVED", "REJECTED"}
PROGRESSION_TYPES = {"NORMAL", "SUPERCHARGE", "NONE"}
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SystemExit(f"Registry file not found: {path}") from error
    except json.JSONDecodeError as error:
        raise SystemExit(f"Invalid JSON in {path}: {error}") from error


def is_nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def valid_datetime(value: Any) -> bool:
    if not is_nonempty_string(value):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.tzinfo is not None
    except ValueError:
        return False


def load_village_type_enum(
    catalog_root: Path,
    expected_apk_sha256: Any,
    errors: list[str],
) -> dict[str, Any] | None:
    """Load the numeric VillageType meaning from exact APK-derived deeplink evidence."""
    relative = "sig-csv-decoded/csv/deeplinks.csv"
    csv_path = safe_relative_path(catalog_root, relative)
    report_path = safe_relative_path(catalog_root, "sig-csv-decoded/report.json")
    if csv_path is None or report_path is None:
        return None
    if not csv_path.is_file() or not report_path.is_file():
        return None

    try:
        report = read_json(report_path)
    except SystemExit:
        errors.append("registry: Sig CSV decode report is invalid")
        return None

    if report.get("catalog", {}).get("sourceApkSha256") != expected_apk_sha256:
        errors.append("registry: Sig CSV decode report belongs to a different source APK")
        return None

    resource = next(
        (
            item for item in report.get("resources", [])
            if isinstance(item, dict)
            and item.get("decodedOutputPath") == "csv/deeplinks.csv"
        ),
        None,
    )
    if not isinstance(resource, dict):
        errors.append("registry: APK deeplink CSV resource is absent from decode report")
        return None

    decoded_bytes = csv_path.read_bytes()
    decoded_sha = hashlib.sha256(decoded_bytes).hexdigest()
    if decoded_sha.casefold() != str(resource.get("decodedSha256") or "").casefold():
        errors.append("registry: decoded deeplinks.csv SHA-256 differs from its APK decode report")
        return None

    try:
        decoded_text = decoded_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        errors.append("registry: decoded deeplinks.csv is not UTF-8")
        return None

    required_actions: dict[str, dict[str, Any]] = {}
    reader = csv.DictReader(io.StringIO(decoded_text))
    for row in reader:
        action = str(row.get("Name") or "").strip()
        if action not in {"OpenShop", "OpenLayoutEditor"}:
            continue
        parameter_type = str(row.get("ParameterType") or "").strip()
        parameter_name = str(row.get("ParameterName") or "").strip()
        description = str(row.get("Description") or "")
        has_home = re.search(r"\b0\s*==\s*Home\b", description, re.IGNORECASE)
        has_builder = re.search(r"\b1\s*==\s*BuilderBase\b", description, re.IGNORECASE)
        if parameter_type != "int" or parameter_name != "village":
            continue
        if not (has_home and has_builder):
            continue
        required_actions[action] = {
            "action": action,
            "parameterType": parameter_type,
            "parameterName": parameter_name,
            "description": description,
            "sourceLine": reader.line_num,
        }

    if set(required_actions) != {"OpenShop", "OpenLayoutEditor"}:
        errors.append("registry: APK deeplink CSV does not prove both VillageType selector values")
        return None

    return {
        "values": {"0": "HOME", "1": "BUILDER"},
        "sourceFile": relative,
        "sourceApkPath": str(resource.get("sourceApkPath") or ""),
        "sourceApkSha256": expected_apk_sha256,
        "decodedSha256": decoded_sha,
        "sourceActions": [
            required_actions["OpenShop"],
            required_actions["OpenLayoutEditor"],
        ],
    }


def safe_relative_path(root: Path, value: Any) -> Path | None:
    if not is_nonempty_string(value):
        return None
    candidate_text = str(value)
    path = Path(candidate_text)
    if path.is_absolute() or ".." in path.parts:
        return None
    candidate = (root / path).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return None
    return candidate


def require_fields(record: dict[str, Any], fields: set[str], label: str, errors: list[str]) -> None:
    for field in sorted(fields - set(record)):
        errors.append(f"{label}: missing required field '{field}'")


def reject_unknown_fields(record: dict[str, Any], allowed: set[str], label: str, errors: list[str]) -> None:
    for field in sorted(set(record) - allowed):
        errors.append(f"{label}: unsupported field '{field}'")


def validate_evidence(evidence: Any, label: str, errors: list[str]) -> None:
    if not isinstance(evidence, list) or not evidence:
        errors.append(f"{label}: evidence must be a non-empty array")
        return
    allowed_types = {
        "apk_logic_reference", "apk_container_export", "apk_asset_registry",
        "official_supercell_page", "official_supercell_api", "manual_visual_review",
        "client_comparison", "other",
    }
    for index, item in enumerate(evidence):
        item_label = f"{label}.evidence[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{item_label}: expected object")
            continue
        reject_unknown_fields(item, {"type", "reference", "details"}, item_label, errors)
        if item.get("type") not in allowed_types:
            errors.append(f"{item_label}: unsupported evidence type")
        if not is_nonempty_string(item.get("reference")):
            errors.append(f"{item_label}: reference is required")


def validate_shared_exception(value: Any, label: str, errors: list[str]) -> bool:
    if not isinstance(value, dict):
        errors.append(f"{label}: sharedAssetException must be an object")
        return False
    reject_unknown_fields(value, {"reason", "approvedBy", "reviewedAt", "evidence"}, label, errors)
    require_fields(value, {"reason", "approvedBy", "reviewedAt", "evidence"}, label, errors)
    valid = (
        is_nonempty_string(value.get("reason"))
        and is_nonempty_string(value.get("approvedBy"))
        and valid_datetime(value.get("reviewedAt"))
    )
    if not valid:
        errors.append(f"{label}: sharedAssetException requires reason, approvedBy and timezone-aware reviewedAt")
    validate_evidence(value.get("evidence"), label, errors)
    return valid


def validate_registry(
    payload: Any,
    catalog_root: Path,
    check_files: bool = False,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(payload, dict):
        return ["Registry root must be a JSON object"]

    reject_unknown_fields(payload, {"schemaVersion", "catalog", "sourceInventory", "items", "assets", "mappings"}, "registry", errors)
    require_fields(payload, {"schemaVersion", "catalog", "sourceInventory", "items", "assets", "mappings"}, "registry", errors)
    if payload.get("schemaVersion") != 1:
        errors.append("registry: schemaVersion must be 1")

    catalog = payload.get("catalog")
    if not isinstance(catalog, dict):
        errors.append("registry.catalog: expected object")
        catalog = {}
    reject_unknown_fields(catalog, {"gameDataVersion", "sourceApkBuildVersion", "sourceApkSha256"}, "registry.catalog", errors)
    require_fields(catalog, {"gameDataVersion", "sourceApkBuildVersion", "sourceApkSha256"}, "registry.catalog", errors)
    if not is_nonempty_string(catalog.get("gameDataVersion")):
        errors.append("registry.catalog.gameDataVersion: required non-empty string")
    if not is_nonempty_string(catalog.get("sourceApkBuildVersion")):
        errors.append("registry.catalog.sourceApkBuildVersion: required non-empty string")
    if not isinstance(catalog.get("sourceApkSha256"), str) or not SHA256_RE.fullmatch(catalog.get("sourceApkSha256", "")):
        errors.append("registry.catalog.sourceApkSha256: expected 64-character SHA-256")

    village_type_enum = load_village_type_enum(
        catalog_root,
        catalog.get("sourceApkSha256"),
        errors,
    )

    source_inventory = payload.get("sourceInventory")
    if not isinstance(source_inventory, dict):
        errors.append("registry.sourceInventory: expected object")
    else:
        reject_unknown_fields(source_inventory, {"path", "sha256"}, "registry.sourceInventory", errors)
        require_fields(source_inventory, {"path", "sha256"}, "registry.sourceInventory", errors)
        inventory_path = safe_relative_path(catalog_root, source_inventory.get("path"))
        expected_inventory_sha = source_inventory.get("sha256")
        if not isinstance(expected_inventory_sha, str) or not SHA256_RE.fullmatch(expected_inventory_sha):
            errors.append("registry.sourceInventory.sha256: expected 64-character SHA-256")
        elif inventory_path is None or not inventory_path.is_file():
            errors.append("registry.sourceInventory.path: candidate inventory file is missing or unsafe")
        else:
            actual_inventory_sha = hashlib.sha256(inventory_path.read_bytes()).hexdigest()
            if actual_inventory_sha.casefold() != expected_inventory_sha.casefold():
                errors.append("registry.sourceInventory.sha256: candidate inventory hash mismatch")

    arrays: dict[str, list[Any]] = {}
    for name in ("items", "assets", "mappings"):
        value = payload.get(name)
        if not isinstance(value, list):
            errors.append(f"registry.{name}: expected array")
            arrays[name] = []
        else:
            arrays[name] = value

    source_table_cache: dict[str, dict[int, dict[str, Any]]] = {}

    def load_source_table(table: str, label: str) -> dict[int, dict[str, Any]]:
        if table in source_table_cache:
            return source_table_cache[table]
        if not table.startswith("logic/") or ".." in Path(table).parts:
            errors.append(f"{label}.table: expected a safe logic table name")
            source_table_cache[table] = {}
            return {}
        relative = f"tables/{table}.json"
        source_path = safe_relative_path(catalog_root, relative)
        if source_path is None or not source_path.is_file():
            errors.append(f"{label}.table: raw source table is missing ({relative})")
            source_table_cache[table] = {}
            return {}
        payload = read_json(source_path)
        rows = payload.get("rows")
        if not isinstance(rows, list):
            errors.append(f"{label}.table: raw source table has no rows array ({relative})")
            source_table_cache[table] = {}
            return {}
        row_map: dict[int, dict[str, Any]] = {}
        for row in rows:
            if isinstance(row, dict) and isinstance(row.get("_row_index"), int):
                row_map[row["_row_index"]] = row
        source_table_cache[table] = row_map
        return row_map

    items_by_id: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(arrays["items"]):
        label = f"items[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{label}: expected object")
            continue
        reject_unknown_fields(
            item,
            {"dataId", "name", "base", "category", "catalogFingerprint", "coverageStatus", "reviewStatus",
             "reviewNotes", "sourceNames", "sourceTables", "tids", "infoTids", "sourceReferences"},
            label,
            errors,
        )
        require_fields(
            item,
            {"dataId", "name", "base", "category", "catalogFingerprint", "coverageStatus", "reviewStatus", "sourceReferences"},
            label,
            errors,
        )
        data_id = item.get("dataId")
        if not is_nonempty_string(data_id):
            errors.append(f"{label}.dataId: expected non-empty string")
        elif data_id in items_by_id:
            errors.append(f"{label}.dataId: duplicate item ID {data_id}")
        else:
            items_by_id[data_id] = item
        if item.get("base") not in BASES:
            errors.append(f"{label}.base: unsupported Base")
        if not is_nonempty_string(item.get("name")) or not is_nonempty_string(item.get("category")):
            errors.append(f"{label}: name and category must be non-empty strings")
        if item.get("catalogFingerprint") != catalog.get("gameDataVersion"):
            errors.append(f"{label}.catalogFingerprint: does not match registry catalog.gameDataVersion")
        if item.get("coverageStatus") not in {"COMPLETE", "PARTIAL", "PORTRAIT_ONLY", "NOT_AVAILABLE", "UNRESOLVED", "UNKNOWN"}:
            errors.append(f"{label}.coverageStatus: unsupported value")
        if item.get("reviewStatus") not in {"NOT_REVIEWED", "IN_REVIEW", "APPROVED", "REJECTED"}:
            errors.append(f"{label}.reviewStatus: unsupported value")

        source_names = item.get("sourceNames")
        if source_names is not None and (
            not isinstance(source_names, list)
            or not source_names
            or any(not is_nonempty_string(value) for value in source_names)
        ):
            errors.append(f"{label}.sourceNames: expected non-empty string array when provided")
            source_names = []
        if isinstance(source_names, list) and item.get("name") not in source_names:
            errors.append(f"{label}.name: must appear in sourceNames when sourceNames is provided")

        source_tables = item.get("sourceTables")
        if source_tables is not None and (
            not isinstance(source_tables, list)
            or not source_tables
            or any(not is_nonempty_string(value) or not value.startswith("logic/") for value in source_tables)
        ):
            errors.append(f"{label}.sourceTables: expected non-empty logic table name array when provided")
            source_tables = []

        for list_field in ("tids", "infoTids"):
            values = item.get(list_field)
            if values is not None and (
                not isinstance(values, list)
                or any(not is_nonempty_string(value) for value in values)
            ):
                errors.append(f"{label}.{list_field}: expected string array when provided")

        source_references = item.get("sourceReferences")
        if not isinstance(source_references, list) or not source_references:
            errors.append(f"{label}.sourceReferences: at least one exact APK CSV source reference is required")
            source_references = []

        recognized_bases: set[str] = set()
        for ref_index, source_ref in enumerate(source_references):
            ref_label = f"{label}.sourceReferences[{ref_index}]"
            if not isinstance(source_ref, dict):
                errors.append(f"{ref_label}: expected object")
                continue
            reject_unknown_fields(
                source_ref,
                {"sourceType", "sourceFile", "table", "sourceRowIndex", "globalIdField", "globalIdValue",
                 "nameField", "nameValue", "tid", "infoTid", "identityStatus", "baseEvidence"},
                ref_label,
                errors,
            )
            require_fields(
                source_ref,
                {"sourceType", "sourceFile", "table", "sourceRowIndex", "globalIdField", "globalIdValue",
                 "nameField", "nameValue", "identityStatus"},
                ref_label,
                errors,
            )
            table = source_ref.get("table")
            if source_ref.get("sourceType") != "csv":
                errors.append(f"{ref_label}.sourceType: only direct APK CSV rows are accepted for item identity")
            if not is_nonempty_string(table) or not str(table).startswith("logic/"):
                errors.append(f"{ref_label}.table: expected logic table")
                continue
            if source_ref.get("sourceFile") != f"{table}.csv":
                errors.append(f"{ref_label}.sourceFile: must exactly match table + '.csv'")
            if source_ref.get("globalIdField") != "GlobalID":
                errors.append(f"{ref_label}.globalIdField: must be GlobalID")
            if source_ref.get("globalIdValue") != data_id:
                errors.append(f"{ref_label}.globalIdValue: must exactly equal item dataId")
            if source_ref.get("nameField") != "Name":
                errors.append(f"{ref_label}.nameField: must be Name")
            if not is_nonempty_string(source_ref.get("nameValue")):
                errors.append(f"{ref_label}.nameValue: required")
            elif source_ref.get("nameValue") != item.get("name") and source_ref.get("nameValue") not in (source_names or []):
                errors.append(f"{ref_label}.nameValue: must match item name or one of sourceNames")
            if source_ref.get("identityStatus") != "direct_source_global_id":
                errors.append(f"{ref_label}.identityStatus: inherited/candidate rows are not direct item identities")
            row_index = source_ref.get("sourceRowIndex")
            if not isinstance(row_index, int) or row_index < 0:
                errors.append(f"{ref_label}.sourceRowIndex: expected non-negative integer")
                continue
            if source_tables is not None and table not in source_tables:
                errors.append(f"{ref_label}.table: missing from item sourceTables")

            source_rows = load_source_table(str(table), ref_label)
            raw = source_rows.get(row_index)
            if raw is None:
                errors.append(f"{ref_label}: exact raw source row not found")
                continue
            if str(raw.get("GlobalID") or "").strip() != str(data_id or ""):
                errors.append(f"{ref_label}: raw source GlobalID does not match item dataId")
            if str(raw.get("Name") or "").strip() != str(source_ref.get("nameValue") or ""):
                errors.append(f"{ref_label}: raw source Name does not match source reference")
            for field_name, ref_field in (("TID", "tid"), ("InfoTID", "infoTid")):
                if source_ref.get(ref_field) is not None and str(raw.get(field_name) or "").strip() != str(source_ref[ref_field]):
                    errors.append(f"{ref_label}.{ref_field}: raw source field mismatch")

            base_evidence = source_ref.get("baseEvidence", [])
            if not isinstance(base_evidence, list):
                errors.append(f"{ref_label}.baseEvidence: expected array")
                base_evidence = []
            for evidence_index, evidence in enumerate(base_evidence):
                evidence_label = f"{ref_label}.baseEvidence[{evidence_index}]"
                if not isinstance(evidence, dict):
                    errors.append(f"{evidence_label}: expected object")
                    continue
                reject_unknown_fields(
                    evidence,
                    {
                        "field", "sourceValue", "evidenceType", "interpretedBase",
                        "enumSourceFile", "enumSourceApkPath", "enumSourceApkSha256",
                        "enumSourceDecodedSha256", "enumSourceActions",
                    },
                    evidence_label,
                    errors,
                )
                field_name = evidence.get("field")
                source_value = evidence.get("sourceValue")
                if not is_nonempty_string(field_name) or str(raw.get(field_name) or "").strip() != str(source_value or ""):
                    errors.append(f"{evidence_label}: base evidence does not match raw source field")
                    continue

                evidence_type = evidence.get("evidenceType")
                normalized = str(source_value).strip().upper()
                if evidence_type in (None, "literal_base_value"):
                    if normalized in {"HOME", "BUILDER", "GLOBAL"}:
                        if evidence_type == "literal_base_value" or evidence_type is None:
                            recognized_bases.add(normalized)
                    else:
                        errors.append(f"{evidence_label}: literal Base evidence is not a canonical Base value")
                elif evidence_type == "literal_home_type_value":
                    if (
                        field_name == "HomeType"
                        and table == "logic/village_backgrounds"
                        and normalized == "BB"
                        and evidence.get("interpretedBase") == "BUILDER"
                    ):
                        recognized_bases.add("BUILDER")
                    else:
                        errors.append(f"{evidence_label}: HomeType evidence does not prove BUILDER")
                elif evidence_type == "apk_deeplink_numeric_village_selector":
                    source_key = str(source_value).strip()
                    expected_base = (
                        village_type_enum.get("values", {}).get(source_key)
                        if village_type_enum is not None
                        else None
                    )
                    expected_actions = village_type_enum.get("sourceActions") if village_type_enum else None
                    expected_fields = {
                        "field": "VillageType",
                        "sourceValue": source_key,
                        "evidenceType": "apk_deeplink_numeric_village_selector",
                        "interpretedBase": expected_base,
                        "enumSourceFile": village_type_enum.get("sourceFile") if village_type_enum else None,
                        "enumSourceApkPath": village_type_enum.get("sourceApkPath") if village_type_enum else None,
                        "enumSourceApkSha256": village_type_enum.get("sourceApkSha256") if village_type_enum else None,
                        "enumSourceDecodedSha256": village_type_enum.get("decodedSha256") if village_type_enum else None,
                        "enumSourceActions": expected_actions,
                    }
                    if field_name != "VillageType" or expected_base is None or any(
                        evidence.get(key) != value for key, value in expected_fields.items()
                    ):
                        errors.append(f"{evidence_label}: numeric VillageType evidence is not backed by the exact APK deeplink enum")
                    else:
                        recognized_bases.add(expected_base)
                else:
                    errors.append(f"{evidence_label}: unsupported Base evidence type")

        if item.get("base") in {"HOME", "BUILDER", "GLOBAL"}:
            if recognized_bases != {item.get("base")}:
                errors.append(f"{label}.base: assigned Base requires matching literal APK source evidence")
        elif recognized_bases:
            errors.append(f"{label}.base: use a Base value supported by the literal APK source evidence")

    assets_by_id: dict[str, dict[str, Any]] = {}
    for index, asset in enumerate(arrays["assets"]):
        label = f"assets[{index}]"
        if not isinstance(asset, dict):
            errors.append(f"{label}: expected object")
            continue
        reject_unknown_fields(
            asset,
            {"assetId", "sourceProvider", "sourcePage", "sourceUrl", "sourceApkPath", "sourceApkSha256",
             "assetTitle", "declaredBase", "verifiedBase", "assetRole", "mimeType", "width", "height",
             "sizeBytes", "sha256", "storagePath", "assetVerificationStatus", "verificationMethod",
             "reviewedAt", "notes", "sharedAssetException"},
            label,
            errors,
        )
        require_fields(
            asset,
            {"assetId", "sourceProvider", "assetTitle", "declaredBase", "verifiedBase",
             "assetRole", "assetVerificationStatus"},
            label,
            errors,
        )
        asset_id = asset.get("assetId")
        if not is_nonempty_string(asset_id):
            errors.append(f"{label}.assetId: expected non-empty string")
        elif asset_id in assets_by_id:
            errors.append(f"{label}.assetId: duplicate asset ID {asset_id}")
        else:
            assets_by_id[asset_id] = asset

        if not is_nonempty_string(asset.get("sourceProvider")) or not is_nonempty_string(asset.get("assetTitle")):
            errors.append(f"{label}: sourceProvider and assetTitle are required")
        if asset.get("declaredBase") not in BASES or asset.get("verifiedBase") not in BASES:
            errors.append(f"{label}: declaredBase and verifiedBase must be valid Base values")
        if asset.get("assetRole") not in ROLES:
            errors.append(f"{label}.assetRole: unsupported role")
        if asset.get("assetVerificationStatus") not in ASSET_STATUSES:
            errors.append(f"{label}.assetVerificationStatus: unsupported status")

        source_apk_path = asset.get("sourceApkPath")
        source_url = asset.get("sourceUrl")
        if not is_nonempty_string(source_apk_path) and not is_nonempty_string(source_url):
            errors.append(f"{label}: sourceApkPath or sourceUrl is required")
        if is_nonempty_string(source_url):
            parsed_url = urlsplit(source_url)
            if parsed_url.scheme != "https" or not parsed_url.netloc:
                errors.append(f"{label}.sourceUrl: a valid HTTPS URL is required")
        if is_nonempty_string(source_apk_path):
            source_path = Path(source_apk_path)
            if source_path.is_absolute() or ".." in source_path.parts:
                errors.append(f"{label}.sourceApkPath: expected a safe APK-relative path")
        if is_nonempty_string(asset.get("sourceApkSha256")) and not SHA256_RE.fullmatch(asset["sourceApkSha256"]):
            errors.append(f"{label}.sourceApkSha256: expected 64-character SHA-256")

        declared_base = asset.get("declaredBase")
        verified_base = asset.get("verifiedBase")
        if declared_base not in ("UNKNOWN", None) and verified_base not in ("UNKNOWN", None) and declared_base != verified_base:
            errors.append(f"{label}: declaredBase conflicts with verifiedBase")

        mime_type = asset.get("mimeType")
        if mime_type is not None:
            if not isinstance(mime_type, str) or not re.fullmatch(r"[A-Za-z0-9.+-]+/[A-Za-z0-9.+-]+", mime_type):
                errors.append(f"{label}.mimeType: invalid MIME type")
            elif mime_type.startswith("image/"):
                if not isinstance(asset.get("width"), int) or asset["width"] < 1:
                    errors.append(f"{label}.width: positive image width is required")
                if not isinstance(asset.get("height"), int) or asset["height"] < 1:
                    errors.append(f"{label}.height: positive image height is required")

        sha256 = asset.get("sha256")
        if sha256 is not None and (not isinstance(sha256, str) or not SHA256_RE.fullmatch(sha256)):
            errors.append(f"{label}.sha256: expected 64-character SHA-256")
        size = asset.get("sizeBytes")
        if size is not None and (not isinstance(size, int) or size < 1):
            errors.append(f"{label}.sizeBytes: expected positive integer")

        storage_path = asset.get("storagePath")
        resolved_storage: Path | None = None
        if storage_path is not None:
            resolved_storage = safe_relative_path(catalog_root, storage_path)
            if resolved_storage is None:
                errors.append(f"{label}.storagePath: expected safe path relative to catalog root")

        if asset.get("assetVerificationStatus") == "VERIFIED":
            required_binary = ("mimeType", "sizeBytes", "sha256", "storagePath", "verificationMethod", "reviewedAt")
            for field in required_binary:
                if field not in asset:
                    errors.append(f"{label}: VERIFIED asset requires {field}")
            if not is_nonempty_string(asset.get("verificationMethod")):
                errors.append(f"{label}.verificationMethod: required for VERIFIED asset")
            if not valid_datetime(asset.get("reviewedAt")):
                errors.append(f"{label}.reviewedAt: timezone-aware ISO-8601 timestamp required")
            if verified_base == "UNKNOWN":
                errors.append(f"{label}: VERIFIED asset cannot have verifiedBase UNKNOWN")
            if check_files and resolved_storage is not None and resolved_storage.is_file():
                content = resolved_storage.read_bytes()
                actual_sha = hashlib.sha256(content).hexdigest()
                if len(content) != size:
                    errors.append(f"{label}.storagePath: file size mismatch (expected {size}, actual {len(content)})")
                if isinstance(sha256, str) and actual_sha.casefold() != sha256.casefold():
                    errors.append(f"{label}.storagePath: SHA-256 mismatch")
            elif check_files and resolved_storage is not None:
                errors.append(f"{label}.storagePath: stored binary file does not exist")
        elif check_files and resolved_storage is not None and not resolved_storage.is_file():
            errors.append(f"{label}.storagePath: stored binary file does not exist")

        if asset.get("sharedAssetException") is not None:
            validate_shared_exception(asset["sharedAssetException"], f"{label}.sharedAssetException", errors)

    mapping_scope_seen: set[tuple[Any, ...]] = set()
    mappings_by_asset: dict[str, list[dict[str, Any]]] = defaultdict(list)
    mapping_ids: set[str] = set()
    for index, mapping in enumerate(arrays["mappings"]):
        label = f"mappings[{index}]"
        if not isinstance(mapping, dict):
            errors.append(f"{label}: expected object")
            continue
        reject_unknown_fields(
            mapping,
            {"mappingId", "dataId", "base", "category", "assetId", "role", "level", "progressionType",
             "form", "mappingStatus", "evidence", "reviewNotes", "reviewedAt", "approvedBy", "aliasGroup"},
            label,
            errors,
        )
        require_fields(
            mapping,
            {"mappingId", "dataId", "base", "category", "role", "progressionType", "mappingStatus", "evidence"},
            label,
            errors,
        )
        mapping_id = mapping.get("mappingId")
        if not is_nonempty_string(mapping_id):
            errors.append(f"{label}.mappingId: expected non-empty string")
        elif mapping_id in mapping_ids:
            errors.append(f"{label}.mappingId: duplicate mapping ID {mapping_id}")
        else:
            mapping_ids.add(mapping_id)

        data_id = mapping.get("dataId")
        item = items_by_id.get(data_id) if isinstance(data_id, str) else None
        if item is None:
            errors.append(f"{label}.dataId: item does not exist in registry")
        elif mapping.get("base") != item.get("base"):
            errors.append(f"{label}.base: mapping Base must exactly match the item Base")
        elif mapping.get("category") != item.get("category"):
            errors.append(f"{label}.category: mapping category must match the item category")

        if mapping.get("base") not in BASES:
            errors.append(f"{label}.base: unsupported Base")
        if mapping.get("role") not in ROLES:
            errors.append(f"{label}.role: unsupported role")
        progression = mapping.get("progressionType")
        if progression not in PROGRESSION_TYPES:
            errors.append(f"{label}.progressionType: unsupported value")

        role = mapping.get("role")
        level = mapping.get("level")
        form = mapping.get("form")
        if role == "LEVEL_ARTWORK":
            if not isinstance(level, int) or level < 1:
                errors.append(f"{label}: LEVEL_ARTWORK requires a positive integer level")
            if progression != "NORMAL" or form is not None:
                errors.append(f"{label}: LEVEL_ARTWORK requires progressionType NORMAL and no form")
        elif role == "SUPERCHARGE_ARTWORK":
            if not isinstance(level, int) or level < 1:
                errors.append(f"{label}: SUPERCHARGE_ARTWORK requires a positive integer level")
            if progression != "SUPERCHARGE" or form is not None:
                errors.append(f"{label}: SUPERCHARGE_ARTWORK requires progressionType SUPERCHARGE and no form")
        elif role == "ENTITY_ICON":
            if level is not None or form is not None or progression != "NONE":
                errors.append(f"{label}: ENTITY_ICON cannot have a level/form and requires progressionType NONE")
        elif role == "TRANSFORMED_FORM":
            if not is_nonempty_string(form) or progression != "NONE":
                errors.append(f"{label}: TRANSFORMED_FORM requires form and progressionType NONE")
        elif progression != "NONE":
            errors.append(f"{label}: non-progression roles must use progressionType NONE")

        status = mapping.get("mappingStatus")
        if status not in MAPPING_STATUSES:
            errors.append(f"{label}.mappingStatus: unsupported status")
        validate_evidence(mapping.get("evidence"), label, errors)

        asset_id = mapping.get("assetId")
        asset = assets_by_id.get(asset_id) if isinstance(asset_id, str) else None
        if status == "NOT_AVAILABLE":
            if asset_id is not None:
                errors.append(f"{label}: NOT_AVAILABLE mapping must not reference an asset")
        else:
            if not is_nonempty_string(asset_id):
                errors.append(f"{label}.assetId: required unless mappingStatus is NOT_AVAILABLE")
            elif asset is None:
                errors.append(f"{label}.assetId: asset does not exist in registry")
            else:
                mappings_by_asset[asset_id].append(mapping)
                if asset.get("assetRole") != role:
                    errors.append(f"{label}: mapping role does not match asset assetRole")
                asset_base = asset.get("verifiedBase")
                if asset_base == "GLOBAL" and mapping.get("base") in {"HOME", "BUILDER"}:
                    if asset.get("sharedAssetException") is None:
                        errors.append(f"{label}: GLOBAL asset requires an approved sharedAssetException for Base-specific use")
                elif asset_base != mapping.get("base"):
                    errors.append(f"{label}: asset verifiedBase does not match mapping Base")

                if status == "VERIFIED":
                    if asset.get("assetVerificationStatus") != "VERIFIED":
                        errors.append(f"{label}: VERIFIED mapping requires VERIFIED binary asset")
                    if not is_nonempty_string(asset.get("storagePath")):
                        errors.append(f"{label}: VERIFIED mapping requires stored binary")
                    if not is_nonempty_string(mapping.get("approvedBy")):
                        errors.append(f"{label}.approvedBy: required for VERIFIED mapping")
                    if not valid_datetime(mapping.get("reviewedAt")):
                        errors.append(f"{label}.reviewedAt: timezone-aware ISO-8601 timestamp required for VERIFIED mapping")
                    if item is not None and item.get("base") == "UNKNOWN":
                        errors.append(f"{label}: UNKNOWN Base item cannot have a VERIFIED mapping")

        scope = (
            mapping.get("dataId"), mapping.get("base"), mapping.get("category"),
            mapping.get("role"), level, progression, form,
        )
        if scope in mapping_scope_seen:
            errors.append(f"{label}: duplicate item/Base/category/role/level/form mapping scope")
        mapping_scope_seen.add(scope)

    for asset_id, mappings in mappings_by_asset.items():
        data_ids = {mapping.get("dataId") for mapping in mappings}
        bases = {mapping.get("base") for mapping in mappings}
        if len(data_ids) > 1 or len(bases) > 1:
            asset = assets_by_id.get(asset_id, {})
            if asset.get("sharedAssetException") is None:
                errors.append(f"asset {asset_id}: use across multiple items/Bases requires sharedAssetException")

        if len(mappings) > 1 and len(data_ids) == 1 and len(bases) == 1:
            scopes = {
                (mapping.get("level"), mapping.get("form"), mapping.get("progressionType"))
                for mapping in mappings
            }
            if len(scopes) > 1:
                alias_groups = {mapping.get("aliasGroup") for mapping in mappings}
                if None in alias_groups or "" in alias_groups or len(alias_groups) != 1:
                    errors.append(f"asset {asset_id}: reuse across multiple levels/forms requires one shared aliasGroup")

    return errors


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate item/Base/role/level mapping separately from binary asset integrity."
    )
    parser.add_argument("--registry", help="Path to artwork registry JSON.")
    parser.add_argument("--catalog-root", help="Catalog root used to resolve relative storagePath values.")
    parser.add_argument("--check-files", action="store_true", help="Check stored binary existence, byte size and SHA-256.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    registry_path = Path(args.registry).resolve() if args.registry else None
    if registry_path is None:
        latest = read_json(Path("data/latest.json"))
        version = latest.get("active_catalog", {}).get("game_data_version")
        if not version:
            raise SystemExit("data/latest.json has no active_catalog.game_data_version")
        catalog_root = Path("data/generated") / str(version)
        registry_path = catalog_root / "artwork-registry" / "registry.json"
    else:
        catalog_root = Path(args.catalog_root).resolve() if args.catalog_root else registry_path.parent.parent.resolve()

    payload = read_json(registry_path)
    errors = validate_registry(payload, catalog_root.resolve(), args.check_files)
    report = {
        "registry": str(registry_path),
        "catalog_root": str(catalog_root.resolve()),
        "items": len(payload.get("items", [])) if isinstance(payload, dict) and isinstance(payload.get("items"), list) else 0,
        "assets": len(payload.get("assets", [])) if isinstance(payload, dict) and isinstance(payload.get("assets"), list) else 0,
        "mappings": len(payload.get("mappings", [])) if isinstance(payload, dict) and isinstance(payload.get("mappings"), list) else 0,
        "valid": not errors,
        "errors": errors,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
