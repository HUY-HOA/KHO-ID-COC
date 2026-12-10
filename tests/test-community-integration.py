#!/usr/bin/env python3
"""Static contract checks for the community browser and Android copy-in client."""
from pathlib import Path
import struct
import unittest

ROOT = Path(__file__).resolve().parents[1]
COMMUNITY = ROOT / "docs" / "community"
ANDROID = ROOT / "integrations" / "android"


class CommunityIntegrationTests(unittest.TestCase):
    def test_community_page_loads_local_assets(self):
        html = (COMMUNITY / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="styles.css"', html)
        self.assertIn('src="app.js"', html)
        for element_id in (
            "search-form", "search-input", "status", "stats", "results",
            "detail-panel", "source-references", "asset-results",
        ):
            self.assertIn('id="' + element_id + '"', html)

    def test_pwa_app_shell_files_exist(self):
        manifest = (COMMUNITY / "manifest.webmanifest").read_text(encoding="utf-8")
        worker = (COMMUNITY / "service-worker.js").read_text(encoding="utf-8")
        icon = (COMMUNITY / "icon.svg").read_text(encoding="utf-8")
        app = (COMMUNITY / "app.js").read_text(encoding="utf-8")
        self.assertIn('"start_url": "/community/"', manifest)
        self.assertIn("serviceWorker", app)
        self.assertIn("addEventListener", worker)
        self.assertIn("<svg", icon)
        self.assertIn("192x192", manifest)
        self.assertIn("512x512", manifest)
        self.assertIn("icon-192.png", manifest)
        self.assertIn("icon-512.png", manifest)

    def test_pwa_raster_icon_dimensions(self):
        signature = bytes([137, 80, 78, 71, 13, 10, 26, 10])
        for size in (192, 512):
            path = COMMUNITY / f"icon-{size}.png"
            payload = path.read_bytes()
            self.assertTrue(payload.startswith(signature), path)
            width, height = struct.unpack(">II", payload[16:24])
            self.assertEqual((width, height), (size, size), path)

    def test_install_prompt_is_wired(self):
        html = (COMMUNITY / "index.html").read_text(encoding="utf-8")
        app = (COMMUNITY / "app.js").read_text(encoding="utf-8")
        self.assertIn('id="install-app"', html)
        self.assertIn("beforeinstallprompt", app)
        self.assertIn("appinstalled", app)

    def test_browser_uses_active_pointer_and_exact_indexes(self):
        source = (COMMUNITY / "app.js").read_text(encoding="utf-8")
        for token in (
            "data/latest.json",
            "global-id-index/manifest.json",
            "asset-map/manifest.json",
            "by_global_id",
            "asset_key_index_path",
            'reference.status === "matched"',
            "stored_in_repository",
            "sha256",
        ):
            self.assertIn(token, source)
        self.assertNotIn("api.github.com", source)
        self.assertNotIn("github_pat_", source.lower())

    def test_android_client_is_versioned_and_hash_verified(self):
        source = (ANDROID / "ClashArchiveClient.kt").read_text(encoding="utf-8")
        for token in (
            "fun lookupGlobalId",
            "fun downloadAsset",
            "data/latest.json",
            "global-id-index/manifest.json",
            "asset_key_index_path",
            "stored_in_repository",
            "MessageDigest.getInstance",
            "SHA-256",
            "safeRelative",
        ):
            self.assertIn(token, source)
        self.assertNotIn("github_pat_", source.lower())
        self.assertNotIn("ghp_", source.lower())

    def test_android_readme_documents_worker_thread_and_permission(self):
        readme = (ANDROID / "README.md").read_text(encoding="utf-8")
        self.assertIn("Dispatchers.IO", readme)
        self.assertIn("android.permission.INTERNET", readme)
        self.assertIn("SHA-256", readme)
        self.assertIn("coc-id-lio-api.coc-id-lio.workers.dev", readme)


if __name__ == "__main__":
    unittest.main()
