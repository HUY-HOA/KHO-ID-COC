from __future__ import annotations

import hashlib
import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "populate-artwork-asset-inventory.py"
SPEC = importlib.util.spec_from_file_location("populate_artwork_asset_inventory", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)

GAME_VERSION = "26.12.30"
APK_BUILD = "26.12.29"
APK_SHA = "b" * 64


def png_stub(width: int, height: int) -> bytes:
    return b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", width, height) + bytes([8, 6, 0, 0, 0])


class PopulateArtworkAssetInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / GAME_VERSION
        self.root.mkdir()
        self.apk_assets = self.root / "apk-assets"
        self.apk_assets.mkdir()
        (self.apk_assets / "manifest.json").write_text(json.dumps({
            "game_version": GAME_VERSION,
            "apk_build_version": APK_BUILD,
            "source": {
                "apk_name": "verified-source.apk",
                "apk_sha256": APK_SHA,
                "apk_size_bytes": 987654,
            },
        }), encoding="utf-8")
        self.registry_dir = self.root / "artwork-registry"
        self.registry_dir.mkdir()
        self.registry_path = self.registry_dir / "registry.json"
        self.inventory_path = self.registry_dir / "item-inventory.candidates.json"
        self.inventory_path.write_text(
            json.dumps({"items": []}),
            encoding="utf-8",
        )
        self.registry = {
            "schemaVersion": 1,
            "catalog": {
                "gameDataVersion": GAME_VERSION,
                "sourceApkBuildVersion": APK_BUILD,
                "sourceApkSha256": APK_SHA,
            },
            "sourceInventory": {
                "path": "artwork-registry/item-inventory.candidates.json",
                "sha256": hashlib.sha256(self.inventory_path.read_bytes()).hexdigest(),
            },
            "items": [],
            "assets": [],
            "mappings": [],
        }
        self.registry_path.write_text(
            json.dumps(self.registry),
            encoding="utf-8",
        )
        self.two_d_storage = self.root / "2d-assets" / "files"
        self.three_d_storage = self.root / "3d-assets" / "sc3d"
        self.attachment_storage = self.root / "attachment-assets" / "files"
        self.two_d_storage.mkdir(parents=True)
        self.three_d_storage.mkdir(parents=True)
        self.attachment_storage.mkdir(parents=True)

        self.png = png_stub(32, 24)
        self.glb = b"GLB fixture bytes"
        self.sctx = b"SCTX fixture bytes"
        (self.two_d_storage / "icon.png").write_bytes(self.png)
        (self.three_d_storage / "model.glb").write_bytes(self.glb)
        (self.attachment_storage / "ui" / "icon.sctx").parent.mkdir(parents=True)
        (self.attachment_storage / "ui" / "icon.sctx").write_bytes(self.sctx)

        self.write_manifest(
            "2d-assets",
            {"stored_path": "icon.png", "archive_path": "assets/ui/icon.png",
             "asset_path": "ui/icon.png", "extension": ".png", "size_bytes": len(self.png),
             "sha256": hashlib.sha256(self.png).hexdigest()},
        )
        self.write_manifest(
            "3d-assets",
            {"stored_path": "sc3d/model.glb", "archive_path": "assets/sc3d/model.glb",
             "asset_path": "sc3d/model.glb", "extension": ".glb", "size_bytes": len(self.glb),
             "sha256": hashlib.sha256(self.glb).hexdigest()},
        )
        self.write_manifest(
            "attachment-assets",
            {"stored_path": "attachment-assets/files/ui/icon.sctx",
             "archive_path": "assets/base-attachments/example.scattachment",
             "asset_path": "ui/icon.sctx", "extension": ".sctx", "size_bytes": len(self.sctx),
             "sha256": hashlib.sha256(self.sctx).hexdigest()},
        )

    def tearDown(self):
        self.temp.cleanup()

    def write_manifest(self, namespace: str, entry: dict) -> None:
        directory = self.root / namespace
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "manifest.json").write_text(
            json.dumps({"assets": [entry]}),
            encoding="utf-8",
        )

    def test_uses_source_identity_from_versioned_apk_manifest(self):
        result, _ = MODULE.build_asset_inventory(self.root, self.registry_path)
        self.assertEqual(result["catalog"]["gameDataVersion"], GAME_VERSION)
        self.assertEqual(result["catalog"]["sourceApkBuildVersion"], APK_BUILD)
        self.assertEqual(result["catalog"]["sourceApkSha256"], APK_SHA)
        self.assertTrue(all(asset["assetId"].startswith(f"apk:{GAME_VERSION}:") for asset in result["assets"]))

    def test_indexes_three_namespaces_without_mapping_items(self):
        result, summary = MODULE.build_asset_inventory(self.root, self.registry_path)
        self.assertEqual(summary["addedAssets"], 3)
        self.assertEqual(summary["namespaceCounts"], {"2d": 1, "3d": 1, "attachment": 1})
        self.assertEqual(summary["mappingCount"], 0)
        self.assertTrue(all(item["assetId"].startswith(f"apk:{GAME_VERSION}:") for item in result["assets"]))
        self.assertTrue(all(item["sourceApkSha256"] == APK_SHA for item in result["assets"]))
        self.assertEqual(len(result["items"]), 0)
        self.assertEqual(len(result["mappings"]), 0)

        png, glb, sctx = sorted(result["assets"], key=lambda item: item["assetId"])
        png = next(item for item in result["assets"] if item["mimeType"] == "image/png")
        self.assertEqual((png["width"], png["height"]), (32, 24))
        self.assertEqual(png["assetVerificationStatus"], "NEEDS_REVIEW")
        self.assertEqual(png["declaredBase"], "UNKNOWN")
        self.assertEqual(png["verifiedBase"], "UNKNOWN")
        self.assertEqual(png["assetRole"], "UNKNOWN")
        self.assertTrue(png["storagePath"].startswith("2d-assets/files/"))
        self.assertTrue(any(item["storagePath"].startswith("3d-assets/") for item in result["assets"]))
        self.assertTrue(any(item["storagePath"].startswith("attachment-assets/files/") for item in result["assets"]))

    def test_is_idempotent_and_does_not_duplicate_existing_assets(self):
        first, first_summary = MODULE.build_asset_inventory(self.root, self.registry_path)
        self.registry_path.write_text(json.dumps(first), encoding="utf-8")
        second, second_summary = MODULE.build_asset_inventory(self.root, self.registry_path)
        self.assertEqual(first_summary["addedAssets"], 3)
        self.assertEqual(second_summary["addedAssets"], 0)
        self.assertEqual(len(second["assets"]), 3)

    def test_skips_non_visual_entries(self):
        manifest_path = self.root / "2d-assets" / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["assets"].append({
            "stored_path": "layout.json",
            "archive_path": "assets/layout.json",
            "asset_path": "layout.json",
            "extension": ".json",
            "size_bytes": 2,
            "sha256": "0" * 64,
        })
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        _, summary = MODULE.build_asset_inventory(self.root, self.registry_path)
        self.assertEqual(summary["skippedNonVisualManifestEntries"], 1)

    def test_fails_on_manifest_hash_mismatch(self):
        manifest_path = self.root / "2d-assets" / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["assets"][0]["sha256"] = "0" * 64
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, "SHA-256 missing or mismatched"):
            MODULE.build_asset_inventory(self.root, self.registry_path)

    def test_fails_on_png_without_valid_ihdr(self):
        path = self.two_d_storage / "icon.png"
        path.write_bytes(b"not a png")
        manifest_path = self.root / "2d-assets" / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["assets"][0]["size_bytes"] = path.stat().st_size
        manifest["assets"][0]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, "does not contain a PNG IHDR"):
            MODULE.build_asset_inventory(self.root, self.registry_path)

    def test_fails_on_unsafe_attachment_storage_path(self):
        manifest_path = self.root / "attachment-assets" / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["assets"][0]["stored_path"] = "../../outside.sctx"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, "unsafe relative path"):
            MODULE.build_asset_inventory(self.root, self.registry_path)


if __name__ == "__main__":
    unittest.main()
