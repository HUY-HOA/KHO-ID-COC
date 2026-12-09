# Source policy

## Primary source
The primary dataset is the APK-derived package stored at HUY-HOA/COC-LIO, path Dữ liệu game.zip. The package SHA and Git blob identity are copied into every generated manifest.

## No community-ID imports
Community databases, wikis, Fandom pages, private servers, and other GitHub repositories are not used as sources for the primary catalog. They may not be silently merged into the APK-derived dataset.

## Decoder policy
sc-compression is used only as a technical decoder for Supercell-compressed bytes. It is not an ID database and contributes no item identifiers. Every resulting record retains the original file/table/row provenance.

## Completeness labels
- decoded: the source table was decompressed and parsed.
- preserved-unparsed: an opaque binary index was decoded from its wrapper and preserved, but its internal structure is not yet interpreted.
- excluded-3d: an explicit 3D source file or row was excluded from the 2D catalog.
- failed: source decoding or CSV parsing failed and is listed in coverage.json.

Never claim 100% coverage while any expected source table is failed, any relevant mixed asset index remains unclassified, or a source version/fingerprint cannot be verified.