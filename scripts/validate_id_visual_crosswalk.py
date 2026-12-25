#!/usr/bin/env python3
"""Validate the versioned GlobalID-to-2D/3D visual-resource crosswalk.

This validator checks source provenance and index integrity only. It deliberately
does not approve artwork semantics or runtime mappings.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path, PurePosixPath
from typing import Any

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
BINARY_STATUSES = {
    "HASH_MATCHED_BY_CANDIDATE_GENERATOR",
    "EXACT_PATH_AND_STORED_BINARY",
    "METADATA_ONLY",
    "NOT_FULLY_STORED",
    "UNRESOLVED",
    "EXPORT_NOT_FOUND_EXACT",
}
IDENTITY_CANONICAL = "CANONICAL_LOGIC_ITEM"
IDENTITY_CSV3D = "DIRECT_CSV_3D_ENTITY_NOT_IN_CANONICAL_ITEM_REGISTRY"
IDENTITY_SCINDEX = "DIRECT_SCINDEX_ASSET_RESOURCE_NOT_IN_CANONICAL_ITEM_REGISTRY"
RESOURCE_CLASSES = {"2D", "3D", "ASSET_CONTAINER"}


class CrosswalkError(ValueError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise CrosswalkError(message)


def safe_file(root: Path, relative: str) -> Path:
    rel = PurePosixPath(str(relative).replace("\\", "/"))
    require(bool(str(relative)) and not rel.is_absolute() and ".." not in rel.parts,
            f"Unsafe relative path: {relative!r}")
    target = (root / Path(*rel.parts)).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError as exc:
        raise CrosswalkError(f"Path escapes crosswalk directory: {relative}") from exc
    return target


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CrosswalkError(f"Cannot read valid JSON {path}: {exc}") from exc
    require(isinstance(value, dict), f"Expected JSON object: {path}")
    return value


def count_link_class(records: list[dict[str, Any]], resource_class: str) -> int:
    return sum(
        1
        for item in records
        for link in item.get("candidateLinks", [])
        if link.get("class") == resource_class
    )



def validate_effect_dependencies(report: dict[str, Any]) -> dict[str, int]:
    require(report.get("schemaVersion") == 1, "Unsupported effect dependency schemaVersion")
    require(report.get("reportType") == "exact-globalid-effect-dependencies",
            "Unexpected effect dependency reportType")
    catalog = report.get("catalog") or {}
    require(catalog.get("gameDataVersion") == "19.32.2", "Effect dependency game version mismatch")
    require(catalog.get("sourceApkBuildVersion") == "19.32.4", "Effect dependency APK build mismatch")
    require(catalog.get("sourceApkSha256") ==
            "99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0",
            "Effect dependency APK SHA-256 mismatch")
    require(report.get("matchPolicy") ==
            "Exact case-sensitive Name equality to a row with a direct GlobalID; no normalization, fuzzy matching, substring matching, or guessed IDs.",
            "Effect dependency matching policy must remain exact-only")

    links = report.get("links")
    unresolved = report.get("unresolved")
    ambiguous = report.get("ambiguous")
    require(isinstance(links, list) and isinstance(unresolved, list) and isinstance(ambiguous, list),
            "Effect dependency arrays are missing")
    seen = set()
    by_field: dict[str, int] = {}
    by_source: dict[str, int] = {}
    target_tables: dict[str, int] = {}
    for link in links:
        source_id = str(link.get("sourceGlobalId") or "")
        target_id = str(link.get("targetGlobalId") or "")
        source_field = str(link.get("sourceField") or "")
        source_table = str(link.get("sourceTable") or "")
        target_table = str(link.get("targetTable") or "")
        require(source_id.isdigit() and target_id.isdigit(), "Effect dependency has invalid GlobalID")
        require(link.get("sourceName") and link.get("sourceFile") and link.get("sourceValue"),
                "Effect dependency source provenance is incomplete")
        require(link.get("targetName") and link.get("targetSourceFile"),
                "Effect dependency target provenance is incomplete")
        require(isinstance(link.get("sourceRowIndex"), int) and link["sourceRowIndex"] > 0,
                "Effect dependency source row is invalid")
        require(isinstance(link.get("targetSourceRowIndex"), int) and link["targetSourceRowIndex"] >= 0,
                "Effect dependency target row is invalid")
        require(link.get("matchMethod") == "EXACT_CASE_SENSITIVE_NAME_TO_GLOBALID",
                "Effect dependency must use exact case-sensitive matching")
        require(link.get("status") == "EXACT_UNIQUE_GLOBALID_LINK",
                "Effect dependency must be an exact unique GlobalID link")
        require(link.get("renderApproval") == "NOT_APPROVED",
                "Effect dependency cannot approve runtime rendering")
        require(source_table in {"logic/characters", "logic/spells", "logic/skins", "csv/3d"},
                f"Unsupported effect dependency source table: {source_table}")
        require("Effect" in source_field,
                f"Non-effect source field included as an effect dependency: {source_field}")
        if source_table == "csv/3d":
            require(source_field == "ParticleEffect3D",
                    "csv/3d dependency source must be ParticleEffect3D")
        expected_target = "csv/particle_effects_3d" if "3D" in source_field else "logic/effects_logic"
        require(target_table == expected_target,
                f"Effect dependency target table does not match {source_field}: {target_table}")
        key = (source_table, source_id, link.get("sourceRowIndex"), source_field, target_id)
        require(key not in seen, "Duplicate exact GlobalID effect dependency")
        seen.add(key)
        by_field[source_field] = by_field.get(source_field, 0) + 1
        by_source[source_table] = by_source.get(source_table, 0) + 1
        target_tables[target_table] = target_tables.get(target_table, 0) + 1

    for item in unresolved:
        require(str(item.get("sourceGlobalId") or "").isdigit(), "Unresolved effect source GlobalID is invalid")
        require(item.get("sourceName") and item.get("sourceFile") and item.get("sourceValue"),
                "Unresolved effect provenance is incomplete")
        require(item.get("reason") == "NO_EXACT_TARGET_NAME_WITH_GLOBALID",
                "Unresolved effect must retain exact no-target reason")
        require(item.get("matchMethod") == "EXACT_CASE_SENSITIVE_NAME_TO_GLOBALID",
                "Unresolved effect matching policy must remain exact-only")

    require(len(ambiguous) == 0, "Ambiguous effect dependencies require manual review before publishing as exact")
    summary = report.get("summary") or {}
    excluded_by_field = summary.get("excludedNonReferenceFieldsByField") or {}
    require(sum(excluded_by_field.values()) == summary.get("excludedNonReferenceFields"),
            "Effect dependency excluded-field count mismatch")
    expected = {
        "exactUniqueLinks": len(links),
        "uniqueSourceGlobalIds": len({x["sourceGlobalId"] for x in links}),
        "uniqueTargetGlobalIds": len({x["targetGlobalId"] for x in links}),
        "exactLinksBySourceField": by_field,
        "exactLinksBySourceTable": by_source,
        "exactLinksByTargetTable": target_tables,
        "unresolvedReferences": len(unresolved),
        "unresolvedBySourceTable": {},
        "unresolvedBySourceField": {},
        "ambiguousExactMatches": len(ambiguous),
        "projectileFieldsResolvedBySeparateExactExportReport": 300,
    }
    for key, actual in expected.items():
        require(summary.get(key) == actual, f"Effect dependency summary mismatch for {key}")
    return {
        "exactLinks": len(links),
        "unresolved": len(unresolved),
        "ambiguous": len(ambiguous),
        "uniqueSourceIds": expected["uniqueSourceGlobalIds"],
        "uniqueTargetIds": expected["uniqueTargetGlobalIds"],
        "sourceLinks": by_source,
        "excludedNonReferenceFields": summary.get("excludedNonReferenceFields", 0),
    }


def validate_projectile_export_dependencies(manifest: dict[str, Any], payload: dict[str, Any]) -> dict[str, int]:
    require(manifest.get("schemaVersion") == 1, "Unsupported projectile dependency schemaVersion")
    require(manifest.get("reportType") == "exact-projectile-visual-export-dependencies",
            "Unexpected projectile dependency reportType")
    catalog = manifest.get("catalog") or {}
    require(catalog.get("gameDataVersion") == "19.32.2", "Projectile dependency game version mismatch")
    require(catalog.get("sourceApkBuildVersion") == "19.32.4", "Projectile dependency APK build mismatch")
    require(catalog.get("sourceApkSha256") ==
            "99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0",
            "Projectile dependency APK SHA-256 mismatch")
    require(manifest.get("matchPolicy") ==
            "Exact case-sensitive Name equality in csv/skin_projectile_vis followed by exact case-sensitive (SWF path, ExportName) pair in assetdata.scindex/movie-clip.",
            "Projectile dependency matching policy must remain exact-only")
    records = payload.get("records")
    require(isinstance(records, list), "Projectile dependency records must be an array")
    require(payload.get("recordCount") == len(records), "Projectile dependency recordCount mismatch")
    summary = manifest.get("summary") or {}
    require(summary.get("sourceReferences") == len(records), "Projectile dependency sourceReferences mismatch")

    source_keys: set[tuple[str, str, str]] = set()
    unique_names: set[str] = set()
    unique_exports: set[tuple[str, str]] = set()
    unique_rows: set[tuple[str, str, int]] = set()
    unique_containers: set[str] = set()
    stored_containers: set[str] = set()
    missing_containers: set[str] = set()
    stored_refs = missing_refs = ambiguous = no_match = 0

    for record in records:
        source_id = str(record.get("sourceGlobalId") or "")
        field = str(record.get("sourceField") or "")
        value = str(record.get("sourceValue") or "")
        require(source_id.isdigit(), "Projectile source GlobalID is invalid")
        require(field in {"ProjectileVis", "RageProjectileVis", "AbilityProjectileVis"},
                "Unexpected projectile source field")
        require(record.get("sourceTable") == "logic/skins" and record.get("sourceFile") == "logic/skins.csv",
                "Projectile source table/file mismatch")
        require(isinstance(record.get("sourceRowIndex"), int) and record["sourceRowIndex"] > 0,
                "Projectile source row is invalid")
        require(value and record.get("sourceName"), "Projectile source identity is incomplete")
        key = (source_id, field, value)
        require(key not in source_keys, "Duplicate projectile source reference")
        source_keys.add(key)

        projectile = record.get("projectileSource") or {}
        require(projectile.get("table") == "csv/skin_projectile_vis" and
                projectile.get("file") == "skin_projectile_vis.csv",
                "Projectile target table/file mismatch")
        require(projectile.get("name") == value,
                "Projectile visual Name does not exactly match the source value")
        require(isinstance(projectile.get("rowIndex"), int) and projectile["rowIndex"] > 0,
                "Projectile visual table row is invalid")
        swf_path = str(projectile.get("swfPath") or "")
        export_name = str(projectile.get("exportName") or "")
        require(swf_path.startswith("sc/") and swf_path.endswith(".sc"),
                "Projectile visual SWF path is invalid")
        require(export_name, "Projectile visual ExportName is missing")

        match_count = record.get("movieClipMatchCount")
        matches = record.get("exactMovieClipMatches")
        require(isinstance(matches, list) and match_count == len(matches),
                "Projectile movie-clip match count is inconsistent")
        if match_count == 0:
            no_match += 1
            continue
        if match_count > 1:
            ambiguous += 1
            continue
        require(match_count == 1, "Unsupported projectile movie-clip match count")
        clip = matches[0]
        require(clip.get("sourceTable") == "movie-clip", "Projectile target is not a movie-clip record")
        require(clip.get("swfPath") == swf_path and clip.get("exportName") == export_name,
                "Projectile movie-clip pair does not exactly match SWF path and ExportName")
        require(isinstance(clip.get("sourceRowIndex"), int) and clip["sourceRowIndex"] >= 0,
                "Projectile movie-clip source row is invalid")
        payload_ref = clip.get("payloadReference") or {}
        require(payload_ref.get("binary_source") == "binary-indexes/data__assetdata.scindex.bin",
                "Projectile movie-clip payload source is invalid")
        require(SHA256_RE.fullmatch(str(payload_ref.get("payload_sha256") or "")) is not None,
                "Projectile movie-clip payload hash is invalid")
        require(isinstance(payload_ref.get("payload_size"), int) and payload_ref["payload_size"] > 0,
                "Projectile movie-clip payload size is invalid")

        swf = clip.get("swfAsset") or {}
        asset = swf.get("asset_map") or {}
        require(swf.get("mapping_status") == "matched_exact", "Projectile SWF container does not have an exact asset-map match")
        require(asset.get("asset_filename") == swf_path and asset.get("asset_type") == "SWF",
                "Projectile SWF container identity mismatch")
        require(asset.get("uuid") and str(asset.get("uuid")).startswith("4b18244b-"),
                "Projectile SWF UUID is missing or invalid")
        require(isinstance(asset.get("present_in_apk"), bool) and
                isinstance(asset.get("stored_in_repository"), bool),
                "Projectile SWF availability flags are invalid")
        unique_names.add(value)
        unique_exports.add((swf_path, export_name))
        unique_rows.add((swf_path, export_name, clip["sourceRowIndex"]))
        unique_containers.add(swf_path)
        if asset["stored_in_repository"]:
            require(asset["present_in_apk"] is True, "Stored projectile SWF is not present in APK")
            require(asset.get("storage_path"), "Stored projectile SWF has no storage path")
            require(SHA256_RE.fullmatch(str(asset.get("sha256") or "")) is not None,
                    "Stored projectile SWF has invalid SHA-256")
            stored_refs += 1
            stored_containers.add(swf_path)
        else:
            require(asset["present_in_apk"] is False and asset.get("storage_path") is None and asset.get("sha256") is None,
                    "Missing projectile SWF must not claim a stored path or hash")
            missing_refs += 1
            missing_containers.add(swf_path)

    expected = {
        "uniqueSourceGlobalIds": len({x.get("sourceGlobalId") for x in records}),
        "uniqueProjectileNames": len(unique_names),
        "uniqueMovieClipExportRows": len(unique_rows),
        "uniqueMovieClipExports": len(unique_exports),
        "uniqueSwfContainers": len(unique_containers),
        "exactUniqueMovieClipMatches": len(records) - no_match - ambiguous,
        "noExactMovieClipMatches": no_match,
        "ambiguousMovieClipMatches": ambiguous,
        "referencesToStoredSwfBinaries": stored_refs,
        "referencesToMissingSwfBinaries": missing_refs,
        "uniqueStoredSwfBinaries": len(stored_containers),
        "uniqueMissingSwfBinaries": len(missing_containers),
    }
    for key, actual in expected.items():
        require(summary.get(key) == actual, f"Projectile dependency summary mismatch for {key}")
    return {
        "sourceReferences": len(records),
        "exactMovieClipExports": expected["exactUniqueMovieClipMatches"],
        "referencesToStoredSwfBinaries": stored_refs,
        "referencesToMissingSwfBinaries": missing_refs,
        "uniqueMissingSwfBinaries": len(missing_containers),
        "ambiguous": ambiguous,
    }


def validate_no_visual_candidate_audit(report: dict[str, Any]) -> dict[str, int]:
    require(report.get("schemaVersion") == 1, "Unsupported no-visual-candidate audit schemaVersion")
    require(report.get("reportType") == "no-direct-visual-candidate-coverage-audit",
            "Unexpected no-visual-candidate audit reportType")
    catalog = report.get("catalog") or {}
    require(catalog.get("gameDataVersion") == "19.32.2" and
            catalog.get("sourceApkBuildVersion") == "19.32.4",
            "No-visual-candidate audit catalog fingerprint mismatch")
    records = report.get("records")
    require(isinstance(records, list), "No-visual-candidate audit records must be an array")
    seen: set[str] = set()
    by_category: dict[str, int] = {}
    by_status: dict[str, int] = {}
    items_with_effects = total_effect_links = 0
    ui_export_only = non_visual = direct_no_visual = no_visual_rarity = 0
    allowed_statuses = {
        "NOT_VISUAL_ENTITY", "NO_DIRECT_VISUAL_REFERENCE",
        "EFFECT_DEPENDENCY_ONLY_NO_ARTWORK_REFERENCE",
        "NO_VISUAL_REFERENCE", "UI_EXPORT_NAME_ONLY", "REQUIRES_SOURCE_REVIEW",
    }
    for item in records:
        global_id = str(item.get("globalId") or "")
        require(global_id.isdigit(), "No-visual-candidate audit has invalid GlobalID")
        require(global_id not in seen, "Duplicate GlobalID in no-visual-candidate audit")
        seen.add(global_id)
        require(item.get("directVisualCandidateCount") == 0,
                f"{global_id}: no-visual audit record unexpectedly has direct artwork")
        require(item.get("name") and item.get("category"), f"{global_id}: missing item name/category")
        require(item.get("sourceTables") and item.get("sourceReferences"),
                f"{global_id}: source provenance is missing")
        status = item.get("coverageStatus")
        require(status in allowed_statuses, f"{global_id}: unknown no-visual coverage status")
        effect_count = item.get("effectDependencyCount")
        require(isinstance(effect_count, int) and effect_count >= 0,
                f"{global_id}: invalid effect dependency count")
        if effect_count:
            items_with_effects += 1
            total_effect_links += effect_count
        by_category[item["category"]] = by_category.get(item["category"], 0) + 1
        by_status[status] = by_status.get(status, 0) + 1

        if status == "NOT_VISUAL_ENTITY":
            require(item.get("category") == "experience_levels",
                    f"{global_id}: only experience progression rows may be non-visual")
            non_visual += 1
        elif status == "UI_EXPORT_NAME_ONLY":
            require(item.get("category") == "collection_rarities" and item.get("uiExportName"),
                    f"{global_id}: UI export-name-only classification is invalid")
            ui_export_only += 1
        elif status == "NO_VISUAL_REFERENCE" and item.get("category") == "collection_rarities":
            require(not item.get("uiExportName"), f"{global_id}: rarity visual status conflicts with export name")
            no_visual_rarity += 1
        elif status == "NO_DIRECT_VISUAL_REFERENCE":
            direct_no_visual += 1
        elif status == "EFFECT_DEPENDENCY_ONLY_NO_ARTWORK_REFERENCE":
            require(effect_count > 0, f"{global_id}: effect-only status has no exact effect links")

    summary = report.get("summary") or {}
    expected = {
        "canonicalItemsWithoutDirectVisualCandidates": len(records),
        "byCategory": by_category,
        "byCoverageStatus": by_status,
        "itemsWithEffectDependencies": items_with_effects,
        "totalEffectDependencyLinksForTheseItems": total_effect_links,
        "itemsWithUiExportNameOnly": ui_export_only,
    }
    for key, actual in expected.items():
        require(summary.get(key) == actual, f"No-visual-candidate audit summary mismatch for {key}")
    return {
        "records": len(records),
        "nonVisualProgressionItems": non_visual,
        "itemsWithEffectDependencies": items_with_effects,
        "effectDependencyLinks": total_effect_links,
        "uiExportNameOnlyItems": ui_export_only,
        "noVisualRarityItems": no_visual_rarity,
        "directNoVisualReferenceItems": direct_no_visual,
    }


def validate_particle_emitter_dependencies(report: dict[str, Any]) -> dict[str, int]:
    require(report.get("schemaVersion") == 1, "Unsupported particle-emitter dependency schemaVersion")
    require(report.get("reportType") == "exact-particle-emitter-globalid-dependencies",
            "Unexpected particle-emitter dependency reportType")
    catalog = report.get("catalog") or {}
    require(catalog.get("gameDataVersion") == "19.32.2" and
            catalog.get("sourceApkBuildVersion") == "19.32.4",
            "Particle-emitter dependency catalog mismatch")
    require(catalog.get("sourceApkSha256") ==
            "99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0",
            "Particle-emitter source APK SHA-256 mismatch")
    require(report.get("matchPolicy") ==
            "Exact case-sensitive Emitter value to particle_emitters_logic.Name with a direct GlobalID. No fuzzy, normalized, substring or inferred matching.",
            "Particle-emitter matching policy must remain exact-only")
    links = report.get("links")
    unresolved = report.get("unresolved")
    ambiguous = report.get("ambiguous")
    require(isinstance(links, list) and isinstance(unresolved, list) and isinstance(ambiguous, list),
            "Particle-emitter dependency arrays are missing")
    source_keys = set()
    source_ids = set()
    emitter_names = set()
    target_ids = set()

    for link in links:
        source_id = str(link.get("sourceGlobalId") or "")
        target_id = str(link.get("targetGlobalId") or "")
        emitter_name = str(link.get("sourceValue") or "")
        require(source_id.isdigit() and target_id.isdigit(),
                "Particle-emitter dependency has invalid GlobalID")
        require(link.get("sourceTable") == "csv/particle_effects_3d" and
                link.get("sourceFile") == "particle_effects_3d.csv",
                "Particle-emitter source table/file mismatch")
        require(link.get("targetTable") == "csv/particle_emitters_logic" and
                link.get("targetSourceFile") == "csv/particle_emitters_logic.scindex",
                "Particle-emitter target table/file mismatch")
        require(link.get("sourceName") and emitter_name and link.get("targetName"),
                "Particle-emitter source or target name is missing")
        require(link.get("sourceField") == "Emitter",
                "Unexpected particle-emitter source field")
        require(isinstance(link.get("sourceRowIndex"), int) and link["sourceRowIndex"] > 0,
                "Particle-emitter source row is invalid")
        require(isinstance(link.get("sourceArrayIndex"), int) and link["sourceArrayIndex"] >= 0,
                "Particle-emitter source array index is invalid")
        require(isinstance(link.get("targetSourceRowIndex"), int) and link["targetSourceRowIndex"] >= 0,
                "Particle-emitter target row is invalid")
        require(link.get("matchMethod") == "EXACT_CASE_SENSITIVE_NAME_TO_GLOBALID",
                "Particle-emitter dependency must use exact case-sensitive matching")
        require(link.get("status") == "EXACT_UNIQUE_GLOBALID_LINK",
                "Particle-emitter dependency must be an exact unique GlobalID link")
        key = (source_id, link.get("sourceRowIndex"), link.get("sourceArrayIndex"), emitter_name, target_id)
        require(key not in source_keys, "Duplicate particle-emitter exact link")
        source_keys.add(key)
        source_ids.add(source_id)
        emitter_names.add(emitter_name)
        target_ids.add(target_id)

    for item in unresolved:
        source_id = str(item.get("sourceGlobalId") or "")
        require(source_id.isdigit(), "Unresolved particle-emitter source GlobalID is invalid")
        require(item.get("sourceTable") == "csv/particle_effects_3d" and
                item.get("sourceFile") == "particle_effects_3d.csv",
                "Unresolved particle-emitter source table/file mismatch")
        require(item.get("sourceName") and item.get("sourceValue"),
                "Unresolved particle-emitter source name/value missing")
        require(item.get("sourceField") == "Emitter",
                "Unresolved particle-emitter source field mismatch")
        require(isinstance(item.get("sourceRowIndex"), int) and item["sourceRowIndex"] > 0,
                "Unresolved particle-emitter source row is invalid")
        require(isinstance(item.get("sourceArrayIndex"), int) and item["sourceArrayIndex"] >= 0,
                "Unresolved particle-emitter source array index is invalid")
        require(item.get("matchMethod") == "EXACT_CASE_SENSITIVE_NAME_TO_GLOBALID",
                "Unresolved particle-emitter matching policy must remain exact-only")
        require(item.get("reason") == "NO_EXACT_TARGET_EMITTER_NAME_WITH_GLOBALID",
                "Unresolved particle-emitter reason mismatch")
        source_ids.add(source_id)
        emitter_names.add(str(item["sourceValue"]))

    require(len(ambiguous) == 0, "Ambiguous particle-emitter dependencies require manual review")
    summary = report.get("summary") or {}
    expected = {
        "sourceReferences": len(links) + len(unresolved) + len(ambiguous),
        "uniqueSourceParticleEffectIds": len(source_ids),
        "uniqueEmitterNames": len(emitter_names),
        "exactUniqueEmitterGlobalIdLinks": len(links),
        "unresolvedEmitterGlobalIdLinks": len(unresolved),
        "ambiguousEmitterGlobalIdLinks": len(ambiguous),
        "uniqueEmitterTargetGlobalIds": len(target_ids),
        "unresolvedByReason": {
            reason: sum(x.get("reason") == reason for x in unresolved)
            for reason in sorted({x.get("reason") for x in unresolved})
        },
    }
    for key, actual in expected.items():
        require(summary.get(key) == actual, f"Particle-emitter summary mismatch for {key}")
    return {
        "sourceReferences": expected["sourceReferences"],
        "exactLinks": len(links),
        "unresolved": len(unresolved),
        "ambiguous": len(ambiguous),
        "uniqueEmitterNames": len(emitter_names),
        "uniqueTargetGlobalIds": len(target_ids),
    }

def validate_payload(
    manifest: dict[str, Any],
    chunks: list[dict[str, Any]],
    unbound: dict[str, Any],
) -> dict[str, int]:
    require(manifest.get("schemaVersion") == 1, "Unsupported crosswalk schemaVersion")
    require(manifest.get("reportType") == "canonical-item-id-visual-crosswalk",
            "Unexpected reportType")
    catalog = manifest.get("catalog") or {}
    require(catalog.get("gameDataVersion") == "19.32.2", "Unexpected game data version")
    require(catalog.get("sourceApkBuildVersion") == "19.32.4", "Unexpected APK build version")
    require(SHA256_RE.fullmatch(str(catalog.get("sourceApkSha256") or "")) is not None,
            "Invalid catalog APK SHA-256")
    require(catalog.get("coverageStatus") == "partial",
            "Crosswalk must not claim complete source coverage")

    chunk_specs = manifest.get("chunks")
    require(isinstance(chunk_specs, list) and len(chunk_specs) == len(chunks),
            "Chunk list differs from the loaded chunk files")
    records: list[dict[str, Any]] = []
    for index, (spec, payload) in enumerate(zip(chunk_specs, chunks), start=1):
        expected_name = f"part-{index:04d}.json"
        require(spec.get("path") == expected_name, f"Unexpected chunk name: {spec.get('path')}")
        items = payload.get("items")
        require(isinstance(items, list), f"{expected_name}: items must be an array")
        require(payload.get("part") == index, f"{expected_name}: part number mismatch")
        require(payload.get("recordCount") == len(items), f"{expected_name}: recordCount mismatch")
        require(spec.get("recordCount") == len(items), f"{expected_name}: manifest count mismatch")
        if items:
            require(spec.get("firstGlobalId") == items[0].get("globalId"),
                    f"{expected_name}: firstGlobalId mismatch")
            require(spec.get("lastGlobalId") == items[-1].get("globalId"),
                    f"{expected_name}: lastGlobalId mismatch")
        records.extend(items)

    canonical = [x for x in records if x.get("identityType") == IDENTITY_CANONICAL]
    csv3d = [x for x in records if x.get("identityType") == IDENTITY_CSV3D]
    scindex = [x for x in records if x.get("identityType") == IDENTITY_SCINDEX]
    require(len(canonical) + len(csv3d) + len(scindex) == len(records),
            "Unknown identityType found")
    ids = [str(x.get("globalId") or "") for x in records]
    require(all(ids), "A record has an empty GlobalID")
    require(len(ids) == len(set(ids)), "Duplicate GlobalID in crosswalk")
    require(len({str(x.get("globalId")) for x in canonical}) == len(canonical),
            "Duplicate canonical item ID")

    count_hash = count_metadata = count_exact = 0
    ids_2d = ids_3d = ids_both = ids_none = ids_any = 0
    all_link_count = 0
    scindex_container_ids = scindex_atlas_ids = env_ids = 0
    scindex_container_links = scindex_atlas_links = env_links = 0
    env_unique_paths: set[str] = set()

    for item in records:
        links = item.get("candidateLinks")
        require(isinstance(links, list), f"{item.get('globalId')}: candidateLinks must be an array")
        n2 = n3 = n_container = 0
        for link in links:
            all_link_count += 1
            require(link.get("class") in RESOURCE_CLASSES, "Unknown visual resource class")
            source = link.get("source") or {}
            require(source.get("table") and source.get("file") and source.get("field") and source.get("value"),
                    f"{item['globalId']}: missing source provenance")
            require(isinstance(source.get("row"), int) and source["row"] > 0,
                    f"{item['globalId']}: invalid source row")
            asset = link.get("asset") or {}
            status = asset.get("binaryStatus")
            require(status in BINARY_STATUSES,
                    f"{item['globalId']}: unknown binaryStatus {status!r}")
            if status in {"HASH_MATCHED_BY_CANDIDATE_GENERATOR", "EXACT_PATH_AND_STORED_BINARY"}:
                require(SHA256_RE.fullmatch(str(asset.get("sha256") or "")) is not None,
                        f"{item['globalId']}: stored binary has invalid SHA-256")
                require(isinstance(asset.get("sizeBytes"), int) and asset["sizeBytes"] > 0,
                        f"{item['globalId']}: stored binary has invalid size")
                require(asset.get("path"), f"{item['globalId']}: stored binary has no storage path")
            require(link.get("semanticReviewStatus") == "NEEDS_VISUAL_REVIEW",
                    f"{item['globalId']}: semantic review status must remain pending")
            require(link.get("mappingStatus") == "NOT_VERIFIED",
                    f"{item['globalId']}: unreviewed mapping must not be VERIFIED")

            if link["class"] == "2D":
                n2 += 1
            elif link["class"] == "3D":
                n3 += 1
            else:
                n_container += 1
            if status == "HASH_MATCHED_BY_CANDIDATE_GENERATOR":
                count_hash += 1
            elif status == "METADATA_ONLY":
                count_metadata += 1
            elif status == "EXACT_PATH_AND_STORED_BINARY":
                count_exact += 1

        identity_type = item["identityType"]
        if identity_type == IDENTITY_CANONICAL:
            require(item.get("name") and item.get("category"), "Canonical item missing name/category")
            require(item.get("base") == "UNKNOWN" or item.get("base") in {"HOME", "BUILDER", "GLOBAL"},
                    "Unexpected canonical Base status")
            require(item.get("twoDReferenceCount") == n2, f"{item['globalId']}: 2D count mismatch")
            require(item.get("threeDReferenceCount") == n3, f"{item['globalId']}: 3D count mismatch")
            require(item.get("otherVisualReferenceCount") == n_container,
                    f"{item['globalId']}: non-renderable asset count mismatch")
            require(n_container == 0, f"{item['globalId']}: canonical item cannot expose an asset-container link")
            if n2 and n3:
                ids_both += 1
                coverage = "HAS_2D_AND_3D_CANDIDATES"
            elif n2:
                ids_2d += 1
                coverage = "HAS_2D_CANDIDATE_ONLY"
            elif n3:
                ids_3d += 1
                coverage = "HAS_3D_CANDIDATE_ONLY"
            else:
                ids_none += 1
                coverage = "NO_DIRECT_VISUAL_CANDIDATE"
            if n2 and n3:
                ids_2d += 1
                ids_3d += 1
            if n2 or n3:
                ids_any += 1
            require(item.get("coverageStatus") == coverage,
                    f"{item['globalId']}: coverageStatus mismatch")

        elif identity_type == IDENTITY_CSV3D:
            require(item.get("category") is None and item.get("base") == "UNKNOWN",
                    "Supplemental CSV/3D identity must remain explicitly unclassified")
            require(item.get("sourceTables") == ["csv/3d"],
                    "Supplemental CSV/3D identity must retain its source table")
            require(n2 == 0 and n_container == 0 and n3 == len(links) and n3 > 0,
                    "Supplemental CSV/3D identity must contain only exact 3D links")
            require(item.get("coverageStatus") == "HAS_3D_CANDIDATE_ONLY",
                    "Supplemental CSV/3D coverage status mismatch")

        else:
            require(item.get("category") is None and item.get("base") == "UNKNOWN",
                    "Supplemental SCINDEX identity must remain explicitly unclassified")
            require(item.get("sourceIdentityRefs") == 1,
                    "Supplemental SCINDEX identity must retain one direct source row")
            require(item.get("twoDReferenceCount") == n2, f"{item['globalId']}: SCINDEX 2D count mismatch")
            require(item.get("threeDReferenceCount") == n3, f"{item['globalId']}: SCINDEX 3D count mismatch")
            require(item.get("otherVisualReferenceCount") == n_container,
                    f"{item['globalId']}: SCINDEX container count mismatch")
            source_tables = item.get("sourceTables") or []
            if source_tables == ["csv/assets"]:
                require(n3 == 0 and len(links) == 1,
                        "csv/assets SCINDEX records must have exactly one asset reference")
                if n_container == 1:
                    require(n2 == 0 and links[0].get("class") == "ASSET_CONTAINER",
                            "SC asset container identity has an invalid resource class")
                    require(item.get("coverageStatus") == "HAS_ASSET_CONTAINER_ONLY",
                            "SC asset container coverage status mismatch")
                    scindex_container_ids += 1
                    scindex_container_links += 1
                elif n2 == 1:
                    require(n_container == 0 and links[0].get("class") == "2D",
                            "PNG atlas identity must use the 2D resource class")
                    require(item.get("coverageStatus") == "HAS_2D_CANDIDATE_ONLY",
                            "PNG atlas coverage status mismatch")
                    scindex_atlas_ids += 1
                    scindex_atlas_links += 1
                else:
                    raise CrosswalkError(f"{item['globalId']}: unsupported csv/assets visual reference shape")
            elif source_tables == ["csv/3d_environment"]:
                require(n2 == 0 and n_container == 0 and n3 == 2 and len(links) == 2,
                        "3D environment identity must have exactly diffuse/specular 3D texture links")
                require(item.get("coverageStatus") == "HAS_3D_CANDIDATE_ONLY",
                        "Environment coverage status mismatch")
                require({x["source"].get("field") for x in links} == {"Diffuse", "Specular"},
                        "Environment GlobalID must have one Diffuse and one Specular link")
                env_ids += 1
                env_links += len(links)
                env_unique_paths.update(str(x["asset"].get("path")) for x in links)
            else:
                raise CrosswalkError(f"{item['globalId']}: unsupported SCINDEX source table {source_tables!r}")

    unbound_records = unbound.get("records")
    require(isinstance(unbound_records, list), "unbound records must be an array")
    require(unbound.get("recordCount") == len(unbound_records), "unbound recordCount mismatch")
    require(all(x.get("globalId") is None for x in unbound_records),
            "A no-GlobalID source reference was assigned a GlobalID")
    require(all(x.get("runtimeApproved") is False for x in unbound_records),
            "Unbound references must not be runtime-approved")

    summary = manifest.get("summary") or {}
    canonical_links = sum(len(x.get("candidateLinks", [])) for x in canonical)
    checks = {
        "canonicalItems": len(canonical),
        "idsWithAnyVisualCandidates": ids_any,
        "idsWith2dCandidates": ids_2d,
        "idsWith3dCandidates": ids_3d,
        "idsWithBoth2dAnd3dCandidates": ids_both,
        "idsWithoutDirectVisualCandidates": ids_none,
        "directCandidateLinks": canonical_links,
        "linksClassified2d": count_link_class(canonical, "2D"),
        "linksClassified3d": count_link_class(canonical, "3D"),
        "hashMatchedCandidateLinks": count_status(records, "HASH_MATCHED_BY_CANDIDATE_GENERATOR"),
        "metadataOnlyCandidateLinks": count_status(records, "METADATA_ONLY"),
        "supplementalCsv3dEntities": len(csv3d),
        "supplementalCsv3dReferences": sum(len(x["candidateLinks"]) for x in csv3d),
        "supplementalScindexEntities": len(scindex),
        "supplementalScindexLinks": sum(len(x["candidateLinks"]) for x in scindex),
        "scindexAssetContainerIds": scindex_container_ids,
        "scindexAssetContainerLinks": scindex_container_links,
        "scindex2dAtlasIds": scindex_atlas_ids,
        "scindex2dAtlasLinks": scindex_atlas_links,
        "environmentGlobalIds": env_ids,
        "environmentTextureReferences": env_links,
        "environmentUniqueTextureAssets": len(env_unique_paths),
        "exactPathAndStoredBinaryLinks": count_exact,
        "noGlobalIdSceneryReferences": sum(x.get("referenceType") == "SCENERY_SOURCE_REFERENCE" for x in unbound_records),
    }
    for key, actual in checks.items():
        require(summary.get(key) == actual,
                f"Manifest summary mismatch for {key}: expected {actual}, found {summary.get(key)}")
    require(summary.get("verifiedItemArtworkMappings") == 0,
            "Crosswalk must not create verified artwork mappings")
    require(summary.get("runtimeApprovedMappings") == 0,
            "Crosswalk must not create runtime-approved mappings")
    return {
        "records": len(records),
        "canonicalItems": len(canonical),
        "supplementalEntities": len(csv3d) + len(scindex),
        "csv3dEntities": len(csv3d),
        "scindexEntities": len(scindex),
        "candidateLinks": all_link_count,
        "exactPathAndStoredBinaryLinks": count_exact,
        "unboundReferences": len(unbound_records),
    }


def count_status(records: list[dict[str, Any]], status: str) -> int:
    return sum(
        1
        for item in records
        for link in item.get("candidateLinks", [])
        if (link.get("asset") or {}).get("binaryStatus") == status
    )


def validate_directory(crosswalk_root: Path) -> dict[str, int]:
    root = crosswalk_root.resolve()
    manifest = load_json(root / "manifest.json")
    chunks = []
    for spec in manifest.get("chunks", []):
        chunks.append(load_json(safe_file(root, spec.get("path", ""))))
    unbound = load_json(root / "unbound-visual-references.json")
    result = validate_payload(manifest, chunks, unbound)
    dependencies = load_json(root / "effect-globalid-dependencies.json")
    dependency_summary = validate_effect_dependencies(dependencies)
    manifest_summary = manifest.get("summary") or {}
    expected_dependencies = {
        "effectDependencyExactGlobalIdLinks": dependency_summary["exactLinks"],
        "effectDependencySourceGlobalIds": dependency_summary["uniqueSourceIds"],
        "effectDependencyTargetGlobalIds": dependency_summary["uniqueTargetIds"],
        "effectDependencyUnresolved": dependency_summary["unresolved"],
        "effectDependencyAmbiguous": dependency_summary["ambiguous"],
    }
    for key, actual in expected_dependencies.items():
        require(manifest_summary.get(key) == actual, f"Crosswalk manifest effect dependency mismatch for {key}")
    result["effectDependencies"] = dependency_summary["exactLinks"]
    result["unresolvedEffectDependencies"] = dependency_summary["unresolved"]

    projectile_root = root / "projectile-visual-export-dependencies"
    projectile_manifest = load_json(projectile_root / "manifest.json")
    projectile_chunks = []
    for spec in projectile_manifest.get("chunks", []):
        projectile_chunks.append(load_json(safe_file(projectile_root, spec.get("path", ""))))
    require(len(projectile_chunks) == 1, "Unexpected projectile dependency chunk count")
    projectile_summary = validate_projectile_export_dependencies(projectile_manifest, projectile_chunks[0])
    for key, manifest_key in {
        "sourceReferences": "projectileVisualSourceReferences",
        "exactMovieClipExports": "projectileVisualExactMovieClipExports",
        "referencesToStoredSwfBinaries": "projectileVisualReferencesWithStoredSwfBinary",
        "referencesToMissingSwfBinaries": "projectileVisualReferencesWithMissingSwfBinary",
        "uniqueMissingSwfBinaries": "projectileVisualUniqueMissingSwfBinaries",
    }.items():
        require(manifest_summary.get(manifest_key) == projectile_summary[key],
                f"Crosswalk manifest projectile dependency mismatch for {manifest_key}")

    expected_effects = {
        "effectDependencyExactGlobalIdLinks": dependency_summary["exactLinks"],
        "effectDependencySourceGlobalIds": dependency_summary["uniqueSourceIds"],
        "effectDependencyTargetGlobalIds": dependency_summary["uniqueTargetIds"],
        "effectDependencyUnresolved": dependency_summary["unresolved"],
        "effectDependencyAmbiguous": dependency_summary["ambiguous"],
        "effectDependencyCharacterSourceLinks": dependency_summary["sourceLinks"].get("logic/characters", 0),
        "effectDependencySpellSourceLinks": dependency_summary["sourceLinks"].get("logic/spells", 0),
        "effectDependencySkinSourceLinks": dependency_summary["sourceLinks"].get("logic/skins", 0),
        "effectDependencyCsv3dSourceLinks": dependency_summary["sourceLinks"].get("csv/3d", 0),
        "effectDependencyExcludedNonReferenceFields": dependency_summary["excludedNonReferenceFields"],
    }
    for key, actual in expected_effects.items():
        require(manifest_summary.get(key) == actual,
                f"Crosswalk manifest effect dependency mismatch for {key}")
    result["projectileVisualDependencies"] = projectile_summary["sourceReferences"]
    result["projectileVisualExactExports"] = projectile_summary["exactMovieClipExports"]
    result["projectileVisualRefsWithMissingBinary"] = projectile_summary["referencesToMissingSwfBinaries"]

    coverage_audit = load_json(root / "no-direct-visual-candidate-audit.json")
    coverage_summary = validate_no_visual_candidate_audit(coverage_audit)
    for key, manifest_key in {
        "records": "noDirectVisualCandidateAuditEntries",
        "nonVisualProgressionItems": "nonVisualProgressionIds",
        "itemsWithEffectDependencies": "effectOnlyNoArtworkCandidateIds",
        "effectDependencyLinks": "effectLinksForNoArtworkCandidateIds",
        "uiExportNameOnlyItems": "uiExportNameOnlyRarityIds",
        "noVisualRarityItems": "noVisualReferenceRarityIds",
    }.items():
        require(manifest_summary.get(manifest_key) == coverage_summary[key],
                f"Crosswalk manifest no-visual coverage mismatch for {manifest_key}")
    result["noDirectVisualCandidateItems"] = coverage_summary["records"]
    result["nonVisualProgressionItems"] = coverage_summary["nonVisualProgressionItems"]
    result["effectOnlyItemsWithoutArtwork"] = coverage_summary["itemsWithEffectDependencies"]

    particle_emitter_report = load_json(root / "particle-emitter-globalid-dependencies.json")
    particle_summary = validate_particle_emitter_dependencies(particle_emitter_report)
    for key, manifest_key in {
        "sourceReferences": "particleEffectEmitterReferences",
        "uniqueSourceParticleEffectIds": "particleEffectEmitterSourceIds",
        "uniqueEmitterNames": "particleEffectEmitterUniqueNames",
        "exactLinks": "particleEffectEmitterExactGlobalIdLinks",
        "unresolved": "particleEffectEmitterUnresolved",
        "ambiguous": "particleEffectEmitterAmbiguous",
    }.items():
        require(manifest_summary.get(manifest_key) == particle_summary[key],
                f"Crosswalk manifest particle-emitter mismatch for {manifest_key}")
    result["particleEffectEmitterReferences"] = particle_summary["sourceReferences"]
    result["particleEffectEmitterExactLinks"] = particle_summary["exactLinks"]
    result["particleEffectEmitterUnresolved"] = particle_summary["unresolved"]
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--crosswalk-root", type=Path,
                        default=Path("data/generated/19.32.2/visual-crosswalk-items"))
    args = parser.parse_args()
    try:
        summary = validate_directory(args.crosswalk_root)
    except CrosswalkError as exc:
        parser.error(str(exc))
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

    manifest: dict[str, Any],
    chunks: list[dict[str, Any]],
    unbound: dict[str, Any],
) -> dict[str, int]:
    require(manifest.get("schemaVersion") == 1, "Unsupported crosswalk schemaVersion")
    require(manifest.get("reportType") == "canonical-item-id-visual-crosswalk",
            "Unexpected reportType")
    catalog = manifest.get("catalog") or {}
    require(catalog.get("gameDataVersion") == "19.32.2", "Unexpected game data version")
    require(catalog.get("sourceApkBuildVersion") == "19.32.4", "Unexpected APK build version")
    require(SHA256_RE.fullmatch(str(catalog.get("sourceApkSha256") or "")) is not None,
            "Invalid catalog APK SHA-256")
    require(catalog.get("coverageStatus") == "partial",
            "Crosswalk must not claim complete source coverage")

    chunk_specs = manifest.get("chunks")
    require(isinstance(chunk_specs, list) and len(chunk_specs) == len(chunks),
            "Chunk list differs from the loaded chunk files")
    records: list[dict[str, Any]] = []
    for index, (spec, payload) in enumerate(zip(chunk_specs, chunks), start=1):
        expected_name = f"part-{index:04d}.json"
        require(spec.get("path") == expected_name, f"Unexpected chunk name: {spec.get('path')}")
        items = payload.get("items")
        require(isinstance(items, list), f"{expected_name}: items must be an array")
        require(payload.get("part") == index, f"{expected_name}: part number mismatch")
        require(payload.get("recordCount") == len(items), f"{expected_name}: recordCount mismatch")
        require(spec.get("recordCount") == len(items), f"{expected_name}: manifest count mismatch")
        if items:
            require(spec.get("firstGlobalId") == items[0].get("globalId"),
                    f"{expected_name}: firstGlobalId mismatch")
            require(spec.get("lastGlobalId") == items[-1].get("globalId"),
                    f"{expected_name}: lastGlobalId mismatch")
        records.extend(items)

    canonical = [x for x in records if x.get("identityType") == IDENTITY_CANONICAL]
    csv3d = [x for x in records if x.get("identityType") == IDENTITY_CSV3D]
    scindex = [x for x in records if x.get("identityType") == IDENTITY_SCINDEX]
    require(len(canonical) + len(csv3d) + len(scindex) == len(records),
            "Unknown identityType found")
    ids = [str(x.get("globalId") or "") for x in records]
    require(all(ids), "A record has an empty GlobalID")
    require(len(ids) == len(set(ids)), "Duplicate GlobalID in crosswalk")
    require(len({str(x.get("globalId")) for x in canonical}) == len(canonical),
            "Duplicate canonical item ID")

    count_hash = count_metadata = count_exact = 0
    ids_2d = ids_3d = ids_both = ids_none = ids_any = 0
    all_link_count = 0
    scindex_container_ids = scindex_atlas_ids = env_ids = 0
    scindex_container_links = scindex_atlas_links = env_links = 0
    env_unique_paths: set[str] = set()

    for item in records:
        links = item.get("candidateLinks")
        require(isinstance(links, list), f"{item.get('globalId')}: candidateLinks must be an array")
        n2 = n3 = n_container = 0
        for link in links:
            all_link_count += 1
            require(link.get("class") in RESOURCE_CLASSES, "Unknown visual resource class")
            source = link.get("source") or {}
            require(source.get("table") and source.get("file") and source.get("field") and source.get("value"),
                    f"{item['globalId']}: missing source provenance")
            require(isinstance(source.get("row"), int) and source["row"] > 0,
                    f"{item['globalId']}: invalid source row")
            asset = link.get("asset") or {}
            status = asset.get("binaryStatus")
            require(status in BINARY_STATUSES,
                    f"{item['globalId']}: unknown binaryStatus {status!r}")
            if status in {"HASH_MATCHED_BY_CANDIDATE_GENERATOR", "EXACT_PATH_AND_STORED_BINARY"}:
                require(SHA256_RE.fullmatch(str(asset.get("sha256") or "")) is not None,
                        f"{item['globalId']}: stored binary has invalid SHA-256")
                require(isinstance(asset.get("sizeBytes"), int) and asset["sizeBytes"] > 0,
                        f"{item['globalId']}: stored binary has invalid size")
                require(asset.get("path"), f"{item['globalId']}: stored binary has no storage path")
            require(link.get("semanticReviewStatus") == "NEEDS_VISUAL_REVIEW",
                    f"{item['globalId']}: semantic review status must remain pending")
            require(link.get("mappingStatus") == "NOT_VERIFIED",
                    f"{item['globalId']}: unreviewed mapping must not be VERIFIED")

            if link["class"] == "2D":
                n2 += 1
            elif link["class"] == "3D":
                n3 += 1
            else:
                n_container += 1
            if status == "HASH_MATCHED_BY_CANDIDATE_GENERATOR":
                count_hash += 1
            elif status == "METADATA_ONLY":
                count_metadata += 1
            elif status == "EXACT_PATH_AND_STORED_BINARY":
                count_exact += 1

        identity_type = item["identityType"]
        if identity_type == IDENTITY_CANONICAL:
            require(item.get("name") and item.get("category"), "Canonical item missing name/category")
            require(item.get("base") == "UNKNOWN" or item.get("base") in {"HOME", "BUILDER", "GLOBAL"},
                    "Unexpected canonical Base status")
            require(item.get("twoDReferenceCount") == n2, f"{item['globalId']}: 2D count mismatch")
            require(item.get("threeDReferenceCount") == n3, f"{item['globalId']}: 3D count mismatch")
            require(item.get("otherVisualReferenceCount") == n_container,
                    f"{item['globalId']}: non-renderable asset count mismatch")
            require(n_container == 0, f"{item['globalId']}: canonical item cannot expose an asset-container link")
            if n2 and n3:
                ids_both += 1
                coverage = "HAS_2D_AND_3D_CANDIDATES"
            elif n2:
                ids_2d += 1
                coverage = "HAS_2D_CANDIDATE_ONLY"
            elif n3:
                ids_3d += 1
                coverage = "HAS_3D_CANDIDATE_ONLY"
            else:
                ids_none += 1
                coverage = "NO_DIRECT_VISUAL_CANDIDATE"
            if n2 and n3:
                ids_2d += 1
                ids_3d += 1
            if n2 or n3:
                ids_any += 1
            require(item.get("coverageStatus") == coverage,
                    f"{item['globalId']}: coverageStatus mismatch")

        elif identity_type == IDENTITY_CSV3D:
            require(item.get("category") is None and item.get("base") == "UNKNOWN",
                    "Supplemental CSV/3D identity must remain explicitly unclassified")
            require(item.get("sourceTables") == ["csv/3d"],
                    "Supplemental CSV/3D identity must retain its source table")
            require(n2 == 0 and n_container == 0 and n3 == len(links) and n3 > 0,
                    "Supplemental CSV/3D identity must contain only exact 3D links")
            require(item.get("coverageStatus") == "HAS_3D_CANDIDATE_ONLY",
                    "Supplemental CSV/3D coverage status mismatch")

        else:
            require(item.get("category") is None and item.get("base") == "UNKNOWN",
                    "Supplemental SCINDEX identity must remain explicitly unclassified")
            require(item.get("sourceIdentityRefs") == 1,
                    "Supplemental SCINDEX identity must retain one direct source row")
            require(item.get("twoDReferenceCount") == n2, f"{item['globalId']}: SCINDEX 2D count mismatch")
            require(item.get("threeDReferenceCount") == n3, f"{item['globalId']}: SCINDEX 3D count mismatch")
            require(item.get("otherVisualReferenceCount") == n_container,
                    f"{item['globalId']}: SCINDEX container count mismatch")
            source_tables = item.get("sourceTables") or []
            if source_tables == ["csv/assets"]:
                require(n3 == 0 and len(links) == 1,
                        "csv/assets SCINDEX records must have exactly one asset reference")
                if n_container == 1:
                    require(n2 == 0 and links[0].get("class") == "ASSET_CONTAINER",
                            "SC asset container identity has an invalid resource class")
                    require(item.get("coverageStatus") == "HAS_ASSET_CONTAINER_ONLY",
                            "SC asset container coverage status mismatch")
                    scindex_container_ids += 1
                    scindex_container_links += 1
                elif n2 == 1:
                    require(n_container == 0 and links[0].get("class") == "2D",
                            "PNG atlas identity must use the 2D resource class")
                    require(item.get("coverageStatus") == "HAS_2D_CANDIDATE_ONLY",
                            "PNG atlas coverage status mismatch")
                    scindex_atlas_ids += 1
                    scindex_atlas_links += 1
                else:
                    raise CrosswalkError(f"{item['globalId']}: unsupported csv/assets visual reference shape")
            elif source_tables == ["csv/3d_environment"]:
                require(n2 == 0 and n_container == 0 and n3 == 2 and len(links) == 2,
                        "3D environment identity must have exactly diffuse/specular 3D texture links")
                require(item.get("coverageStatus") == "HAS_3D_CANDIDATE_ONLY",
                        "Environment coverage status mismatch")
                require({x["source"].get("field") for x in links} == {"Diffuse", "Specular"},
                        "Environment GlobalID must have one Diffuse and one Specular link")
                env_ids += 1
                env_links += len(links)
                env_unique_paths.update(str(x["asset"].get("path")) for x in links)
            else:
                raise CrosswalkError(f"{item['globalId']}: unsupported SCINDEX source table {source_tables!r}")

    unbound_records = unbound.get("records")
    require(isinstance(unbound_records, list), "unbound records must be an array")
    require(unbound.get("recordCount") == len(unbound_records), "unbound recordCount mismatch")
    require(all(x.get("globalId") is None for x in unbound_records),
            "A no-GlobalID source reference was assigned a GlobalID")
    require(all(x.get("runtimeApproved") is False for x in unbound_records),
            "Unbound references must not be runtime-approved")

    summary = manifest.get("summary") or {}
    canonical_links = sum(len(x.get("candidateLinks", [])) for x in canonical)
    checks = {
        "canonicalItems": len(canonical),
        "idsWithAnyVisualCandidates": ids_any,
        "idsWith2dCandidates": ids_2d,
        "idsWith3dCandidates": ids_3d,
        "idsWithBoth2dAnd3dCandidates": ids_both,
        "idsWithoutDirectVisualCandidates": ids_none,
        "directCandidateLinks": canonical_links,
        "linksClassified2d": count_link_class(canonical, "2D"),
        "linksClassified3d": count_link_class(canonical, "3D"),
        "hashMatchedCandidateLinks": count_status(records, "HASH_MATCHED_BY_CANDIDATE_GENERATOR"),
        "metadataOnlyCandidateLinks": count_status(records, "METADATA_ONLY"),
        "supplementalCsv3dEntities": len(csv3d),
        "supplementalCsv3dReferences": sum(len(x["candidateLinks"]) for x in csv3d),
        "supplementalScindexEntities": len(scindex),
        "supplementalScindexLinks": sum(len(x["candidateLinks"]) for x in scindex),
        "scindexAssetContainerIds": scindex_container_ids,
        "scindexAssetContainerLinks": scindex_container_links,
        "scindex2dAtlasIds": scindex_atlas_ids,
        "scindex2dAtlasLinks": scindex_atlas_links,
        "environmentGlobalIds": env_ids,
        "environmentTextureReferences": env_links,
        "environmentUniqueTextureAssets": len(env_unique_paths),
        "exactPathAndStoredBinaryLinks": count_exact,
        "noGlobalIdSceneryReferences": sum(x.get("referenceType") == "SCENERY_SOURCE_REFERENCE" for x in unbound_records),
    }
    for key, actual in checks.items():
        require(summary.get(key) == actual,
                f"Manifest summary mismatch for {key}: expected {actual}, found {summary.get(key)}")
    require(summary.get("verifiedItemArtworkMappings") == 0,
            "Crosswalk must not create verified artwork mappings")
    require(summary.get("runtimeApprovedMappings") == 0,
            "Crosswalk must not create runtime-approved mappings")
    return {
        "records": len(records),
        "canonicalItems": len(canonical),
        "supplementalEntities": len(csv3d) + len(scindex),
        "csv3dEntities": len(csv3d),
        "scindexEntities": len(scindex),
        "candidateLinks": all_link_count,
        "exactPathAndStoredBinaryLinks": count_exact,
        "unboundReferences": len(unbound_records),
    }


def count_status(records: list[dict[str, Any]], status: str) -> int:
    return sum(
        1
        for item in records
        for link in item.get("candidateLinks", [])
        if (link.get("asset") or {}).get("binaryStatus") == status
    )


def validate_directory(crosswalk_root: Path) -> dict[str, int]:
    root = crosswalk_root.resolve()
    manifest = load_json(root / "manifest.json")
    chunks = []
    for spec in manifest.get("chunks", []):
        chunks.append(load_json(safe_file(root, spec.get("path", ""))))
    unbound = load_json(root / "unbound-visual-references.json")
    result = validate_payload(manifest, chunks, unbound)
    dependencies = load_json(root / "effect-globalid-dependencies.json")
    dependency_summary = validate_effect_dependencies(dependencies)
    manifest_summary = manifest.get("summary") or {}
    expected_dependencies = {
        "effectDependencyExactGlobalIdLinks": dependency_summary["exactLinks"],
        "effectDependencySourceGlobalIds": dependency_summary["uniqueSourceIds"],
        "effectDependencyTargetGlobalIds": dependency_summary["uniqueTargetIds"],
        "effectDependencyUnresolved": dependency_summary["unresolved"],
        "effectDependencyAmbiguous": dependency_summary["ambiguous"],
    }
    for key, actual in expected_dependencies.items():
        require(manifest_summary.get(key) == actual, f"Crosswalk manifest effect dependency mismatch for {key}")
    result["effectDependencies"] = dependency_summary["exactLinks"]
    result["unresolvedEffectDependencies"] = dependency_summary["unresolved"]

    projectile_root = root / "projectile-visual-export-dependencies"
    projectile_manifest = load_json(projectile_root / "manifest.json")
    projectile_chunks = []
    for spec in projectile_manifest.get("chunks", []):
        projectile_chunks.append(load_json(safe_file(projectile_root, spec.get("path", ""))))
    require(len(projectile_chunks) == 1, "Unexpected projectile dependency chunk count")
    projectile_summary = validate_projectile_export_dependencies(projectile_manifest, projectile_chunks[0])
    for key, manifest_key in {
        "sourceReferences": "projectileVisualSourceReferences",
        "exactMovieClipExports": "projectileVisualExactMovieClipExports",
        "referencesToStoredSwfBinaries": "projectileVisualReferencesWithStoredSwfBinary",
        "referencesToMissingSwfBinaries": "projectileVisualReferencesWithMissingSwfBinary",
        "uniqueMissingSwfBinaries": "projectileVisualUniqueMissingSwfBinaries",
    }.items():
        require(manifest_summary.get(manifest_key) == projectile_summary[key],
                f"Crosswalk manifest projectile dependency mismatch for {manifest_key}")

    expected_effects = {
        "effectDependencyExactGlobalIdLinks": dependency_summary["exactLinks"],
        "effectDependencySourceGlobalIds": dependency_summary["uniqueSourceIds"],
        "effectDependencyTargetGlobalIds": dependency_summary["uniqueTargetIds"],
        "effectDependencyUnresolved": dependency_summary["unresolved"],
        "effectDependencyAmbiguous": dependency_summary["ambiguous"],
        "effectDependencyCharacterSourceLinks": dependency_summary["sourceLinks"].get("logic/characters", 0),
        "effectDependencySpellSourceLinks": dependency_summary["sourceLinks"].get("logic/spells", 0),
        "effectDependencySkinSourceLinks": dependency_summary["sourceLinks"].get("logic/skins", 0),
        "effectDependencyCsv3dSourceLinks": dependency_summary["sourceLinks"].get("csv/3d", 0),
        "effectDependencyExcludedNonReferenceFields": dependency_summary["excludedNonReferenceFields"],
    }
    for key, actual in expected_effects.items():
        require(manifest_summary.get(key) == actual,
                f"Crosswalk manifest effect dependency mismatch for {key}")
    result["projectileVisualDependencies"] = projectile_summary["sourceReferences"]
    result["projectileVisualExactExports"] = projectile_summary["exactMovieClipExports"]
    result["projectileVisualRefsWithMissingBinary"] = projectile_summary["referencesToMissingSwfBinaries"]

    coverage_audit = load_json(root / "no-direct-visual-candidate-audit.json")
    coverage_summary = validate_no_visual_candidate_audit(coverage_audit)
    for key, manifest_key in {
        "records": "noDirectVisualCandidateAuditEntries",
        "nonVisualProgressionItems": "nonVisualProgressionIds",
        "itemsWithEffectDependencies": "effectOnlyNoArtworkCandidateIds",
        "effectDependencyLinks": "effectLinksForNoArtworkCandidateIds",
        "uiExportNameOnlyItems": "uiExportNameOnlyRarityIds",
        "noVisualRarityItems": "noVisualReferenceRarityIds",
    }.items():
        require(manifest_summary.get(manifest_key) == coverage_summary[key],
                f"Crosswalk manifest no-visual coverage mismatch for {manifest_key}")
    result["noDirectVisualCandidateItems"] = coverage_summary["records"]
    result["nonVisualProgressionItems"] = coverage_summary["nonVisualProgressionItems"]
    result["effectOnlyItemsWithoutArtwork"] = coverage_summary["itemsWithEffectDependencies"]
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--crosswalk-root", type=Path,
                        default=Path("data/generated/19.32.2/visual-crosswalk-items"))
    args = parser.parse_args()
    try:
        summary = validate_directory(args.crosswalk_root)
    except CrosswalkError as exc:
        parser.error(str(exc))
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
