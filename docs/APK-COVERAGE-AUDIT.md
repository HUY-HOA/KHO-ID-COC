# APK coverage audit — fingerprint 19.32.2

**Snapshot đã publish:** 17/12/2026 04:08 UTC.  
**GitHub Actions:** [run #54 — success](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/49973071399).  
**Publication commit:** [de3d63f](https://github.com/HUY-HOA/KHO-ID-COC/commit/de3d63f3ba2077557f3561e7abf78ef91b983dc2).  
**Source APK:** build 19.32.4, fingerprint 19.32.2, 1,077,437,731 bytes, SHA-256 `99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0`.  
**Source release:** [HUY-HOA/COC-LIO — coc-apk-assets](https://github.com/HUY-HOA/COC-LIO/releases/tag/coc-apk-assets).  
**Policy:** APK-derived data only; third-party decoders are technical parsers, not game-data sources.

## 1. Kết quả accounting — 100% file entries trong APK ZIP

| Hạng mục | Kết quả run #54 |
|---|---:|
| Tổng file entries trong ZIP | **6.136** |
| Entries trong `assets/` + `res/` | **5.906** |
| Entries ngoài `assets/` + `res/` | **230** |
| `assets/` + `res/` được hạch toán | **5.906/5.906** |
| Package entries được lập inventory metadata | **230/230** |
| Unaccounted entries | **0** |
| Kết luận | `all_zip_entries_accounted_for` |

Accounting report: `data/generated/19.32.2/apk-assets/accounting-report.json`.

100% trong báo cáo này có nghĩa mọi file entry trong đúng APK ZIP nguồn đều được phân loại/giải trình bằng payload đã lưu, structured-source manifest, dedicated SCDB/SCINDEX pipeline, opaque quarantine hoặc excluded metadata. Nó **không** có nghĩa mọi binary đã được giải mã ngữ nghĩa, mọi item đã được ghép artwork, hoặc dữ liệu tải từ máy chủ Supercell đã có trong APK.

### Nhóm dữ liệu đã lưu

| Namespace | Số lượng |
|---|---:|
| Direct 2D/UI files | 574 |
| Direct 3D raw files | 631 |
| 3D bucket entries | 636 (631 raw + 5 CSV/SCINDEX) |
| Visual base attachments | 1.122 (341 SC + 781 SCTX) |
| Audio attachments | 1.681 |
| Direct MP4 | 2 |
| Registered extra assets | 36 |
| Support files | 117 |
| APK resource files | 1.728 |
| Raw structured source files | **167/167** |

Direct raw 3D includes 422 GLB, 138 SCTX and 71 PNG. The five structured 3D-bucket sources are preserved in the raw structured-source namespace rather than being mistaken for 3D binary models.

### Raw structured sources

`structured-source-assets/manifest.json` reports 167 selected and 167 stored files, zero failures, 19,659,541 bytes:

- 144 CSV
- 21 SCINDEX
- 1 `assets.scdb`
- 1 `fingerprint.json`

Each stored source has exact APK archive path, byte count, ZIP CRC32 and SHA-256. The accounting validator independently recomputes these raw-source SHA-256 hashes. Decoded tables/indexes remain in separate namespaces.

### Package-level files

The 230 entries outside `assets/` and `res/` are preserved as path/size/compressed-size/CRC32 inventory metadata in `apk-assets/package-files/`. They include DEX, 42 native libraries, package signatures and SDK/library metadata. Their original bytes remain in the supplied APK release. These executable/platform/package files are not copied into game-asset payload directories.

## 2. Opaque and excluded APK entries

### Preserved unknown payload

- APK path: `assets/khbieklakjmh.dat`
- Stored path: `opaque-assets/files/khbieklakjmh.dat`
- Size: 529,137 bytes
- SHA-256: `5077bd8f07c11e7a6b63bd67c7a6babba2ee4a9ed72cc09bd38b3a5081d4c2c3`
- Status: `preserved_unparsed`

The bounded inspection records entropy, prefix bytes and printable strings. It finds no recognized common magic signature and no standard zlib/gzip/raw-deflate stream. Its semantic format remains unknown; it is not inserted into ID indexes or runtime lookup. No decryption, DRM bypass or proprietary key recovery is attempted.

### Metadata-only excluded entries

13 entries are recorded individually in `excluded-assets/manifest.json` with source path, size, CRC32, SHA-256 and exclusion reason:
- Two Braze marketing/in-app-message bridge scripts.
- Four AppsFlyer SDK internal payloads.
- Two Android dexopt profiles.
- Two Helpshift support-client scripts.
- Two Sentry telemetry metadata files.
- One Supercell ID authentication/service configuration.

Their bytes remain inside the immutable APK release; the public game-data archive keeps metadata/provenance only for these non-game SDK/service files.

## 3. Decoded data and stored catalog coverage

| Dataset | Latest verified state |
|---|---:|
| CSV sources | 144/144 decoded |
| CSV/logic/localization rows retained | 297,727 |
| SCINDEX | 21/21 decoded; 0 failed |
| Total SCINDEX parsed rows | 45,069 |
| Multi-table `assetdata.scindex` | 31,679 rows in four tables |
| Asset registry | 6,515 metadata rows / UUIDs; 357 ShortIDs |
| Asset records | 11,187 |
| Asset records with stored file | 5,884 |
| Game asset references | 14,170 |
| Exact matched references | 14,167 |
| Unresolved references | 3 |
| Validator payload files | 5,892/5,892 SHA-256 checked |

### Three references intentionally unresolved

All three are `logic/special_abilities.OverrideExportNameBase` references (rows 1964, 1966 and 1968). Each exact export name has two valid container candidates, `sc/building_bases.sc` and `sc/buildings.sc`; the source row does not identify which is correct. Do not guess or promote either candidate to a resolved runtime mapping.

### Remaining assetdata/3D gaps

- 781 SWF-texture rows still contain opaque keys without an exact path/UUID join.
- Of 803 SWF bundle metadata rows, 341 source binaries are stored and 462 are referenced but absent as standalone binaries in this supplied APK snapshot.
- Of 26,675 movie-clip rows, 17,872 point to a stored SWF bundle; 8,803 depend on bundle binaries absent from this APK snapshot.
- Of 3,420 sound rows, 1,681 match stored APK paths; 1,739 do not have an asset-map record in this snapshot.
- The 3D logic crosswalk records 1,472 SC3D references across 339 GlobalIDs: 215 binary references are stored/hash-verified and 1,257 are metadata-only.
- The `assets.scdb` list of 5,643 records not embedded as standalone ZIP entries is a registry metadata count, **not** a count of missing game files. Some entries resolve through attachments or shared/container paths; 340 exact links into base attachments have been identified.

## 4. Artwork registry — candidate is not verified mapping

Latest artwork registry validation succeeds: `valid=true`, `errors=[]`.

- 1,826 canonical item identities.
- 2,161 APK-derived asset records.
- 3,529 direct candidate links across 969 items.
- 1,631 exact SC-export candidate links.
- 1,576 continuation-context candidate links.
- 857 item identities have no candidate links.
- **0 VERIFIED item-to-artwork mappings**.

Candidates stay in review status. Base/role/level/form must be grounded by exact source evidence and review; no fuzzy match, nearby level or first available image is promoted as a verified mapping.

## 5. What the APK cannot provide

This archive is limited to bytes present in the specified APK. It cannot reconstruct:
- Content fetched dynamically from Supercell servers after login or during runtime.
- SWF bundles, sound files or 3D binaries referenced by metadata but absent from this APK release.
- Semantics of undocumented opaque payloads until a legitimate decoder/specification is available.
- Exact container selection when the APK source rows do not disambiguate multiple valid candidates.

Such cases remain `not_in_apk`, `metadata_only`, `preserved_unparsed` or `unresolved`. No external Wiki, Fandom, community repo, private server or third-party game-data dump is imported into the canonical APK catalog.

## 6. Integrity and reproducibility

Run #54 completed successfully. Its logs record:
- Artwork registry validator: `valid=true`, no errors.
- Source accounting: `all_zip_entries_accounted_for`, zero unaccounted assets/resources.
- Catalog validator: `checked_payload_files=5892`, `hashed_payload_files=5892`, `errors=[]`.

The latest published pointer is `data/latest.json`. Binary storage counts refer to actual stored files and verified hashes; metadata rows, reference rows and asset records are separate measures and must not be added together.
