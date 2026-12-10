#!/usr/bin/env python3
"""Regression tests for the APK-derived SC container header classifier."""
from __future__ import annotations
import hashlib, importlib.util, json, struct, tempfile, unittest
from pathlib import Path

MODULE_PATH=Path(__file__).resolve().parents[1]/"scripts"/"audit-sc-container-versions.py"
SPEC=importlib.util.spec_from_file_location("audit_sc_container_versions",MODULE_PATH)
MODULE=importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def write_json(path:Path,value:dict)->None:
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value),encoding="utf-8")


class ScHeaderTests(unittest.TestCase):
    def test_sc_v5_header_with_valid_descriptor_is_candidate(self):
        data=b"SC"+struct.pack("<II",5,4)+b"FBS1"+b"\x28\xb5\x2f\xfd"
        result=MODULE.parse_sc_header(data)
        self.assertEqual(result["formatStatus"],"SC_V5_CANDIDATE")
        self.assertEqual(result["version"],5)
        self.assertEqual(result["descriptorSizeBytes"],4)
        self.assertEqual(result["descriptorSha256"],hashlib.sha256(b"FBS1").hexdigest())

    def test_sc_v6_header_uses_flags_then_descriptor_size(self):
        data=b"SC"+struct.pack("<I",6)+b"\\x01\\x02"+struct.pack("<I",4)+b"FBS1"+b"\\x28\\xb5\\x2f\\xfd"
        result=MODULE.parse_sc_header(data)
        self.assertEqual(result["formatStatus"],"SC_V6_CANDIDATE")
        self.assertEqual(result["version"],6)
        self.assertEqual(result["v6FlagsHex"],"0102")
        self.assertEqual(result["descriptorRange"],[12,16])
        self.assertEqual(result["descriptorSizeBytes"],4)

    def test_unknown_version_is_identified_without_guessing(self):
        data=b"SC"+struct.pack("<II",4,4)+b"DATA"
        result=MODULE.parse_sc_header(data)
        self.assertEqual(result["formatStatus"],"SC_VERSION_IDENTIFIED")
        self.assertEqual(result["version"],4)

    def test_truncated_descriptor_is_not_promoted_to_v5(self):
        data=b"SC"+struct.pack("<II",5,64)+b"short"
        result=MODULE.parse_sc_header(data)
        self.assertEqual(result["formatStatus"],"INVALID_DESCRIPTOR_RANGE")

    def test_short_or_wrong_magic_is_rejected(self):
        self.assertEqual(MODULE.parse_sc_header(b"SC")["formatStatus"],"TRUNCATED_HEADER")
        self.assertEqual(MODULE.parse_sc_header(b"NO"+b"\0"*8)["formatStatus"],"INVALID_MAGIC")

    def test_registry_inventory_rechecks_size_and_sha256(self):
        root=Path(tempfile.mkdtemp())
        path=root/"attachment-assets/files/test.sc"
        path.parent.mkdir(parents=True)
        binary=b"SC"+struct.pack("<II",5,4)+b"FBS1"+b"\x28\xb5\x2f\xfd"
        path.write_bytes(binary)
        asset={"assetId":"sc:test","assetTitle":"test","mimeType":"application/vnd.supercell.sc",
            "storagePath":"attachment-assets/files/test.sc","sizeBytes":len(binary),
            "sha256":hashlib.sha256(binary).hexdigest(),"assetVerificationStatus":"NEEDS_REVIEW"}
        registry=root/"registry.json"
        write_json(registry,{"catalog":{"gameDataVersion":"19.32.2"},"assets":[asset]})
        report=MODULE.audit_sc_headers(root,registry)
        self.assertEqual(report["summary"]["scCandidates"],1)
        self.assertEqual(report["summary"]["scV5Candidates"],1)
        self.assertEqual(report["assets"][0]["version"],5)
        self.assertFalse(report["sourceModified"])


if __name__=="__main__":
    unittest.main(verbosity=2)
