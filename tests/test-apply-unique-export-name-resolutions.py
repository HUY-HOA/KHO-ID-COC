#!/usr/bin/env python3
"""Tests for synchronized, exact export-name reference resolution."""
from __future__ import annotations
import importlib.util, json, tempfile, unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "apply-unique-export-name-resolutions.py"
SPEC = importlib.util.spec_from_file_location("apply_unique_export_name_resolutions", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)
apply_resolutions = MODULE.apply_resolutions

def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")

class UniqueExportResolutionTests(unittest.TestCase):
    def fixture(self) -> Path:
        root=Path(tempfile.mkdtemp())/"19.32.2"
        unique={
            "status":"unresolved","table":"logic/items","source_file":"logic/items.csv",
            "source_row_index":3,"field":"IconExportName","value":"OnlyIcon","export_name":"OnlyIcon",
            "relation":"asset_export_or_file_stem","global_id":"123","entity_name":"Archer"
        }
        ambiguous={
            "status":"unresolved","table":"logic/items","source_file":"logic/items.csv",
            "source_row_index":4,"field":"OverrideExportNameBase","value":"SharedBase",
            "export_name":"SharedBase","relation":"asset_export_or_file_stem","global_id":"123","entity_name":"TownHall"
        }
        # A top-level reference chunk and its game-entity/GlobalID mirrors.
        write_json(root/"asset-map/manifest.json",{
            "game_asset_reference_count":2,"game_asset_reference_matched_count":0,
            "game_asset_reference_unresolved_count":2,"status":"generated_with_unresolved_references",
            "chunks":{
                "references":[{"path":"references/part-0001.json","record_count":2}],
                "game_entities":[{"path":"game-entities/part-0001.json","record_count":1}],
                "by_global_id":[{"path":"by-global-id/part-0001.json","record_count":1}]
            }})
        write_json(root/"asset-map/mapping-rules.json",{"matching_policy":["existing policy"]})
        write_json(root/"asset-map/references/part-0001.json",{"references":[unique,ambiguous]})
        entity={"entity_key":"logic/items:3","table":"logic/items","source_file":"logic/items.csv",
            "source_row_index":3,"global_id":"123","name":"Archer","asset_references":[unique]}
        write_json(root/"asset-map/game-entities/part-0001.json",{"entities":[entity]})
        write_json(root/"asset-map/by-global-id/part-0001.json",{"items":[{"global_id":"123","entities":[entity]}]})
        mc=[
            {"export_name":"OnlyIcon","swf_path":"sc/ui.sc","source_row_index":100,
             "source_key_index":200,"source_key_hex":"aa","path_evidence":{"value_index_path":"sc/ui.sc",
                "flatbuffer_swf_path":"sc/ui.sc","paths_match":True},
             "payload_reference":{"payload_sha256":"b"*64,"payload_offset":10,"payload_size":56},
             "swf_asset":{"mapping_status":"matched_exact","asset_map":{"asset_key":"uuid:u1",
                "asset_filename":"sc/ui.sc","uuid":"u1","asset_type":"SWF","stored_in_repository":True,
                "storage_path":"attachment-assets/files/sc/ui.sc","sha256":"c"*64}}},
            {"export_name":"SharedBase","swf_path":"sc/base_a.sc","source_row_index":101,
             "source_key_index":201,"source_key_hex":"bb","path_evidence":{"value_index_path":"sc/base_a.sc",
                "flatbuffer_swf_path":"sc/base_a.sc","paths_match":True},
             "payload_reference":{"payload_sha256":"d"*64,"payload_offset":20,"payload_size":56},
             "swf_asset":{"mapping_status":"matched_exact","asset_map":{"asset_key":"uuid:u2",
                "asset_filename":"sc/base_a.sc","uuid":"u2","asset_type":"SWF","stored_in_repository":True,
                "storage_path":"attachment-assets/files/sc/base_a.sc","sha256":"e"*64}}},
            {"export_name":"SharedBase","swf_path":"sc/base_b.sc","source_row_index":102,
             "source_key_index":202,"source_key_hex":"cc","path_evidence":{"value_index_path":"sc/base_b.sc",
                "flatbuffer_swf_path":"sc/base_b.sc","paths_match":True},
             "payload_reference":{"payload_sha256":"f"*64,"payload_offset":30,"payload_size":56},
             "swf_asset":{"mapping_status":"matched_exact","asset_map":{"asset_key":"uuid:u3",
                "asset_filename":"sc/base_b.sc","uuid":"u3","asset_type":"SWF","stored_in_repository":True,
                "storage_path":"attachment-assets/files/sc/base_b.sc","sha256":"1"*64}}}
        ]
        write_json(root/"assetdata-links/manifest.json",{"tables":[{"table_name":"movie-clip","record_count":3,
            "chunks":[{"path":"tables/movie-clip/part-0001.json","record_count":3}]}]})
        write_json(root/"assetdata-links/tables/movie-clip/part-0001.json",{"records":mc})
        return root

    def test_unique_resolution_updates_all_three_views_and_keeps_ambiguous(self):
        root=self.fixture()
        result=apply_resolutions(root,write=True)
        self.assertEqual(result["resolvedCount"],1)
        self.assertEqual(result["topLevelReferencesUpdated"],1)
        self.assertEqual(result["gameEntityReferencesUpdated"],1)
        self.assertEqual(result["globalIdReferencesUpdated"],1)
        self.assertEqual(result["unresolvedReferencesAfter"],1)
        self.assertEqual(result["ambiguousRemaining"],1)
        for rel,key in [
            ("asset-map/references/part-0001.json","references"),
            ("asset-map/game-entities/part-0001.json","entities"),
            ("asset-map/by-global-id/part-0001.json","items")
        ]:
            obj=json.loads((root/rel).read_text())
            if key=="references":
                ref=next(x for x in obj[key] if x["value"]=="OnlyIcon")
            elif key=="entities":
                ref=obj[key][0]["asset_references"][0]
            else:
                ref=obj[key][0]["entities"][0]["asset_references"][0]
            self.assertEqual(ref["status"],"matched")
            self.assertEqual(ref["container_reference"],"sc/ui.sc")
            self.assertEqual(ref["match_method"],"exact_unique_export_name_from_assetdata_scindex")
            self.assertEqual(ref["resolution_evidence"]["source_key_hex"],"aa")
        obj=json.loads((root/"asset-map/references/part-0001.json").read_text())
        remaining=next(x for x in obj["references"] if x["value"]=="SharedBase")
        self.assertEqual(remaining["status"],"unresolved")

    def test_rerun_is_idempotent(self):
        root=self.fixture()
        first=apply_resolutions(root,write=True)
        self.assertEqual(first["resolvedCount"],1)
        manifest_before=(root/"asset-map/manifest.json").read_text()
        rules_before=(root/"asset-map/mapping-rules.json").read_text()
        second=apply_resolutions(root,write=True)
        self.assertEqual(second["resolvedCount"],0)
        self.assertEqual(second["unresolvedReferencesAfter"],1)
        self.assertTrue(second["noOp"])
        self.assertFalse(second["writeApplied"])
        self.assertEqual(second["changedFilePaths"],[])
        self.assertEqual((root/"asset-map/manifest.json").read_text(),manifest_before)
        self.assertEqual((root/"asset-map/mapping-rules.json").read_text(),rules_before)

    def test_dry_run_does_not_change_catalog(self):
        root=self.fixture()
        before=(root/"asset-map/references/part-0001.json").read_text()
        result=apply_resolutions(root,write=False)
        after=(root/"asset-map/references/part-0001.json").read_text()
        self.assertEqual(before,after)
        self.assertEqual(result["resolvedCount"],1)
        self.assertFalse(result["writeApplied"])

if __name__=="__main__":
    unittest.main(verbosity=2)
