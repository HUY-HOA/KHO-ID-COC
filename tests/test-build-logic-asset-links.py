import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "build_logic_asset_links",
    Path(__file__).resolve().parents[1] / "scripts" / "build-logic-asset-links.py",
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build-logic-asset-links.py"


def write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def asset_map_record(key, filename, uuid, storage, asset_type):
    return {
        "asset_key": key,
        "source": "assets.scdb",
        "source_table": "meta",
        "source_row_index": 1,
        "asset_path": filename.rsplit(".", 1)[0],
        "asset_filename": filename,
        "asset_type": asset_type,
        "short_id": None,
        "uuid": uuid,
        "present_in_apk": True,
        "stored_in_repository": True,
        "storage_path": storage,
        "sha256": "a" * 64,
    }


class BuildLogicAssetLinksTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        write_json(self.root / "id-index" / "manifest.json", {
            "tables": [{
                "table": "logic/buildings",
                "record_count": 2,
                "source_file": "logic/buildings.csv",
            }],
        })

        logic_rows = [
            {
                "_row_index": 3,
                "Name": "Cannon",
                "GlobalID": "1000010",
                "BuildingLevel": "1",
                "TID": "TID_BUILDING_CANNON",
                "InfoTID": "TID_CANNON_INFO",
                "SWF": "sc/buildings.sc",
                "ExportName": "cannon_level_1",
                "Geometry": "sc3d/cannon_geo.glb",
            },
            {
                "_row_index": 4,
                "Name": "",
                "GlobalID": "",
                "BuildingLevel": "2",
                "TID": "",
                "InfoTID": "",
                "SWF": "",
                "ExportName": "cannon_level_2",
                "Geometry": "sc3d/cannon_geo.glb",
            },
        ]
        write_json(self.root / "tables" / "logic" / "buildings.json", {
            "source_file": "logic/buildings.csv",
            "headers": [
                "Name", "GlobalID", "BuildingLevel", "TID", "InfoTID",
                "SWF", "ExportName", "Geometry",
            ],
            "rows": logic_rows,
        })

        write_json(self.root / "assets-scdb" / "tables-manifest.json", {
            "tables": [{
                "name": "meta",
                "row_chunks": [{
                    "path": "assets-scdb/tables/meta/part-0001.json",
                    "row_count": 2,
                }],
            }],
        })
        meta_rows = [
            {
                "_row_index": 1, "path": "sc/buildings", "assetFilename": "sc/buildings.sc",
                "assetType": "SWF", "shortid": None, "uuid": "11111111-1111-1111-1111-111111111111",
            },
            {
                "_row_index": 2, "path": "sc3d/cannon_geo", "assetFilename": "sc3d/cannon_geo.glb",
                "assetType": "SCW", "shortid": None, "uuid": "22222222-2222-2222-2222-222222222222",
            },
        ]
        write_json(self.root / "assets-scdb" / "tables" / "meta" / "part-0001.json", {
            "rows": meta_rows,
        })

        asset_records = [
            asset_map_record(
                "uuid:11111111-1111-1111-1111-111111111111",
                "sc/buildings.sc", "11111111-1111-1111-1111-111111111111",
                "attachment-assets/files/sc/buildings.sc", "SWF",
            ),
            asset_map_record(
                "uuid:22222222-2222-2222-2222-222222222222",
                "sc3d/cannon_geo.glb", "22222222-2222-2222-2222-222222222222",
                "3d-assets/files/sc3d/cannon_geo.glb", "SCW",
            ),
        ]
        write_json(self.root / "asset-map" / "asset-key-index.json", {
            "items": {
                x["asset_key"]: {"chunk_path": "assets/part-0001.json", "record_index": i}
                for i, x in enumerate(asset_records)
            },
        })
        write_json(self.root / "asset-map" / "assets" / "part-0001.json", {
            "assets": asset_records,
        })

        link_records = [
            {
                "source_table": "movie-clip",
                "source_row_index": i,
                "source_key_hex": f"{i:032x}",
                "swf_path": "sc/buildings.sc",
                "export_name": f"cannon_level_{i + 1}",
                "swf_asset": {
                    "mapping_status": "matched_exact",
                    "assets_scdb": {"uuid": "11111111-1111-1111-1111-111111111111"},
                    "asset_map": asset_records[0],
                },
            }
            for i in range(2)
        ]
        write_json(self.root / "assetdata-links" / "manifest.json", {
            "tables": [{
                "table_name": "movie-clip",
                "chunks": [{
                    "path": "tables/movie-clip/part-0001.json",
                    "record_count": 2,
                }],
            }],
        })
        write_json(self.root / "assetdata-links" / "tables" / "movie-clip" / "part-0001.json", {
            "records": link_records,
        })

    def tearDown(self):
        self.temp.cleanup()

    def build(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.root)],
            check=False, capture_output=True, text=True,
        )

    def rows(self):
        path = self.root / "logic-asset-links" / "tables" / "logic_buildings" / "part-0001.json"
        return json.loads(path.read_text(encoding="utf-8"))["records"]

    def test_bigpicture_swf_includes_same_row_ability_big_picture_export(self):
        headers = ["BigPictureExportName", "AbilityBigPictureExportName"]
        self.assertEqual(
            MODULE.export_fields_for_swf("BigPictureSWF", headers),
            ["BigPictureExportName", "AbilityBigPictureExportName"],
        )

        movie_clip_index = {
            ("sc/info_warden.sc", "unit_warden_big"): [{
                "source_table": "movie-clip",
                "source_row_index": 101,
                "source_key_hex": "1" * 32,
                "swf_asset": {"asset_map": {"stored_in_repository": True}},
            }]
        }
        aggregate = defaultdict(int)
        refs = MODULE.resolve_movie_exports(
            "sc/info_warden.sc",
            {
                "BigPictureExportName": "unit_warden_big",
                "AbilityBigPictureExportName": "unit_warden_ability_big",
            },
            "BigPictureSWF",
            headers,
            movie_clip_index,
            aggregate,
        )
        self.assertEqual(
            [(row["export_field"], row["export_name"], row["mapping_status"]) for row in refs],
            [
                ("BigPictureExportName", "unit_warden_big", "matched_exact"),
                ("AbilityBigPictureExportName", "unit_warden_ability_big", "export_not_found_exact"),
            ],
        )

    def test_exact_swf_export_and_glb_asset_path(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = self.rows()
        row = rows[0]
        swf_ref = next(x for x in row["asset_references"] if x["source_field"] == "SWF")
        self.assertEqual(swf_ref["asset_path_resolution"]["mapping_status"], "matched_exact")
        self.assertEqual(swf_ref["movie_clip_exports"][0]["mapping_status"], "matched_exact")
        self.assertEqual(swf_ref["movie_clip_exports"][0]["export_name"], "cannon_level_1")

        geometry = next(x for x in row["asset_references"] if x["source_field"] == "Geometry")
        self.assertEqual(geometry["asset_path_resolution"]["mapping_status"], "matched_exact")
        self.assertEqual(
            geometry["asset_path_resolution"]["asset_map"]["storage_path"],
            "3d-assets/files/sc3d/cannon_geo.glb",
        )

    def test_continuation_rows_do_not_claim_verified_global_id(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = self.rows()
        continuation = rows[1]
        self.assertEqual(continuation["identity_context"]["status"], "continuation_row_candidate")
        self.assertEqual(
            continuation["identity_context"]["anchor"]["global_id"],
            "1000010",
        )
        self.assertEqual(continuation["raw_entity_fields"]["GlobalID"], "")
        inherited = next(
            x for x in continuation["asset_references"] if x["source_field"] == "SWF"
        )
        self.assertEqual(inherited["reference_origin"], "continuation_row_path_candidate")
        self.assertEqual(inherited["path_origin_source_row_index"], 3)
        self.assertEqual(inherited["movie_clip_exports"][0]["mapping_status"], "matched_exact")
        self.assertEqual(inherited["movie_clip_exports"][0]["export_name"], "cannon_level_2")

    def test_manifest_counts_source_rows_and_references(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = json.loads(
            (self.root / "logic-asset-links" / "manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["source_rows_scanned"], 2)
        self.assertEqual(manifest["rows_with_asset_references"], 2)
        self.assertEqual(manifest["asset_reference_count"], 4)
        self.assertEqual(manifest["reference_status_counts"]["swf_export_matched_exact"], 2)


if __name__ == "__main__":
    unittest.main()
