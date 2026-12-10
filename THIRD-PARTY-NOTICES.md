# Third-party notices

This document records third-party packages and tools used by repository workflows. Dependencies are used only for archive validation, offline previews, or transient format inspection; they are not copied into the Clash of Clans application APK or distributed as part of the runtime app unless a future integration explicitly says so.

## sc5-parser

- Project: https://github.com/obus-globus/sc5-parser
- Pinned commit: `9108080256a0df6cd772d81afdbc26047d79d78d`
- License declared by upstream `pyproject.toml`: MIT
- Workflow use: read-only SC v5 header compatibility checks using `--info` and, when validated, exact export listing/preview extraction. The tool is installed from the pinned Git commit during CI and is not vendored into this repository.
- Scope limitation: it only handles SC v5. Other SC container versions are classified separately and must not be forced through this parser.
- Upstream source: https://github.com/obus-globus/sc5-parser/blob/9108080256a0df6cd772d81afdbc26047d79d78d/README.md

## texture2ddecoder

- Project: https://pypi.org/project/texture2ddecoder/
- Pinned version: `1.0.6`
- License: MIT
- Workflow use: decode ASTC mipmap-zero payloads into offline PNG previews after SCTX container, size, and mipmap integrity checks. It is not an Android runtime renderer.
- The source SCTX files remain unchanged; generated preview images are derivative CI artifacts.

## zstandard

- Project: https://pypi.org/project/zstandard/
- Pinned version: `0.26.0`
- License: BSD-3-Clause
- Workflow use: decompress SCTX payloads and SC v5 containers for validation/preview. It is not used to modify the stored source binaries.

## Pillow

- Project: https://pypi.org/project/pillow/
- License: HPND
- Workflow use: validate standard PNG candidates and generate contact sheets. The workflow uses the runner's current compatible Pillow package; this dependency is not bundled into the runtime application.

## Daniil-SV/gltf-Supercell-IO

- Project: https://github.com/Daniil-SV/gltf-Supercell-IO
- Pinned transient CI commit: `b72900106865d0dd3b9f55f1cdd3d7cd9e0106c4`
- License declared by upstream: GPL-3.0
- Workflow use: transient metadata decoding of the APK-derived Odin FLA2 payloads in an isolated CI checkout. The decoder source is not copied into this repository, not packaged with the app, and not used by runtime code.
- The workflow records the decoder source/commit in its report and uses it only to inspect the existing GLB metadata/layout. This use does not claim an Android renderer is present.

## License and redistribution note

The archive preserves original Clash of Clans data and assets. Third-party parser/decoder licenses do not grant rights to redistribute Supercell game assets. Refer to `docs/SOURCE-POLICY.md` for the archive's source, rights, and binary-sharing policy.
