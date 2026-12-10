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

A passing structural audit means only that the stored GLB files match the archive manifest and their GLB structures can be parsed. It does not prove that external texture files are semantically the correct textures, that every material/shader extension is supported, or that a model can render in COC-LIO.

The report lists nodes, meshes, materials, textures, images, animations, skins, scenes, buffers, buffer views, accessors and declared extensions only for standard JSON glTF files. For Odin FLA2 files, it records the custom chunk inventory and SHA-256 while leaving the FlatBuffer payload untouched. External dependencies are followed only when a parsed JSON document explicitly declares a relative URI. FLA2 models therefore remain dependency-uninspected until a compatible decoder is integrated.

SCTX companions and Supercell-specific attachments require their own format/dependency decoder. Model-to-GlobalID/Base/level mappings require exact source evidence and must be added to the canonical artwork registry only after review.


## Current APK format finding

The first APK-derived model inspected has a GLB v2 outer header but its first chunk is \`FLA2\`, followed by \`BIN\`; it does not use the standard first \`JSON\` chunk expected by ordinary glTF readers. This is a Supercell Odin-style container, not evidence that the model file is corrupt.

The audit preserves this distinction:
- Container/hash validation can pass while the model payload remains \`preserved_unparsed\`.
- The report must not claim mesh/material/animation counts or dependency resolution for FLA2 until a compatible decoder has actually decoded those fields.
- A public optional Blender decoder reference is [Daniil-SV/gltf-Supercell-IO](https://github.com/Daniil-SV/gltf-Supercell-IO). Its repository declares GPL-3.0 and Blender 5.2+ requirements. It is not vendored into this archive or treated as a COC-LIO runtime dependency. Any future integration needs an explicit license/architecture review.
