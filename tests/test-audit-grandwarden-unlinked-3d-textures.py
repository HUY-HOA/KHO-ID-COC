import csv
import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit-grandwarden-unlinked-3d-textures.py"
SPEC = importlib.util.spec_from_file_location("grandwarden_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)

TARGETS = (
    "sc3d/grandwarden_default_01.sctx",
    "sc3d/grandwarden_default_01_emission.sctx",
    "sc3d/grandwarden_default_01_material.sctx",
)
UUIDS = (
    "7e654e71-1e5a-3dfe-be62-075639f706b8",
    "7e654e71-ae88-f516-ae3b-92a431e4214c",
    "7e654e71-523e-bd8b-b2bd-1b2edc63ab7b",
)


class GrandWardenTextureAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.catalog = self.root / "catalog"
        self.data_root = self.catalog / "3d-assets" / "sc3d"
        self.data_root.mkdir(parents=True)

        assets = []
        map_items = []
        for index, (target, asset_uuid) in enumerate(zip(TARGETS, UUIDS), start=1):
            payload = f"fixture-texture-{index}".encode("utf-8")
            (self.data_root / Path(target).name).write_bytes(payload)
            assets.append({
                "asset_path": target,
                "stored_path": target,
                "extension": ".sctx",
                "size_bytes": len(payload),
                "sha256": hashlib.sha256(payload).hexdigest(),
            })
            map_items.append({"path": target, "asset_keys": [f"uuid:{asset_uuid}"]})

        self.manifest_path = self.write_json("manifest.json", {"assets": assets})
        self.logic_path = self.write_json("logic.json", {"references": []})
        self.table_path = self.write_json("table.json", {"references": []})
        self.map_path = self.write_json("asset-map.json", {"items": map_items})

        self.skins_path = self.root / "skins.csv"
        with self.skins_path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(
                stream,
                fieldnames=[
                    "Name", "GlobalID", "Geometry", "Texture",
                    "NormalMap", "MaterialMap", "EmissionMap",
                ],
            )
            writer.writeheader()
            writer.writerow({
                "Name": "GrandWardenDefault",
                "GlobalID": "52000003",
                "Geometry": "sc3d/rig_gw_default_26_ig.glb",
                "Texture": "sc3d/tex_gw_default_26_ig_d.sctx",
                "NormalMap": "sc3d/tex_gw_default_26_ig_n.sctx",
                "MaterialMap": "sc3d/tex_gw_default_26_ig_m.sctx",
                "EmissionMap": "sc3d/tex_gw_default_26_ig_e.sctx",
            })

    def tearDown(self):
        self.temp.cleanup()

    def write_json(self, filename, data):
        path = self.root / filename
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def run_audit(self):
        return MODULE.audit(
            catalog_root=self.catalog,
            manifest_path=self.manifest_path,
            logic_crosswalk_path=self.logic_path,
            table_crosswalk_path=self.table_path,
            asset_map_path=self.map_path,
            skins_csv_path=self.skins_path,
        )

    def test_all_three_stored_files_are_integral_and_unlinked(self):
        result = self.run_audit()
        self.assertEqual(result["targetCount"], 3)
        self.assertTrue(all(result["checks"].values()))
        self.assertEqual(
            result["decision"],
            "STORED_BUT_NO_DIRECT_SOURCE_LINK_IN_CURRENT_CROSSWALKS",
        )
        self.assertEqual(
            [row["assetUuid"] for row in result["targets"]],
            list(UUIDS),
        )
        self.assertTrue(all(row["binaryIntegrity"] == "PASS" for row in result["targets"]))

    def test_exact_logic_skins_reference_fails_closed(self):
        logic = json.loads(self.logic_path.read_text())
        logic["references"].append({
            "sourceTable": "logic/skins",
            "sourceField": "Texture",
            "sourceValue": TARGETS[0],
        })
        self.write_json("logic.json", logic)
        with self.assertRaisesRegex(MODULE.AuditError, "new exact source reference detected"):
            self.run_audit()

    def test_binary_checksum_mismatch_fails_closed(self):
        (self.data_root / Path(TARGETS[1]).name).write_bytes(b"modified")
        with self.assertRaisesRegex(MODULE.AuditError, "size mismatch|SHA-256 mismatch"):
            self.run_audit()

    def test_grand_warden_default_path_collision_fails_closed(self):
        with self.skins_path.open("r", encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        rows[0]["Texture"] = TARGETS[2]
        with self.skins_path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        with self.assertRaisesRegex(MODULE.AuditError, "source fields now reference target paths"):
            self.run_audit()


if __name__ == "__main__":
    unittest.main()
