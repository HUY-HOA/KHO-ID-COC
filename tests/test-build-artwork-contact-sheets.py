#!/usr/bin/env python3
"""Regression tests for PNG contact-sheet generation and integrity checks."""
from __future__ import annotations
import hashlib, importlib.util, json, tempfile, unittest
from pathlib import Path
from PIL import Image

MODULE_PATH=Path(__file__).resolve().parents[1]/"scripts"/"build-artwork-contact-sheets.py"
SPEC=importlib.util.spec_from_file_location("build_artwork_contact_sheets",MODULE_PATH)
MODULE=importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)
build_contact_sheets=MODULE.build_contact_sheets
ContactSheetError=MODULE.ContactSheetError

def write_json(path:Path,value:dict)->None:
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value),encoding="utf-8")

class ContactSheetTests(unittest.TestCase):
    def fixture(self):
        root=Path(tempfile.mkdtemp())
        binary=root/"2d-assets/files/icon.png"
        binary.parent.mkdir(parents=True)
        Image.new("RGBA",(32,24),(255,0,0,255)).save(binary,format="PNG")
        data=binary.read_bytes()
        asset={"assetId":"apk:19.32.2:2d-assets/files/icon.png","sourceProvider":"APK",
            "sourceApkPath":"assets/icon.png","assetTitle":"Test icon","declaredBase":"UNKNOWN",
            "verifiedBase":"UNKNOWN","assetRole":"UNKNOWN","mimeType":"image/png",
            "width":32,"height":24,"sizeBytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),
            "storagePath":"2d-assets/files/icon.png","assetVerificationStatus":"NEEDS_REVIEW"}
        registry=root/"registry.json"
        write_json(registry,{"catalog":{"gameDataVersion":"19.32.2"},"assets":[asset]})
        return root,registry

    def test_builds_preview_but_does_not_approve_mapping(self):
        root,registry=self.fixture()
        result=build_contact_sheets(root,registry,root/"out",columns=2,rows=2)
        self.assertEqual(result["counts"]["pngCandidates"],1)
        self.assertEqual(result["counts"]["verifiedPngBinaries"],1)
        self.assertEqual(result["counts"]["contactSheets"],1)
        self.assertTrue(result["previewOnly"])
        self.assertFalse(result["runtimeApprovalChanged"])
        self.assertEqual(result["artworkMappingsCreated"],0)
        self.assertTrue((root/"out/2d-assets/contact-sheet-001.png").is_file())

    def test_hash_mismatch_fails_closed(self):
        root,registry=self.fixture()
        data=json.loads(registry.read_text())
        data["assets"][0]["sha256"]="0"*64
        write_json(registry,data)
        with self.assertRaisesRegex(ContactSheetError,"SHA-256 mismatch"):
            build_contact_sheets(root,registry,root/"out")

    def test_png_mime_and_extension_must_agree(self):
        root,registry=self.fixture()
        data=json.loads(registry.read_text())
        data["assets"][0]["mimeType"]="application/octet-stream"
        write_json(registry,data)
        with self.assertRaisesRegex(ContactSheetError,"PNG extension and MIME"):
            build_contact_sheets(root,registry,root/"out")

if __name__=="__main__":
    unittest.main(verbosity=2)
