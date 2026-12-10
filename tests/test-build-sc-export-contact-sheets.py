#!/usr/bin/env python3
"""Regression tests for exact dependency checks and SC v5 export preview flow."""
from __future__ import annotations
import hashlib
import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

MODULE_PATH=Path(__file__).resolve().parents[1]/"scripts"/"build-sc-export-contact-sheets.py"
SPEC=importlib.util.spec_from_file_location("build_sc_export_contact_sheets",MODULE_PATH)
MODULE=importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def write_json(path:Path,value:dict)->None:
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value),encoding="utf-8")


class ScExportPreviewTests(unittest.TestCase):
    def fixture(self):
        root=Path(tempfile.mkdtemp())
        sc=root/"attachment-assets/files/sc/building.sc"
        tex=root/"attachment-assets/files/sc/building.sctx"
        sc.parent.mkdir(parents=True)
        sc.write_bytes(b"SC"+struct.pack("<II",5,4)+b"FBS1"+b"\x28\xb5\x2f\xfd")
        tex.write_bytes(b"fake-but-hashed-texture")
        assets=[]
        for p,mime in [(sc,"application/vnd.supercell.sc"),(tex,"application/vnd.supercell.sctx")]:
            data=p.read_bytes()
            assets.append({"assetId":p.name,"storagePath":p.relative_to(root).as_posix(),
                "mimeType":mime,"sizeBytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),
                "assetVerificationStatus":"NEEDS_REVIEW"})
        registry=root/"registry.json"
        write_json(registry,{"catalog":{"gameDataVersion":"19.32.2"},"assets":assets})
        return root,registry

    def fake_runner(self, calls):
        def run(command,**kwargs):
            calls.append(command)
            if "--info" in command:
                return SimpleNamespace(returncode=0,stdout="Textures:    1\n  Texture 0: 4×4  pixel_type=ASTC  file=building.sctx\n",stderr="")
            if "--list" in command:
                return SimpleNamespace(returncode=0,stdout="  icon_cannon  (id=1, shapes=1, regions=4×4)\n",stderr="")
            if "--extract" in command:
                out=Path(command[command.index("-o")+1])
                out.mkdir(parents=True,exist_ok=True)
                from PIL import Image
                Image.new("RGBA",(4,4),(255,0,0,255)).save(out/"icon_cannon.png",format="PNG")
                return SimpleNamespace(returncode=0,stdout="Extracted",stderr="")
            raise AssertionError(command)
        return run

    def test_v5_with_exact_texture_dependency_is_extracted(self):
        root,registry=self.fixture()
        calls=[]
        report=MODULE.build_sc_export_previews(
            root,registry,root/"out",runner=self.fake_runner(calls)
        )
        self.assertEqual(report["summary"]["scV5PreviewContainers"],1)
        self.assertEqual(report["summary"]["exportsDiscovered"],1)
        self.assertEqual(report["summary"]["extractedPngs"],1)
        self.assertTrue(report["previewOnly"])
        self.assertFalse(report["sourceModified"])
        self.assertEqual(report["artworkMappingsCreated"],0)
        self.assertTrue(any("--extract" in command for command in calls))

    def test_missing_texture_dependency_skips_extraction(self):
        root,registry=self.fixture()
        tex=root/"attachment-assets/files/sc/building.sctx"
        tex.unlink()
        data=json.loads(registry.read_text())
        data["assets"]=[x for x in data["assets"] if not x["storagePath"].endswith(".sctx")]
        write_json(registry,data)
        calls=[]
        report=MODULE.build_sc_export_previews(
            root,registry,root/"out",runner=self.fake_runner(calls)
        )
        self.assertEqual(report["summary"]["missingTextureDependencies"],1)
        self.assertFalse(any("--extract" in command for command in calls))

    def test_non_v5_candidate_is_skipped(self):
        root,registry=self.fixture()
        sc=root/"attachment-assets/files/sc/building.sc"
        sc.write_bytes(b"SC"+struct.pack("<II",4,4)+b"DATA")
        data=json.loads(registry.read_text())
        entry=next(x for x in data["assets"] if x["storagePath"].endswith(".sc"))
        entry["sizeBytes"]=sc.stat().st_size
        entry["sha256"]=hashlib.sha256(sc.read_bytes()).hexdigest()
        write_json(registry,data)
        calls=[]
        report=MODULE.build_sc_export_previews(
            root,registry,root/"out",runner=self.fake_runner(calls)
        )
        self.assertEqual(report["summary"]["skippedNonV5OrInvalid"],1)
        self.assertEqual(calls,[])


if __name__=="__main__":
    unittest.main(verbosity=2)
