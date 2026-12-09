# SCINDEX decoder and provenance

To interpret the binary SCINDEX tables from the user-provided APK-derived package, the workflow runs `Enjoyop2/SC_INDEX_TOOL` at pinned commit `90718b8d8461d9617fc1e37dd0b6232bb9631f61`.

The decoder source is licensed under GNU Affero General Public License v3.0 (AGPL-3.0); the upstream license is retained by the upstream repository. The workflow clones the pinned source at runtime and does not copy its bundled sample data into this archive.

Only binary SCINDEX files and matching reference CSVs from `HUY-HOA/COC-LIO/Dữ liệu game.zip` are passed into the decoder. The upstream repository's example IDs, CSVs, and SCINDEX files are never treated as sources for this catalog.

SCINDEX outputs retain the original APK-derived path, source file name, parsed GlobalID values, row indexes, and decoder metadata. An SCINDEX result is a decoded file/table—not proof that every field has been classified as a 2D asset. The archive records failed/unparsed inputs in `data/generated/<version>/scindex-catalog/manifest.json`.

Upstream: https://github.com/Enjoyop2/SC_INDEX_TOOL

License: https://github.com/Enjoyop2/SC_INDEX_TOOL/blob/90718b8d8461d9617fc1e37dd0b6232bb9631f61/LICENSE