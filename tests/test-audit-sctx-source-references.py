#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/audit-sctx-source-references.py"
SPEC = importlib.util.spec_from_file_location("audit_sctx_source_references", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


class SctxSourceReferenceAuditTests(unittest.TestCase):
    def test_exact_csv_path_and_json_extensionless_path_with_uuid(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_json(root / "2d-assets/manifest.json", {
                "assets": [{"asset_path": "image/water.sctx", "stored_path": "2d-assets/image/water.sctx"}]
            })
            write_json(root / "3d-assets/manifest.json", {"assets": []})
            write_json(root / "attachment-assets/manifest.json", {
                "assets": [
                    {"asset_path": "sc/hero.sctx", "stored_path": "attachment-assets/files/sc/hero.sctx"},
                    {"asset_path": "sc/not-linked.sctx", "stored_path": "attachment-assets/files/sc/not-linked.sctx"},
                    {"asset_path": "sc/uuid-less.sctx", "stored_path": "attachment-assets/files/sc/uuid-less.sctx"}
                ]
            })
            write_json(root / "asset-map/manifest.json", {
                "chunks": {"assets": [{"path": "assets/part-0001.json"}]}
            })
            write_json(root / "asset-map/assets/part-0001.json", {"assets": [
                {"asset_filename": "image/water.sctx", "uuid": "7e654e71-3ef5-79b4-3ec5-61ff4d2af77d"},
                {"asset_filename": "sc/hero.sctx", "uuid": "7e654e71-1111-2222-3333-444444444444"},
                {"asset_filename": "sc/not-linked.sctx", "uuid": "7e654e71-aaaa-bbbb-cccc-555555555555"}
            ]})
            ui = root / "2d-assets/files/ui/character_renderer.json"
            write_json(ui, {
                "root": {"children": [{
                    "name": "placeholder",
                    "comps": [{
                        "_t": "Image",
                        "texture": "image/water | 7e654e71-3ef5-79b4-3ec5-61ff4d2af77d"
                    }]
                }]}
            })
            csv_path = root / "sig-csv-decoded/logic/skins.csv"
            csv_path.parent.mkdir(parents=True, exist_ok=True)
            csv_path.write_text(
                "GlobalID,Texture\n52000000,assets/sc/hero.sctx\n",
                encoding="utf-8",
            )

            report = MODULE.build_report(root)
            by_path = {row["path"]: row for row in report["candidates"]}
            water = by_path["image/water.sctx"]
            hero = by_path["sc/hero.sctx"]
            no_link = by_path["sc/not-linked.sctx"]
            uuid_less = by_path["sc/uuid-less.sctx"]

            self.assertEqual(water["sourceReferenceStatus"], "EXACT_PATH_AND_UUID_REFERENCE")
            self.assertEqual(water["sourceReferences"][0]["matchType"], "EXACT_PATH_WITHOUT_EXTENSION_AND_UUID")
            self.assertEqual(hero["sourceReferenceStatus"], "EXACT_PATH_REFERENCE")
            self.assertEqual(hero["sourceReferences"][0]["matchType"], "EXACT_PATH")
            self.assertEqual(no_link["sourceReferenceStatus"], "NO_EXACT_SOURCE_REFERENCE_IN_SCANNED_TEXT")
            self.assertEqual(uuid_less["uuidStatus"], "MISSING")
            self.assertEqual(report["summary"]["uniqueSctxPaths"], 4)
            self.assertEqual(report["summary"]["assetMapUniqueUuidCount"], 3)
            self.assertEqual(report["summary"]["assetMapUuidMissingCount"], 1)
            self.assertEqual(report["summary"]["assetMapUuidAmbiguousCount"], 0)
            self.assertEqual(report["summary"]["sourceFilesScanned"], 2)
            self.assertFalse(report["summary"]["sourceBytesModified"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
