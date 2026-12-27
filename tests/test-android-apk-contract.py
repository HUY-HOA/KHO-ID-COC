#!/usr/bin/env python3
"""Static checks for the CoC ID LIO Android WebView wrapper."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
ANDROID = ROOT / "android"
PWA = ROOT / "docs" / "community"


class AndroidApkContractTests(unittest.TestCase):
    def test_android_project_has_required_gradle_files(self):
        for relative in (
            "settings.gradle.kts",
            "build.gradle.kts",
            "gradle.properties",
            "app/build.gradle.kts",
            "app/src/main/AndroidManifest.xml",
            "app/src/main/java/com/cocidl/app/MainActivity.java",
            "app/src/main/res/layout/activity_main.xml",
        ):
            self.assertTrue((ANDROID / relative).is_file(), relative)

    def test_app_is_a_webview_shell_and_does_not_bundle_game_binary_data(self):
        activity = (ANDROID / "app/src/main/java/com/cocidl/app/MainActivity.java").read_text(encoding="utf-8")
        manifest = (ANDROID / "app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
        self.assertIn("WebViewAssetLoader", activity)
        self.assertIn("raw.githubusercontent.com", activity)
        self.assertIn("/HUY-HOA/KHO-ID-COC/main/", activity)
        self.assertIn("setAllowFileAccess(false)", activity)
        self.assertIn("setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW)", activity)
        self.assertIn("android.permission.INTERNET", manifest)
        self.assertNotIn('usesCleartextTraffic="true"', manifest)
        asset_root = ANDROID / "app/src/main/assets"
        self.assertFalse(asset_root.exists(), "PWA files are copied during the CI build, not maintained as a second source")

    def test_pwa_data_transport_is_canonical_raw_repository(self):
        app = (PWA / "app.js").read_text(encoding="utf-8")
        client = (PWA / "github-static-client.mjs").read_text(encoding="utf-8")
        combined = app + "\n" + client
        self.assertIn("raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main/", app)
        self.assertIn("raw.githubusercontent.com", client)
        for forbidden in (
            "workers.dev",
            "api.clashofclans",
            "clashofclans.fandom.com",
            "clash.ninja",
            "api.github.com",
        ):
            self.assertNotIn(forbidden, combined.lower())

    def test_build_workflow_copies_pwa_and_uploads_apk_artifact(self):
        workflow = (ROOT / ".github/workflows/build-android-apk.yml").read_text(encoding="utf-8")
        self.assertIn("docs/community/", workflow)
        self.assertIn("assembleDebug", workflow)
        self.assertIn("actions/upload-artifact@v4", workflow)
        self.assertIn("CoC-ID-LIO-debug-APK", workflow)

    def test_existing_pwa_assets_are_present(self):
        for relative in (
            "index.html",
            "app.js",
            "github-static-client.mjs",
            "styles.css",
            "manifest.webmanifest",
            "service-worker.js",
        ):
            self.assertTrue((PWA / relative).is_file(), relative)
        html = (PWA / "index.html").read_text(encoding="utf-8")
        self.assertIn("KHO-ID-COC", html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
