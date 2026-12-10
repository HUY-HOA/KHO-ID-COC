#!/usr/bin/env python3
"""Tests for exact movie-clip export-name candidate audit."""
from __future__ import annotations
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "audit-unresolved-export-candidates.py"
SPEC = importlib.util.spec_from_file_location("audit_unresolved_export_candidates", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)
build_candidate_report = MODULE.build_candidate_report

def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")

class ExportCandidateAuditTests(unittest.TestCase):
    def fixture(self) -> Path:
        root=Path(tempfile.mkdtemp())/"19.32.2"
        refs=[
            {"status":"unresolved","table":"logic/buildings","source_file":"logic/buildings.csv",
             "source_row_index":3,"field":"IconExportName","value":"UniqueIcon","entity_name":"Archer"},
            {"status":"unresolved","table":"logic/special_abilities","source_file":"logic/special_abilities.csv",
             "source_row_index":4,"field":"OverrideExportName","value":"SharedExport","entity_name":"Tower"},
            {"status":"unresolved","table":"logic/gem_bundles","source_file":"logic/gem_bundles.csv",
             "source_row_index":5,"field":"ShopItemExportName","value":"MissingPass","entity_name":"Pass"},
            {"status":"unresolved","table":"logic/alliance_levels","source_file":"logic/alliance_levels.csv",
             "source_row_index":6,"field":"BannerSWF","value":"Badge1","entity_name":"1"},
        ]
        write_json(root/"asset-map/manifest.json",{"game_asset_reference_count":4,
            "game_asset_reference_unresolved_count":4,"chunks":{"references":[
                {"path":"references/part-0001.json","record_count":4}]}})
        write_json(root/"asset-map/references/part-0001.json",{"references":refs})
        write_json(root/"assetdata-links/manifest.json",{"tables":[{"table_name":"movie-clip","record_count":4,
            "chunks":[{"path":"tables/movie-clip/part-0001.json","record_count":4}]}]})
        write_json(root/"assetdata-links/tables/movie-clip/part-0001.json",{"records":[
            {"export_name":"UniqueIcon","swf_path":"sc/ui.sc","source_row_index":1,
             "source_key_index":11,"source_key_hex":"a","path_evidence":{"value_index_path":"sc/ui.sc","flatbuffer_swf_path":"sc/ui.sc","paths_match":True},"swf_asset":{"mapping_status":"matched_exact","asset_map":{"asset_key":"uuid:a","asset_filename":"sc/ui.sc","uuid":"a","asset_type":"SWF","stored_in_repository":True,"storage_path":"attachment-assets/files/sc/ui.sc","sha256":"a"*64}}},
            {"export_name":"SharedExport","swf_path":"sc/a.sc","source_row_index":2,
             "source_key_index":12,"source_key_hex":"b","path_evidence":{"value_index_path":"sc/a.sc","flatbuffer_swf_path":"sc/a.sc","paths_match":True},"swf_asset":{"mapping_status":"matched_exact","asset_map":{"asset_key":"uuid:b","asset_filename":"sc/a.sc","uuid":"b","asset_type":"SWF","stored_in_repository":True,"storage_path":"attachment-assets/files/sc/a.sc","sha256":"b"*64}}},
            {"export_name":"SharedExport","swf_path":"sc/b.sc","source_row_index":3,
             "source_key_index":13,"source_key_hex":"c","path_evidence":{"value_index_path":"sc/b.sc","flatbuffer_swf_path":"sc/b.sc","paths_match":True},"swf_asset":{"mapping_status":"matched_exact","asset_map":{"asset_key":"uuid:c","asset_filename":"sc/b.sc","uuid":"c","asset_type":"SWF","stored_in_repository":False,"storage_path":None,"sha256":None}}},
            {"export_name":"Badge1","swf_path":"sc/ui.sc","source_row_index":4,
             "source_key_index":14,"source_key_hex":"d","path_evidence":{"value_index_path":"sc/ui.sc","flatbuffer_swf_path":"sc/ui.sc","paths_match":True},"swf_asset":{"mapping_status":"matched_exact","asset_map":{"asset_key":"uuid:d","asset_filename":"sc/ui.sc","uuid":"d","asset_type":"SWF","stored_in_repository":True,"storage_path":"attachment-assets/files/sc/ui.sc","sha256":"d"*64}}},
        ]})
        return root

    def test_unique_export_is_candidate_not_mapping(self):
        r=build_candidate_report(self.fixture())
        row=next(x for x in r["results"] if x["exportName"]=="UniqueIcon")
        self.assertEqual(row["candidateStatus"],"UNIQUE_CONTAINER_CANDIDATE")
        self.assertEqual(row["containerCandidates"][0]["swfPath"],"sc/ui.sc")
        self.assertEqual(row["containerCandidates"][0]["assetKeys"],["uuid:a"])
        self.assertTrue(row["containerCandidates"][0]["pathEvidenceVerified"])
        self.assertEqual(r["verifiedMappingsCreated"],0)
        self.assertFalse(r["mappingStatusChanged"])

    def test_multiple_container_matches_remain_ambiguous(self):
        r=build_candidate_report(self.fixture())
        row=next(x for x in r["results"] if x["exportName"]=="SharedExport")
        self.assertEqual(row["candidateStatus"],"AMBIGUOUS_CONTAINER_CANDIDATE")
        self.assertEqual(row["uniqueContainerCount"],2)

    def test_no_exact_match_stays_unresolved(self):
        r=build_candidate_report(self.fixture())
        row=next(x for x in r["results"] if x["exportName"]=="MissingPass")
        self.assertEqual(row["candidateStatus"],"NO_EXACT_MOVIE_CLIP_EXPORT")

    def test_non_export_field_can_be_checked_by_exact_value(self):
        r=build_candidate_report(self.fixture())
        row=next(x for x in r["results"] if x["field"]=="BannerSWF")
        self.assertEqual(row["candidateStatus"],"UNIQUE_CONTAINER_CANDIDATE")

if __name__=="__main__":
    unittest.main(verbosity=2)
