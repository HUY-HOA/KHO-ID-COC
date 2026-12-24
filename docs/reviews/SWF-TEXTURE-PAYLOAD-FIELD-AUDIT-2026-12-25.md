# SWF-texture payload field audit — 25/12/2026

**Catalog:** APK 19.32.4, data fingerprint 19.32.2  
**Source binary:** \`data/assetdata.scindex\`  
**Binary SHA-256:** \`bd5e29bd26e5d1d356f686c7aaf958012660f49f695e14abc8e214f1d280ff9d\`  
**Workflow:** [51653199584 — Audit opaque SWF-texture payload fields](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51653199584) — **success**  
**Artifact:** [17796006308 — SWF-texture payload field audit](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51653199584/artifacts/17796006308), retained until 07/01/2027.

## Scope and method

The audit re-read the raw source bytes for all 781 \`swf-texture\` rows, the 31,679-entry shared SCINDEX value table, all 6,515 \`assets.scdb/meta\` rows, and all 803 \`swf\` rows. It verified the source binary against its recorded size and SHA-256; every texture row's payload SHA-256, key-index relation, path relation and block bounds; and every SWF row's payload SHA-256 and block bounds.

The cross-table scan used exact 16-byte token windows inside each SWF data block. It separately compared the texture outer key and the trailing 16-byte field from each texture block. It also compared SCINDEX key indices and 64-bit checksums as exact values. UUID raw and UUID little-endian interpretations were checked against the canonical SCDB UUID set. No fuzzy, basename, filename, guessed UUID or external/community data was used.

## Findings

| Check | Result |
|---|---:|
| SWF-texture rows inspected | 781 / 781 |
| Unique outer 16-byte keys | 781 |
| Unique key indices | 781 |
| Exact outer-key ↔ own SCINDEX value-index matches | 781 / 781 |
| Rows with a declared path | 0 / 781 |
| Unique payload SHA-256 values, all verified | 781 |
| Rows with one 48-byte data block | 781 / 781 |
| Common 32-byte block prefix | 1 unique prefix, used by all 781 |
| Distinct trailing 16-byte fields | 781 |
| Trailing 16-byte raw or UUID-byte-order matches against 6,515 SCDB UUIDs | 0 |
| Outer key raw or UUID-byte-order matches against SCDB UUIDs | 0 |
| Trailing 16-byte matches against other SCINDEX value keys | 0 |
| SWF rows with paths, unique key indices and unique checksums | 803 / 803 |
| SWF payload SHA-256 values verified | 803 / 803 |
| Shared SWF ↔ SWF-texture key-index pairs | 0 |
| Shared SWF ↔ SWF-texture checksum pairs | 0 |
| SWF data blocks containing any texture outer key | 0 |
| SWF data blocks containing any texture trailing-16 field | 0 |

The 781 payloads each contain one 48-byte block. The first 32 bytes are identical across all rows:

\`0c0000000000060008000400060000000c000000080014000c00040008000000\`

The last 16 bytes are different in all 781 rows. Their byte shape resembles a 16-byte identifier, but resemblance is not a schema. No exact source relation in the available APK catalog identifies them as UUIDs, asset IDs, SCINDEX cross-references or SWF dependency keys.

The 781 outer keys also share the first four bytes \`7e654e71\`. That shared prefix is recorded as observed structure only; its meaning is unknown.

### SWF-table comparison

The audit verified all 803 \`swf\` rows and scanned their actual data blocks. It found no overlap with texture records by key index, checksum, outer 16-byte key or trailing 16-byte field. This is a negative result for these exact joins within the supplied \`data/assetdata.scindex\` snapshot; it does not prove that the game client has no other lookup mechanism or that the keys are unrelated in every namespace.

## Reproducible files

- Audit: \`scripts/audit-swf-texture-payload-fields.py\`
- Regression tests: \`tests/test-audit-swf-texture-payload-fields.py\`
- Workflow: \`.github/workflows/audit-swf-texture-payload-fields.yml\`
- Generated crosswalk: \`data/exports/19.32.2/swf-texture-payload-field-audit.csv\` (781 rows; 28 columns)

The workflow passed compilation and focused tests, validated the 781 texture rows and 803 SWF rows, wrote the crosswalk to the PR branch, and byte-compared the committed CSV with the regenerated output.

## Decision

All 781 rows remain \`opaque_unmapped\`. The exact self-join from each outer key to its own SCINDEX value index is a row-integrity relation, not a mapping to a named asset. Neither the trailing 16-byte field nor the shared prefix has an established semantic schema. No texture-to-SWF relationship, UUID mapping, runtime rule, artwork role or approval was created. The source binary was not modified.

To advance this item beyond the present APK-derived evidence, a documented decoder/schema or an independently verified client-side loader contract is required. Re-running the same APK extraction cannot reveal metadata that this snapshot does not contain.
