# Asset format reference

This guide classifies the file formats found by the APK inventory. Extension alone does not prove that a file is a standalone image or model; always check its source path and manifest metadata.

| Format | Type | Meaning | Application handling |
|---|---|---|---|
| PNG | 2D raster | Standard image or texture companion | Native Android image decoder |
| GLB | 3D | glTF binary scene/model, often geometry and animation data | glTF renderer such as Filament |
| SCTX | Texture/resource | Supercell texture payload | Compatible Supercell decoder/runtime |
| SC | Container | May contain many named graphics exports | SC-aware parser; resolve exact export name |
| SI | Icon/vector-style source | Compact icon/vector asset source | Compatible SI renderer/parser |
| JSON | Structured data | UI layout, metadata, manifests, timelines or schema | JSON parser; not inherently an image |
| CSV | Structured table | Logic or data table | CSV decoder with the table's source header |
| SCINDEX | Binary index | Structured references and index metadata | Pinned compatible SCINDEX decoder |
| OGG / MP3 | Audio | Music, sound effects or voice | Android media playback |
| MP4 / WEBM | Video | Video or in-game promotional/upgrade clip | Android video playback |
| TTF / OTF / FNT | Font | Game UI fonts and bitmap font atlases | Font rendering/atlas parser; retain original metadata |
| SHADER | Shader | GPU shader source used by the game renderer | Preserve as source; compile only in a compatible engine |
| SPE / SPG / ZFLEX / BIN | Runtime/effect/data | Game runtime or effect payload | Keep as opaque data unless format is understood |
| XML / SHADER / TTF / OTF | App support | UI, shader or font resources | Use only in the compatible runtime/context |

## 2D files

2d-assets/files/ contains the direct 2D/UI APK bucket. Some game visuals are packaged under base attachments rather than direct APK paths. The archive extracts SC and SCTX attachment payloads to attachment-assets/files/ while retaining the original embedded source path and archive member for provenance.

SCTX should not be renamed to PNG solely to make an image viewer accept it. SC is a container and may need an export name from the game logic table before the correct graphic can be selected.

## 3D files

3d-assets/sc3d/ includes GLB model/animation payloads and companion textures. A model's base geometry, lower-detail variants, animation clips and material/texture files may be separate files. Preserve original filenames and path relationships.

An Android app can render GLB with a glTF-compatible engine, but it may still need an additional SCTX decoder or material mapping. A file's existence is not proof that all dependencies for a complete preview are present.

## Audio and video

Audio base attachments are stored separately from images/models under media-assets/files/. The direct APK media extractor stores MP4/video files in the same media tree. Media should be indexed by original asset path and never mapped as an image.

## Opaque or partially understood formats

Files such as SPE, SPG, ZFLEX, SCINDEX and proprietary container payloads should be preserved with hashes and source metadata even when they are not yet decoded. Their presence can support future analysis, but do not report them as parsed asset records until the internal structure is understood and tested.

## Integrity

For every stored payload, use the generated manifest's byte size and SHA-256. The catalog validator checks file presence and size, and can recompute SHA-256. Never edit or transcode source payloads in-place; store previews or converted runtime copies under separate generated paths with links back to the original source record.


## Structured and packaged resources

The apk-resource-assets directory preserves 1,093 selected APK files: Flutter UI resources, Android res/ files, raw game logic and CSV sources, localization, asset dependency metadata, graphics-device configuration and selected support files. The manifest retains each original APK path, archive member, byte count, SHA-256 and category.

The bundle includes JSON, XML, CSV, SCINDEX, Flutter AssetManifest files and other resource formats. The CSV/logic files are raw source copies; decoded tables and ID indexes remain in their dedicated catalog directories. Do not import Flutter login UI/configuration or generic Android resources as Clash game artwork.

Authentication/service configuration, telemetry bridge scripts, platform binaries and unknown opaque files without a validated purpose are excluded from the public resource bundle.

## Support resources and fingerprint

The support-assets directory holds 24 font resources, 92 shader files and the exact fingerprint.json extracted from the APK. The fingerprint confirms the embedded game-data version and the game's file inventory; it is not itself an asset ID map. Its version and SHA-1 are summarized in fingerprint-summary.json and validated against the original extracted JSON.

Fonts and shaders are supporting resources, not standalone images or 3D geometry. Do not map them to a building or troop artwork field merely because they are stored beside the visual catalog.

