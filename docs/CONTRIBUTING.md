# Community and maintenance guide

This repository is structured as a reusable asset/ID library. Contributions must preserve version boundaries, source provenance and identifier namespaces.

## What can be contributed

- Extraction scripts and parsers with reproducible tests.
- Documentation, examples and Android integration code.
- APK-derived metadata with an exact source APK build, SHA-256 and game-data fingerprint.
- Binary resources only when the contributor has the right to share them.

Do not upload an APK from an unknown source or merge IDs copied from Wiki, Fandom, community archives or private servers into the authoritative APK catalog.

## Adding a new game version

1. Add the authorized APK to the source release used by the workflow.
2. Record the build version, expected SHA-256 and source release URL in the workflow.
3. Run the APK catalog workflow.
4. Check coverage.json for decoded/failed tables and binary indexes.
5. Check each 2D, 3D, attachment, media and registry manifest.
6. Check asset-map/manifest.json for unresolved references and mapping totals.
7. Confirm the validation step has zero errors and all stored files pass size/hash checks.
8. Keep the previous version directory. Never merge data from different fingerprints into the same directory.

## Rules for IDs and mappings

- Preserve GlobalID, ShortID, UUID, TID and ExportName as separate fields.
- Keep source file, table and row index.
- Use exact path, filename or container/export matches only.
- Keep unresolved references in the report; do not guess a matching file.
- Do not rename source binaries or rewrite their bytes in-place.
- Generated previews or converted files must be stored separately and link back to the source asset key and hash.

## Code quality requirements

- Pin decoder versions or commits.
- Validate archive paths before writing files; reject absolute paths and path traversal.
- Generate SHA-256 for every extracted file.
- Keep large outputs chunked and record chunk paths in manifests.
- Make the workflow fail if extraction, parsing, storage or integrity validation fails.
- Do not commit access tokens, Cloudflare credentials, signing keys or private URLs.

## Public/private operation

The repository can be public or private without changing its versioned data schema. Before public release, confirm that all binary assets are permitted to be redistributed. If rights are unclear, use a private repository or publish tooling/metadata only.

Private APK delivery must use an authenticated backend or controlled object storage. Never embed a long-lived GitHub token in Android source or an APK.
