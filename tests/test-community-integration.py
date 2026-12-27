#!/usr/bin/env python3
"""Static contract checks for the community browser, API Worker and Android client."""
from pathlib import Path
import json
import re
import struct
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
COMMUNITY = ROOT / "docs" / "community"
ANDROID = ROOT / "integrations" / "android"
DART = ROOT / "integrations" / "dart" / "coc_id_archive"
API_WORKER = ROOT / "cloudflare" / "workers" / "coc-id-lio-api" / "src" / "index.js"
COMMUNITY_WORKER = ROOT / "cloudflare" / "workers" / "coc-id-lio-community" / "src" / "index.js"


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
        app_source = (COMMUNITY / "app.js").read_text(encoding="utf-8")
        self.assertIn('"start_url": "./"', manifest)
        self.assertIn('"scope": "./"', manifest)
        self.assertIn("serviceWorker", app_source)
        self.assertRegex(worker, r"CACHE_NAME\s*=\s*['\"]coc-id-community-shell-v[0-9]+['\"]")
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
        app_source = (COMMUNITY / "app.js").read_text(encoding="utf-8")
        self.assertIn('id="install-app"', html)
        self.assertIn("beforeinstallprompt", app_source)
        self.assertIn("appinstalled", app_source)

    def test_community_search_supports_all_asset_identifier_namespaces(self):
        html = (COMMUNITY / "index.html").read_text(encoding="utf-8")
        app_source = (COMMUNITY / "app.js").read_text(encoding="utf-8")
        self.assertIn('id="search-namespace"', html)
        for namespace in ("global_id", "short_id", "uuid", "path", "tid_localization", "game_entity"):
            self.assertIn('value="' + namespace + '"', html)
        self.assertIn("archive.lookupAssetIdentifier", app_source)
        self.assertNotIn("v1/lookup/asset-identifier", app_source)
        self.assertIn("archive.lookupLocalization", app_source)
        self.assertIn("localization-language", app_source)
        self.assertIn("renderLocalizationDetail", app_source)
        self.assertIn("archive.searchCategory", app_source)
        self.assertIn("loadGameEntityProfile", app_source)
        self.assertIn("renderGameEntityProfile", app_source)
        self.assertIn("entity-level-table", app_source)
        self.assertIn("entity-category", html)
        self.assertIn("updateSearchPlaceholder", app_source)

    def test_community_game_entity_mode_supports_all_categories_and_profiles(self):
        html = (COMMUNITY / "index.html").read_text(encoding="utf-8")
        app_source = (COMMUNITY / "app.js").read_text(encoding="utf-8")
        self.assertIn('value="game_entity"', html)
        self.assertIn('id="entity-category"', html)
        for category in ("buildings", "defenses", "troops", "heroes", "spells", "traps", "pets", "hero_equipment", "guardians", "squads", "capital_buildings", "capital_troops", "capital_spells", "capital_traps", "capital_districts", "capital_squads", "obstacles", "capital_obstacles", "scenery", "skins", "village_objects", "capital_village_objects", "apprentices", "seasonal_defenses", "seasonal_defense_archetypes", "mini_levels"):
            self.assertIn('value="' + category + '"', html)
        for token in (
            "archive.searchCategory",
            "loadGameEntityProfile",
            "renderGameEntityProfile",
            "entity.levels",
            "source_row_index",
            "entity-level-table",
        ):
            self.assertIn(token, app_source)

    def test_community_reads_data_directly_from_canonical_github_catalog(self):
        app_source = (COMMUNITY / "app.js").read_text(encoding="utf-8")
        html_source = (COMMUNITY / "index.html").read_text(encoding="utf-8")
        service_worker = (COMMUNITY / "service-worker.js").read_text(encoding="utf-8")
        client_source = (COMMUNITY / "github-static-client.mjs").read_text(encoding="utf-8")
        for token in (
            'import { GitHubStaticArchiveClient }',
            "new GitHubStaticArchiveClient()",
            "archive.getCatalogInfo()",
            "archive.searchGlobalIds",
            "archive.lookupGlobalId",
            "archive.lookup3dAssets",
            "archive.lookupAssetIdentifier",
            "archive.lookupLocalization",
            "archive.searchCategory",
            "raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main/",
        ):
            self.assertIn(token, app_source)
        self.assertIn('type="module"', html_source)
        self.assertIn('register("./service-worker.js"', app_source)
        self.assertIn('scope: "./"', app_source)
        self.assertIn("APP_BASE_PATH", service_worker)
        self.assertNotIn('"/community/"', service_worker)
        manifest = json.loads((COMMUNITY / "manifest.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual(manifest["start_url"], "./")
        self.assertEqual(manifest["scope"], "./")
        self.assertIn("github-static-client.mjs", service_worker)
        self.assertIn("class GitHubStaticArchiveClient", client_source)
        canonical_client = (ROOT / "integrations" / "javascript" / "coc-id-archive.mjs").read_text(encoding="utf-8")
        self.assertEqual(client_source, canonical_client)
        self.assertNotIn("getApiJson(", app_source)
        self.assertNotIn('"/v1/', app_source)
        self.assertNotIn("Clash-of-Clans-ID", app_source)
        self.assertNotIn("api.github.com", app_source)
        self.assertNotIn("github_pat_", app_source.lower())

    def test_community_worker_is_static_shell_only_and_reads_canonical_github(self):
        source = COMMUNITY_WORKER.read_text(encoding="utf-8")
        for token in (
            'const GH_BASE = "https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main";',
            '"static-shell-only"',
            '"no-cache"',
            "docs/community/styles.css",
            "Access-Control-Allow-Origin",
            "Only GET, HEAD and OPTIONS are allowed.",
            '"github-static-client.mjs"',
            '".mjs": "text/javascript; charset=utf-8"',
        ):
            self.assertIn(token, source)
        self.assertNotIn("API_BASE", source)
        self.assertNotIn('path.startsWith("/v1/")', source)
        self.assertNotIn('path.startsWith("/data/")', source)

    def test_openapi_contract_lists_app_facing_endpoints(self):
        spec = (ROOT / "integrations" / "openapi.yaml").read_text(encoding="utf-8")
        self.assertIn("openapi: 3.1.0", spec)
        self.assertIn("/v1/search/global-ids:", spec)
        self.assertIn("/v1/lookup/global-id:", spec)
        self.assertIn("/v1/lookup/asset-identifier:", spec)
        self.assertIn("/v1/lookup/localization:", spec)
        self.assertIn("/v1/search/game-entities:", spec)
        self.assertIn("/v1/lookup/game-entity:", spec)
        self.assertIn("/v1/lookup/3d-assets:", spec)
        self.assertIn("GameEntityProfile", spec)
        self.assertIn("SHA-256", spec)
        self.assertIn("in one call", spec)
        self.assertIn("stored_in_repository=true", spec)

    def test_wrangler_config_reuses_existing_cloudflare_bindings(self):
        config = (ROOT / "cloudflare" / "workers" / "coc-id-lio-api" / "wrangler.toml").read_text(encoding="utf-8")
        self.assertIn('name = "coc-id-lio-api"', config)
        self.assertIn('binding = "COC_ID_CACHE"', config)
        self.assertIn('id = "1e616cc7a95646a1a96f19eb24695e02"', config)
        self.assertIn('binding = "DB"', config)
        self.assertIn('database_name = "coc_id_lio_catalog"', config)
        self.assertIn('database_id = "4f7958b6-7d49-4acb-9fdc-4ccebc19ef6f"', config)

    def test_api_worker_exposes_read_only_search_and_lookup(self):
        source = API_WORKER.read_text(encoding="utf-8")
        for token in (
            '"/v1/search/global-ids"',
            '"/v1/lookup/global-id"',
            "searchGlobalIds",
            "lookupGlobalId",
            "lookupAssetIdentifier",
            "lookupLocalization",
            "searchGameEntities",
            "lookupGameEntity",
            "lookup3dAssets",
            '"/v1/lookup/3d-assets"',
            "logic-3d-asset-links.json",
            "app-entity-index",
            "game-entity-search",
            '"/v1/lookup/asset-identifier"',
            "asset_key_index_path",
            "stored_in_repository",
            "sha256",
            "safeRelative",
            "GET, HEAD, OPTIONS",
            "Access-Control-Allow-Origin",
        ):
            self.assertIn(token, source)
        self.assertIn('if (!["GET", "HEAD"].includes(request.method))', source)
        self.assertNotIn("github_pat_", source.lower())

    def test_dart_sdk_exposes_global_and_asset_identifier_lookups(self):
        source = (DART / "lib" / "coc_id_archive.dart").read_text(encoding="utf-8")
        for token in (
            "searchGlobalIds",
            "lookupGlobalId",
            "lookupShortId",
            "lookupUuid",
            "lookupAssetPath",
            "lookupLocalization",
            "lookupAssetIdentifier",
            "searchGameEntities",
            "lookupGameEntity",
            "lookup3dAssets",
            "download3dAsset",
            "ThreeDAssetLookupResult",
            "GameEntityProfile",
            "GameEntityLevel",
            "downloadAsset",
            "storedInRepository",
            "sha256",
            "startChunkedConversion",
        ):
            self.assertIn(token, source)
        readme = (DART / "README.md").read_text(encoding="utf-8")
        self.assertIn("lookupShortId", readme)
        self.assertIn("lookupUuid", readme)
        self.assertIn("lookupAssetPath", readme)
        self.assertIn("lookupLocalization", readme)
        self.assertIn("lookup3dAssets", readme)
        self.assertIn("download3dAsset", readme)
        self.assertIn("/v1/lookup/3d-assets", readme)

    def test_app_entity_index_covers_core_categories_and_retains_source_rows(self):
        manifest_path = ROOT / "data" / "generated" / "19.32.2" / "app-entity-index" / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["game_data_version"], "19.32.2")
        expected_categories = (
            "buildings", "defenses", "troops", "heroes", "spells", "traps", "pets",
            "hero_equipment", "guardians", "squads",
            "capital_buildings", "capital_troops", "capital_spells", "capital_traps",
            "capital_districts", "capital_squads", "obstacles", "capital_obstacles",
            "scenery", "skins", "village_objects", "capital_village_objects",
            "apprentices", "seasonal_defenses", "seasonal_defense_archetypes", "mini_levels",
        )
        for category in expected_categories:
            self.assertGreater(manifest["categories"][category]["entity_count"], 0, category)
            self.assertGreater(len(manifest["categories"][category]["chunks"]), 0, category)

        troop_chunk = ROOT / "data" / "generated" / "19.32.2" / "app-entity-index" / "troops" / "part-0001.json"
        payload = json.loads(troop_chunk.read_text(encoding="utf-8"))
        barbarian = next(item for item in payload["items"] if item["name"] == "Barbarian")
        level_one = barbarian["levels"][0]
        self.assertEqual(barbarian["global_id"], "4000000")
        self.assertEqual(level_one["source_row_index"], 3)
        self.assertEqual(level_one["level_field"], "VisualLevel")
        self.assertEqual(level_one["row_kind"], "level")
        self.assertEqual(barbarian["source_row_count"], barbarian["level_count"])
        self.assertEqual(level_one["fields"]["DPS"], "9")
        self.assertEqual(level_one["fields"]["AttackSpeed"], "1000")

        equipment_chunk = ROOT / "data" / "generated" / "19.32.2" / "app-entity-index" / "hero_equipment" / "part-0001.json"
        equipment_payload = json.loads(equipment_chunk.read_text(encoding="utf-8"))
        equipment = next(item for item in equipment_payload["items"] if item["name"] == "Barbarian Puppet")
        self.assertEqual(equipment["source_table"], "logic/character_items")
        self.assertEqual(equipment["levels"][0]["level_field"], "Level")
        self.assertEqual(equipment["levels"][0]["fields"]["HitPoints"], "309")

        capital_chunk = ROOT / "data" / "generated" / "19.32.2" / "app-entity-index" / "capital_troops" / "part-0001.json"
        capital_payload = json.loads(capital_chunk.read_text(encoding="utf-8"))
        capital_troop = next(item for item in capital_payload["items"] if item["name"] == "Super Barbarian Squad")
        self.assertEqual(capital_troop["levels"][0]["level_field"], "TroopLevel")
        self.assertEqual(capital_troop["levels"][0]["row_kind"], "level")

        skins_chunk = ROOT / "data" / "generated" / "19.32.2" / "app-entity-index" / "skins" / "part-0001.json"
        skins_payload = json.loads(skins_chunk.read_text(encoding="utf-8"))
        default_skin = next(item for item in skins_payload["items"] if item["name"] == "BarbarianKingDefault")
        self.assertEqual(default_skin["level_count"], 0)
        self.assertEqual(default_skin["source_row_count"], 1)
        self.assertEqual(default_skin["levels"][0]["row_kind"], "source_row")

    def test_android_client_uses_single_call_endpoints_and_hash_checks(self):
        source = (ANDROID / "ClashArchiveClient.kt").read_text(encoding="utf-8")
        for token in (
            "fun searchGlobalIds",
            "fun lookupGlobalId",
            "fun lookupAssetIdentifier",
            "fun lookupShortId",
            "fun lookupUuid",
            "fun lookupAssetPath",
            "fun lookupLocalization",
            "fun lookup3dAssets",
            "fun download3dAsset",
            "fun searchGameEntities",
            "fun lookupGameEntity",
            "fun lookupDefense",
            "GameEntityProfile",
            "fun downloadAsset",
            "v1/search/global-ids",
            "v1/lookup/global-id",
            "stored_in_repository",
            "MessageDigest.getInstance",
            "SHA-256",
            "safeRelative",
            "refreshCatalog",
        ):
            self.assertIn(token, source)
        self.assertNotIn("github_pat_", source.lower())
        self.assertNotIn("ghp_", source.lower())

    def test_android_readme_documents_direct_github_static_client(self):
        readme = (ANDROID / "README.md").read_text(encoding="utf-8")
        client = (ANDROID / "GitHubStaticArchiveClient.kt").read_text(encoding="utf-8")
        self.assertIn("Dispatchers.IO", readme)
        self.assertIn("android.permission.INTERNET", readme)
        self.assertIn("SHA-256", readme)
        self.assertIn("raw.githubusercontent.com", readme)
        self.assertIn("searchGlobalIds", readme)
        self.assertIn("lookupGlobalId", readme)
        self.assertIn("searchCategory", readme)
        self.assertIn("downloadAssetRecordToFile", readme)
        self.assertIn("lookupAssetIdentifier", client)
        self.assertIn("lookupLocalization", client)
        self.assertIn("lookup3dAssets", client)
        self.assertIn("download3dReferenceToFile", client)
        self.assertIn("downloadAssetRecordToFile", client)
        self.assertNotIn("workers.dev", readme)
        self.assertNotIn("github_pat_", readme.lower())



    def test_pwa_obeys_single_source_kho_id_coc_policy(self):
        html = (COMMUNITY / "index.html").read_text(encoding="utf-8")
        app_source = (COMMUNITY / "app.js").read_text(encoding="utf-8")
        client_source = (COMMUNITY / "github-static-client.mjs").read_text(encoding="utf-8")
        service_worker = (COMMUNITY / "service-worker.js").read_text(encoding="utf-8")
        styles = (COMMUNITY / "styles.css").read_text(encoding="utf-8")

        self.assertIn("GITHUB-BASED · SINGLE SOURCE · TRACEABLE", html)
        self.assertIn("HUY-HOA/KHO-ID-COC", html)
        self.assertIn("new GitHubStaticArchiveClient()", app_source)
        self.assertIn('RAW_BASE = "https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main/"', app_source)
        self.assertIn('const DEFAULT_OWNER = "HUY-HOA"', client_source)
        self.assertIn('const DEFAULT_REPOSITORY = "KHO-ID-COC"', client_source)
        self.assertIn('this._json("data/latest.json")', client_source)
        self.assertIn("archive.getCatalogInfo()", app_source)
        self.assertIn("archive.lookupGlobalId", app_source)
        self.assertIn("archive.lookup3dAssets", app_source)
        self.assertIn("archive.lookupLocalization", app_source)
        self.assertIn("archive.searchCategory", app_source)
        self.assertIn("raw.githubusercontent.com", client_source)
        self.assertIn("serviceWorker", app_source)
        self.assertIn("CACHE_NAME", service_worker)

        # Scripts may only fetch game/catalog content from the canonical
        # GitHub Raw host. GitHub's repository page is allowed as navigation.
        source_files = {
            "index.html": html,
            "app.js": app_source,
            "github-static-client.mjs": client_source,
            "service-worker.js": service_worker,
            "styles.css": styles,
        }
        allowed_hosts = {"github.com", "raw.githubusercontent.com"}
        for filename, source in source_files.items():
            hosts = [urlsplit(match).hostname or "" for match in re.findall(r"https?://[^\s\"']+", source)]
            for host in hosts:
                self.assertIn(host.lower(), allowed_hosts, f"{filename} contains external host {host}")
            self.assertNotIn("workers.dev", source.lower(), filename)
            self.assertNotIn("api.github.com", source.lower(), filename)
            self.assertNotIn("fandom.com", source.lower(), filename)
            self.assertNotIn("clash.ninja", source.lower(), filename)

        # The app must not silently present third-party data/imagery as a
        # fallback when the canonical catalog has no record.
        self.assertNotIn("onerror =", app_source.lower())
        self.assertNotIn("images.weserv.nl", app_source.lower())
        self.assertNotIn("images.unsplash.com", app_source.lower())
if __name__ == "__main__":
    unittest.main()
