import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "scripts"
    / "resolve-unique-movie-clip-exports.py"
)


class ResolveUniqueMovieClipExportsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "19.32.2"
        self.root.mkdir()
        (self.root / "tables" / "logic").mkdir(parents=True)
        (self.root / "asset-map" / "references").mkdir(parents=True)
        (self.root / "asset-map" / "game-entities").mkdir(parents=True)
        (self.root / "asset-map" / "by-global-id").mkdir(parents=True)
        (self.root / "assetdata-links" / "tables" / "movie-clip").mkdir(parents=True)
        (self.root / "attachment-assets" / "files" / "sc").mkdir(parents=True)

        raw_rows = [
            {"_row_index": 1, "Name": "Unique", "GlobalID": "1",
             "OverrideSWF": "", "ExportName": "unique_export"},
            {"_row_index": 2, "Name": "Town Hall", "GlobalID": "2",
             "OverrideSWF": "", "ExportName": "townhall_base"},
            {"_row_index": 3, "Name": "Conflict", "GlobalID": "3",
             "OverrideSWF": "sc/wrong.sc", "ExportName": "unique_export"},
            {"_row_index": 4, "Name": "Direct", "GlobalID": "4",
             "OverrideSWF": "sc/ui.sc", "ExportName": "unique_export"},
            {"_row_index": 5, "Name": "", "GlobalID": "",
             "OverrideSWF": "", "ExportName": "unique_export"},
        ]
        (self.root / "tables" / "logic" / "special_abilities.json").write_text(
            json.dumps({"table": "logic/special_abilities",
                        "source_file": "logic/special_abilities.csv",
                        "rows": raw_rows}),
            encoding="utf-8",
        )

        self.asset_data = {
            "sc/ui.sc": b"ui container bytes",
            "sc/buildings.sc": b"buildings container bytes",
            "sc/building_bases.sc": b"builder base container bytes",
        }
        assets = {}
        for path, content in self.asset_data.items():
            target = self.root / "attachment-assets" / "files" / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            assets[path] = {
                "asset_key": "uuid:" + {
                    "sc/ui.sc": "uuid-ui",
                    "sc/buildings.sc": "uuid-buildings",
                    "sc/building_bases.sc": "uuid-builder",
                }[path],
                "asset_filename": path,
                "uuid": {
                    "sc/ui.sc": "uuid-ui",
                    "sc/buildings.sc": "uuid-buildings",
                    "sc/building_bases.sc": "uuid-builder",
                }[path],
                "stored_in_repository": True,
                "storage_path": "attachment-assets/files/" + path,
                "sha256": hashlib.sha256(content).hexdigest(),
            }

        def movie_clip(export_name, path, row_index):
            return {
                "export_name": export_name,
                "swf_path": path,
                "source_row_index": row_index,
                "swf_asset": {"asset_map": assets[path]},
            }

        movie_records = [
            movie_clip("unique_export", "sc/ui.sc", 10),
            movie_clip("townhall_base", "sc/buildings.sc", 20),
            movie_clip("townhall_base", "sc/building_bases.sc", 21),
        ]
        movie_chunk = self.root / "assetdata-links" / "tables" / "movie-clip" / "part-0001.json"
        movie_chunk.write_text(json.dumps({
            "record_count": len(movie_records), "records": movie_records
        }), encoding="utf-8")
        (self.root / "assetdata-links" / "manifest.json").write_text(json.dumps({
            "tables": [{
                "table_name": "movie-clip",
                "record_count": len(movie_records),
                "chunks": [{
                    "path": "tables/movie-clip/part-0001.json",
                    "record_count": len(movie_records)
                }]
            }]
        }), encoding="utf-8")

        def reference(row, entity_name=None):
            return {
                "field": "ExportName",
                "value": row["ExportName"],
                "relation": "asset_export_or_file_stem",
                "match_method": None,
                "asset_keys": [],
                "matched_asset_filenames": [],
                "export_name": row["ExportName"],
                "status": "unresolved",
                "table": "logic/special_abilities",
                "source_file": "logic/special_abilities.csv",
                "source_row_index": row["_row_index"],
                "global_id": row.get("GlobalID") or ("4" if row["_row_index"] == 5 else None),
                "entity_name": row["Name"] or entity_name,
                "text_id": None,
            }

        refs = [
            reference(raw_rows[0]),
            reference(raw_rows[1]),
            reference(raw_rows[2]),
            reference(raw_rows[3]),
            reference(raw_rows[4], "Direct"),
        ]
        (self.root / "asset-map" / "references" / "part-0001.json").write_text(
            json.dumps({"first_record_index": 0, "record_count": len(refs),
                        "references": refs}),
            encoding="utf-8",
        )

        def entity(row, ref):
            return {
                "entity_key": "logic/special_abilities:" + str(row["_row_index"]),
                "table": "logic/special_abilities",
                "source_file": "logic/special_abilities.csv",
                "source_row_index": row["_row_index"],
                "global_id": ref.get("global_id"),
                "name": ref.get("entity_name"),
                "text_id": None,
                "info_text_id": None,
                "asset_references": [ref],
            }

        entities = [entity(row, ref) for row, ref in zip(raw_rows, refs)]
        (self.root / "asset-map" / "game-entities" / "part-0001.json").write_text(
            json.dumps({"first_record_index": 0, "record_count": len(entities),
                        "entities": entities}),
            encoding="utf-8",
        )

        gid_items = []
        for gid in ("1", "2", "3", "4"):
            grouped = [
                entity(row, ref) for row, ref in zip(raw_rows, refs)
                if str(ref.get("global_id")) == gid
            ]
            gid_items.append({"global_id": gid, "entities": grouped})
        (self.root / "asset-map" / "by-global-id" / "part-0001.json").write_text(
            json.dumps({"first_record_index": 0, "record_count": len(gid_items),
                        "items": gid_items}),
            encoding="utf-8",
        )

        (self.root / "asset-map" / "mapping-rules.json").write_text(json.dumps({
            "identifier_policy": {},
            "matching_policy": ["Original exact rules only."]
        }), encoding="utf-8")
        chunks = {
            "references": [{"path": "references/part-0001.json", "record_count": len(refs)}],
            "game_entities": [{"path": "game-entities/part-0001.json",
                               "record_count": len(entities)}],
            "by_global_id": [{"path": "by-global-id/part-0001.json",
                              "record_count": len(gid_items)}],
        }
        (self.root / "asset-map" / "manifest.json").write_text(json.dumps({
            "game_data_version": "19.32.2",
            "source_apk_build_version": "19.32.4",
            "source_apk_sha256": "a" * 64,
            "game_asset_reference_count": len(refs),
            "game_asset_reference_matched_count": 0,
            "game_asset_reference_unresolved_count": len(refs),
            "status": "generated_with_unresolved_references",
            "chunks": chunks,
        }), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--version-root", str(self.root)],
            check=False, capture_output=True, text=True,
        )

    def read_json(self, relative):
        return json.loads((self.root / relative).read_text(encoding="utf-8"))

    def test_resolves_only_unique_exact_exports_and_syncs_all_indexes(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["resolvedByUniqueMovieClipExport"], 3)
        self.assertEqual(summary["remainingUnresolved"], 2)
        self.assertEqual(summary["gameEntityCopiesUpdated"], 3)
        self.assertEqual(summary["byGlobalIdCopiesUpdated"], 3)

        manifest = self.read_json("asset-map/manifest.json")
        self.assertEqual(manifest["game_asset_reference_matched_count"], 3)
        self.assertEqual(manifest["game_asset_reference_unresolved_count"], 2)

        refs = self.read_json("asset-map/references/part-0001.json")["references"]
        status_by_row = {ref["source_row_index"]: ref for ref in refs}
        for row in (1, 4, 5):
            ref = status_by_row[row]
            self.assertEqual(ref["status"], "matched")
            self.assertEqual(ref["match_method"], "unique_exact_movie_clip_export_name")
            self.assertEqual(ref["container_reference"], "sc/ui.sc")
            self.assertEqual(ref["asset_keys"], ["uuid:uuid-ui"])
        for row in (2, 3):
            self.assertEqual(status_by_row[row]["status"], "unresolved")

        entities = self.read_json("asset-map/game-entities/part-0001.json")["entities"]
        entity_status = {e["source_row_index"]: e["asset_references"][0]["status"]
                         for e in entities}
        self.assertEqual(entity_status, {1: "matched", 2: "unresolved", 3: "unresolved",
                                         4: "matched", 5: "matched"})

        gid_items = self.read_json("asset-map/by-global-id/part-0001.json")["items"]
        gid_status = {
            (item["global_id"], entity["source_row_index"]):
            entity["asset_references"][0]["status"]
            for item in gid_items for entity in item["entities"]
        }
        self.assertEqual(gid_status[("1", 1)], "matched")
        self.assertEqual(gid_status[("2", 2)], "unresolved")
        self.assertEqual(gid_status[("3", 3)], "unresolved")
        self.assertEqual(gid_status[("4", 4)], "matched")
        self.assertEqual(gid_status[("4", 5)], "matched")

        rules = self.read_json("asset-map/mapping-rules.json")
        self.assertEqual(
            rules["movie_clip_export_resolution_policy"]["method"],
            "unique_exact_movie_clip_export_name",
        )

    def test_ambiguous_export_stays_unresolved_and_is_reported(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        report = self.read_json("asset-map/movie-clip-export-resolution.json")
        ambiguous = [r for r in report["unresolvedCandidates"]
                     if r["value"] == "townhall_base"]
        self.assertEqual(len(ambiguous), 1)
        self.assertEqual(ambiguous[0]["candidateStatus"],
                         "ambiguous_or_missing_movie_clip_export")

    def test_second_run_is_idempotent(self):
        first = self.run_cli()
        self.assertEqual(first.returncode, 0, first.stderr)
        second = self.run_cli()
        self.assertEqual(second.returncode, 0, second.stderr)
        summary = json.loads(second.stdout)
        self.assertEqual(summary["resolvedByUniqueMovieClipExport"], 0)
        self.assertEqual(summary["remainingUnresolved"], 2)
        manifest = self.read_json("asset-map/manifest.json")
        self.assertEqual(manifest["game_asset_reference_matched_count"], 3)
        self.assertEqual(manifest["game_asset_reference_unresolved_count"], 2)

    def test_fails_when_source_export_value_does_not_match_raw_csv(self):
        path = self.root / "tables" / "logic" / "special_abilities.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["rows"][0]["ExportName"] = "wrong"
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Export source value mismatch", result.stderr)


if __name__ == "__main__":
    unittest.main()
