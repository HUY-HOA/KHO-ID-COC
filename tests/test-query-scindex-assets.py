import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "query-scindex-assets.py"


class QueryScindexAssetsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        catalog = self.root / "scindex-catalog" / "data__assetdata.multitable"
        (catalog / "tables" / "movie-clip").mkdir(parents=True)
        (catalog / "tables" / "swf").mkdir(parents=True)
        self.rows = [
            {
                "table_name": "movie-clip",
                "table_row_index": 0,
                "key_hex": "0123456789abcdef0123456789abcdef",
                "path": None,
                "checksum_u64": "123",
                "payload_offset": 500,
                "payload_size": 60,
                "payload_sha256": "a" * 64,
                "blocks": [{"block_index": 0, "offset": 506, "size": 54, "padding_size": 0}],
                "decoded_metadata": {
                    "decode_status": "decoded_fields",
                    "swf_value_index": 1,
                    "swf_path": "sc/buildings.sc",
                    "export_name": "cannon_level_1",
                },
            },
            {
                "table_name": "swf",
                "table_row_index": 0,
                "key_hex": "fedcba9876543210fedcba9876543210",
                "path": "sc/buildings.sc",
                "checksum_u64": "456",
                "payload_offset": 700,
                "payload_size": 80,
                "payload_sha256": "b" * 64,
                "blocks": [],
                "decoded_metadata": None,
            },
        ]
        (catalog / "tables" / "movie-clip" / "part-0001.json").write_text(
            json.dumps({"table_name": "movie-clip", "row_count": 1, "rows": [self.rows[0]]}),
            encoding="utf-8",
        )
        (catalog / "tables" / "swf" / "part-0001.json").write_text(
            json.dumps({"table_name": "swf", "row_count": 1, "rows": [self.rows[1]]}),
            encoding="utf-8",
        )
        manifest = {
            "source_file": "data/assetdata.scindex",
            "binary_source": "binary-indexes/data__assetdata.scindex.bin",
            "binary_sha256": "c" * 64,
            "value_count": 2,
            "path_count": 1,
            "table_count": 2,
            "tables": [
                {"table_name": "movie-clip", "row_count": 1, "chunks": [
                    {"path": "scindex-catalog/data__assetdata.multitable/tables/movie-clip/part-0001.json", "row_count": 1}
                ]},
                {"table_name": "swf", "row_count": 1, "chunks": [
                    {"path": "scindex-catalog/data__assetdata.multitable/tables/swf/part-0001.json", "row_count": 1}
                ]},
            ],
        }
        catalog.joinpath("manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def run_query(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--version-root", str(self.root), *args],
            check=False, capture_output=True, text=True,
        )

    def test_table_list(self):
        result = self.run_query("--table-list")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["table_count"], 2)
        self.assertEqual(payload["tables"][0]["table_name"], "movie-clip")

    def test_path_query_finds_movie_clip_by_source_swf(self):
        result = self.run_query("--path", "sc/buildings.sc")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["matched_records"], 2)

    def test_export_name_query(self):
        result = self.run_query("--export-name", "cannon_level_1")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["matched_records"], 1)
        self.assertEqual(payload["returned_records"][0]["table_name"], "movie-clip")

    def test_exact_key_query(self):
        result = self.run_query("--key-hex", "0123456789abcdef0123456789abcdef")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["matched_records"], 1)
        self.assertEqual(payload["returned_records"][0]["key_hex"], "0123456789abcdef0123456789abcdef")

    def test_unknown_table_is_rejected(self):
        result = self.run_query("--table", "not-a-table")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unknown table", result.stderr)


if __name__ == "__main__":
    unittest.main()
