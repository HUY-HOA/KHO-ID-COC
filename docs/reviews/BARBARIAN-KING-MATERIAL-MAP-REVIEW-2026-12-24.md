# Review material map Barbarian King — 24/12/2026

**Repository:** `HUY-HOA/KHO-ID-COC`  
**PR:** [#14 — Audit and document remaining APK extraction gaps](https://github.com/HUY-HOA/KHO-ID-COC/pull/14)  
**Branch:** `audit/complete-apk-extraction-gaps-2026-12-23`  
**APK snapshot:** `clash-of-clans-19.32.4.apk`  
**Game-data fingerprint:** `19.32.2`  
**Sample:** Barbarian King Default, GlobalID `52000000`  
**Geometry:** `3d-assets/sc3d/barbking_default_geo.glb`

## 1. Exact source crosswalk

The `logic/skins.csv` source row at index 3 directly identifies GlobalID `52000000` / `BarbarianKingDefault` and supplies these exact fields:

| Source field | APK path |
|---|---|
| Geometry | `sc3d/barbking_default_geo.glb` |
| Texture | `sc3d/barbking_default2_01.sctx` |
| NormalMap | `sc3d/barbking_default2_01_normal.sctx` |
| MaterialMap | `sc3d/barbking_default2_01_material.sctx` |

The 3D asset-link report marks these four links as direct source-field references with stored size and SHA-256 verification. The MaterialMap binary is 267,125 bytes with SHA-256:

`3aaafa3f53541da8984eaffe2cf681dda8eb9e122fb1d9d1c3474a04929e5071`

This proves the exact file-to-GlobalID relationship. It does not, by itself, prove what each pixel channel means.

## 2. Raw Odin material evidence

The geometry GLB's FLA2 metadata was decoded using the pinned Supercell Odin importer. Its material record is:

- Material name: `BarbarianKing`
- Shader name: `character`
- Blend mode: `4`
- Constants: `DIFFUSE`, `NORMAL`, `SPECULAR`
- Texture variables:
  - `diffuseTex2D` → `barbking_default2_01.sctx`
  - `normalTex2D` → `barbking_default2_01_normal.sctx`
  - `specularTex2D` → `barbking_default2_01_material.sctx`

The last line establishes the role declared by the Odin material metadata: this file is the input named `specularTex2D`. It still does not describe RGB/A channel packing, numerical ranges, color space, or a Blender socket equivalent.

## 3. SCTX binary and decode verification

The SCTX preview workflow passed for all three source-linked textures. For the material map specifically:

| Property | Verified value |
|---|---|
| Dimensions | 1024 × 1024 |
| Pixel format | `ASTC_RGBA8_8x8` |
| Block size | 8 × 8 |
| Source bytes | 267,125 |
| Source SHA-256 | `3aaafa3f53541da8984eaffe2cf681dda8eb9e122fb1d9d1c3474a04929e5071` |
| Mipmap level 0 hash / size | MATCH / MATCH |
| Decode status | PASS |

The decoded PNG is a derived preview, not a replacement for the original SCTX. Visual inspection and pixel-channel statistics are useful diagnostics but cannot determine semantic channel packing without shader evidence.

## 4. Cross-check against public Odin tooling

The exact upstream importer revision used by the preview is pinned at:

[ DANIIL-SV/gltf-Supercell-IO — commit `b72900106865d0dd3b9f55f1cdd3d7cd9e0106c4` ](https://github.com/Daniil-SV/gltf-Supercell-IO/tree/b72900106865d0dd3b9f55f1cdd3d7cd9e0106c4)

Its `brawlStarsLegacy.py` preset treats `specularTex2D` as a named texture property and routes it to a dedicated input on the custom Supercell shader node. The preset uses a separate socket index for `specular`; it does not define that image as a Principled BSDF roughness, metallic, or specular-level texture.

That is supporting evidence for preserving a separate specular input, not proof that the preset implements the Clash of Clans `character` shader. The pinned add-on's preset directory contains Brawl Stars, Brawl Stars Legacy, Principled BSDF, and Unlit presets; it does not provide a `character` preset matching this material.

A second independent Odin conversion project, [edwardchamblee/brawl-graphics](https://github.com/edwardchamblee/brawl-graphics), explicitly documents that specular/lightmap/stencil/colorize maps are preserved as metadata rather than translated to PBR inputs, because the in-game appearance depends on Supercell's custom `uber` shader. This is useful corroboration of the conversion limitation, not an official specification for Clash of Clans' `character` shader.

The decoded APK-wide material inventory contains 139 material records across 130 GLB models: 136 use shader name `character` and 3 use `uber`. The compact inventory records variable names but does not expose per-channel shader semantics. It therefore cannot resolve the `character` material map by statistical frequency alone.

## 5. Decision for the current PBR preview

**Status: `DECODED_PRESERVED_UNCONNECTED` — keep this state.**

- Base-color map: connected to Principled Base Color.
- Normal map: connected through a Normal Map node to Principled Normal.
- Material map / `specularTex2D`: decoded, hash-verified, and retained as a separate image node; not connected to any Principled input.

Do not guess a mapping to Roughness, Metallic, IOR, Specular IOR Level, Coat, or another PBR socket. Do not reinterpret the RGBA channels based only on their visual appearance or statistical distribution.

The current render is a **PBR approximation** using source-linked base color and normal textures. It is not a reproduction of the original Supercell runtime shader. Keeping the unconnected texture visible in the node graph preserves the evidence and allows a later, evidence-backed implementation.

## 6. Evidence required to change this decision

Only connect the material map after at least one of the following is available and independently checked:

1. The actual Clash of Clans `character` shader implementation or a reliable shader specification that documents channel packing and parameter semantics.
2. A verified material/texture test fixture with known channel values and a known in-game or engine output that distinguishes the channels and their effects.
3. A compatible importer preset explicitly supporting the same `character` shader, with its property and channel mapping traceable to source evidence.

A filename suffix, the `SPECULAR` constant, a color-channel histogram, or a visual resemblance is not enough.

## 7. Scope and safety

- No source APK, GLB, or SCTX binary was modified.
- No texture was re-encoded or overwritten.
- No artwork mapping was promoted to runtime VERIFIED.
- No application build, production deployment, PR merge, or Cloudflare change was performed.
- The existing three-frame PBR preview and report remain the validated output for this sample.

**Conclusion:** the source role `specularTex2D` is now documented and independently cross-checked, but the Clash of Clans `character` shader's channel semantics remain unresolved. Preserving the map without connecting it is the only evidence-supported result at this point.


## 8. Native APK 3D shader channel analysis — 24/12/2026

A second pass over the actual `support-assets/files/shaders` directory found the APK's native 3D material fragment shaders. These are binary shader assets with embedded shader symbol/source strings; they are not the public Brawl Stars importer presets.

### Exact shader binaries checked

| Asset | Bytes | Git blob SHA-1 |
|---|---:|---|
| `support-assets/files/shaders/object3d_default.frag.shader` | 3,296,748 | `327c4925c0a5e886a1eeb430922c106dc8198484` |
| `support-assets/files/shaders/object3d_wind.frag.shader` | 3,313,836 | `d4bfe097481e6a539d2554ef28b622ff13d01999` |
| `support-assets/files/shaders/object3d_default.vert.shader` | 246,924 | `68bc2a0f559d6deccbda02ac6a49053d04bfa059` |

The default vertex shader contains the `GPU_SKINNED` path and `boneTexture` sampler, so the APK's default 3D pipeline includes a skeletal/skinned vertex path compatible with character-type geometry. This supports relevance to a rigged model, but does not alone prove which fragment pipeline the Odin material tag `character` selects.

### Packed-channel semantics in the native default 3D fragment shader

The fragment shader declares the sampler `materialTexMaterial`, samples it into a `vec4`, and uses explicit debug modes named `sc3d_debug_material_ao`, `sc3d_debug_material_roughness`, and `sc3d_debug_material_metallic`.

For the 64 fragment main variants that sample `materialTexMaterial`, component-use analysis returned the same layout in every variant:

| Texture channel | Native shader use | Evidence in shader |
|---|---|---|
| R / X | Ambient occlusion (AO) | `sc3d_debug_material_ao` displays sampled `.x`; diffuse lighting is multiplied by that value. |
| G / Y | Roughness | `sc3d_debug_material_roughness` displays sampled `.y`; it selects the environment/reflection mip and feeds the roughness response. |
| B / Z | Not read in the audited material-sampler variants | No direct `.z` access for the sampled `materialTexMaterial` vector in 64/64 variants. |
| A / W | Metallic | `sc3d_debug_material_metallic` displays sampled `.w`; it controls the dielectric-to-metallic F0/albedo mix and diffuse suppression. |

The independent `object3d_wind.frag.shader` repeats the same result: 64/64 material-sampler variants read R, G and A, and 0/64 read B. This is much stronger evidence than guessing from the SCTX image's visual appearance.

### Relationship to the Barbarian King source map

The exact APK source crosswalk remains:

`logic/skins.csv` `MaterialMap` → `barbking_default2_01_material.sctx`  
Odin material variable `specularTex2D` → the same SCTX path  
Native default/wind shader sampler → `materialTexMaterial`

The source path and Odin variable establish that the Barbarian King texture is the material/specular companion. The native shader establishes the channel semantics for its generic `materialTexMaterial` input. However, no explicit binding table was found in the APK that literally states `character.specularTex2D` is bound to `materialTexMaterial`. Therefore the channel mapping is verified for the native default/wind material sampler, while applying it to the `character` material remains an evidence-backed engine-shader crosswalk rather than a fully proven shader-selection/binding record.

### Updated PBR preview implementation

The sample renderer now uses the native shader channel evidence as an **engine-informed PBR approximation**:

- Material-map G → Principled BSDF Roughness.
- Material-map A → Principled BSDF Metallic.
- Material-map R → retained as AO evidence but not connected; Principled BSDF has no dedicated AO input. Multiplying base color would introduce a different approximation, so it is not silently applied.
- Material-map B → retained in the source image; the audited native shader variants do not read it.
- Base color and normal remain connected to their exact, directly source-linked textures.

Before the render starts, the workflow verifies the exact byte length and Git blob SHA-1 of all three support shader assets above. A changed or missing shader causes the preview job to fail closed instead of applying a stale channel map. The 40-character values in this shader table are Git blob SHA-1 identifiers, not SHA-256 file digests.

The renderer status is now `CHANNELS_APPLIED_TO_PBR_PREVIEW_WITH_BINDING_CAVEAT`, replacing the earlier fully-unconnected material-map preview. This does **not** promote any asset mapping to runtime `VERIFIED` and does not claim an exact reproduction of the Supercell character shader.

**Revised conclusion:** APK-native shader evidence supports R=AO, G=roughness, A=metallic, B=unused for the generic 3D material sampler. G and A are now used in the Barbarian King PBR preview; R is preserved separately. The outstanding exact proof is the runtime binding from the Odin `character` material's `specularTex2D` variable to the generic `materialTexMaterial` sampler.


## 9. Odin importer binding cross-check — pinned commit

The renderer's pinned upstream importer was inspected at commit `b72900106865d0dd3b9f55f1cdd3d7cd9e0106c4`:

[Importer material parser](https://github.com/Daniil-SV/gltf-Supercell-IO/blob/b72900106865d0dd3b9f55f1cdd3d7cd9e0106c4/gltf_supercell_io/com/materials/variables.py) parses the incoming `variables` dictionary and preserves texture properties under their original variable names. [ScShaderMaterial.get_property](https://github.com/Daniil-SV/gltf-Supercell-IO/blob/b72900106865d0dd3b9f55f1cdd3d7cd9e0106c4/gltf_supercell_io/com/materials/__init__.py) performs exact-key lookup; it does not rename `specularTex2D` to `materialTexMaterial`.

[ShaderImporter._set_texture_prop_internal](https://github.com/Daniil-SV/gltf-Supercell-IO/blob/b72900106865d0dd3b9f55f1cdd3d7cd9e0106c4/gltf_supercell_io/com/shader/importer.py) only consumes a texture property when a shader preset explicitly requests a property name and input socket index. The upstream `BrawlStarsLegacyShaderPreset` maps its `specular` input to the property named `specularTex2D` on that Brawl Stars legacy shader node. It is not a Clash of Clans `character` preset and does not establish the latter's native sampler binding.

The pinned add-on preset tree contains `brawlStars`, `brawlStarsLegacy`, `bsdf`, and `unlit`; no CoC `character` preset is supplied. With the renderer's `shader_preset = "None"` setting, the importer preserves the Odin metadata but intentionally skips custom shader-node construction.

This independent code-path review therefore confirms the report's caveat: the Odin importer proves the name and path of `character.specularTex2D`, but it cannot prove a runtime connection to `materialTexMaterial` without a matching CoC preset or the game's engine-side binding source. The roughness/metallic channels remain a shader-informed visualization aid, not an exact character shader reproduction.
