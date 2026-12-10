# GLB dependency audit

## Purpose

This report checks the APK-derived GLB files as stored in the versioned catalog. It verifies each manifest file's path, byte length and SHA-256, and checks the GLB v2 envelope/chunk boundaries. Standard glTF JSON chunks are parsed and their relative buffer/image URIs are resolved only by exact normalized path. The current APK's Supercell Odin files use a custom FLA2 FlatBuffer chunk instead of glTF JSON; those files are classified as preserved_unparsed and their chunk offsets/lengths/hashes are recorded.

The audit deliberately does not infer a model's game item, Base, level, animation role or visual purpose from its filename. It also does not decode SC, SCTX or SI, and it does not claim that a GLB is render-ready on Android.

## Run

From the repository root:

\`\`\`bash
python3 -m py_compile scripts/audit-gltf-dependencies.py
python3 tests/test-audit-gltf-dependencies.py -v
python3 scripts/audit-gltf-dependencies.py --catalog-root data/generated/19.32.2 --strict
\`\`\`

The generated report is:

\`data/generated/19.32.2/3d-assets/gltf-dependency-audit.json\`

GitHub Actions runs the regression tests and audits every GLB when the audit code, tests, workflow or 3D manifest changes. On success, the report is committed to the same fingerprinted catalog and uploaded as a workflow artifact.

## Status meanings

- \`VERIFIED\`: the file exists and its actual byte length and SHA-256 match the 3D manifest.
- \`PARSED\`: the GLB v2 header, chunk boundaries, JSON and glTF asset version were structurally parsed.
- \`embedded_glb_bin_chunk\` / \`embedded_buffer_view\`: the buffer/image is stored inside the GLB.
- \`resolved_local_dependency\`: a relative URI resolved to an exact file inside the catalog. The report records the resolved path, byte length and SHA-256.
- \`missing_local_dependency\`: an exact relative URI was present but its target file was not found.
- \`non_local_uri_not_fetched\`: a URI is remote or otherwise non-local. The audit does not fetch network resources.
- \`unsafe_uri_path\`: an absolute path, traversal path or unsafe manifest path was rejected.
- \`FAILED\`: GLB structure or JSON failed validation.

The \`--strict\` option fails the workflow on missing files, manifest integrity mismatches and structurally invalid GLBs. Missing or non-local external dependencies remain visible in the report for investigation; they are not silently guessed or replaced.

## Interpreting the result

A passing FLA2 metadata decode means that the stored GLB matches the archive manifest and the decoded Odin/glTF metadata passes the structural buffer and reference checks. It does not prove that SCTX companions are the correct textures for each model, that material shaders are supported by the Android runtime, or that a model can render in COC-LIO.

The initial structural audit records the GLB v2 envelope and per-chunk hashes. A separate optional metadata workflow now decodes the Odin FLA2 FlatBuffer using a pinned transient CI checkout of Daniil-SV/gltf-Supercell-IO. The resulting report inventories meshDataInfos, vertex descriptors/attributes, primitive links, nodes, skins, Odin materials and packed animation metadata. It does not modify source GLB files or vendor the upstream GPL decoder into the repository.

SCTX companions and Supercell-specific attachments require their own format/dependency decoder. Model-to-GlobalID/Base/level mappings require exact source evidence and must be added to the canonical artwork registry only after review.


## Current APK format finding and decoder status

The APK-derived GLB v2 files use a Supercell Odin layout: a first \`FLA2\` FlatBuffer chunk followed by \`BIN\`, rather than the ordinary glTF JSON chunk. The files are not corrupt because they do not contain JSON.

The initial structural audit validates the outer container, chunk boundaries, manifest size and SHA-256. A separate metadata workflow subsequently decoded all 422 Odin FLA2 chunks using a pinned transient checkout of [Daniil-SV/gltf-Supercell-IO](https://github.com/Daniil-SV/gltf-Supercell-IO). That upstream project declares GPL-3.0 and Blender 5.2+ requirements. Its decoder is not vendored into this archive or included in COC-LIO.

Current report: \`data/generated/19.32.2/3d-assets/odin-model-decode-report.json\`.
- 422/422 files passed integrity and metadata decoding.
- 1,129 mesh/primitive records, 69,220 nodes, 115 skins.
- 136 meshDataInfo records, 272 vertex descriptors, 789 vertex attributes.
- 139 Odin material records and animation metadata in 290 models.
- All 1,129 primitive-to-meshDataInfo references are valid; zero buffer-layout or Odin validation failures.

This is a decoded metadata/layout report, not a complete render pipeline. The report does not prove that SCTX companions are associated with the correct model/material, that shaders are supported on Android, or that any model has been rendered in COC-LIO. Exact model-to-GlobalID/Base/level mappings remain separate registry work.


## Decoded Odin metadata snapshot — 10/12/2026

Workflow `48509797912` passed for all 422 GLB files. The generated `odin-model-decode-report.json` records 422/422 decoded metadata, 1,129 meshes/primitives, 69,220 nodes, 115 skins, 136 meshDataInfos, 272 vertex descriptors, 789 vertex attributes, 139 Odin material records and custom animation metadata in 290 models (20,222 keyframes, 25,958 packed track nodes). All 1,129 primitive-to-meshDataInfo references are valid; there are no buffer-layout or Odin validation failures.

This is metadata decoding, not an Android render test. The asset registry still has no approved model-to-GlobalID/Base/level mappings.

## Exact APK source references to 3D assets

The separate \`logic-3d-asset-links.json\` report records exact source-row references from \`logic/skins\` to GLB Geometry and SCTX Texture/NormalMap/MaterialMap/EmissionMap files. It scans all populated logic asset-link chunks and verifies stored binaries against the exact 3D manifest. Current result: 1,472 references from 339 direct GlobalIDs, 215 stored binary links verified and 1,257 exact metadata-only links. Shared asset paths are not automatically approved for multiple items. This link report complements Odin metadata decoding; it does not replace Base/role/level review or Android render testing.
