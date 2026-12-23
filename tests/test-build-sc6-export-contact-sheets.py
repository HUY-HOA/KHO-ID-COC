#!/usr/bin/env python3
"""Tests for SC2 v6 parser/preview gates with injected reader and renderer."""
from __future__ import annotations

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
