#!/usr/bin/env python3
"""Tests for the pinned SC v5 parser compatibility probe."""
from __future__ import annotations
import hashlib, importlib.util, json, struct, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace

MODULE_PATH=Path(__file__).resolve().parents[1]/"scripts"/"audit-sc5-parser-compatibility.py"
SPEC=importlib.util.spec_from_file_location("audit_sc5_parser_compatibility",MODULE_PATH)
MODULE=importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def write_json(path:Path,value:dict)->None:
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value),encoding="utf-8")


class Sc5ParserProbeTests(unittest.TestCase):
    def fixture(self):
        root=Path(tempfile.mkdtemp())
        v5=root/"attachment-assets/files/test-v5.sc"
        v4=root/"attachment-assets/files/test-v4.sc"
        v5.parent.mkdir(parents=True)
        v5.write_bytes(b"SC"+struct.pack("<II",5,4)+b"FBS1"+b"\x28\xb5\x2f\xfd")
        v4.write_bytes(b"SC"+struct.pack("<II",4,4)+b"DATA")
        assets=[]
        for path in (v5,v4):
            data=path.read_bytes()
            assets.append({
                "assetId":path.name,"mimeType":"application/vnd.supercell.sc",
                "storagePath":path.relative_to(root).as_posix(),"sizeBytes":len(data),
                "sha256":hashlib.sha256(data).hexdigest(),"assetVerificationStatus":"NEEDS_REVIEW"
            })
        registry=root/"registry.json"
        write_json(registry,{"catalog":{"gameDataVersion":"19.32.2"},"assets":assets})
        return root,registry

    def test_only_sc_v5_is_passed_to_parser(self):
        root,registry=self.fixture()
        calls=[]
        def runner(command,**kwargs):
            calls.append(command)
            return SimpleNamespace(returncode=0,stdout="SC v5 information",stderr="")
        report=MODULE.audit_sc5_parser(root,registry,runner=runner)
        self.assertEqual(report["summary"]["scCandidates"],2)
        self.assertEqual(report["summary"]["scV5HeaderCandidates"],1)
        self.assertEqual(report["summary"]["scV5InfoSucceeded"],1)
        self.assertEqual(report["summary"]["skippedNonV5OrInvalid"],1)
        self.assertEqual(len(calls),1)
        self.assertEqual(calls[0][-1],"--info")
        self.assertTrue(report["sourceModified"] is False)

    def test_parser_failure_is_reported_not_silently_promoted(self):
        root,registry=self.fixture()
        def runner(command,**kwargs):
            return SimpleNamespace(returncode=2,stdout="",stderr="unsupported descriptor")
        report=MODULE.audit_sc5_parser(root,registry,runner=runner)
        self.assertEqual(report["summary"]["scV5InfoFailedOrTimedOut"],1)
        self.assertEqual(report["assets"][0]["parserStatus"],"INFO_FAILED")

    def test_source_hash_mismatch_fails_closed(self):
        root,registry=self.fixture()
        data=json.loads(registry.read_text())
        data["assets"][0]["sha256"]="0"*64
        write_json(registry,data)
        with self.assertRaisesRegex(MODULE.ParserAuditError,"SHA-256 mismatch"):
            MODULE.audit_sc5_parser(root,registry,runner=lambda *a,**k:None)


if __name__=="__main__":
    unittest.main(verbosity=2)
