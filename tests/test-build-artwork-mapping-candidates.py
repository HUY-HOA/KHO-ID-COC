#!/usr/bin/env python3
"""Tests for exact source-row and resource evidence in artwork mapping candidates."""
from __future__ import annotations
import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

MODULE_PATH=Path(__file__).resolve().parents[1]/"scripts"/"build-artwork-mapping-candidates.py"
SPEC=importlib.util.spec_from_file_location("build_artwork_mapping_candidates",MODULE_PATH)
MODULE=importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def write_json(path:Path,value:dict)->None:
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value),encoding="utf-8")


class MappingCandidateTests(unittest.TestCase):
    def fixture(self):
        root=Path(tempfile.mkdtemp())
        image=root/"2d-assets/files/cannon.png"
        image.parent.mkdir(parents=True)
        image.write_bytes(b"candidate-binary")
        digest=hashlib.sha256(image.read_bytes()).hexdigest()
        registry={
            "catalog":{"gameDataVersion":"19.32.2","sourceApkBuildVersion":"19.32.4","sourceApkSha256":"a"*64},
            "items":[{
                "dataId":"1000001","name":"Cannon","base":"UNKNOWN","category":"buildings",
                "sourceReferences":[{
                    "table":"logic/buildings","sourceRowIndex":1,"globalIdValue":"1000001","nameValue":"Cannon"
                }]
            }],
            "assets":[{
                "assetId":"apk:19.32.2:2d-assets/files/cannon.png",
                "assetTitle":"cannon.png","storagePath":"2d-assets/files/cannon.png",
                "sizeBytes":len(image.read_bytes()),"sha256":digest,
                "assetVerificationStatus":"NEEDS_REVIEW","assetRole":"UNKNOWN",
                "declaredBase":"UNKNOWN","verifiedBase":"UNKNOWN"
            }],
            "mappings":[],
            "sourceInventory":{"path":"artwork-registry/item-inventory.candidates.json","sha256":"b"*64}
        }
        write_json(root/"artwork-registry/registry.json",registry)
        records=[
            {
                "source_table":"logic/buildings","source_file":"logic/buildings.csv","source_row_index":1,
                "identity_context":{"status":"direct_global_id","anchor":{"global_id":"1000001","name":"Cannon","source_row_index":1}},
                "raw_entity_fields":{"Name":"Cannon","GlobalID":"1000001","BuildingLevel":"1"},
                "asset_references":[{
                    "source_field":"Icon","source_value":"ui/cannon.png","reference_origin":"direct_source_field",
                    "asset_path_resolution":{
                        "mapping_status":"matched_exact",
                        "asset_map":{"asset_key":"uuid:one","asset_filename":"ui/cannon.png",
                            "asset_type":"scAssetTexture","stored_in_repository":True,
                            "storage_path":"2d-assets/files/cannon.png","sha256":digest}
                    },
                    "movie_clip_exports":[]
                }]
            },
            {
                "source_table":"logic/buildings","source_file":"logic/buildings.csv","source_row_index":2,
                "identity_context":{"status":"continuation_row_candidate","anchor":{"global_id":"1000001","name":"Cannon","source_row_index":1}},
                "raw_entity_fields":{"Name":"","GlobalID":"","BuildingLevel":"2"},
                "asset_references":[{
                    "source_field":"SWF","source_value":"sc/buildings.sc","reference_origin":"continuation_row_path_candidate",
                    "asset_path_resolution":{"mapping_status":"matched_exact","asset_map":{
                        "asset_key":"uuid:two","asset_filename":"sc/buildings.sc","asset_type":"SWF",
                        "stored_in_repository":False,"storage_path":None,"sha256":None}},
                    "movie_clip_exports":[{
                        "export_field":"ExportName","mapping_status":"matched_exact",
                        "export_name":"cannon_lvl2","swf_path":"sc/buildings.sc",
                        "source_table":"assetdata.scindex/movie-clip","source_row_index":22,
                        "assetdata_key_hex":"00"*16,
                        "bundle_asset":{"asset_key":"uuid:three","asset_filename":"sc/buildings.sc",
                            "stored_in_repository":False,"storage_path":None,"sha256":None}
                    }]
                }]
            }
        ]
        write_json(root/"logic-asset-links/manifest.json",{
            "game_data_version":"19.32.2",
            "tables":[{"table":"logic/buildings","chunks":[{"path":"tables/buildings/part-0001.json","record_count":2}]}]
        })
        write_json(root/"logic-asset-links/tables/buildings/part-0001.json",{"records":records})
        return root

    def test_direct_candidate_uses_exact_source_and_verified_binary_bytes_only(self):
        root=self.fixture()
        report=MODULE.build_report(root)
        self.assertEqual(report["summary"]["canonicalItemIdentities"],1)
        self.assertEqual(report["summary"]["itemsWithDirectCandidateLinks"],1)
        self.assertEqual(report["summary"]["directCandidateLinks"],1)
        link=report["items"][0]["candidateLinks"][0]
        self.assertEqual(link["candidateStatus"],"EXACT_DIRECT_ARTWORK_BINARY_CANDIDATE")
        self.assertEqual(link["identityContext"]["directGlobalId"],"1000001")
        self.assertEqual(link["assetCandidate"]["assetVerificationStatus"],"NEEDS_REVIEW")
        self.assertFalse(link["review"]["mappingVerified"])
        self.assertEqual(report["summary"]["verifiedArtworkMappingsCreated"],0)

    def test_continuation_export_stays_context_only(self):
        root=self.fixture()
        report=MODULE.build_report(root)
        self.assertEqual(len(report["continuationContextCandidates"]),2)
        for item in report["continuationContextCandidates"]:
            self.assertIsNone(item["identityContext"]["directGlobalId"])
            self.assertEqual(item["identityContext"]["anchorGlobalIdContextOnly"],"1000001")
            self.assertFalse(item["review"]["mappingVerified"])

    def test_direct_identity_must_match_canonical_raw_source_reference(self):
        root=self.fixture()
        payload=json.loads((root/"logic-asset-links/tables/buildings/part-0001.json").read_text())
        payload["records"][0]["raw_entity_fields"]["Name"]="Wrong name"
        write_json(root/"logic-asset-links/tables/buildings/part-0001.json",payload)
        with self.assertRaisesRegex(MODULE.CandidateBuildError,"does not match canonical item source row"):
            MODULE.build_report(root)


if __name__=="__main__":
    unittest.main(verbosity=2)
