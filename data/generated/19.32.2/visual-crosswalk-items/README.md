# ID–2D–3D visual crosswalk

This directory is an item-oriented discovery index for game-data fingerprint **19.32.2** / APK build **19.32.4**.

- It contains all **1,826** direct canonical item identities and **six** additional entities sourced directly from `csv/3d`.
- The 3,529 direct candidate links include the complete 1,472-reference `logic/skins` 3D crosswalk and all 50 direct `logic/skins.Icon` 2D SCTX references.
- The 24 direct `csv/3d` references are added as six separately sourced 3D entities; they are not falsely merged into the canonical item registry.
- 42 scenery references and one exact UI texture reference with no GlobalID are stored in `unbound-visual-references.json`.

## Status rules

`HASH_MATCHED_BY_CANDIDATE_GENERATOR` means the existing candidate builder verified the stored binary's size/SHA-256. It does not approve the visual meaning or mapping. `METADATA_ONLY` means the referenced binary is absent from the supplied APK. All candidate links remain `NEEDS_VISUAL_REVIEW`; the index creates no `VERIFIED` mapping or runtime approval.

The canonical artwork registry remains at zero verified item-to-artwork mappings. Current archive coverage is partial. Do not render candidates as approved assets or use fuzzy/name-based replacements.

See `manifest.json` for counts, chunks and source reports; the full 14,014-ID universe remains in `../global-id-index/`.
