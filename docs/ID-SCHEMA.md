# ID catalog schema

Generated data is versioned under `data/generated/<game-version>/`.

## tables/
Each decoded CSV becomes a JSON file preserving its source table, original headers, type row, and all retained source rows. In mixed tables, explicit 3D-only fields and 3D asset paths are blanked while record IDs, TIDs, other metadata, and 2D icon/art references remain.

## all-id-records/
`manifest.json` lists the chunks grouped by source table. Each record preserves its source row, detected GlobalID/primary key, internal-name candidate, text-ID candidate, and identifier-like fields. Complete rows remain in `tables/`.

## id-index/
`manifest.json` lists compact index chunks grouped by source table. Each entry is `[value, field, row_index, internal_name, text_id]`. The original field name is retained, so a TID, file reference, internal name, and numeric GlobalID are not conflated.

## binary-indexes/
Decompressed `.scindex`/`.scdb` files are retained separately until parsed. See `scindex-catalog/` for interpreted SCINDEX rows and GlobalID references. Unparsed binary files are not counted as completed mappings.

## coverage.json
Reports how many CSV tables were found, decoded, retained, rows/fields removed for the explicit 3D-only policy, and binary indexes parsed or still unclassified.

## Confidence
Every generated row originates in the APK-derived package identified by `source-manifest.json`. Values are not assumed to be Supercell global IDs merely because a field name contains `ID`; the original source table and field remain traceable.

## 2D-only policy
Dedicated 3D tables/files are excluded. For mixed tables, only explicit 3D-only fields (such as Geometry, NormalMap, MaterialMap, EmissionMap and 3D effect fields) and asset values pointing into `sc3d/` or 3D model files are blanked. The containing game record and 2D icon paths are retained. Opaque binary indexes remain unclassified until their 2D/3D content is interpreted.