## Generated SCTX previews

The archive now has an offline preview builder: `scripts/build-sctx-contact-sheets.py`. It reads only canonical registry SCTX candidates, rechecks each source file's byte size and SHA-256, parses the SCTX container, validates mipmap-0 length/hash evidence, decompresses the payload when required, and decodes the ASTC mip-zero image into generated contact sheets.

The preview builder is intentionally separate from source extraction:
- Original SCTX bytes, manifests and SHA-256 values are never rewritten.
- Only mipmap level 0 is converted for visual inspection; lower mip levels remain in the original payload.
- The report retains asset ID, source storage path, size/hash and texture format/dimensions.
- Preview success does not prove the texture belongs to a specific GlobalID, model, Base, role or level. It does not approve an artwork candidate or create a mapping.
- The preview tool is an offline CI aid, not the Android runtime renderer.

CI pins `texture2ddecoder==1.0.6` for ASTC block decoding. The PyPI project documents the BGRA output contract and identifies the wrapper/codecs as MIT-licensed: [texture2ddecoder on PyPI](https://pypi.org/project/texture2ddecoder/). The dependency is used only in the preview workflow; it is not copied into the game APK or runtime application.
## SC container header and version-specific inspection

The archive includes `scripts/audit-sc-container-versions.py`. It rechecks every canonical SC candidate against its stored byte length and SHA-256, then classifies the header using the exact `SC` magic, little-endian version and descriptor byte range. A version-5 header is only a `SC_V5_CANDIDATE`; it is not automatically treated as a successfully parsed file.

For version-5 candidates only, `scripts/audit-sc5-parser-compatibility.py` invokes the pinned upstream `sc5-parser` tool in read-only `--info` mode. Non-v5 or invalid headers are skipped. The parser is pinned at commit `9108080256a0df6cd772d81afdbc26047d79d78d` and declared MIT by upstream. No parser source is vendored into this archive.

Full license and dependency provenance is recorded in [THIRD-PARTY-NOTICES.md](../THIRD-PARTY-NOTICES.md). A successful `--info` result is a format-inspection result only; it does not prove that every export has all dependencies, that an image matches an item/Base/level, or that an Android renderer is available.
## SC2 v6 containers and export previews

The APK-derived SC header audit identified the active catalog's SC files as version 6. SC v6 has a different header layout from v5: two flag bytes follow the version, then the descriptor length and FlatBuffer header. `scripts/audit-sc-container-versions.py` parses that layout separately and verifies each file against the canonical registry size/SHA-256.

For v6 containers, CI uses the pinned upstream [SC-Studio](https://github.com/rawnullbyte/SC-Studio) reader at commit `be656dcd12ac88d1ca7986c8985dacb812bf9506`. `scripts/build-sc6-export-contact-sheets.py` reads canonical files with its `Document.load` API, checks each external texture reference against the exact stored path, byte length and SHA-256, then renders named resources with the upstream offline `Renderer` and assembles contact sheets.

External `.sctx` sidecars are not passed to an unsupported generic texture decoder. The workflow uses the archive's SCTX parser and ASTC mip-zero decoder, after container and payload integrity checks. If a sidecar is missing, not in the canonical asset inventory, has a hash mismatch or uses an unsupported external format, the container is recorded as dependency-blocked and is not previewed.

The SC-Studio output is an **approximate preview**, not a match for Titan Engine/game rendering. By default, animated exports are sampled at up to three frames (first, middle and last), not every frame. A preview is not approval of item, Base, role or level mapping. Original SC/SCTX bytes and canonical approval states are never changed.

The upstream parser is GPL-3.0-or-later and is installed transiently at a pinned commit during CI; it is not copied into this repository or an application package. Full dependency and schema licenses are listed in [THIRD-PARTY-NOTICES.md](../THIRD-PARTY-NOTICES.md).
### SC v6 review scope — direct item exports only

The SC v6 preview workflow derives its export allowlist from `logic-asset-links/manifest.json`. It passes an export to the renderer only when the source row has a direct GlobalID and `assetdata.scindex/movie-clip` provides an exact `(SWF path, ExportName)` tuple linked to the same stored SC bundle. Continuation-row exports and other context-only references are deliberately excluded from direct item previews. This bounds preview work to item-backed resources and prevents a level continuation from being rendered as a separate identity.
