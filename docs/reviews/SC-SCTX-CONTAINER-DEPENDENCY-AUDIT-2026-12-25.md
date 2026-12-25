# SC/SCTX container dependency audit — 25/12/2026

## Source and method

- Repository: HUY-HOA/KHO-ID-COC
- Branch: audit/complete-apk-extraction-gaps-2026-12-23
- APK build: 19.32.4
- Embedded data fingerprint: 19.32.2
- APK SHA-256: 99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0

The audit reads every canonical attachment .sc file, verifies size/SHA against the attachment manifest, classifies the SC header, and reads the Textures table. It inspects both highres.external_texture and lowres.external_texture. Each sidecar must resolve from the container directory to an exact stored_path in attachment-assets/manifest.json and also match the previous SCTX structural/integrity report.

Matching is exact relative-path resolution only. No basename, prefix, fuzzy, case-folded or visual matching is used. The audit does not modify source data, create artwork mappings or approve runtime assets.

## Final result

Workflow [51676260351](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51676260351) — SUCCESS. All regression tests passed; strict manifest, header, parse-status and sidecar accounting passed.

| Metric | Result |
|---|---:|
| .sc files | 341 |
| SC file size/SHA-256 verified | 341/341 |
| SC headers classified | 341/341 |
| SC v6 headers | 341 |
| Full SC-Studio document loads | 340 |
| Texture-only fallback loads | 1 |
| SC parse failures after fallback | 0 |
| SC texture records | 949 |
| .sctx sidecars | 781 |
| SCTX files covered by prior structural/integrity audit | 781/781 |
| External texture reference rows | 781 |
| External SCTX reference rows | 781 |
| Exact path + size + SHA verified references | 781/781 |
| Unresolved SCTX reference rows | 0 |
| Unique SCTX sidecar paths referenced | 781/781 |
| Unreferenced SCTX sidecar paths | 0 |
| Containers with external SCTX refs | 176 |
| Containers with no external SCTX refs | 165 |
| Non-SCTX external texture refs | 0 |

Artifact [17803694062](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51676260351/artifacts/17803694062), ZIP size 118,161 bytes, SHA-256 5b64948742abb785bdd12c6adfc2bd5da14361bfbf4a007620608fba3f449d09, expires 07/01/2027.

## SC v6 parser compatibility exception

One file, attachment-assets/files/sc/event_wwe_chest.sc, has a valid SC v6 header, correct manifest size and SHA-256. The pinned SC-Studio full-document reader rejects its DataStorage table because that table contains a newer unknown field: DataStorage contains newer unknown fields; editing is blocked to avoid loss.

A read-only fallback was added. It uses the length-prefixed chunk boundaries and Header resources_offset to skip the complete DataStorage byte range without interpreting or rewriting it, then decodes only the Textures chunk. The fallback found one texture record and zero external SCTX references for this container. The unknown DataStorage bytes remain untouched and unmodified.

The validation requires full document loads + texture-only fallbacks + remaining parse failures = 341 SC v6 containers. Final result: 340 full document loads + 1 texture-only fallback + 0 parse failures. No container is silently skipped.

## Relationship to the CSV/UI source audit

The separate exact-path text audit scanned 142 decoded CSV files and 167 UI JSON files (309 total) against 945 unique stored SCTX paths:

| Namespace | SCTX paths | Exact text source refs | No exact text ref |
|---|---:|---:|---:|
| 2D | 26 | 26 | 0 |
| 3D | 138 | 135 | 3 |
| Attachment | 781 | 0 | 781 |
| Total | 945 | 161 | 784 |

The 781 attachment sidecars do not appear in the SCDB UUID map or decoded CSV/UI path text because their ownership is expressed by their parent SC containers. This SC texture-table audit closes that gap: each of the 781 SCTX sidecars now has an exact binary container reference and verified integrity.

Three 3D paths remain without an exact CSV/UI text reference: sc3d/grandwarden_default_01.sctx, sc3d/grandwarden_default_01_emission.sctx, sc3d/grandwarden_default_01_material.sctx. Do not assign these to GlobalID 52000003; the Grand Warden default rig uses other exact source paths. They remain stored and integrity-verified, but source mapping remains unresolved.

## What this proves — and what it does not

This establishes the complete attachment-sidecar dependency graph from SC container Texture rows to SCTX binary files for the APK snapshot. All 781 attachment SCTX files are referenced, and all reference bytes/hash checks pass.

It does not establish 781 entity artwork mappings, object category, building level, Home/Builder Base ownership or Android/Titan rendering approval. These still require separate exact source or visual evidence. Canonical artwork registry remains at zero VERIFIED mappings; candidates are not promoted by this audit.

## Files and validation

- scripts/audit-sc-sctx-external-textures.py
- tests/test-audit-sc-sctx-external-textures.py
- .github/workflows/audit-sc-sctx-external-textures.yml
- Read-only fallback skips only a length-delimited unknown DataStorage chunk and decodes the Textures table.
- Regression tests cover highres/lowres exact path references, no basename fallback, traversal rejection, non-SCTX handling, DataStorage skipping and chunk-range validation.
- Source SC/SCTX bytes unchanged; no mapping or runtime approval writes.

PR [#14](https://github.com/HUY-HOA/KHO-ID-COC/pull/14) remains open and unmerged.
