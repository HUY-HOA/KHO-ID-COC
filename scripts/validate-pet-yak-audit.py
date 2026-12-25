#!/usr/bin/env python3
"""Validate the source-grounded Mighty Yak entity/asset audit.

This validator checks exact source-row joins, manifest hashes and stored binaries.
It intentionally keeps the Pet record separate from its DefaultSkin GlobalID.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path
from typing import Any


class AuditError(ValueError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AuditError(message)


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AuditError(f"Cannot read JSON {path}: {exc}") from exc
    require(isinstance(value, dict), f"Expected JSON object: {path}")
    return value


def validate_pet_skin_identity(pet: dict[str, Any], skin: dict[str, Any]) -> None:
    """Reject accidental inheritance of the skin GlobalID by the Pet entity."""
    require(pet.get("globalId") is None, "Pet entity must not receive a direct GlobalID by inheritance")
    require(bool(pet.get("tid")), "Pet TID is missing")
    require(pet.get("defaultSkin") == skin.get("name"), "Pet DefaultSkin does not exactly match skin Name")
    require(bool(skin.get("globalId")), "Skin direct GlobalID is missing")
    require(pet.get("globalId") != skin.get("globalId"), "Pet and Skin GlobalIDs must remain separate")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_binary(root: Path, relative_path: str, expected_size: int, expected_sha: str, label: str) -> None:
    path = root / relative_path
    require(path.is_file(), f"{label}: missing stored binary {relative_path}")
    actual_size = path.stat().st_size
    require(actual_size == int(expected_size), f"{label}: size mismatch for {relative_path}: {actual_size}")
    actual_sha = sha256_file(path)
    require(actual_sha == expected_sha, f"{label}: SHA-256 mismatch for {relative_path}")


def verify_binary_slice(root: Path, relative_path: str, offset: int, size: int, expected_sha: str, label: str) -> None:
    path = root / relative_path
    require(path.is_file(), f"{label}: missing source binary {relative_path}")
    with path.open("rb") as handle:
        handle.seek(int(offset))
        payload = handle.read(int(size))
    require(len(payload) == int(size), f"{label}: truncated source payload at {offset}")
    actual_sha = hashlib.sha256(payload).hexdigest()
    require(actual_sha == expected_sha, f"{label}: payload SHA-256 mismatch")


def validate_sound_assetdata_join(sound_record: dict[str, Any], audio_item: dict[str, Any]) -> None:
    """Require an exact SCINDEX path -> asset-map -> stored-binary chain."""
    source_path = audio_item.get("path")
    require(sound_record.get("source_table") == "sound", "Unexpected SCINDEX sound table")
    require(sound_record.get("source_path") == source_path, "SCINDEX source_path does not exactly match audio path")
    link = sound_record.get("link", {})
    require(link.get("mapping_status") == "matched_exact", "SCINDEX sound path is not exact-mapped")
    asset_map = link.get("asset_map", {})
    require(asset_map.get("asset_key") == f"apk-path:{source_path}", "SCINDEX sound asset key is not exact path key")
    require(asset_map.get("asset_path") == source_path, "SCINDEX sound asset-map path mismatch")
    require(asset_map.get("storage_path") == audio_item.get("storagePath"), "SCINDEX sound storage path mismatch")
    require(asset_map.get("sha256") == audio_item.get("sha256"), "SCINDEX sound SHA-256 differs from audio manifest")
    evidence = audio_item.get("assetdataSoundReference", {})
    require(evidence.get("sourceRowIndex") == sound_record.get("source_row_index"),
            "Saved SCINDEX sound row index differs from source")
    require(evidence.get("sourceKeyIndex") == sound_record.get("source_key_index"),
            "Saved SCINDEX sound key index differs from source")
    require(evidence.get("sourceKeyHex") == sound_record.get("source_key_hex"),
            "Saved SCINDEX sound key differs from source")
    payload = sound_record.get("payload_reference", {})
    saved_payload = evidence.get("payloadReference", {})
    for source_key, saved_key in (("binary_source", "binarySource"), ("payload_offset", "payloadOffset"),
                                  ("payload_size", "payloadSize"), ("payload_sha256", "payloadSha256")):
        require(payload.get(source_key) == saved_payload.get(saved_key),
                f"Saved SCINDEX sound payload evidence differs: {source_key}")


def validate_animation_source_record(
    animation_row: dict[str, Any], clip_paths: set[str], saved_source: dict[str, Any]
) -> set[str]:
    """Check that exact clip path tokens coexist in the referenced animation SCINDEX record."""
    require(animation_row.get("Name") == "PetYakDefault", "Animation SCINDEX row name mismatch")
    require(str(animation_row.get("GlobalID")) == "5000452", "Animation SCINDEX GlobalID mismatch")
    require(animation_row.get("_x", {}).get("idx") == 4508, "Animation SCINDEX source index mismatch")
    raw_hex = animation_row.get("_x", {}).get("fbraw", "")
    require(bool(raw_hex) and len(raw_hex) % 2 == 0, "Animation SCINDEX raw record payload is missing/invalid")
    try:
        raw_ascii = bytes.fromhex(raw_hex).decode("latin-1")
    except ValueError as exc:
        raise AuditError("Animation SCINDEX raw record is not valid hexadecimal") from exc
    states = {entry.get("0") for entry in animation_row.get("f0", [])}
    required_states = {"walk", "idle", "attack", "celebrate", "die", "sleep", "menu", "upgrade", "wardrobe"}
    require(required_states.issubset(states), "PetYakDefault SCINDEX animation states are incomplete")
    require(all(path in raw_ascii for path in clip_paths),
            "One or more exact GLB path tokens are absent from the PetYakDefault SCINDEX record")
    require(saved_source.get("globalId") == "5000452" and saved_source.get("rowIndex") == 452
            and saved_source.get("sourceIndex") == 4508,
            "Saved animation SCINDEX provenance mismatch")
    require(set(saved_source.get("stateNames", [])) == required_states,
            "Saved animation state inventory differs from the SCINDEX row")
    require(set(saved_source.get("exactClipPathTokens", [])) == clip_paths,
            "Saved exact animation path set differs from the SCINDEX record")
    return states


def records_by_row(report: dict[str, Any], row_index: int) -> dict[str, Any]:
    rows = report.get("rows", [])
    for row in rows:
        if row.get("_row_index") == row_index:
            return row
    raise AuditError(f"Source row {row_index} not found in {report.get('source_file')}")


def find_asset(assets: list[dict[str, Any]], field: str, value: str, path_key: str) -> dict[str, Any]:
    for item in assets:
        if item.get(field) == value and item.get(path_key):
            return item
    raise AuditError(f"Manifest entry not found for {value}")


def validate_animation_runtime_evidence(audit: dict[str, Any]) -> None:
    """Keep offline Blender animation validation separate from Android/Titan runtime approval."""
    evidence = audit.get("threeD", {}).get("animationRuntimeEvidence", {})
    require(evidence.get("environment") == "OFFLINE_BLENDER", "Yak animation runtime evidence environment mismatch")
    require(evidence.get("blenderVersion") == "5.2.5", "Unexpected Blender runtime version")
    require(evidence.get("importerCommit") == "b72900106865d0dd3b9f55f1cdd3d7cd9e0106c4",
            "Unexpected pinned Odin importer commit")
    require(evidence.get("workflowRunId") == 51854516080
            and evidence.get("workflowJobId") == 160314889275
            and evidence.get("workflowJobConclusion") == "success",
            "Yak animation retarget workflow/job provenance mismatch")
    require(evidence.get("importRetargetStep") == "success"
            and evidence.get("validationStep") == "success",
            "Seven-clip animation import/validation did not pass")
    summary = evidence.get("resultSummary", {})
    require(summary.get("clipCount") == 7
            and summary.get("retargetedPassCount") == 7
            and summary.get("renderedPreviewCount") == 7
            and summary.get("clipsWithMeasuredBoneMotion") == 7
            and summary.get("clipsWithMeasuredVertexMotion") == 7,
            "Seven-clip offline Blender animation result counts are incomplete")
    checks = evidence.get("checks", {})
    require(all(checks.get(name) is True for name in (
        "exactSourceBinarySizeShaVerified",
        "odinMetadataValidForAllSeven",
        "actionsHaveFCurvesForAllSeven",
        "measurableBoneMovementForAllSeven",
        "measurableVertexMovementForAllSeven",
        "midpointPreviewRenderedForAllSeven",
        "externalNetworkCallsAllowed",
    )[:-1]), "Offline Blender animation technical checks are incomplete")
    require(checks.get("externalNetworkCallsAllowed") is False,
            "Offline animation audit unexpectedly permits network calls")
    require(evidence.get("runtimeScope") == "BLENDER_OFFLINE_RETARGET_AND_RENDER_VERIFIED"
            and evidence.get("androidTitanRuntime") == "NOT_TESTED",
            "Offline/Android runtime boundary is not explicit")
    upload = evidence.get("artifactUpload", {})
    require(upload.get("status") == "SUCCESS"
            and upload.get("workflowRunId") == 51854516080
            and upload.get("artifactId") == 17874808026
            and upload.get("artifactName") == "pet-yak-odin-animation-retarget-f9e59bffb17277901c336eee68de2217f1e4dbd8"
            and upload.get("sizeBytes") == 6370907
            and upload.get("sha256") == "c67f595140227837232ec99542507c7480e8f0c905ae9565d9f64e77deefc537",
            "Latest main-branch animation artifact provenance missing or inconsistent")


def validate_geometry_lod_family(
    audit: dict[str, Any],
    scdb_rows: list[dict[str, Any]],
    manifest_assets: list[dict[str, Any]],
    odin_models: list[dict[str, Any]],
) -> int:
    """Validate base geometry + LOD variants against exact SCDB rows, manifest and Odin decode."""
    family = audit.get("threeD", {}).get("geometryLodFamily", {})
    require(family.get("relationshipStatus") == "SCDB_METADATA_VERIFIED_LOD_FAMILY",
            "Geometry LOD family has not been verified from SCDB metadata")
    require(family.get("sourcePath") == "assets-scdb/tables/meta/part-0007.json",
            "Unexpected geometry LOD SCDB metadata source")
    require(family.get("sharedTextureDependencies") == [
        "sc3d/yak_default_a.sctx", "sc3d/yak_default_m.sctx", "sc3d/yak_default_n.sctx"
    ], "Geometry LOD family shared texture dependency list mismatch")

    expected = [
        (6320, "sc3d/yak_default_geo.glb", "ec79f249-5e5d-2633-9ecb-235f5bdadd8e", 0.005),
        (6321, "sc3d/yak_default_geo.loda1.glb", "ec79f249-51c7-61a2-3118-dc3fc50846a8", 0.1),
        (6322, "sc3d/yak_default_geo.loda2.glb", "ec79f249-98c2-619f-1813-dc3fc50546a8", 0.18),
    ]
    manifest_by_path = {x.get("asset_path"): x for x in manifest_assets}
    odin_by_path = {x.get("storedPath"): x for x in odin_models}
    saved = {x.get("path"): x for x in family.get("members", [])}
    require(set(saved) == {x[1] for x in expected[1:]},
            "Saved geometry LOD family must contain exactly LOD1 and LOD2")
    for row_index, path, uuid, error_estimate in expected:
        row = next((x for x in scdb_rows if x.get("_row_index") == row_index), None)
        require(row is not None, f"SCDB meta source row missing: {row_index}")
        require(row.get("assetFilename") == path and row.get("uuid") == uuid and row.get("assetType") == "SCW",
                f"SCDB geometry/LOD identity mismatch: {path}")
        data_hex = row.get("data", {}).get("__blob_hex", "")
        require(bool(data_hex) and "74657874757265446570656e64656e63696573" in data_hex,
                f"SCDB textureDependencies metadata missing: {path}")
        require("6572726f72457374696d6174654c4f44" in data_hex,
                f"SCDB errorEstimateLOD metadata missing: {path}")
        for texture in family["sharedTextureDependencies"]:
            require(texture.encode("utf-8").hex() in data_hex,
                    f"SCDB texture dependency mismatch for {path}: {texture}")
        encoded_error = struct.pack("<d", float(error_estimate)).hex()
        require(encoded_error in data_hex,
                f"SCDB errorEstimateLOD value mismatch for {path}: {error_estimate}")

        manifest_item = manifest_by_path.get(path)
        model = odin_by_path.get(path)
        require(manifest_item is not None and model is not None, f"Geometry/LOD manifest or decode row missing: {path}")
        require(model.get("integrityStatus") == "VERIFIED"
                and model.get("decodeStatus") == "DECODED_METADATA"
                and model.get("metadata", {}).get("odin", {}).get("status") == "VALID",
                f"Geometry/LOD Odin metadata not valid: {path}")
        require(model.get("metadata", {}).get("counts", {}).get("meshes") == 6
                and model.get("metadata", {}).get("counts", {}).get("skins") == 1,
                f"Geometry/LOD mesh/skin structure mismatch: {path}")
        require(manifest_item.get("size_bytes") == model.get("actualSizeBytes")
                and manifest_item.get("sha256") == model.get("actualSha256"),
                f"Geometry/LOD manifest and decoded-binary hash mismatch: {path}")
        if row_index != 6320:
            saved_item = saved[path]
            require(saved_item.get("uuid") == uuid and saved_item.get("scdbRowIndex") == row_index,
                    f"Saved LOD identity mismatch: {path}")
            require(saved_item.get("errorEstimateLOD") == error_estimate,
                    f"Saved LOD error estimate mismatch: {path}")
            require(saved_item.get("sizeBytes") == manifest_item.get("size_bytes")
                    and saved_item.get("sha256") == manifest_item.get("sha256"),
                    f"Saved LOD binary provenance mismatch: {path}")
            require(saved_item.get("relationshipStatus") == "EXACT_SCDB_LOD_FAMILY_METADATA_AND_ASSET_REGISTRY",
                    f"Saved LOD relationship is not SCDB-verified: {path}")
    return 2


def validate_catalog(catalog_root: Path, audit_path: Path, crosswalk_path: Path) -> dict[str, Any]:
    audit = load_json(audit_path)
    require(audit.get("schemaVersion") == 1, "Unsupported audit schemaVersion")
    require(audit.get("reportType") == "pet-entity-and-skin-asset-audit", "Unexpected audit reportType")
    require(audit.get("catalog", {}).get("gameDataVersion") == "19.32.2", "Unexpected game-data fingerprint")

    pets = load_json(catalog_root / "tables/logic/pets.json")
    skins = load_json(catalog_root / "tables/logic/skins.json")
    collections = load_json(catalog_root / "tables/logic/collection_items.json")
    pet_row = records_by_row(pets, 18)
    skin_row = records_by_row(skins, 93)
    collection_row = records_by_row(collections, 107)

    require(pet_row.get("Name") == "Mighty Yak", "logic/pets row 18 is not Mighty Yak")
    require("GlobalID" not in pet_row and not pet_row.get("GlobalID"), "Pet source row unexpectedly contains a direct GlobalID")
    require(skin_row.get("Name") == "PetYakDefault" and skin_row.get("GlobalID") == "52000082",
            "logic/skins row 93 does not identify PetYakDefault / 52000082")
    require(collection_row.get("Name") == "Mighty Yak", "logic/collection_items row 107 is not Mighty Yak")

    pet_identity = audit["identity"]["pet"]
    skin_identity = audit["identity"]["skin"]
    validate_pet_skin_identity(pet_identity, skin_identity)
    require(pet_identity.get("globalId") is None, "Audit assigns a GlobalID to the Pet")
    require(skin_identity.get("globalId") == skin_row["GlobalID"], "Audit Skin GlobalID differs from source")
    require(pet_identity.get("defaultSkin") == pet_row.get("DefaultSkin"), "Audit Pet DefaultSkin differs from source")
    require(skin_identity.get("name") == skin_row.get("Name"), "Audit Skin name differs from source")

    # Preserve every non-empty field from all 15 source level rows.
    source_rows = pets.get("rows", [])
    start = next((i for i, row in enumerate(source_rows)
                  if row.get("_row_index") == 18 and row.get("Name") == "Mighty Yak"), None)
    require(start is not None, "Mighty Yak level-one source row was not found")
    expected_levels = []
    for row in source_rows[start:]:
        if expected_levels and row.get("Name"):
            break
        fields = {key: str(value) for key, value in row.items()
                  if key != "_row_index" and value not in ("", None)}
        expected_levels.append({"sourceRowIndex": row["_row_index"], "fields": fields})
    saved_levels = audit.get("levelProgression", {}).get("rows", [])
    require(len(expected_levels) == 15, f"Expected 15 source levels, found {len(expected_levels)}")
    require(saved_levels == expected_levels, "Saved level progression does not exactly match source rows")

    # Validate the five direct source links from logic/skins: icon, geometry and 3 maps.
    direct_3d = load_json(catalog_root / "3d-assets/logic-3d-asset-links.json")
    three_d_manifest = load_json(catalog_root / "3d-assets/manifest.json")
    three_d_by_path = {item["asset_path"]: item for item in three_d_manifest.get("assets", [])}
    expected_3d_fields = {"Geometry", "Texture", "NormalMap", "MaterialMap"}
    linked_3d = [item for item in direct_3d.get("references", [])
                 if item.get("globalId") == "52000082"]
    require({item.get("sourceField") for item in linked_3d} == expected_3d_fields,
            "Direct Skin 3D source fields do not match Geometry/Texture/NormalMap/MaterialMap")
    for item in linked_3d:
        manifest_item = three_d_by_path.get(item["sourceValue"])
        require(manifest_item is not None, f"3D manifest missing {item['sourceValue']}")
        require(manifest_item["size_bytes"] == item["manifestSizeBytes"], "3D source/manifest size mismatch")
        require(manifest_item["sha256"] == item["manifestSha256"], "3D source/manifest SHA mismatch")
        require(item["binaryStatus"] == "STORED_SIZE_SHA256_VERIFIED", "Direct 3D binary is not hash-verified")
        verify_binary(catalog_root, item["storagePath"], item["manifestSizeBytes"], item["manifestSha256"], "3D direct link")

    two_d_manifest = load_json(catalog_root / "2d-assets/manifest.json")
    icon = find_asset(two_d_manifest.get("assets", []), "asset_path", "image/skin_icons/bk_original.sctx", "stored_path")
    verify_binary(catalog_root, "2d-assets/files/" + icon["stored_path"], icon["size_bytes"], icon["sha256"], "Skin 2D icon")

    # Pet and collection art must remain separate from the Skin GlobalID.
    pet_links = load_json(catalog_root / "logic-asset-links/tables/logic_pets/part-0001.json")
    collection_links = load_json(catalog_root / "logic-asset-links/tables/logic_collection_items/part-0001.json")
    pet_record = next(x for x in pet_links["records"] if x.get("source_row_index") == 18)
    collection_record = next(x for x in collection_links["records"] if x.get("source_row_index") == 107)
    require(pet_record["identity_context"]["status"] == "no_direct_global_id",
            "Pet link report must preserve the no-direct-GlobalID state")
    require(collection_record["identity_context"]["status"] == "no_direct_global_id",
            "Collection item link report must preserve the no-direct-GlobalID state")
    expected_exports = {
        ("IconExportName", "icon_unit_pet_bulldozer", 23980),
        ("BigPicture", "unit_pet_mightyyak_big", 19354),
    }
    actual_pet_exports = {
        (ref["export_field"], ref["export_name"], ref["source_row_index"])
        for asset in pet_record["asset_references"] for ref in asset.get("movie_clip_exports", [])
    }
    require(expected_exports.issubset(actual_pet_exports), "Pet icon/large-picture exact exports are incomplete")
    expected_collection_exports = {
        ("IconExportName", "icon_unit_pet_bulldozer", 23980),
        ("LargeIconExportName", "card_pet_mightyyak_big", 19353),
    }
    actual_collection_exports = {
        (ref["export_field"], ref["export_name"], ref["source_row_index"])
        for asset in collection_record["asset_references"] for ref in asset.get("movie_clip_exports", [])
    }
    require(expected_collection_exports.issubset(actual_collection_exports),
            "Collection icon/card exact exports are incomplete")
    army_ref = next(x for x in pet_record["asset_references"] if x["source_field"] == "ArmyTrainingPictureSWF")
    require(army_ref.get("movie_clip_exports") == [],
            "ArmyTrainingPicture now has an assetdata movie-clip row; review the audit before changing this expectation")
    hero_art = audit["petArtwork"]["armyTrainingPicture"]
    require(hero_art.get("exportName") == pet_row.get("ArmyTrainingPicture") == "hero_art_pet_yak",
            "ArmyTrainingPicture export name differs from logic/pets source row")
    require(hero_art.get("path") == pet_row.get("ArmyTrainingPictureSWF") == "sc/ui.sc",
            "ArmyTrainingPicture SWF path differs from logic/pets source row")
    require(hero_art.get("assetdataMovieClipIndexStatus") == "NO_EXACT_MOVIE_CLIP_ROW_IN_ASSETDATA_INDEX",
            "Do not claim an assetdata movie-clip row for hero_art_pet_yak without source evidence")
    sc_evidence = hero_art.get("scStudioEvidence", {})
    require(sc_evidence.get("resourceId") == "22388" and sc_evidence.get("resourceKind") == "movieclips",
            "SC-Studio did not identify the expected hero_art_pet_yak movieclip resource")
    require(sc_evidence.get("frameCount") == 1 and sc_evidence.get("renderStatus") == "RENDERED",
            "hero_art_pet_yak SC-Studio preview was not rendered")
    require(sc_evidence.get("sourceContainerStoragePath") == "attachment-assets/files/sc/ui.sc"
            and sc_evidence.get("sourceContainerSha256") == "173525eb0fa6110dfc4d8917ec533e21d2b5b3c276e20d07c108862799daefe4",
            "hero_art_pet_yak SC-Studio evidence source container/hash mismatch")
    require(sc_evidence.get("workflowRunId") == 51854516146
            and sc_evidence.get("workflowConclusion") == "success"
            and sc_evidence.get("artifactId") == 17875765082
            and sc_evidence.get("artifactName") == "pet-yak-ui-sc-symbol-audit-f9e59bffb17277901c336eee68de2217f1e4dbd8",
            "hero_art_pet_yak SC-Studio workflow evidence is missing or not successful")
    require(sc_evidence.get("globalIdAssigned") is False
            and sc_evidence.get("canonicalArtworkMappingCreated") is False
            and sc_evidence.get("runtimeApprovalChanged") is False,
            "SC-Studio preview must not create IDs, mapping approval or runtime approval")

    attachment_manifest = load_json(catalog_root / "attachment-assets/manifest.json")
    attachment_by_path = {item["asset_path"]: item for item in attachment_manifest.get("assets", [])}
    for path in ("sc/ui.sc", "sc/info_pet_mightyyak.sc"):
        item = attachment_by_path.get(path)
        require(item is not None, f"Visual attachment manifest missing {path}")
        verify_binary(catalog_root, item["stored_path"], item["size_bytes"], item["sha256"], "2D SWF bundle")

    visual_review = load_json(catalog_root / "artwork-registry/reviews/sc6-18-logic-referenced-info-visual-review.json")
    yak_container = next(x for x in visual_review.get("containers", [])
                         if x.get("container") == "info_pet_mightyyak.sc")
    require(yak_container.get("namedExports") == ["card_pet_mightyyak_big", "unit_pet_mightyyak_big"],
            "Yak visual-review exports differ from the audited pair")
    require(yak_container.get("mappingStatus") == "UNMAPPED_NEEDS_REVIEW",
            "Yak visual mapping was unexpectedly approved")
    require(visual_review["summary"].get("globalIdsAssigned") == 0 and
            visual_review["summary"].get("artworkMappingsCreated") == 0,
            "Visual review unexpectedly assigned IDs or artwork mappings")

    # Seven Yak-named Odin clips and two LOD variants: hash-verified candidates, not direct skin fields.
    odin = load_json(catalog_root / "3d-assets/odin-model-decode-report.json")
    model_manifest = {item["asset_path"]: item for item in three_d_manifest.get("assets", [])}
    yak_models = {item["storedPath"]: item for item in odin.get("models", []) if "yak_default_" in item.get("storedPath", "")}
    clip_names = {
        "sc3d/yak_default_attack1.glb", "sc3d/yak_default_cheer1.glb",
        "sc3d/yak_default_idle1.glb", "sc3d/yak_default_menu1.glb",
        "sc3d/yak_default_sleep1.glb", "sc3d/yak_default_stunned1.glb",
        "sc3d/yak_default_walk1.glb",
    }
    lod_names = {"sc3d/yak_default_geo.loda1.glb", "sc3d/yak_default_geo.loda2.glb"}
    require(clip_names.issubset(yak_models), "One or more Yak animation GLBs are missing from Odin metadata report")
    require(lod_names.issubset(yak_models), "One or more Yak LOD GLBs are missing from Odin metadata report")
    # Prove the seven GLB path tokens occur in the exact PetYakDefault animation SCINDEX record.
    animation_rows = load_json(catalog_root / "scindex-catalog/csv__animations_logic/rows/part-0001.json")
    animation_row = animation_rows["rows"][452]
    animation_record = audit.get("threeD", {}).get("animationLogicSource", {})
    animation_refs = audit.get("threeD", {}).get("animationClipReferences", [])
    require({x.get("path") for x in animation_refs} == clip_names, "Saved animation source path set differs from the seven GLBs")
    animation_state_names = validate_animation_source_record(animation_row, clip_names, animation_record)
    for ref_item in animation_refs:
        require(ref_item.get("relationshipStatus") == "EXACT_GLB_PATH_TOKEN_IN_SAME_SCINDEX_ANIMATION_RECORD",
                f"Animation relationship is not marked as same-record exact: {ref_item.get('path')}")
        require(ref_item.get("sourceAnimationGlobalId") == "5000452"
                and ref_item.get("sourceAnimationRowIndex") == 452
                and ref_item.get("sourceAnimationIndex") == 4508,
                f"Animation source identity mismatch: {ref_item.get('path')}")
        require(set(ref_item.get("sourceStateNamesPresent", [])) == animation_state_names,
                f"Animation state inventory mismatch: {ref_item.get('path')}")
    for name in clip_names:
        model = yak_models[name]
        manifest_item = model_manifest[name]
        require(model["decodeStatus"] == "DECODED_METADATA" and model["integrityStatus"] == "VERIFIED",
                f"Animation GLB metadata/integrity is not verified: {name}")
        require(model["metadata"]["odin"]["status"] == "VALID" and model["metadata"]["odin"]["animationPresent"] is True,
                f"Animation metadata is not valid/present: {name}")
        require(manifest_item["sha256"] == model["actualSha256"] and manifest_item["size_bytes"] == model["actualSizeBytes"],
                f"Animation manifest mismatch: {name}")
        verify_binary(catalog_root, "3d-assets/" + model["storedPath"], model["actualSizeBytes"], model["actualSha256"], "Yak animation candidate")
    validate_animation_runtime_evidence(audit)
    for name in lod_names:
        model = yak_models[name]
        require(model["decodeStatus"] == "DECODED_METADATA" and model["integrityStatus"] == "VERIFIED",
                f"LOD metadata/integrity is not verified: {name}")
        verify_binary(catalog_root, "3d-assets/" + model["storedPath"], model["actualSizeBytes"], model["actualSha256"], "Yak LOD candidate")

    scdb_meta = load_json(catalog_root / "assets-scdb/tables/meta/part-0007.json")
    validate_geometry_lod_family(
        audit, scdb_meta.get("rows", []), three_d_manifest.get("assets", []), odin.get("models", [])
    )

    # Exact SCINDEX sound rows now join by full source path to the audio manifest and stored binaries.
    audio_manifest = load_json(catalog_root / "media-assets/attachments-manifest.json")
    yak_audio = [item for item in audio_manifest.get("assets", [])
                 if item["asset_path"] in {
                     "sfx/clash_pet_yak_atk_01.ogg",
                     "sfx/clash_pet_yak_dep_01.ogg",
                     "sfx/clash_pet_yak_die_01.ogg",
                 }]
    require(len(yak_audio) == 3, "Expected exactly three stored Yak-named audio binaries")
    sound_links = load_json(catalog_root / "assetdata-links/tables/sound/part-0001.json")
    sound_rows = [row for row in sound_links.get("records", [])
                  if row.get("source_path") in {item["asset_path"] for item in yak_audio}]
    require(len(sound_rows) == 3, "Expected exactly three matching SCINDEX sound rows")
    for item in yak_audio:
        verify_binary(catalog_root, item["stored_path"], item["size_bytes"], item["sha256"], "Yak audio binary")
        row = next((x for x in sound_rows if x.get("source_path") == item["asset_path"]), None)
        require(row is not None, f"Missing exact SCINDEX sound row for {item['asset_path']}")
        candidate = next((x for x in audit["audioCandidates"]["assets"] if x.get("path") == item["asset_path"]), None)
        require(candidate is not None, f"Audit JSON missing sound evidence for {item['asset_path']}")
        validate_sound_assetdata_join(row, candidate)
        payload = row["payload_reference"]
        verify_binary_slice(catalog_root, payload["binary_source"], payload["payload_offset"],
                            payload["payload_size"], payload["payload_sha256"], "Yak SCINDEX sound payload")

    # The canonical crosswalk deliberately keeps the five direct skin links unapproved.
    crosswalk = load_json(crosswalk_path)
    yak_skin = next(x for x in crosswalk.get("items", []) if x.get("globalId") == "52000082")
    require(yak_skin.get("name") == "PetYakDefault", "Crosswalk skin identity mismatch")
    require(len(yak_skin.get("candidateLinks", [])) == 5, "Expected five direct Skin visual candidates")
    require(all(x.get("mappingStatus") == "NOT_VERIFIED" for x in yak_skin["candidateLinks"]),
            "A Skin visual candidate was unexpectedly approved")

    animation_index = load_json(catalog_root / "scindex-catalog/csv__animations_logic/global-id-index/part-0001.json")
    animation_record = next(x for x in animation_index["entries"] if x.get("name") == "PetYakDefault")
    require(animation_record.get("global_id") == "5000452", "Animation logic SCINDEX record changed unexpectedly")
    require(animation_record.get("global_id") != skin_row.get("GlobalID"),
            "Animation logic GlobalID must remain separate from the Skin GlobalID")

    return {
        "status": "PASS",
        "petLevels": len(expected_levels),
        "petDirectGlobalId": None,
        "defaultSkinGlobalId": skin_row["GlobalID"],
        "directSkin3DLinks": len(linked_3d),
        "skinIconLinks": 1,
        "petExactSwfExports": len(actual_pet_exports),
        "collectionExactSwfExports": len(actual_collection_exports),
        "animationClipSourceLinks": len(clip_names),
        "lodCandidates": len(lod_names),
        "audioCandidates": len(yak_audio),
        "unapprovedSkinCandidates": len(yak_skin["candidateLinks"]),
        "visualMappingsApproved": False,
        "notes": [
            "All tested stored binaries match their catalog size/SHA-256.",
            "Pet and Skin GlobalID namespaces remain separate.",
            "Seven animation GLB paths are exact tokens in the PetYakDefault animations_logic SCINDEX record; two LOD variants remain candidates.",
            "Audio paths now have exact SCINDEX-to-asset-map-to-binary joins; association to effect-name fields remains unresolved.",
            "2D exports remain UNMAPPED_NEEDS_REVIEW; no artwork/runtime approval was created."
        ]
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-root", type=Path, default=Path("data/generated/19.32.2"))
    parser.add_argument("--audit-file", type=Path, default=Path("data/generated/19.32.2/entity-audits/pet-yak.json"))
    parser.add_argument("--crosswalk-file", type=Path, default=Path("data/generated/19.32.2/visual-crosswalk-items/part-0005.json"))
    args = parser.parse_args()
    try:
        result = validate_catalog(args.catalog_root.resolve(), args.audit_file.resolve(), args.crosswalk_file.resolve())
    except (AuditError, KeyError, StopIteration, TypeError) as exc:
        raise SystemExit(f"Pet Yak audit validation failed: {exc}") from exc
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
