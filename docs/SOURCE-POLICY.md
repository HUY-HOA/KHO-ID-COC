# Source policy and data integrity

## Authoritative source

The primary catalog is generated from the Clash of Clans APK uploaded by the repository owner and referenced by the APK asset workflow. The current source is:

- APK build: 19.32.4
- Embedded game-data fingerprint: 19.32.2
- SHA-256: 99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0
- Source release: [HUY-HOA/COC-LIO — coc-apk-assets](https://github.com/HUY-HOA/COC-LIO/releases/tag/coc-apk-assets)

The source APK hash, build, data fingerprint and extraction timestamp must be retained in version manifests. APK build and embedded game-data version are separate fields.

## No community-ID imports

Wiki, Fandom, community repositories, private servers and third-party ID dumps are not imported into the primary APK-derived catalog. They must never silently overwrite APK-derived values. A future comparison dataset, if needed, must be kept in a separate namespace with explicit provenance and must not be used as authoritative APK data.

## 2D and 3D scope — final project requirement

The archive's final scope includes **both 2D and 3D assets**. A prior temporary decision to defer 3D because some files were too large to upload does not remove 3D from the final scope. Do not disable or delete 3D indexes, SC3D/GLB metadata, 3D references, models or companion resources as a permanent policy.

Include the 2D and 3D source assets needed for correct lookup and app use. For 3D, inspect model dependencies such as SCTX/PNG textures, materials, rigs/skeletons and animation resources. If a payload is too large for ordinary Git storage, evaluate Git LFS or object storage and preserve its version, source path, size and SHA-256. If its internal format cannot be decoded, retain an honest `preserved_unparsed` status where permitted; never claim it can already be rendered.

Audio/video and UI/support resources remain separate namespaces. SC/SCTX attachment payloads remain distinct from direct APK files. Do not misclassify every SCTX or attachment as 2D; use the embedded source path and asset metadata.

## Decoder policy

- sc-compression is a technical decompressor, not an ID source.
- The pinned SCINDEX decoder is used only to interpret APK-derived binary indexes. It must not contribute community sample records or substitute identifiers.
- Any external decoder/library must have a pinned version/commit and its license must be recorded in third-party notices.
- Every parsed result must preserve source file, source table, source row/index and identifier field wherever available.

## Identifier namespaces

- **GlobalID:** game entity identifier from game logic/source data.
- **ShortID:** asset registry integer key, such as assets.scdb.meta.shortid.
- **UUID:** asset-registry UUID.
- **TID:** localization/text identifier.
- **ExportName:** named export inside a container such as an SC file.
- Internal names, resource paths and filenames are separate lookup keys, not substitute GlobalIDs.

These namespaces are not interchangeable. A path or an export name is not an ID unless the source schema explicitly defines it as one.

## Binary and mapping status

Use explicit status labels:
- decoded: binary/source table decoded and parsed.
- preserved_unparsed: bytes were preserved or decompressed but the internal structure is not fully interpreted.
- failed: decoding/parsing failed; include the source and error in coverage.
- matched: mapping resolved by an exact rule.
- unresolved: a source reference exists but no exact stored resource was found.
- stored_in_repository: physical payload exists at the recorded storage path.

Never fill an unresolved reference with a guessed or fuzzy match. Never infer that a metadata record has a file merely because its path or ShortID exists.

## Checksums and reproducibility

Every extracted binary should retain source archive path, source path, byte count, SHA-256 and, when available, CRC32. The validator checks presence and size; the full workflow also recomputes SHA-256 before publishing. A failed validation must stop publication.

Version directories must not be merged merely because two APK builds have similar version labels. Use the embedded fingerprint and APK source hash.

## Completeness statements

Never claim 100% coverage of all Clash of Clans assets or IDs. The catalog only describes what is present and extractable from the identified APK/package. Resources may be delivered later by the game client, be server-side, require runtime resolution or remain inside unresolved binary formats. Report every known failed index and unresolved mapping in version manifests.

## Intellectual property and sharing

This is an independent technical archive and is not endorsed by Supercell. Supercell and other rights holders retain rights in their game assets and related materials. A public GitHub repository does not grant permission to redistribute or commercially use copyrighted models, textures, audio, images or other game data. Confirm applicable rights and terms before public distribution. Where sharing rights are unclear, keep affected binary assets private and publish only non-infringing metadata or tooling. Do not circumvent DRM, access controls or other technical protections; extraction and format handling must remain within applicable rights and terms.


## Asset-source policy is separate from ID-source policy

The authoritative **ID/game-data** catalog is APK-derived only. Asset binaries may include the original APK payloads and supplemental artwork from traceable official Supercell sources (FanKit, official API for API-defined resources, or official support/release pages). Do not combine these concepts.

Community repositories, Wikis, null/private servers and third-party asset collections are not acceptable evidence for a `VERIFIED` runtime mapping. They may only be used as non-authoritative search leads when permitted; record provenance and keep such candidates out of the verified runtime registry. Never import third-party IDs into the APK-derived catalog.

For COC-LIO artwork, enforce exact Base, item identity, role and level. Download success, a working CDN URL or a similar title is not proof that the mapping is correct.
