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
