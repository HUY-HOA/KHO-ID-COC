# APK coverage audit — fingerprint 19.32.2

**Audit baseline:** published catalog referenced by `data/latest.json` (last publication recorded at 2026-12-10T18:27:42Z).  
**Source APK:** build 19.32.4, SHA-256 `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`, 1,077,437,731 bytes.  
**Source:** [owner-supplied APK release](https://github.com/HUY-HOA/COC-LIO/releases/tag/coc-apk-assets).  
**Policy:** APK-derived data only; third-party decoders are tools, not game-data sources.

> This document separates the *published baseline* from the next one-shot rebuild requested on 2026-12-17. Do not treat the rebuild as complete until its GitHub Actions run succeeds and the new manifests and checksums are present.

## 1. What the published baseline already contains

| Layer | Published baseline |
|---|---:|
| APK central-directory file entries | 6,136 |
| Indexed entries under `assets/` and selected Android resource roots | 5,014 |
| Direct 2D/UI payloads | 317 files |
| 3D bucket entries | 636 (631 raw files plus 5 structured CSV/SCINDEX sources) |
| Base attachments | 2,803 (1,122 visual/container + 1,681 audio) |
| CSV tables | 144/144 decoded |
| CSV/logic/localization rows preserved | 297,727 |
| SCINDEX | 21/21 decoded; 45,069 rows |
| Multi-table `assetdata.scindex` | 31,679 rows in four tables |
| Asset registry | 6,515 metadata rows / UUIDs; 357 ShortIDs |
| Asset records | 10,295; 4,992 with stored file mapping |
| Game asset references | 14,170; 14,167 exact matched; 3 unresolved |
| Binary payload integrity | 4,999/4,999 file-size/hash checks at the published validation snapshot |
| Resource/support outputs | 1,093 APK resources; 117 fonts/shaders/fingerprint files; 36 extra registry files; 2 MP4 |

The 3D bucket count is not the same as the number of raw model files: five entries are structured source data, already routed through the CSV/SCINDEX pipeline. Direct raw 3D files are 422 GLB, 138 SCTX and 71 PNG.

## 2. Confirmed gaps in the published baseline

### Binary paths not stored as payloads

A crosswalk of the 4,061 `other` inventory entries against the currently published payload manifests left 16 paths unmatched. Two are structured source files stored through their dedicated pipelines rather than the generic resource manifest:

- `assets/assets.scdb` — extracted and represented under `assets-scdb/`.
- `assets/data/assetdata.scindex` — retained under `binary-indexes/` and decoded by the multi-table SCINDEX parser.

The remaining **14 paths** were not stored as payloads in the published baseline:

| APK path | Bytes | Treatment |
|---|---:|---|
| `assets/braze-html-bridge.js` | 4,647 | Braze SDK bridge; metadata only |
| `assets/braze-html-in-app-message-bridge.js` | 4,677 | Braze in-app-message bridge; metadata only |
| `assets/com/appsflyer/internal/28445207a6f5af97c-` | 6,609 | AppsFlyer SDK payload; metadata only |
| `assets/com/appsflyer/internal/2b7867f15e66c02ea-` | 7,308 | AppsFlyer SDK payload; metadata only |
| `assets/com/appsflyer/internal/d1bb394ba89138f2d-` | 3,489 | AppsFlyer SDK payload; metadata only |
| `assets/com/appsflyer/internal/eebc3677933725bab-` | 13,452 | AppsFlyer SDK payload; metadata only |
| `assets/dexopt/baseline.prof` | 12,588 | Android runtime optimization profile; metadata only |
| `assets/dexopt/baseline.profm` | 1,317 | Android runtime optimization metadata; metadata only |
| `assets/helpshift/Helpcenter.js` | 600 | Helpshift support web client; metadata only |
| `assets/helpshift/Webchat.js` | 4,711 | Helpshift support web client; metadata only |
| `assets/khbieklakjmh.dat` | 529,137 | Unknown opaque payload; preserve separately, do not decode/label yet |
| `assets/sentry-debug-meta.properties` | 133 | Sentry telemetry metadata; metadata only |
| `assets/sentry-external-modules.txt` | 11,723 | Sentry telemetry metadata; metadata only |
| `assets/supercell_id_config.json` | 414 | Supercell ID/authentication service configuration; metadata only |

The rebuild adds a dedicated quarantine namespace for the unknown `.dat` file. It will be copied byte-for-byte to `opaque-assets/files/`, recorded as `preserved_unparsed`, and checked by the catalog SHA-256 validator. It will **not** be interpreted as an ID table or included in runtime lookup until its format and purpose are established.

The 13 SDK/authentication/telemetry/optimization entries remain path/size/CRC metadata only. Their binaries are not game-content records and are intentionally not copied into the public game-data catalog.

### Asset-reference and mapping gaps

- Three `logic/special_abilities.OverrideExportNameBase` references remain unresolved because each exact export name exists in both `sc/building_bases.sc` and `sc/buildings.sc`; the source row does not identify which container is correct.
- The multi-table `assetdata.scindex` contains 781 SWF-texture rows that still have opaque keys without an exact path/UUID join.
- Of 803 SWF bundle metadata rows, 341 source binaries are stored and 462 are referenced but absent as standalone binaries from this APK snapshot.
- Of 26,675 movie-clip rows, 17,872 point to a stored SWF bundle; 8,803 depend on a bundle binary not present in this APK snapshot.
- Of 3,420 sound rows, 1,681 join to stored APK paths; 1,739 have no asset-map record in this APK snapshot.
- The canonical artwork registry has 1,826 item identities and 1,904 binary candidates, but candidates remain `NEEDS_REVIEW`; canonical verified mappings are still zero. This is a mapping/review gap, not evidence that the raw APK files were omitted.
- The 3D logic crosswalk records 1,472 SC3D references across 339 GlobalIDs; 215 binary references are stored and hash-verified, while 1,257 remain metadata-only. Do not infer that missing binaries can be downloaded from an external community source.

The asset registry's `not_in_apk` list contains 5,643 metadata rows not embedded as standalone ZIP entries. This number must not be described as 5,643 missing game files: some records may resolve through attachments or shared/container paths. For example, exact path cross-checks found 340 links into base attachments.

## 3. Scope of the one-shot rebuild

The request marker `docs/APK-EXTRACTION-REQUEST.json` triggers one build on `main`; ordinary commits do not trigger repeated APK extraction. The build will:

1. Re-index every non-directory APK entry. All `assets/` and `res/` paths are kept in the asset inventory; files outside those roots are listed in `apk-assets/package-files/` with path, size, compressed size and CRC32 metadata only.
2. Keep compiled code, native libraries, package signatures and other platform/package entries out of the game-data payload directories.
3. Preserve the unknown `khbieklakjmh.dat` payload in `opaque-assets/` as `preserved_unparsed`.
4. Re-extract the 2D, 3D, SC/SCTX attachments, audio/video, fonts, shaders, fingerprint, logic, CSV, localization and Android resources from the same owner-supplied APK.
5. Rebuild ID and asset indexes, then run size/SHA-256 validation before publishing.

The rebuild still uses the pinned SCINDEX decoder as a technical parser only. No Wiki, Fandom, community IDs, private-server dumps or third-party game assets are imported.

## 4. What cannot be obtained from this APK alone

This archive describes only bytes present in the supplied APK. It cannot reconstruct content that is server-delivered after login, fetched dynamically from Supercell services, absent from the APK release, or hidden behind a runtime dependency that is not packaged in the source. Those gaps must remain `not_in_apk`, `metadata_only` or `unresolved`; no values or files should be fabricated to make coverage appear complete.

A successful rebuild updates the version manifests and `data/latest.json`. Coverage remains `partial` while unresolved references, missing standalone bundles, opaque texture keys or unreviewed artwork candidates remain.


## Raw structured source preservation

A further accounting pass identified five 3D-bucket CSV/SCINDEX entries that were decoded through the structured-source pipeline but were not referenced by a payload manifest. The workflow now preserves the exact bytes of all selected structured sources (CSV, SCINDEX, assets.scdb and fingerprint.json; 167 files in the current APK) in `structured-source-assets/files/`, with size, ZIP CRC32 and SHA-256. The accounting validator independently recomputes every stored source hash before treating its APK path as accounted.
