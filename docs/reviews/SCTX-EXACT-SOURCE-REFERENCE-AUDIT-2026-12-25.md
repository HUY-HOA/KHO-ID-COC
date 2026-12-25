# APK SCTX exact source-reference audit — 2026-12-25

## Scope

This read-only audit examined every stored SCTX path in the APK-derived 2D, 3D and attachment manifests for exact references in the decoded APK CSV tables and extracted UI JSON configuration files.

Source APK: \`clash-of-clans-19.32.4.apk\`  
Game-data fingerprint: \`19.32.2\`  
APK SHA-256: \`99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0\`

The scanner read 142 decoded CSV files and 167 extracted UI JSON files (309 total). It matched only exact case-sensitive path references, with an optional \`assets/\` prefix. Extensionless texture paths were not accepted because no candidate passed the required same-record exact UUID check. Basename, prefix, substring, fuzzy and visual matching were not used.

## Result

Workflow [51675171927](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51675171927) — **SUCCESS**. Artifact [17803578309](https://github.com/HUY-HOA/KHO-ID-COC/actions/runs/51675171927/artifacts/17803578309), retained until 07/01/2027.

| Namespace | SCTX paths | Exact CSV/UI source references | No exact text reference | Unique SCDB UUID |
|---|---:|---:|---:|---:|
| 2D | 26 | 26 | 0 | 26 |
| 3D | 138 | 135 | 3 | 138 |
| Attachment | 781 | 0 | 781 | 0 |
| **Total** | **945** | **161** | **784** | **164** |

Additional checks:
- All 945 candidate paths were classified; no conflicting UUID values were found.
- All 309 source text files were scanned.
- No source bytes were modified.
- No artwork mapping or runtime approval was created.

The three 3D paths without direct CSV/UI text references are:
- \`sc3d/grandwarden_default_01.sctx\`
- \`sc3d/grandwarden_default_01_emission.sctx\`
- \`sc3d/grandwarden_default_01_material.sctx\`

They remain stored, integrity-verified assets without a verified direct source link to GlobalID 52000003. Do not assign them to the Grand Warden default rig, which uses other source paths.

## Interpretation

The 781 attachment SCTX files are absent from the SCDB UUID map because they are attachment sidecars, not SCDB UUID-addressed asset-map entries. Their absence from CSV/UI JSON text is not evidence that they are unused or unmappable. All 781 already passed the separate SCTX integrity/structure audit (size/SHA, structure, payload length/hash and ASTC mip level-0 decode); they need to be traced through the \`Textures\` tables inside their owning SC containers.

For this reason, a separate read-only audit has been added to parse all 341 SC attachment containers and inspect both \`highres\` and \`lowres\` \`external_texture\` fields. That audit will link an SCTX only on an exact resolved storage path plus matching prior integrity evidence. It does not create item artwork mappings.

## Files added

- \`scripts/audit-sctx-source-references.py\`
- \`tests/test-audit-sctx-source-references.py\`
- \`.github/workflows/audit-sctx-source-references.yml\`

The next-stage SC sidecar dependency audit is kept separate so text-based source evidence and binary SC texture-table evidence remain independently inspectable.
