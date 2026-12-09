# ID catalog schema

Generated data is versioned under data/generated/<game-version>/.

## tables/
Each decoded non-3D CSV becomes JSON containing its source path, headers, optional schema/type row, row count, and complete retained rows. Row fields are preserved as source strings; no inferred display names or numeric IDs are fabricated.

## all-id-records.json
One record per retained CSV data row. Each record keeps its source table, source file, source row number, detected primary key (when present), TID/name candidates, identifier-like fields, and the complete row under fields.

## id-index.json
Search index of values in source columns that may represent IDs, TIDs, internal names, assets, file names, visual references, resources, effects, decorations, skins, objects, buildings, characters, projectiles, scenery, or layout references. These are labelled by original field name; a value is not assumed to be a Supercell global ID unless the source schema says so.

## coverage.json
Counts discovered CSV tables, successfully decoded tables, rows retained, rows excluded by explicit 3D markers, primary-key rows, missing-key rows, identifier-like references, binary indexes preserved, and decode/parse errors.

## source-manifest.json
Records the source repository/path, Git blob SHA, source ZIP SHA-256, game fingerprint when readable, source entry counts, and explicit 3D exclusions.

## Confidence
All rows originate in the user-supplied APK-derived data package. Source field names and values are preserved. An ID is not promoted to a verified numeric object ID merely because its column name contains the word ID; the original table and field are always retained for traceability.

## 2D-only policy
Files and rows with explicit 3D markers are excluded from the generated 2D catalog. Mixed or opaque binary indexes are preserved separately and labelled unclassified; they are not treated as a completed 2D asset map.