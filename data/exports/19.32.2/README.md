# CoC ID LIO — ID and asset reference exports

Game-data fingerprint: **19.32.2**  
Source APK build: **19.32.4**  
Source APK SHA-256: `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`

These exports are derived only from the APK-derived catalog already stored under `data/generated/19.32.2/`. They preserve the source table, row, field, and resource key where available. They are not claims of complete server-side game data.

## Export files

| File | Verified content |
|---|---:|
| `global-id-references.csv` | 14,014 unique GlobalIDs; 17,080 source references |
| `asset-shortid-uuid.csv` | 6,515 assets/UUIDs; 357 ShortIDs |
| `assets-scdb-identifier-index.csv` | 26,417 entries from the assets.scdb identifier index |
| `assetdata-scindex-keys.csv` | 31,679 distinct 128-bit SCINDEX keys; 4,223 have a declared path |
| `asset-reference-index.csv` | 14,170 entity-to-asset references; 14,167 exact matches; 3 unresolved |
| `logic-3d-asset-references.csv` | 1,472 3D references across 339 direct GlobalIDs; 215 binaries verified, 1,257 metadata-only |

## Full source indexes retained in the catalog

- `data/generated/19.32.2/id-index/manifest.json`: 365,422 identifier-like entries from 144 decoded CSV tables, in 198 chunks. This index includes GlobalID, TID, InfoTID, Name and resource-related fields selected by the source-field indexer.
- `data/generated/19.32.2/all-id-records/manifest.json`: 297,727 row records from the 144 tables.
- `data/generated/19.32.2/scindex-catalog/manifest.json`: 21/21 SCINDEX sources decoded; 45,069 parsed rows.
- `data/generated/19.32.2/assets-scdb/tables-manifest.json`: 6,515 asset registry rows.
- `data/generated/19.32.2/asset-map/manifest.json`: canonical asset map and reverse indexes.

## Important limits

- GlobalID, TID, InfoTID, ShortID, UUID and the opaque SCINDEX key are different namespaces; do not merge them into one ID type.
- SCINDEX `opaque_128_bit_key` values are preserved as keys. Their semantics are not guessed.
- The three unresolved asset references remain unresolved because the source does not uniquely identify the correct container.
- The APK archive can be fully accounted for without proving every opaque binary or server-delivered resource has been decoded. The catalog coverage status remains `partial`.
- Player and clan account data are not a complete APK-static ID namespace; access to live player/clan details requires an appropriate online source.

## Application integration

Use GlobalID as the entity key. Resolve text labels through TID/InfoTID and localization. Resolve assets through the exact asset reference, then UUID/ShortID/path indexes. Keep source version and provenance attached to every result.
