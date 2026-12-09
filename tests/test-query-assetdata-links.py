import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "query-assetdata-links.py"


class QueryAssetdataLinksTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        link_root = self.root / "assetdata-links"
        tables = {
            "movie-clip": [{
                "source_table": "movie-clip",
                "source_path": None,
                "swf_path": "sc/buildings.sc",
                "export_name": "cannon_level_1",
                "source_key_hex": "a" * 32,
                "swf_asset": {"asset_map": {
                    "uuid": "4b18244b-4080-fcdd-00cb-8a4990dfdfd8",
                    "storage_path": "attachment-assets/files/sc/buildings.sc",
                }},
            }],
            "sound": [{
                "source_table": "sound",
                "source_path": "sfx/attack.ogg",
                "source_key_hex": "b" * 32,
                "link": {"asset_map": {
                    "uuid": None,
                    "storage_path": "media-assets/files/sfx/attack.ogg",
                }},
            }],
        }
        manifest_tables = []
        for name, rows in tables.items():
            rel = f"tables/{name}/part-0001.json"
            path = link_root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"records": rows}), encoding="utf-8")
            manifest_tables.append({
                "table_name": name,
                "record_count": len(rows),
                "chunks": [{"path": rel, "record_count": len(rows)}],
            })
        (link_root / "manifest.json").write_text(
            json.dumps({"record_count": 2, "tables": manifest_tables}),
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def query(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--version-root", str(self.root), *args],
            check=False, capture_output=True, text=True,
        )

    def test_exact_export_name(self):
        result = self.query("--export-name", "cannon_level_1")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["matched_records"], 1)
        self.assertEqual(payload["returned_records"][0]["swf_path"], "sc/buildings.sc")

    def test_exact_swf_path(self):
        result = self.query("--swf-path", "sc/buildings.sc")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["matched_records"], 1)

    def test_exact_sound_path(self):
        result = self.query("--path", "sfx/attack.ogg")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["matched_records"], 1)

    def test_uuid_and_storage_path(self):
        result = self.query("--uuid", "4b18244b-4080-fcdd-00cb-8a4990dfdfd8")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["matched_records"], 1)
        result = self.query("--storage-path", "attachment-assets/files/sc/buildings.sc")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["matched_records"], 1)

    def test_limit_and_no_match(self):
        result = self.query("--search", "cannon", "--limit", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(len(payload["returned_records"]), 1)
        self.assertFalse(payload["truncated"])
        result = self.query("--export-name", "not-present")
        self.assertEqual(result.returncode, 1)


if __name__ == "__main__":
    unittest.main()
