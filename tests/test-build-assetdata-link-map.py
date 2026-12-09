import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build-assetdata-link-map.py"
UUID = "4b18244b-4080-fcdd-00cb-8a4990dfdfd8"


def write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def source_row(table, row_index, key_index, key_hex, path=None, metadata=None):
    return {
        "table_name": table,
        "table_row_index": row_index,
        "key_index": key_index,
        "key_hex": key_hex,
        "path": path,
        "checksum_u64": str(row_index + 10),
        "payload_offset": 100 + row_index,
        "payload_size": 40,
        "payload_sha256": "a" * 64,
        "blocks": [{"block_index": 0, "offset": 104 + row_index, "size": 36, "padding_size": 0}],
        "decoded_metadata": metadata,
    }


class AssetdataLinkMapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        ad = self.root / "scindex-catalog" / "data__assetdata.multitable"

        tables = {
            "swf": [source_row("swf", 0, 0, "4b18244b" + "1" * 24, "sc/buildings.sc")],
            "movie-clip": [source_row(
                "movie-clip", 0, 1, "a" * 32, metadata={
                    "decode_status": "decoded_fields",
                    "swf_value_index": 0,
                    "swf_path": "sc/buildings.sc",
                    "export_name": "cannon_level_1",
                }
            )],
            "sound": [
                source_row("sound", 0, 2, "b" * 32, "sfx/attack.ogg"),
                source_row("sound", 1, 3, "c" * 32, "sfx/missing.ogg"),
            ],
            "swf-texture": [source_row("swf-texture", 0, 4, "d" * 32)],
        }
        manifest_tables = []
        for table_name, rows in tables.items():
            rel = f"tables/{table_name}/part-0001.json"
            write_json(ad / rel, {
                "table_name": table_name,
                "row_count": len(rows),
                "rows": rows,
            })
            manifest_tables.append({
                "table_name": table_name,
                "row_count": len(rows),
                "chunks": [{"path": rel, "row_count": len(rows)}],
            })

        values_rel = "values/part-0001.json"
        write_json(ad / values_rel, {
            "value_count": 1,
            "values": [{"value_index": 0, "value_hex": "4b18244b" + "2" * 24, "path": "sc/buildings.sc"}],
        })
        write_json(ad / "manifest.json", {
            "source_file": "data/assetdata.scindex",
            "binary_source": "binary-indexes/data__assetdata.scindex.bin",
            "binary_sha256": "e" * 64,
            "value_count": 1,
            "value_chunks": [{"path": values_rel, "value_count": 1}],
            "tables": manifest_tables,
        })

        write_json(self.root / "assets-scdb" / "tables-manifest.json", {
            "tables": [{
                "name": "meta",
                "row_chunks": [{"path": "assets-scdb/tables/meta/part-0001.json", "row_count": 1}],
            }],
        })
        write_json(self.root / "assets-scdb" / "tables" / "meta" / "part-0001.json", {
            "rows": [{
                "_row_index": 599,
                "path": "sc/buildings",
                "assetFilename": "sc/buildings.sc",
                "assetType": "SWF",
                "shortid": None,
                "uuid": UUID,
            }],
        })

        asset_records = [
            {
                "asset_key": "uuid:" + UUID,
                "source": "assets.scdb",
                "source_table": "meta",
                "source_row_index": 599,
                "asset_path": "sc/buildings",
                "asset_filename": "sc/buildings.sc",
                "asset_type": "SWF",
                "short_id": None,
                "uuid": UUID,
                "present_in_apk": True,
                "stored_in_repository": True,
                "storage_path": "attachment-assets/files/sc/buildings.sc",
                "sha256": "f" * 64,
            },
            {
                "asset_key": "apk-path:sfx/attack.ogg",
                "source": "apk-inventory",
                "source_table": "apk-path",
                "source_row_index": 1,
                "asset_filename": "sfx/attack.ogg",
                "present_in_apk": True,
                "stored_in_repository": True,
                "storage_path": "media-assets/files/sfx/attack.ogg",
                "sha256": "9" * 64,
            },
        ]
        write_json(self.root / "asset-map" / "asset-key-index.json", {
            "record_count": 2,
            "items": {
                "uuid:" + UUID: {"chunk_path": "assets/part-0001.json", "record_index": 0},
                "apk-path:sfx/attack.ogg": {"chunk_path": "assets/part-0001.json", "record_index": 1},
            },
        })
        write_json(self.root / "asset-map" / "assets" / "part-0001.json", {
            "assets": asset_records,
        })

    def tearDown(self):
        self.temp.cleanup()

    def build(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.root)],
            capture_output=True,
            check=False,
            text=True,
        )

    def read_rows(self, table):
        path = self.root / "assetdata-links" / "tables" / table / "part-0001.json"
        return json.loads(path.read_text(encoding="utf-8"))["records"]

    def test_exact_swf_to_scdb_to_asset_map_join(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        row = self.read_rows("swf")[0]
        self.assertEqual(row["link"]["mapping_status"], "matched_exact")
        self.assertEqual(row["link"]["assets_scdb"]["uuid"], UUID)
        self.assertEqual(
            row["link"]["asset_map"]["storage_path"],
            "attachment-assets/files/sc/buildings.sc",
        )
        self.assertEqual(row["link"]["asset_map"]["sha256"], "f" * 64)

    def test_movie_clip_export_resolves_through_swf_path(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        row = self.read_rows("movie-clip")[0]
        self.assertEqual(row["export_name"], "cannon_level_1")
        self.assertEqual(row["swf_path"], "sc/buildings.sc")
        self.assertEqual(row["swf_asset"]["mapping_status"], "matched_exact")
        self.assertEqual(row["swf_asset"]["asset_map"]["uuid"], UUID)

    def test_sound_uses_exact_apk_path_key_and_keeps_unmatched(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = self.read_rows("sound")
        self.assertEqual(rows[0]["link"]["mapping_status"], "matched_exact")
        self.assertEqual(
            rows[0]["link"]["asset_map"]["storage_path"],
            "media-assets/files/sfx/attack.ogg",
        )
        self.assertEqual(rows[1]["link"]["mapping_status"], "not_in_asset_map")
        self.assertIsNone(rows[1]["link"]["asset_map"])

    def test_texture_key_stays_opaque_without_exact_join(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        row = self.read_rows("swf-texture")[0]
        self.assertEqual(row["key_type"], "opaque_128_bit_key")
        self.assertEqual(row["mapping_status"], "opaque_unmapped")
        self.assertEqual(row["source_key_hex"], "d" * 32)

    def test_manifest_reports_all_source_rows(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = json.loads(
            (self.root / "assetdata-links" / "manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["record_count"], 5)
        stats = {table["table_name"]: table["counts"] for table in manifest["tables"]}
        self.assertEqual(stats["swf"]["matched_exact"], 1)
        self.assertEqual(stats["swf"]["stored_in_repository"], 1)
        self.assertEqual(stats["swf"]["present_in_apk"], 1)
        self.assertEqual(stats["movie-clip"]["stored_bundle_binary"], 1)
        self.assertEqual(stats["sound"]["matched_exact"], 1)
        self.assertEqual(stats["sound"]["not_in_asset_map"], 1)
        self.assertEqual(stats["swf-texture"]["opaque_unmapped"], 1)


if __name__ == "__main__":
    unittest.main()
