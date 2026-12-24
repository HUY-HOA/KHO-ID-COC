#!/usr/bin/env python3
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "audit-global-exportnamebase-candidate-symbol-texture-usage.py"
SPEC = importlib.util.spec_from_file_location("audit_global_exportnamebase_candidate_symbol_texture_usage", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)

class FakeDoc:
    version = 6
    index = {
        100: ("movieclips", {}),
        200: ("shapes", {}),
    }
    names = {100: ["candidate_base"]}
    tables = {
        "Textures": {
            "textures": [
                {"highres": {
                    "external_texture": "building_bases_0.sctx",
                    "width": 8,
                    "height": 8,
                    "pixel_type": 0,
                    "texture_format": 0,
                }}
            ]
        }
    }

    def resource(self, resource_id):
        if resource_id == 100:
            return {
                "children": [{"id": 200}],
                "frames": [{
                    "placements": [
                        (0, [1, 0, 0, 1, 0, 0], [255, 255, 255, 255, 0, 0, 0])
                    ]
                }],
            }
        if resource_id == 200:
            return {
                "commands": [{
                    "texture_index": 0,
                    "vertices": [
                        [0, 0, 0, 0], [1, 0, 65535, 0],
                        [1, 1, 65535, 65535], [0, 1, 0, 65535],
                    ],
                }]
            }
        raise KeyError(resource_id)

def candidate_row(source_path: str, digest: str) -> dict[str, str]:
    return {
        "catalog_fingerprint": "19.32.2",
        "source_container_path": source_path,
        "export_name": "candidate_base",
        "source_pair_reference_row_count": "1",
        "source_tables": "logic/buildings",
        "source_global_ids": "1000001",
        "source_entities": "Town Hall",
        "source_source_rows": "3",
        "source_path_exact_pair_status": "NO_EXACT_PAIR",
        "candidate_swf_path": "sc/building_bases.sc",
        "candidate_scindex_source_row_index": "300",
        "candidate_scindex_source_key_index": "321",
        "candidate_scindex_key_hex": "00" * 16,
        "candidate_scindex_checksum_u64": "1",
        "candidate_payload_offset": "100",
        "candidate_payload_size_bytes": "10",
        "candidate_payload_sha256": "a" * 64,
        "candidate_path_evidence_matches": "true",
        "candidate_swf_asset_mapping_status": "matched_exact",
        "candidate_stored_container_path": "attachment-assets/files/sc/building_bases.sc",
        "candidate_stored_container_sha256": digest,
        "candidate_status": "EXACT_NAME_MATCH_IN_FIELD_SPECIFIC_CONTAINER_CANDIDATE",
        "decision_status": "UNREVIEWED_DO_NOT_MAP",
        "runtime_mapping_status": "NOT_CREATED",
        "asset_role_status": "UNKNOWN",
    }

class GlobalCandidateAuditTests(unittest.TestCase):
    def test_groups_same_candidate_symbol_without_collapsing_source_pairs(self):
        digest = "a" * 64
        rows = [
            candidate_row("sc/buildings.sc", digest),
            candidate_row("sc/buildings2.sc", digest),
        ]
        grouped = MODULE.build_candidate_groups(
            rows, expected_source_pair_count=2, expected_container_count=1
        )
        self.assertEqual(list(grouped), ["attachment-assets/files/sc/building_bases.sc"])
        self.assertEqual(list(grouped.values())[0]["candidate_base"], rows)

    def test_rejects_candidate_that_was_promoted(self):
        row = candidate_row("sc/buildings.sc", "a" * 64)
        row["runtime_mapping_status"] = "CREATED"
        with self.assertRaises(MODULE.AuditError):
            MODULE.build_candidate_groups([row], expected_source_pair_count=1)

    def test_rejects_duplicate_declared_source_pair(self):
        row = candidate_row("sc/buildings.sc", "a" * 64)
        with self.assertRaises(MODULE.AuditError):
            MODULE.build_candidate_groups(
                [row, dict(row)], expected_source_pair_count=2
            )

    def test_traces_candidate_movieclip_through_shape_to_texture(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            storage = "attachment-assets/files/sc/building_bases.sc"
            sc_path = root / storage
            sc_path.parent.mkdir(parents=True)
            binary = b"fake sc v6 container for test"
            sc_path.write_bytes(binary)
            digest = hashlib.sha256(binary).hexdigest()

            registry_path = root / "registry.json"
            registry_path.write_text(json.dumps({
                "catalog": {"gameDataVersion": "19.32.2"},
                "assets": [{
                    "storagePath": storage,
                    "sizeBytes": len(binary),
                    "sha256": digest,
                }],
            }), encoding="utf-8")

            row = candidate_row("sc/buildings.sc", digest)
            crosswalk = root / "candidates.csv"
            with crosswalk.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(row))
                writer.writeheader()
                writer.writerow(row)

            helper = MODULE.load_symbol_audit_helper()
            report = MODULE.build_diagnostic_report(
                root,
                registry_path,
                crosswalk,
                preview_module=SimpleNamespace(),
                document_loader=lambda _path: FakeDoc(),
                frame_resolver=lambda _doc, obj: obj.get("frames", []),
                texture_decoder=None,
                expected_source_pair_count=1,
                resource_graph_inspector=helper.inspect_export_resource_graph,
            )
            summary = report["summary"]
            self.assertEqual(summary["candidateSourcePairs"], 1)
            self.assertEqual(summary["uniqueCandidateExportSymbols"], 1)
            self.assertEqual(summary["candidateExportSymbolsFound"], 1)
            self.assertEqual(summary["candidateExportSymbolsMissing"], 0)
            self.assertEqual(summary["exportsWithShapeCommands"], 1)
            self.assertEqual(summary["uniqueTextureIndicesOverall"], [0])
            self.assertFalse(report["sourceModified"])
            self.assertEqual(report["artworkMappingsCreated"], 0)
            item = report["containers"][0]["exports"][0]
            self.assertEqual(item["exactPairStatus"], "NO_EXACT_PAIR")
            self.assertEqual(item["decisionStatus"], "UNREVIEWED_DO_NOT_MAP")
            self.assertEqual(item["sourceExportFields"], ["ExportNameBase"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
