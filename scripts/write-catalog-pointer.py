#!/usr/bin/env python3
"""Write data/latest.json for the active generated catalog."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

if len(sys.argv) != 3:
    print("Usage: write-catalog-pointer.py <version-root> <output-json>")
    raise SystemExit(2)

root = Path(sys.argv[1])
output = Path(sys.argv[2])

def read(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except Exception as exc:
        raise SystemExit("Cannot parse " + str(path) + ": " + str(exc))

coverage = read(root / "coverage.json")
source = read(root / "source-manifest.json")
apk = read(root / "apk-assets" / "manifest.json")
asset_map = read(root / "asset-map" / "manifest.json")
two_d = read(root / "2d-assets" / "manifest.json")
three_d = read(root / "3d-assets" / "manifest.json")
attachments = read(root / "attachment-assets" / "manifest.json")
audio_attachments = read(root / "media-assets" / "attachments-manifest.json")
direct_media = read(root / "media-assets" / "manifest.json")
registry = read(root / "registry-assets" / "manifest.json")
support = read(root / "support-assets" / "manifest.json")
apk_resources = read(root / "apk-resource-assets" / "manifest.json")
structured_sources = read(root / "structured-source-assets" / "manifest.json")
fingerprint = read(root / "support-assets" / "fingerprint-summary.json")

source_info = apk.get("source", {})
payload = {
    "schema_version": 1,
    "updated_at_utc": datetime.now(timezone.utc).isoformat(),
    "active_catalog": {
        "game_data_version": root.name,
        "source_apk_build_version": apk.get("apk_build_version"),
        "source_apk_name": source_info.get("apk_name"),
        "source_apk_sha256": source_info.get("apk_sha256"),
        "source_apk_bytes": source_info.get("apk_size_bytes"),
        "coverage_status": coverage.get("status"),
        "paths": {
            "coverage": "coverage.json",
            "source_manifest": "source-manifest.json",
            "asset_map_manifest": "asset-map/manifest.json",
            "asset_map_rules": "asset-map/mapping-rules.json",
            "2d_manifest": "2d-assets/manifest.json",
            "3d_manifest": "3d-assets/manifest.json",
            "visual_attachments_manifest": "attachment-assets/manifest.json",
            "audio_attachments_manifest": "media-assets/attachments-manifest.json",
            "direct_media_manifest": "media-assets/manifest.json",
            "registered_assets_manifest": "registry-assets/manifest.json",
            "support_assets_manifest": "support-assets/manifest.json",
            "apk_resource_assets_manifest": "apk-resource-assets/manifest.json",
            "structured_source_assets_manifest": "structured-source-assets/manifest.json",
            "accounting_report": "apk-assets/accounting-report.json",
            "game_fingerprint": "support-assets/files/fingerprint.json",
            "game_fingerprint_summary": "support-assets/fingerprint-summary.json",
        },
        "counts": {
            "game_asset_references": asset_map.get("game_asset_reference_count", 0),
            "matched_asset_references": asset_map.get("game_asset_reference_matched_count", 0),
            "unresolved_asset_references": asset_map.get("game_asset_reference_unresolved_count", 0),
            "asset_records": asset_map.get("asset_records", 0),
            "stored_asset_records": asset_map.get("asset_records_stored_in_repository", 0),
            "2d_direct_files": two_d.get("asset_count", 0),
            "3d_direct_files": three_d.get("asset_count", 0),
            "visual_attachment_files": attachments.get("extracted_visual_asset_count", 0),
            "audio_attachment_files": audio_attachments.get("extracted_audio_asset_count", 0),
            "direct_media_files": direct_media.get("extracted_video_file_count", 0),
            "registered_extra_files": len(registry.get("files", [])),
            "support_asset_files": support.get("extracted_support_file_count", 0),
            "support_asset_bytes": support.get("extracted_payload_bytes", 0),
            "apk_resource_files": apk_resources.get("extracted_resource_file_count", 0),
            "apk_resource_bytes": apk_resources.get("extracted_payload_bytes", 0),
            "structured_source_files": structured_sources.get("stored_source_file_count", 0),
            "structured_source_bytes": structured_sources.get("stored_payload_bytes", 0),
            "game_fingerprint_file_count": fingerprint.get("file_count", 0),
            "apk_file_entries": apk.get("apk_file_entry_count", 0),
        },
    },
}
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(payload, ensure_ascii=False, indent=2))
