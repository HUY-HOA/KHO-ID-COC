#!/usr/bin/env python3
"""Regression tests for SCTX ASTC mip-0 preview generation."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "build-sctx-contact-sheets.py"
SPEC = importlib.util.spec_from_file_location("build_sctx_contact_sheets", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def fake_metadata(binary: bytes) -> dict:
    return {
        "containerStatus": "STRUCTURE_VALID",
        "texture": {"pixelFormatId": 208, "pixelFormatName": "ASTC_RGBA8_6x6",
                    "width": 6, "height": 6, "declaredDataLength": 16},
        "texturePayload": {"offset": 4, "compression": "RAW", "decodedLength": 16,
                           "decodedSha256": hashlib.sha256(binary[4:]).hexdigest()},
        "mainMetadata": {"mipmaps": [{
            "level": 0, "width": 6, "height": 6, "offset": 0,
            "expectedLength": 16, "storedLength": 16, "sizeStatus": "MATCH",
            "hashStatus": "MATCH", "payloadStatus": "VALID"
        }]}
    }


def fake_decoder(data: bytes, width: int, height: int, block_width: int, block_height: int) -> bytes:
    if len(data) != 16 or (width, height, block_width, block_height) != (6, 6, 6, 6):
        raise ValueError("unexpected ASTC test arguments")
    return bytes((0, 0, 255, 255)) * (width * height)


class SctxPreviewTests(unittest.TestCase):
    def fixture(self):
        root = Path(tempfile.mkdtemp())
        binary = root / "attachment-assets/files/test.sctx"
        binary.parent.mkdir(parents=True)
        raw = b"HEAD" + bytes(range(16))
        binary.write_bytes(raw)
        asset = {
            "assetId": "apk:19.32.2:attachment-assets/files/test.sctx",
            "assetTitle": "Test SCTX",
            "mimeType": "application/vnd.supercell.sctx",
            "sizeBytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "storagePath": "attachment-assets/files/test.sctx",
            "assetVerificationStatus": "NEEDS_REVIEW"
        }
        registry = root / "registry.json"
        write_json(registry, {"catalog": {"gameDataVersion": "19.32.2"}, "assets": [asset]})
        return root, registry

    def test_builds_preview_without_changing_approval_or_mapping(self):
        root, registry = self.fixture()
        result = MODULE.build_contact_sheets(
            root, registry, root / "out",
            parser=fake_metadata,
            astc_decoder=fake_decoder,
            zstd_decompressor=lambda payload, maximum: payload,
        )
        self.assertEqual(result["counts"]["sctxCandidates"], 1)
        self.assertEqual(result["counts"]["integrityVerifiedBinaries"], 1)
        self.assertEqual(result["counts"]["decodedMip0Previews"], 1)
        self.assertEqual(result["counts"]["decodeFailures"], 0)
        self.assertEqual(result["counts"]["contactSheets"], 1)
        self.assertTrue(result["previewOnly"])
        self.assertFalse(result["runtimeApprovalChanged"])
        self.assertEqual(result["artworkMappingsCreated"], 0)
        output = root / "out/attachment-assets/sctx-contact-sheet-001.png"
        self.assertTrue(output.is_file())
        with Image.open(output) as image:
            image.verify()
        self.assertEqual(result["assets"][0]["previewDecode"], "ASTC_MIP0_DECODED")

    def test_namespace_filter_limits_preview_to_requested_storage_group(self):
        root, registry = self.fixture()
        second = root / "3d-assets/sc3d/test.sctx"
        second.parent.mkdir(parents=True)
        raw = b"HEAD" + bytes(range(16))
        second.write_bytes(raw)
        payload = json.loads(registry.read_text(encoding="utf-8"))
        original = payload["assets"][0]
        second_asset = {
            **original,
            "assetId": "apk:19.32.2:3d-assets/sc3d/test.sctx",
            "assetTitle": "3D texture test",
            "storagePath": "3d-assets/sc3d/test.sctx",
        }
        payload["assets"].append(second_asset)
        write_json(registry, payload)

        result = MODULE.build_contact_sheets(
            root, registry, root / "filtered-out",
            namespaces={"3d-assets"},
            parser=fake_metadata,
            astc_decoder=fake_decoder,
            zstd_decompressor=lambda payload, maximum: payload,
        )
        self.assertEqual(result["counts"]["registrySctxCandidates"], 2)
        self.assertEqual(result["counts"]["sctxCandidates"], 1)
        self.assertEqual(result["counts"]["decodedMip0Previews"], 1)
        self.assertEqual(result["counts"]["namespaceFilters"], ["3d-assets"])
        self.assertEqual([sheet["namespace"] for sheet in result["sheets"]], ["3d-assets"])
        self.assertTrue((root / "filtered-out/3d-assets/sctx-contact-sheet-001.png").is_file())


    def test_exact_storage_path_filter_selects_only_requested_sctx_assets(self):
        root, registry = self.fixture()
        first_path = "attachment-assets/files/test.sctx"
        second_path = "attachment-assets/files/sc/building_bases_0.sctx"
        second = root / second_path
        second.parent.mkdir(parents=True)
        raw = b"HEAD" + bytes(range(16))
        second.write_bytes(raw)
        data = json.loads(registry.read_text(encoding="utf-8"))
        data["assets"].append({
            **data["assets"][0],
            "assetId": "apk:19.32.2:" + second_path,
            "assetTitle": "Builder Base texture 0",
            "storagePath": second_path,
        })
        write_json(registry, data)

        result = MODULE.build_contact_sheets(
            root, registry, root / "exact-filter",
            storage_paths={first_path, second_path},
            parser=fake_metadata,
            astc_decoder=fake_decoder,
            zstd_decompressor=lambda payload, maximum: payload,
        )
        self.assertEqual(result["counts"]["registrySctxCandidates"], 2)
        self.assertEqual(result["counts"]["sctxCandidates"], 2)
        self.assertEqual(result["counts"]["integrityVerifiedBinaries"], 2)
        self.assertEqual(result["counts"]["decodedMip0Previews"], 2)
        self.assertEqual(result["counts"]["decodeFailures"], 0)
        self.assertEqual(set(result["counts"]["storagePathFilters"]), {first_path, second_path})
        self.assertEqual({row["storagePath"] for row in result["assets"]}, {first_path, second_path})
        self.assertEqual(result["artworkMappingsCreated"], 0)
        self.assertFalse(result["runtimeApprovalChanged"])

    def test_exact_storage_path_filter_rejects_missing_registry_asset(self):
        root, registry = self.fixture()
        with self.assertRaisesRegex(MODULE.PreviewError, "missing from canonical registry"):
            MODULE.build_contact_sheets(
                root, registry, root / "missing-filter",
                storage_paths={"attachment-assets/files/sc/not_present.sctx"},
                parser=fake_metadata,
                astc_decoder=fake_decoder,
                zstd_decompressor=lambda payload, maximum: payload,
            )

    def test_unknown_namespace_filter_fails_closed(self):
        root, registry = self.fixture()
        with self.assertRaisesRegex(MODULE.PreviewError, "Unsupported namespace"):
            MODULE.build_contact_sheets(
                root, registry, root / "out",
                namespaces={"external"},
                parser=fake_metadata,
                astc_decoder=fake_decoder,
                zstd_decompressor=lambda payload, maximum: payload,
            )

    def test_hash_mismatch_fails_closed(self):
        root, registry = self.fixture()
        payload = json.loads(registry.read_text())
        payload["assets"][0]["sha256"] = "0" * 64
        write_json(registry, payload)
        with self.assertRaisesRegex(MODULE.PreviewError, "SHA-256 mismatch"):
            MODULE.build_contact_sheets(
                root, registry, root / "out",
                parser=fake_metadata,
                astc_decoder=fake_decoder,
                zstd_decompressor=lambda payload, maximum: payload,
            )

    def test_bad_mipmap_is_not_rendered(self):
        root, registry = self.fixture()
        def bad_metadata(binary):
            result = fake_metadata(binary)
            result["mainMetadata"]["mipmaps"][0]["payloadStatus"] = "MISMATCH"
            return result
        result = MODULE.build_contact_sheets(
            root, registry, root / "out",
            parser=bad_metadata,
            astc_decoder=fake_decoder,
            zstd_decompressor=lambda payload, maximum: payload,
        )
        self.assertEqual(result["counts"]["decodedMip0Previews"], 0)
        self.assertEqual(result["counts"]["decodeFailures"], 1)
        self.assertEqual(result["assets"][0]["previewDecode"], "FAILED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
