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
from types import SimpleNamespace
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


class Sc6PreviewTests(unittest.TestCase):
    def test_sctx_decoder_returns_pillow_image_for_renderer_atlas(self):
        root, _registry, sc = self.fixture()
        sidecar = sc.parent / "buildings_texture.sctx"
        sidecar.write_bytes(b"decoded-by-fixture")
        doc = SimpleNamespace(path=sc)
        expected = Image.new("RGBA", (2, 2), (12, 34, 56, 255))
        helper = SimpleNamespace(
            decode_sctx_mip0=lambda binary, **kwargs: (expected.copy(), {"status": "OK"})
        )
        audit = SimpleNamespace(
            parse_sctx=lambda binary: {"containerStatus": "STRUCTURE_VALID"},
            decompress_zstd=lambda payload, maximum: payload,
        )
        embedded_image = Image.new("RGBA", (1, 1), (1, 2, 3, 255))
        decoder = MODULE.make_sctx_texture_decoder(
            lambda _doc, _texture: embedded_image,
            helper,
            audit,
            lambda *_args: b"",
        )

        decoded = decoder(doc, {"external_texture": sidecar.name})
        self.assertIsInstance(decoded, Image.Image)
        self.assertEqual(decoded.getpixel((0, 0)), (12, 34, 56, 255))
        self.assertIs(decoder(doc, {"external_texture": "embedded.ktx"}), embedded_image)

    def test_sctx_decoder_rejects_missing_and_escaping_sidecars(self):
        root, _registry, sc = self.fixture()
        doc = SimpleNamespace(path=sc)
        helper = SimpleNamespace(
            decode_sctx_mip0=lambda binary, **kwargs: (
                Image.new("RGBA", (1, 1), (0, 0, 0, 255)), {}
            )
        )
        audit = SimpleNamespace(
            parse_sctx=lambda binary: {},
            decompress_zstd=lambda payload, maximum: payload,
        )
        decoder = MODULE.make_sctx_texture_decoder(
            lambda _doc, _texture: Image.new("RGBA", (1, 1)),
            helper,
            audit,
            lambda *_args: b"",
        )

        with self.assertRaisesRegex(MODULE.Sc6PreviewError, "sidecar missing"):
            decoder(doc, {"external_texture": "missing.sctx"})
        with self.assertRaises(MODULE.Sc6PreviewError):
            decoder(doc, {"external_texture": "../outside.sctx"})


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
