# GLB dependency audit

## Purpose

This report checks the APK-derived GLB files as stored in the versioned catalog. It verifies each manifest file's path, byte length and SHA-256, parses the GLB v2 container/JSON chunk, inventories common glTF structures, and resolves relative buffer/image URIs only by exact normalized path.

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

The report lists nodes, meshes, materials, textures, images, animations, skins, scenes, buffers, buffer views, accessors and declared extensions. External dependencies are followed only when the GLB explicitly declares a relative URI. Embedded resources are recorded separately from external files.

SCTX companions and Supercell-specific attachments require their own format/dependency decoder. Model-to-GlobalID/Base/level mappings require exact source evidence and must be added to the canonical artwork registry only after review.
