import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit-sound-reference-availability.py"
SPEC = importlib.util.spec_from_file_location("sound_audit", SCRIPT)
sound_audit = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(sound_audit)


def write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def audio_record(root: Path, rel: str, stored: str, category="audio"):
    payload = (root / stored)
    payload.parent.mkdir(parents=True, exist_ok=True)
    payload.write_bytes(b"test-audio:" + rel.encode("utf-8"))
    data = payload.read_bytes()
    return {
        "asset_path": rel,
        "asset_filename": rel,
        "stored_path": stored,
        "extension": Path(rel).suffix,
        "category": category,
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


class SoundReferenceAvailabilityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        media_asset = audio_record(
            self.root,
            "sfx/known.ogg",
            "media-assets/files/sfx/known.ogg",
        )
        extra_registry_audio = audio_record(
            self.root,
            "music/extra.mp3",
            "registry-assets/files/music/extra.mp3",
        )
        write_json(
            self.root / "assetdata-links" / "manifest.json",
            {
                "game_data_version": "test",
                "tables": [{
                    "table_name": "sound",
                    "record_count": 3,
                    "counts": {"matched_exact": 1, "not_in_asset_map": 2},
                    "chunks": [{"path": "tables/sound/part-0001.json", "record_count": 3}],
                }],
            },
        )
        rows = [
            {
                "source_row_index": 0,
                "source_path": "sfx/known.ogg",
                "source_key_hex": "01" * 16,
                "link": {
                    "mapping_status": "matched_exact",
                    "asset_map": {
                        "asset_key": "apk-path:sfx/known.ogg",
                        "asset_path": "sfx/known.ogg",
                        "present_in_apk": True,
                        "stored_in_repository": True,
                        "storage_path": media_asset["stored_path"],
                        "sha256": media_asset["sha256"],
                    },
                },
            },
            {
                "source_row_index": 1,
                "source_path": "sfx/not_in_apk.ogg",
                "source_key_hex": "02" * 16,
                "link": {"mapping_status": "not_in_asset_map"},
            },
            {
                "source_row_index": 2,
                "source_path": "music/extra.mp3",
                "source_key_hex": "03" * 16,
                "link": {"mapping_status": "not_in_asset_map"},
            },
        ]
        write_json(
            self.root / "assetdata-links" / "tables" / "sound" / "part-0001.json",
            {"records": rows},
        )
        write_json(
            self.root / "media-assets" / "attachments-manifest.json",
            {"assets": [media_asset]},
        )
        write_json(
            self.root / "registry-assets" / "manifest.json",
            {"files": [extra_registry_audio]},
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_exact_path_match_and_missing_path_are_separated(self):
        report = sound_audit.build_report(self.root)
        counts = report["counts"]
        self.assertEqual(counts["sound_table_records"], 3)
        self.assertEqual(counts["matched_exact_to_stored_audio_file"], 1)
        self.assertEqual(counts["no_exact_file_in_supplied_apk_audio_inventories"], 1)
        self.assertEqual(counts["exact_file_exists_but_asset_map_join_needs_review"], 1)
        self.assertEqual(counts["media_audio_files"], 1)
        self.assertEqual(counts["registry_audio_files"], 1)
        self.assertEqual(counts["inventory_integrity_errors"], 0)
        self.assertEqual(counts["inventory_files_missing"], 0)

    def test_case_sensitive_exact_matching_does_not_use_basename(self):
        report = sound_audit.build_report(self.root)
        missing = report["missing_path_examples"]
        self.assertEqual(missing[0]["source_path"], "sfx/not_in_apk.ogg")
        self.assertEqual(
            missing[0]["status"],
            "no_exact_file_in_supplied_apk_audio_inventories",
        )

    def test_unsafe_manifest_storage_path_is_rejected(self):
        from copy import deepcopy
        original = json.loads(
            (self.root / "media-assets" / "attachments-manifest.json").read_text()
        )
        broken = deepcopy(original)
        broken["assets"][0]["stored_path"] = "../outside.ogg"
        write_json(self.root / "media-assets" / "attachments-manifest.json", broken)
        with self.assertRaises(ValueError):
            sound_audit.build_report(self.root)

    def test_manifest_count_mismatch_fails_closed(self):
        manifest_path = self.root / "assetdata-links" / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["tables"][0]["record_count"] = 99
        write_json(manifest_path, manifest)
        with self.assertRaises(SystemExit):
            sound_audit.build_report(self.root)


if __name__ == "__main__":
    unittest.main()
