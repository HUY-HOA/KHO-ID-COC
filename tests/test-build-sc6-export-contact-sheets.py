#!/usr/bin/env python3
"""Tests for SC2 v6 parser/preview gates with injected reader and renderer."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path
from PIL import Image

MODULE_PATH=Path(__file__).resolve().parents[1]/"scripts"/"build-sc6-export-contact-sheets.py"
SPEC=importlib.util.spec_from_file_location("build_sc6_export_contact_sheets",MODULE_PATH)
MODULE=importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def write_json(path:Path,value:dict)->None:
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value),encoding="utf-8")


class FakeDoc:
    version=6
    def __init__(self,textures=None):
        self.tables={"Textures":{"textures":textures or []},
                     "MovieClips":{"movieclips":[{"id":1}]},
                     "Shapes":{"shapes":[]}}
        self.index={1:("movieclips",{}), 2:("movieclips",{})}
        self.names={1:["cannon_default"], 2:["unlinked_debug"]}
    def resource(self,resource_id):
        return {"frames":[{"elements":[]},{"elements":[]},{"elements":[]}]}


class FakeRenderer:
    def __init__(self,doc):
        self.doc=doc
    def render(self,resource_id,frame=0,scale=0.5):
        return Image.new("RGBA",(8,8),(frame*60,0,0,255)), None


class FailingRenderer:
    def __init__(self,doc):
        self.doc=doc
    def render(self,resource_id,frame=0,scale=0.5):
        raise ValueError("not enough image data")


class Sc6PreviewTests(unittest.TestCase):
    def test_size_prefixed_sctx_header_is_recognized_exactly(self):
        valid = (56).to_bytes(4,"little") + (32).to_bytes(4,"little") + b"SCTX" + bytes(56)
        self.assertTrue(MODULE.has_size_prefixed_sctx_header(valid))
        self.assertFalse(MODULE.has_size_prefixed_sctx_header(b"12345678SCTX"))
        self.assertFalse(MODULE.has_size_prefixed_sctx_header(
            (999).to_bytes(4,"little") + (32).to_bytes(4,"little") + b"SCTX"
        ))
        self.assertFalse(MODULE.has_size_prefixed_sctx_header(
            (56).to_bytes(4,"little") + (0).to_bytes(4,"little") + b"SCTX" + bytes(56)
        ))

    def test_info_container_filter_selects_only_exact_canonical_info_sc_paths(self):
        candidates=[
            {"storagePath":"attachment-assets/files/sc/info_apprentice.sc"},
            {"storagePath":"attachment-assets/files/sc/info_witch.sc"},
            {"storagePath":"attachment-assets/files/sc/buildings.sc"},
            {"storagePath":"attachment-assets/files/sc/info_ui.sctx"},
            {"storagePath":"other/files/sc/info_other.sc"},
            {"storagePath":"attachment-assets/files/sc/nested/info_nested.sc"},
        ]
        eligible={
            "attachment-assets/files/sc/info_apprentice.sc",
            "attachment-assets/files/sc/info_witch.sc",
            "attachment-assets/files/sc/nested/info_nested.sc",
        }
        selected=MODULE.select_info_sc_candidates(
            candidates,eligible_storage_paths=eligible,expected_count=2
        )
        self.assertEqual(
            [row["storagePath"] for row in selected],
            [
                "attachment-assets/files/sc/info_apprentice.sc",
                "attachment-assets/files/sc/info_witch.sc",
            ],
        )
        with self.assertRaisesRegex(MODULE.Sc6PreviewError,"Expected exactly 3"):
            MODULE.select_info_sc_candidates(
                candidates,eligible_storage_paths=eligible,expected_count=3
            )

    def test_raw_texture_buffer_diagnostics_reports_expected_length_without_pixels(self):
        details=MODULE.raw_texture_buffer_diagnostics(
            {"texture_format":0,"pixel_type":10,"width":4,"height":3,
             "data":b"abcdefgh"},
            b"abcdefgh",
        )
        self.assertEqual(details["pillowRawMode"],"L")
        self.assertEqual(details["expectedPixelBufferBytes"],12)
        self.assertEqual(details["decodedPixelBufferBytes"],8)
        self.assertFalse(details["pixelBufferLengthMatchesExpected"])
        self.assertEqual(details["externalTexture"],None)
        self.assertNotIn("pixels",details)

    def fixture(self,textures=None):
        root=Path(tempfile.mkdtemp())
        sc=root/"attachment-assets/files/sc/buildings.sc"
        sc.parent.mkdir(parents=True)
        binary=b"SC"+struct.pack("<I",6)+b"\x00\x00"+struct.pack("<I",4)+b"FBS1"+b"payload"
        sc.write_bytes(binary)
        asset={"assetId":"sc:buildings","storagePath":sc.relative_to(root).as_posix(),
            "mimeType":"application/vnd.supercell.sc","sizeBytes":len(binary),
            "sha256":hashlib.sha256(binary).hexdigest(),"assetVerificationStatus":"NEEDS_REVIEW"}
        assets=[asset]
        if textures:
            for path in textures:
                data=path.read_bytes()
                assets.append({"assetId":path.name,"storagePath":path.relative_to(root).as_posix(),
                    "mimeType":"application/vnd.supercell.sctx","sizeBytes":len(data),
                    "sha256":hashlib.sha256(data).hexdigest(),"assetVerificationStatus":"NEEDS_REVIEW"})
        registry=root/"registry.json"
        write_json(registry,{"catalog":{"gameDataVersion":"19.32.2"},"assets":assets})
        write_json(root/"logic-asset-links/manifest.json",{
            "tables":[{
                "table":"logic/buildings",
                "chunks":[{"path":"tables/buildings/part-0001.json","record_count":1}]
            }]
        })
        write_json(root/"logic-asset-links/tables/buildings/part-0001.json",{
            "records":[{
                "source_table":"logic/buildings",
                "source_row_index":1,
                "identity_context":{"status":"direct_global_id","anchor":{
                    "global_id":"1000001","name":"Cannon","source_row_index":1
                }},
                "asset_references":[{
                    "source_field":"SWF","source_value":"sc/buildings.sc",
                    "movie_clip_exports":[{
                        "mapping_status":"matched_exact","export_name":"cannon_default",
                        "swf_path":"sc/buildings.sc","source_table":"assetdata.scindex/movie-clip",
                        "source_row_index":22,"assetdata_key_hex":"00"*16,
                        "bundle_asset":{"asset_key":"uuid:sc","storage_path":sc.relative_to(root).as_posix()}
                    }]
                }]
            }]
        })
        return root,registry,sc


    def write_builder_base_crosswalk(self,root,rows):
        crosswalk=root/"builder-base-level-crosswalk.csv"
        columns=[
            "global_id","entity_name","base","category","tid","info_tid","village_type",
            "building_level","level_count","source_file","source_row_index","source_row_kind",
            "global_id_field_present_on_level_row","identity_basis","source_export_field",
            "export_name","source_container_path","source_reference_index_status",
            "source_reference_match_method","scindex_table","scindex_row_index",
            "scindex_key_hex","scindex_payload_size_bytes","scindex_payload_sha256",
            "assetdata_source_row_index","assetdata_source_key_hex","stored_container_path",
            "stored_container_size_bytes","stored_container_sha256","scindex_asset_mapping_status",
        ]
        with crosswalk.open("w",encoding="utf-8",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)
        return crosswalk

    def test_builder_base_crosswalk_renders_levels_without_borrowing_continuation_globalid(self):
        root,registry,sc=self.fixture()
        asset=json.loads(registry.read_text(encoding="utf-8"))["assets"][0]
        rows=[]
        for level,name in [(1,"cannon_default"),(2,"unlinked_debug")]:
            key=("11" if level==1 else "22")*16
            rows.append({
                "global_id":"1000001","entity_name":"Cannon","base":"BUILDER","category":"buildings",
                "tid":"TID_BUILDING_CANNON","info_tid":"TID_CANNON_INFO","village_type":"1",
                "building_level":str(level),"level_count":"2","source_file":"logic/buildings.csv",
                "source_row_index":str(level),"source_row_kind":"level",
                "global_id_field_present_on_level_row":"true" if level==1 else "false",
                "identity_basis":"app-entity-index exact item GlobalID + source-row level membership",
                "source_export_field":"ExportName","export_name":name,
                "source_container_path":"sc/buildings.sc","source_reference_index_status":"matched",
                "source_reference_match_method":"paired_container_path","scindex_table":"movie-clip",
                "scindex_row_index":str(21+level),"scindex_key_hex":key,
                "scindex_payload_size_bytes":"64","scindex_payload_sha256":("a" if level==1 else "b")*64,
                "assetdata_source_row_index":str(21+level),"assetdata_source_key_hex":key,
                "stored_container_path":"attachment-assets/files/sc/buildings.sc",
                "stored_container_size_bytes":str(asset["sizeBytes"]),"stored_container_sha256":asset["sha256"],
                "scindex_asset_mapping_status":"matched_exact",
            })
        crosswalk=self.write_builder_base_crosswalk(root,rows)
        result=MODULE.build_sc6_previews(
            root,registry,root/"out",
            document_loader=lambda path:FakeDoc(),
            renderer_factory=FakeRenderer,
            image_converter=lambda image:image,
            builder_base_level_crosswalk=crosswalk,
            builder_base_expected_level_count=2,
            builder_base_expected_entity_count=1,
            builder_base_expected_container_count=1,
        )
        container=result["containers"][0]
        evidence=container["requestedExportEvidence"]
        direct=[item for item in evidence if item["identityContextStatus"]=="direct_global_id"]
        continuation=[item for item in evidence if item["identityContextStatus"]=="continuation_row"]
        self.assertEqual(result["selection"]["scope"],"builder-base-level-crosswalk")
        self.assertTrue(result["selection"]["selectionRequiresExactBuilderBaseLevelCrosswalkEvidence"])
        self.assertEqual(result["summary"]["builderBaseLevelExportCandidateContainers"],1)
        self.assertEqual(result["summary"]["requestedBuilderBaseLevelExports"],2)
        self.assertEqual(result["summary"]["matchedBuilderBaseLevelExports"],2)
        self.assertEqual(result["summary"]["missingBuilderBaseLevelExports"],0)
        self.assertEqual(result["summary"]["matchedDirectItemExports"],1)
        self.assertEqual(container["requestedBuilderBaseLevelExportCount"],2)
        self.assertEqual(len(direct),1)
        self.assertEqual(direct[0]["globalId"],"1000001")
        self.assertEqual(len(continuation),1)
        self.assertIsNone(continuation[0]["globalId"])
        self.assertEqual(continuation[0]["anchorGlobalIdContextOnly"],"1000001")
        self.assertEqual(continuation[0]["buildingLevel"],2)
        self.assertEqual(continuation[0]["sourceRowIndex"],2)
        self.assertEqual(continuation[0]["referenceOrigin"],"builder_base_level_crosswalk")
        self.assertEqual(container["matchedRequestedExportCount"],2)
        self.assertEqual(container["renderedResourceCount"],2)
        self.assertEqual(result["summary"]["resourceRenderFailures"],0)
        self.assertTrue(result["previewOnly"])
        self.assertFalse(result["sourceModified"])
        self.assertEqual(result["artworkMappingsCreated"],0)

    def test_builder_base_crosswalk_rejects_incomplete_level_coverage(self):
        root,registry,sc=self.fixture()
        asset=json.loads(registry.read_text(encoding="utf-8"))["assets"][0]
        row={
            "global_id":"1000001","entity_name":"Cannon","base":"BUILDER","category":"buildings",
            "tid":"TID_BUILDING_CANNON","info_tid":"TID_CANNON_INFO","village_type":"1",
            "building_level":"1","level_count":"2","source_file":"logic/buildings.csv",
            "source_row_index":"1","source_row_kind":"level","global_id_field_present_on_level_row":"true",
            "identity_basis":"app-entity-index exact item GlobalID + source-row level membership",
            "source_export_field":"ExportName","export_name":"cannon_default",
            "source_container_path":"sc/buildings.sc","source_reference_index_status":"matched",
            "source_reference_match_method":"paired_container_path","scindex_table":"movie-clip",
            "scindex_row_index":"22","scindex_key_hex":"11"*16,"scindex_payload_size_bytes":"64",
            "scindex_payload_sha256":"a"*64,"assetdata_source_row_index":"22",
            "assetdata_source_key_hex":"11"*16,"stored_container_path":"attachment-assets/files/sc/buildings.sc",
            "stored_container_size_bytes":str(asset["sizeBytes"]),"stored_container_sha256":asset["sha256"],
            "scindex_asset_mapping_status":"matched_exact",
        }
        crosswalk=self.write_builder_base_crosswalk(root,[row])
        with self.assertRaisesRegex(MODULE.Sc6PreviewError,"Expected exactly 2 Builder Base primary level rows"):
            MODULE.build_sc6_previews(
                root,registry,root/"out",
                document_loader=lambda path:FakeDoc(),
                renderer_factory=FakeRenderer,
                image_converter=lambda image:image,
                builder_base_level_crosswalk=crosswalk,
                builder_base_expected_level_count=2,
                builder_base_expected_entity_count=1,
                builder_base_expected_container_count=1,
            )


    def write_builder_base_path_candidate_crosswalk(self,root,rows):
        crosswalk=root/"builder-base-path-candidates.csv"
        columns=[
            "source_container_path","export_name","source_reference_row_count",
            "source_export_fields","source_row_indices","global_ids","entity_names",
            "building_levels","candidate_swf_path","candidate_scindex_source_row_index",
            "candidate_scindex_source_key_hex","candidate_swf_asset_mapping_status",
            "candidate_stored_container_path","candidate_container_sha256",
            "candidate_path_evidence_matches","exact_pair_status","candidate_status",
            "decision_status","runtime_mapping_status","asset_role_status",
        ]
        with crosswalk.open("w",encoding="utf-8",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)
        return crosswalk

    def test_builder_base_name_only_candidate_preview_keeps_globalid_null_and_unapproved(self):
        root,registry,_sc=self.fixture()
        asset=json.loads(registry.read_text(encoding="utf-8"))["assets"][0]
        rows=[
            {
                "source_container_path":"sc/buildings2.sc",
                "export_name":"cannon_default",
                "source_reference_row_count":"1",
                "source_export_fields":"ExportNameBase",
                "source_row_indices":"2",
                "global_ids":"1000001",
                "entity_names":"Cannon",
                "building_levels":"2",
                "candidate_swf_path":"sc/buildings.sc",
                "candidate_scindex_source_row_index":"22",
                "candidate_scindex_source_key_hex":"11"*16,
                "candidate_swf_asset_mapping_status":"matched_exact",
                "candidate_stored_container_path":"attachment-assets/files/sc/buildings.sc",
                "candidate_container_sha256":asset["sha256"],
                "candidate_path_evidence_matches":"true",
                "exact_pair_status":"NO_EXACT_PAIR",
                "candidate_status":"FOUND_OTHER_PATH",
                "decision_status":"UNREVIEWED_DO_NOT_MAP",
                "runtime_mapping_status":"NOT_CREATED",
                "asset_role_status":"UNKNOWN",
            },
            {
                "source_container_path":"sc/buildings2.sc",
                "export_name":"unlinked_debug",
                "source_reference_row_count":"1",
                "source_export_fields":"ExportNameDamaged",
                "source_row_indices":"3",
                "global_ids":"1000001",
                "entity_names":"Cannon",
                "building_levels":"3",
                "candidate_swf_path":"sc/buildings.sc",
                "candidate_scindex_source_row_index":"23",
                "candidate_scindex_source_key_hex":"22"*16,
                "candidate_swf_asset_mapping_status":"matched_exact",
                "candidate_stored_container_path":"attachment-assets/files/sc/buildings.sc",
                "candidate_container_sha256":asset["sha256"],
                "candidate_path_evidence_matches":"true",
                "exact_pair_status":"NO_EXACT_PAIR",
                "candidate_status":"FOUND_OTHER_PATH",
                "decision_status":"UNREVIEWED_DO_NOT_MAP",
                "runtime_mapping_status":"NOT_CREATED",
                "asset_role_status":"UNKNOWN",
            },
        ]
        crosswalk=self.write_builder_base_path_candidate_crosswalk(root,rows)
        result=MODULE.build_sc6_previews(
            root,registry,root/"out",
            document_loader=lambda path:FakeDoc(),
            renderer_factory=FakeRenderer,
            image_converter=lambda image:image,
            builder_base_path_candidate_crosswalk=crosswalk,
            builder_base_path_candidate_expected_count=2,
            builder_base_path_candidate_expected_source_pair_count=2,
            builder_base_path_candidate_expected_container_count=1,
        )
        container=result["containers"][0]
        evidence=container["requestedExportEvidence"]
        self.assertEqual(result["selection"]["scope"],"builder-base-path-candidate-crosswalk")
        self.assertTrue(result["selection"]["selectionRequiresNameOnlyAlternatePathCandidateEvidence"])
        self.assertEqual(result["summary"]["requestedBuilderBasePathCandidateExports"],2)
        self.assertEqual(result["summary"]["matchedBuilderBasePathCandidateExports"],2)
        self.assertEqual(result["summary"]["missingBuilderBasePathCandidateExports"],0)
        self.assertEqual(container["requestedBuilderBasePathCandidateExportCount"],2)
        self.assertEqual(container["requestedSourceLinkedExportCount"],0)
        self.assertEqual(len(evidence),2)
        self.assertTrue(all(item["globalId"] is None for item in evidence))
        self.assertEqual(evidence[0]["exactPairStatus"],"NO_EXACT_PAIR")
        self.assertEqual(evidence[0]["decisionStatus"],"UNREVIEWED_DO_NOT_MAP")
        self.assertEqual(evidence[0]["runtimeMappingStatus"],"NOT_CREATED")
        self.assertEqual(container["matchedRequestedExportCount"],2)
        self.assertEqual(container["renderedResourceCount"],2)
        self.assertEqual(result["summary"]["resourceRenderFailures"],0)
        self.assertTrue(result["previewOnly"])
        self.assertFalse(result["sourceModified"])
        self.assertEqual(result["artworkMappingsCreated"],0)
        self.assertFalse(result["runtimeApprovalChanged"])

    def test_builder_base_path_candidate_rejects_promoted_exact_pair(self):
        root,registry,_sc=self.fixture()
        asset=json.loads(registry.read_text(encoding="utf-8"))["assets"][0]
        row={
            "source_container_path":"sc/buildings2.sc","export_name":"cannon_default",
            "source_reference_row_count":"1","source_export_fields":"ExportNameBase",
            "source_row_indices":"2","global_ids":"1000001","entity_names":"Cannon",
            "building_levels":"2","candidate_swf_path":"sc/buildings.sc",
            "candidate_scindex_source_row_index":"22","candidate_scindex_source_key_hex":"11"*16,
            "candidate_swf_asset_mapping_status":"matched_exact",
            "candidate_stored_container_path":"attachment-assets/files/sc/buildings.sc",
            "candidate_container_sha256":asset["sha256"],"candidate_path_evidence_matches":"true",
            "exact_pair_status":"MATCHED_EXACT","candidate_status":"FOUND_OTHER_PATH",
            "decision_status":"UNREVIEWED_DO_NOT_MAP","runtime_mapping_status":"NOT_CREATED",
            "asset_role_status":"UNKNOWN",
        }
        crosswalk=self.write_builder_base_path_candidate_crosswalk(root,[row])
        with self.assertRaisesRegex(MODULE.Sc6PreviewError,"must remain a non-exact source pair"):
            MODULE.build_sc6_previews(
                root,registry,root/"out",
                document_loader=lambda path:FakeDoc(),
                renderer_factory=FakeRenderer,
                image_converter=lambda image:image,
                builder_base_path_candidate_crosswalk=crosswalk,
                builder_base_path_candidate_expected_count=1,
                builder_base_path_candidate_expected_source_pair_count=1,
                builder_base_path_candidate_expected_container_count=1,
            )

    def test_v6_container_renders_sampled_export_frames(self):
        root,registry,_sc=self.fixture()
        result=MODULE.build_sc6_previews(
            root,registry,root/"out",
            document_loader=lambda path:FakeDoc(),
            renderer_factory=FakeRenderer,
            image_converter=lambda image:image,
        )
        self.assertEqual(result["summary"]["scV6Candidates"],1)
        self.assertEqual(result["summary"]["parsedV6Containers"],1)
        self.assertEqual(result["summary"]["previewBuiltContainers"],1)
        self.assertEqual(result["summary"]["renderedResources"],1)
        self.assertEqual(result["summary"]["renderedFrames"],3)
        self.assertEqual(result["summary"]["matchedDirectItemExports"],1)
        self.assertEqual(result["summary"]["missingDirectItemExports"],0)
        self.assertEqual(result["summary"]["renderedResources"],1)
        self.assertEqual(result["containers"][0]["requestedDirectGlobalIdExportCount"],1)
        self.assertTrue(result["previewOnly"])
        self.assertFalse(result["sourceModified"])
        self.assertEqual(result["artworkMappingsCreated"],0)

    def test_missing_external_texture_blocks_preview(self):
        root,registry,_sc=self.fixture()
        result=MODULE.build_sc6_previews(
            root,registry,root/"out",
            document_loader=lambda path:FakeDoc([{"highres":{"external_texture":"missing.sctx"}}]),
            renderer_factory=FakeRenderer,
            image_converter=lambda image:image,
        )
        self.assertEqual(result["summary"]["dependencyBlockedContainers"],1)
        self.assertEqual(result["summary"]["renderedResources"],0)

    def test_container_without_direct_global_id_export_candidate_is_skipped(self):
        root,registry,_sc=self.fixture()
        # Replace the exact item/export linkage with a context-only continuation row.
        write_json(root/"logic-asset-links/tables/buildings/part-0001.json",{
            "records":[{
                "source_table":"logic/buildings","source_row_index":2,
                "identity_context":{"status":"continuation_row_candidate","anchor":{
                    "global_id":"1000001","name":"Cannon","source_row_index":1
                }},
                "asset_references":[{
                    "movie_clip_exports":[{
                        "mapping_status":"matched_exact","export_name":"cannon_default",
                        "swf_path":"sc/buildings.sc",
                        "bundle_asset":{"storage_path":"attachment-assets/files/sc/buildings.sc"}
                    }]
                }]
            }]
        })
        result=MODULE.build_sc6_previews(
            root,registry,root/"out",
            document_loader=lambda path: (_ for _ in ()).throw(AssertionError("context-only export must not render")),
            renderer_factory=FakeRenderer,
            image_converter=lambda image:image,
        )
        self.assertEqual(result["summary"]["noDirectItemExportCandidates"],1)
        self.assertEqual(result["summary"]["parsedV6Containers"],0)

    def test_no_global_id_direct_source_field_renders_without_assigning_global_id(self):
        root,registry,sc=self.fixture()
        write_json(root/"logic-asset-links/tables/buildings/part-0001.json",{
            "records":[{
                "source_table":"logic/capital_buildings",
                "source_row_index":3,
                "identity_context":{"status":"no_direct_global_id","anchor":None},
                "raw_entity_fields":{
                    "Name":"Capital Hall",
                    "TID":"TID_CAPBUILD_CAPHQ",
                    "InfoTID":"TID_CAPBUILD_CAPHQ_INFO",
                    "BuildingLevel":"1",
                },
                "asset_references":[{
                    "source_field":"SWF",
                    "source_value":"sc/buildings.sc",
                    "reference_origin":"direct_source_field",
                    "movie_clip_exports":[{
                        "mapping_status":"matched_exact",
                        "export_name":"cannon_default",
                        "swf_path":"sc/buildings.sc",
                        "source_table":"assetdata.scindex/movie-clip",
                        "source_row_index":4542,
                        "assetdata_key_hex":"11"*16,
                        "bundle_asset":{
                            "asset_key":"uuid:sc",
                            "storage_path":sc.relative_to(root).as_posix(),
                        },
                    }],
                }],
            }],
        })
        result=MODULE.build_sc6_previews(
            root,registry,root/"out",
            document_loader=lambda path:FakeDoc(),
            renderer_factory=FakeRenderer,
            image_converter=lambda image:image,
            only_storage_path=sc.relative_to(root).as_posix(),
            no_global_id_source_links=True,
        )
        container=result["containers"][0]
        evidence=container["requestedExportEvidence"][0]
        self.assertEqual(result["selection"]["scope"],"single-container-no-global-id-source-links")
        self.assertTrue(result["selection"]["selectionRequiresExactDirectSourceFieldEvidence"])
        self.assertEqual(result["summary"]["directItemExportCandidateContainers"],0)
        self.assertEqual(result["summary"]["noGlobalIdSourceExportCandidateContainers"],1)
        self.assertEqual(result["summary"]["matchedDirectItemExports"],0)
        self.assertEqual(result["summary"]["missingDirectItemExports"],0)
        self.assertEqual(result["summary"]["matchedNoGlobalIdSourceExports"],1)
        self.assertEqual(result["summary"]["missingNoGlobalIdSourceExports"],0)
        self.assertEqual(container["requestedDirectGlobalIdExportCount"],0)
        self.assertEqual(container["requestedNoGlobalIdSourceExportCount"],1)
        self.assertEqual(container["requestedSourceLinkedExportCount"],1)
        self.assertIsNone(evidence["globalId"])
        self.assertEqual(evidence["identityContextStatus"],"no_direct_global_id")
        self.assertEqual(evidence["entityName"],"Capital Hall")
        self.assertEqual(evidence["tid"],"TID_CAPBUILD_CAPHQ")
        self.assertEqual(evidence["infoTid"],"TID_CAPBUILD_CAPHQ_INFO")
        self.assertEqual(evidence["referenceOrigin"],"direct_source_field")
        self.assertTrue(result["previewOnly"])
        self.assertFalse(result["sourceModified"])
        self.assertEqual(result["artworkMappingsCreated"],0)

    def test_no_global_id_mode_excludes_continuation_row_path_candidates(self):
        root,registry,sc=self.fixture()
        write_json(root/"logic-asset-links/tables/buildings/part-0001.json",{
            "records":[{
                "source_table":"logic/capital_buildings",
                "source_row_index":4,
                "identity_context":{"status":"no_direct_global_id","anchor":None},
                "raw_entity_fields":{"Name":"Capital District","TID":"TID_CAPBUILD_DISTRICT"},
                "asset_references":[{
                    "source_field":"SWF",
                    "source_value":"sc/buildings.sc",
                    "reference_origin":"continuation_row_path_candidate",
                    "movie_clip_exports":[{
                        "mapping_status":"matched_exact",
                        "export_name":"cannon_default",
                        "swf_path":"sc/buildings.sc",
                        "bundle_asset":{"storage_path":sc.relative_to(root).as_posix()},
                    }],
                }],
            }],
        })
        result=MODULE.build_sc6_previews(
            root,registry,root/"out",
            document_loader=lambda path: (_ for _ in ()).throw(AssertionError("continuation candidate must not render")),
            renderer_factory=FakeRenderer,
            image_converter=lambda image:image,
            only_storage_path=sc.relative_to(root).as_posix(),
            no_global_id_source_links=True,
        )
        self.assertEqual(result["summary"]["noGlobalIdSourceExportCandidateContainers"],0)
        self.assertEqual(result["summary"]["noDirectItemExportCandidates"],1)
        self.assertEqual(result["summary"]["parsedV6Containers"],0)

    def test_no_global_id_mode_requires_one_exact_container(self):
        root,registry,_sc=self.fixture()
        with self.assertRaisesRegex(MODULE.Sc6PreviewError,"must target exactly one"):
            MODULE.build_sc6_previews(
                root,registry,root/"out",
                document_loader=lambda path:FakeDoc(),
                renderer_factory=FakeRenderer,
                image_converter=lambda image:image,
                no_global_id_source_links=True,
            )

    def test_single_and_batch_filters_cannot_be_combined(self):
        root,registry,sc=self.fixture()
        with self.assertRaisesRegex(MODULE.Sc6PreviewError,"cannot be combined"):
            MODULE.build_sc6_previews(
                root,registry,root/"out",
                document_loader=lambda path:FakeDoc(),
                renderer_factory=FakeRenderer,
                image_converter=lambda image:image,
                only_storage_path=sc.relative_to(root).as_posix(),
                all_info_containers=True,
            )

    def test_single_container_filter_requires_one_exact_canonical_path(self):
        root,registry,sc=self.fixture()
        selected=sc.relative_to(root).as_posix()
        result=MODULE.build_sc6_previews(
            root,registry,root/"out",
            document_loader=lambda path:FakeDoc(),
            renderer_factory=FakeRenderer,
            image_converter=lambda image:image,
            only_storage_path=selected,
        )
        self.assertEqual(result["selection"]["scope"],"single-container")
        self.assertEqual(result["selection"]["storagePath"],selected)
        self.assertEqual(result["summary"]["scCandidates"],1)
        self.assertEqual(len(result["containers"]),1)
        with self.assertRaisesRegex(MODULE.Sc6PreviewError,"must match exactly one"):
            MODULE.build_sc6_previews(
                root,registry,root/"out-missing",
                document_loader=lambda path:FakeDoc(),
                renderer_factory=FakeRenderer,
                image_converter=lambda image:image,
                only_storage_path="attachment-assets/files/sc/info_missing.sc",
            )

    def test_render_failure_keeps_stage_and_traceback_for_diagnosis(self):
        root,registry,_sc=self.fixture()
        result=MODULE.build_sc6_previews(
            root,registry,root/"out",
            document_loader=lambda path:FakeDoc(),
            renderer_factory=FailingRenderer,
            image_converter=lambda image:image,
        )
        failure=result["containers"][0]["renderFailures"][0]
        self.assertEqual(failure["failureStage"],"renderer.render frame=0")
        self.assertIn("ValueError: not enough image data",failure["traceback"])
        self.assertEqual(failure["error"],"ValueError: not enough image data")

    def test_non_v6_header_is_skipped(self):
        root,registry,sc=self.fixture()
        binary=b"SC"+struct.pack("<II",5,4)+b"FBS1"
        sc.write_bytes(binary)
        data=json.loads(registry.read_text())
        data["assets"][0]["sizeBytes"]=len(binary)
        data["assets"][0]["sha256"]=hashlib.sha256(binary).hexdigest()
        write_json(registry,data)
        result=MODULE.build_sc6_previews(
            root,registry,root/"out",
            document_loader=lambda path: (_ for _ in ()).throw(AssertionError("v5 must not open")),
            renderer_factory=FakeRenderer,
            image_converter=lambda image:image,
        )
        self.assertEqual(result["summary"]["skippedNonV6OrInvalid"],1)
        self.assertEqual(result["summary"]["parsedV6Containers"],0)


if __name__=="__main__":
    unittest.main(verbosity=2)
