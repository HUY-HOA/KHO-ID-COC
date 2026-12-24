# Grand Warden Default — exact-source 3D static preview review — 25/12/2026

**Repository:** `HUY-HOA/KHO-ID-COC`  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**GlobalID:** `52000003`  
**Source identity:** `logic/skins.csv`, row 7, `GrandWardenDefault`

## 1. Exact source chain and file integrity

All five direct source fields from the exact `logic/skins` row were resolved against the 3D logic crosswalk and manifest, then checked against the stored binary by size and SHA-256.

| Source field | Exact APK path | Bytes | SHA-256 |
|---|---|---:|---|
| Geometry | `sc3d/rig_gw_default_26_ig.glb` | 488,348 | `ed723f71a67d7eeeb79dea93c4cbcbd5deba1d0173f20eebf6dccba6d065d4a7` |
| Texture | `sc3d/tex_gw_default_26_ig_d.sctx` | 308,683 | `7df1533a55df00a75931d55e41fe0d1e2d3347418d53159e8274b8e9a90031ae` |
| NormalMap | `sc3d/tex_gw_default_26_ig_n.sctx` | 554,928 | `f557645a20a17b86cc83682846e5d07074dc9161fe0e2d1f61632df4a37fa309` |
| MaterialMap | `sc3d/tex_gw_default_26_ig_m.sctx` | 262,777 | `270f66031faac3ef880eaf86fc2b52e1b409ce0472f40cd506154a2d3eda3acb` |
| EmissionMap | `sc3d/tex_gw_default_26_ig_e.sctx` | 26,303 | `5724bbc237edb321dfb2c761644f24d3918fda53079cd686ade84b789ad908e0` |

The separately audited three files named `grandwarden_default_01*.sctx` were **not** substituted: they do not have a direct source-field link in the current `logic/skins` or `csv/3d` crosswalks.

## 2. SCTX decode

Workflow [51661734933](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51661734933) decoded all four exact SCTX companions to derived mipmap-0 PNGs.

| Map | Decode result | Dimensions | ASTC format |
|---|---|---:|---|
| Texture | PASS | 1024 × 1024 | ASTC_SRGBA8_8x8 |
| NormalMap | PASS | 1024 × 1024 | ASTC_RGBA8_6x6 |
| MaterialMap | PASS | 1024 × 1024 | ASTC_RGBA8_8x8 |
| EmissionMap | PASS | 256 × 256 | ASTC_RGBA8_6x6 |

All source-file size/SHA-256 checks, SCTX structure checks, mipmap-0 payload length checks and available mipmap hash checks passed. The original SCTX bytes were not modified. Decoded PNGs are preview derivatives only.

## 3. Model import and static render

The same workflow imported the exact GLB with Blender 5.2.5 LTS and pinned Supercell Odin importer commit `b72900106865d0dd3b9f55f1cdd3d7cd9e0106c4`.

| Check | Result |
|---|---:|
| Imported mesh objects | 18 |
| Vertices | 9,937 |
| Polygons | 15,216 |
| Armatures | 1 |
| Bones | 157 |
| UV-bearing mesh objects | 18 |
| Static PNG frames | 1 |
| Rendered frame | `grand-warden-default-static-frame-000.png` |
| Render result | PASS |
| Validation errors | 0 |
| Warnings | 0 |

The workflow's final validation passed all 12 checks, including exact GlobalID, all five direct-source hashes, mesh/rig presence, four source texture maps in the material preview, static frame output, animation non-claim, emission-map preservation and unchanged source binaries.

Artifact: [coc-id-lio-grand-warden-odin-render](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51661734933/artifacts/17799186422)  
Artifact size: 4,622,789 bytes. Retention ends 07/01/2027.

## 4. Material and rendering limitations

The render is an **engine-informed Principled BSDF approximation**, not the exact Supercell character shader and not an Android/Titan runtime render.

- Base color and tangent-space normal use the exact source-linked Texture and NormalMap.
- MaterialMap's G channel is connected to Principled Roughness and A to Principled Metallic using the audited APK default/wind fragment shader channel evidence. R (AO) is preserved without connection; B is not read by the audited variants.
- The Odin material declares the companion as `character.specularTex2D`. The APK shaders expose `materialTexMaterial`; the repository does not contain an explicit binding table proving that exact runtime binding. Keep this limitation explicit.
- EmissionMap was decoded and retained as a separate image, but intentionally left unconnected because its exact runtime sampler binding is not established by the current evidence.
- No animation GLB was imported. The `logic/skins` row provides animation names, but this exact source row does not provide a corresponding GLB path relation. The preview is static; it does not claim animation verification.

The rendered image visually shows the Grand Warden model and staff. A separate platform/sign-like mesh appears offset beside the character in this offline render; its semantic role is not determined by this review and remains a visual-review item.

## 5. Registry and runtime decision

- Do not promote the model, textures or item-to-artwork relation to runtime `VERIFIED`.
- Do not infer Base/role/skin animation coverage or an exact emission shader binding from this preview.
- Keep the canonical source GLB/SCTX files, manifest hashes and GlobalID index unchanged.
- The preview proves the exact linked GLB and four source textures can be imported/decoded and rendered in this pinned offline tooling environment. It does not close the overall artwork registry or Android runtime coverage.

**Conclusion:** Grand Warden Default now has a reproducible exact-source static 3D preview and all source/decoder/render checks pass. Animation path resolution, exact character shader binding, emission sampler semantics and Android/Titan runtime validation remain open.
