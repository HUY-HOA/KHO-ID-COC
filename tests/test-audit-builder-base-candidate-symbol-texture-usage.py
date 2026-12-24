#!/usr/bin/env python3
"""Regression tests for Builder Base candidate MovieClip/Shape texture diagnostics."""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path
from PIL import Image

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "audit-builder-base-candidate-symbol-texture-usage.py"
SPEC = importlib.util.spec_from_file_location("audit_builder_base_candidate_symbol_texture_usage", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class FakeDoc:
    index = {
        100: ("movieclips", {}),
        200: ("shapes", {}),
    }
    names = {100: ["base_candidate"]}
    tables = {
        "Textures": {
            "textures": [
                {"highres": {
                    "external_texture": "building_bases_0.sctx",
                    "width": 16,
                    "height": 16,
                    "pixel_type": 0,
                    "texture_format": 0,
                }}
            ]
        }
    }

    def resource(self, resource_id):
        if resource_id == 100:
            return {
                "children": [{"id": 200, "name": "shape", "blend": 0}],
                "frames": [{"elements": []}],
            }
        if resource_id == 200:
            return {
                "commands": [{
                    "texture_index": 0,
                    "vertices": [
                        [0.0, 0.0, 0, 0],
                        [10.0, 0.0, 65535, 0],
                        [0.0, 10.0, 0, 65535],
                    ],
                }]
            }
        raise KeyError(resource_id)


def fake_resolved_frames(_doc, clip):
    if clip is None:
        return []
    return [{
        "placements": [
            (0, [1, 0, 0, 1, 0, 0], [0, 0, 0, 255, 0, 0, 0])
        ]
    }]


class CandidateSymbolTextureTests(unittest.TestCase):
    def test_color_transform_reports_zero_rgb_multipliers(self):
        summary = MODULE.summarize_color_transform([0, 0, 0, 255, 0, 0, 0])
        self.assertTrue(summary["all_rgb_multipliers_zero"])
        self.assertTrue(summary["any_rgb_multiplier_zero"])
        self.assertFalse(summary["is_white_identity"])

    def test_shape_command_reports_texture_index_and_uv_bounds(self):
        summary = MODULE.summarize_shape_command({
            "texture_index": 1,
            "vertices": [
                [0, 0, 0, 100],
                [1, 0, 65535, 100],
                [0, 1, 0, 65535],
            ],
        })
        self.assertEqual(summary["textureIndex"], 1)
        self.assertEqual(summary["vertexCount"], 3)
        self.assertFalse(summary["constantUv"])
        self.assertEqual(summary["uvBounds"]["u_min_16"], 0)
        self.assertEqual(summary["uvBounds"]["u_max_16"], 65535)

    def test_movieclip_graph_traces_shape_uv_and_blackening_transform(self):
        doc = FakeDoc()
        image = Image.new("RGBA", (16, 16), (40, 80, 120, 255))
        report = MODULE.inspect_export_resource_graph(
            doc,
            100,
            "base_candidate",
            frame_resolver=fake_resolved_frames,
            texture_decoder=lambda _doc, _texture: image.copy(),
            max_animation_samples=2,
        )
        self.assertEqual(report["rootResourceId"], 100)
        self.assertEqual(report["shapeResourceIds"], [200])
        self.assertEqual(report["shapeCommandCount"], 1)
        self.assertEqual(report["textureUsage"]["0"]["externalTexture"], "building_bases_0.sctx")
        self.assertEqual(report["textureUsage"]["0"]["decodedVisibleNonBlackPixelCount"], 256)
        self.assertEqual(report["zeroRgbMultiplierPlacementCount"], 1)
        self.assertEqual(report["textureUsage"]["0"]["uvBounds16"]["u_max"], 65535)
        image.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
