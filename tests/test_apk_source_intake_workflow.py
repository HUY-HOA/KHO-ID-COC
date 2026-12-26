from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github" / "workflows" / "build-apk-asset-catalog.yml").read_text(encoding="utf-8")
INDEXER = (ROOT / "scripts" / "index-apk-assets.py").read_text(encoding="utf-8")
CATALOG = (ROOT / "scripts" / "build-catalog.mjs").read_text(encoding="utf-8")
SCINDEX = (ROOT / "scripts" / "prepare-scindex.mjs").read_text(encoding="utf-8")
ARTWORK = (ROOT / "scripts" / "populate-artwork-asset-inventory.py").read_text(encoding="utf-8")
ARTWORK_ITEMS = (ROOT / "scripts" / "build-artwork-item-inventory.py").read_text(encoding="utf-8")
LINKS_3D = (ROOT / "scripts" / "build-logic-3d-asset-links.py").read_text(encoding="utf-8")


class APKSourceIntakeWorkflowTests(unittest.TestCase):
    def test_source_is_explicit_and_versioned(self):
        for field in (
            "source_repository", "source_release_tag", "source_apk_asset_name",
            "apk_build_version", "expected_game_data_fingerprint", "expected_sha256",
            "expected_version_code", "expected_signing_cert_sha256",
        ):
            self.assertIn(field + ":", WORKFLOW)
        self.assertIn("type: boolean", WORKFLOW)
        self.assertRegex(WORKFLOW, r"publish_to_main:[\s\S]{0,180}default: false")

    def test_private_source_download_is_scoped_and_hash_checked(self):
        self.assertIn("secrets.SOURCE_APK_ACCESS_TOKEN || github.token", WORKFLOW)
        self.assertIn("SOURCE_REPOSITORY: ${{ inputs.source_repository }}", WORKFLOW)
        self.assertIn('[[ "$SOURCE_APK_ASSET_NAME" == "$(basename "$SOURCE_APK_ASSET_NAME")" ]]', WORKFLOW)
        self.assertIn('gh release download "$SOURCE_RELEASE_TAG"', WORKFLOW)
        self.assertIn('if [ "$actual_sha256" != "$normalized_expected_sha" ]; then', WORKFLOW)
        self.assertIn("unzip -tq .work/source.apk", WORKFLOW)
        self.assertIn("SOURCE_APK_SHA256=$actual_sha256", WORKFLOW)
        self.assertIn('[[ "$APK_BUILD_VERSION" =~ ^[A-Za-z0-9._+-]+$ ]]', WORKFLOW)
        self.assertIn('[[ "$EXPECTED_GAME_DATA_FINGERPRINT" =~ ^[A-Za-z0-9._-]+$ ]]', WORKFLOW)
        self.assertIn('[[ -z "$EXPECTED_VERSION_CODE" || "$EXPECTED_VERSION_CODE" =~ ^[0-9]+$ ]]', WORKFLOW)
        self.assertIn('echo "APK_BUILD_VERSION=$APK_BUILD_VERSION"', WORKFLOW)
        self.assertNotIn('echo "APK_BUILD_VERSION=${{ inputs.apk_build_version }}"', WORKFLOW)

    def test_android_package_version_and_signer_are_checked(self):
        for token in (
            "dump badging", "verify --verbose --print-certs",
            '"com.supercell.clashofclans"', 'os.environ["APK_BUILD_VERSION"]',
            "EXPECTED_VERSION_CODE", "APK_SIGNING_CERT_SHA256",
        ):
            self.assertIn(token, WORKFLOW)

    def test_embedded_fingerprint_is_required_to_match(self):
        self.assertIn("EXPECTED_GAME_DATA_FINGERPRINT", WORKFLOW)
        self.assertIn('if [ "$version" != "$EXPECTED_GAME_DATA_FINGERPRINT" ]; then', WORKFLOW)
        self.assertIn("Embedded fingerprint mismatch", WORKFLOW)

    def test_publication_defaults_to_validate_only_and_requires_owner_gate(self):
        self.assertIn('if [ "$PUBLISH_TO_MAIN" != "true" ]; then', WORKFLOW)
        self.assertIn('if [ "$CATALOG_PUBLISH_APPROVED" != "true" ]; then', WORKFLOW)
        self.assertIn("vars.COC_ID_LIO_CATALOG_PUBLISH_APPROVED", WORKFLOW)
        self.assertLess(WORKFLOW.index('if [ "$CATALOG_PUBLISH_APPROVED" != "true" ]; then'),
                        WORKFLOW.index("scripts/write-catalog-pointer.py"))
        self.assertIn("validated_only_latest_pointer_unchanged", WORKFLOW)

    def test_build_steps_no_longer_pin_legacy_apk_source_or_version(self):
        for content in (WORKFLOW, INDEXER, CATALOG, SCINDEX, ARTWORK, ARTWORK_ITEMS, LINKS_3D):
            self.assertNotIn("HUY-HOA/COC-LIO", content)
            self.assertNotIn("19.32.4", content)
            self.assertNotIn("99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0", content)
        self.assertIn('os.environ.get("GAME_VERSION", "unknown")', INDEXER)
        self.assertIn("SOURCE_REPOSITORY_URL", CATALOG)
        self.assertIn("source_repository: process.env.SOURCE_REPOSITORY_URL", SCINDEX)
        self.assertIn('apk_manifest = read_json(root / "apk-assets" / "manifest.json")', ARTWORK)
        self.assertIn('apk_manifest = read_json(root / "apk-assets" / "manifest.json")', ARTWORK_ITEMS)
        self.assertIn('apk_manifest = read_json(root / "apk-assets" / "manifest.json")', LINKS_3D)

    def test_validation_report_is_saved_without_publishing_apk_binary(self):
        self.assertIn(".work/source-intake-validation.json", WORKFLOW)
        self.assertIn("retention-days: 14", WORKFLOW)
        artifact_block = WORKFLOW.split("Upload compact APK source validation report", 1)[-1]
        self.assertIn(".work/source-intake-validation.json", artifact_block)
        self.assertNotIn(".work/source.apk", artifact_block)


if __name__ == "__main__":
    unittest.main()
