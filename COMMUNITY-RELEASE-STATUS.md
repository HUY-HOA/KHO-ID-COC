# Community release status — CoC ID LIO archive

**Review date:** 26 December 2026  
**Repository:** HUY-HOA/KHO-ID-COC  
**Status:** **BLOCKED — not cleared for open redistribution**

## Executive decision

This repository is publicly visible on GitHub, but public visibility is not a license and is not proof that every file may be copied, redistributed, relicensed, or packaged into another application.

The repository is **not yet ready to advertise as an open community data archive**. It can be described as a public project under technical review. Do not call its extracted game data “open data”, “public domain”, “CC0”, or “freely reusable” until the rights and license gates below are resolved.

This is a conservative project-readiness assessment, not legal advice.

## Why the release is blocked

Supercell's Fan Content Policy (page last updated 27 September 2023 when checked on 25 December 2026) allows certain fan content, including non-commercial online guides and guide apps, when Supercell assets are used only to display, identify, and discuss Supercell products and the policy is followed. It also requires an unofficial-content notice and prohibits modifying Supercell assets without express permission. This is **not a blanket license to redistribute every extracted APK image, model, texture, sound, or game file**.

Supercell's Terms of Service (effective 6 November 2024 when checked on 25 December 2026) state that game content—including code, artwork, animations, sounds, and game clients—is owned by Supercell or its licensors. The terms also restrict reverse engineering, decompiling, disassembling, deciphering, modifying game files, and obtaining game information through methods not expressly permitted. The current APK-derived extraction workflow therefore needs a rights/terms review before further public redistribution or a claim that the extracted catalog is openly licensed.

Official references:
- https://supercell.com/en/fan-content-policy/
- https://supercell.com/en/terms-of-service/

## Data classes must stay separate

| Data class | Release rule |
|---|---|
| Original project code and documentation | No repository-wide license has been selected. Do not assume others have permission to reuse it; see [LICENSE-STATUS.md](LICENSE-STATUS.md). |
| APK-derived IDs, names, tables, indexes, and mappings | Keep provenance and status. Do not declare the dataset openly licensed until a rights review determines what can be published and under which terms. |
| Supercell images, SC/SCTX containers, GLB/3D models, textures, audio, video, fonts, and other game binaries | Do not add to a public download/release allowlist without documented authorization or another valid permission basis. Do not relicense these materials. |
| Third-party tools and libraries | Follow each upstream license; keep notices and pinned versions. |
| Independently authored community contributions | Accept only with clear authorship, provenance, and a license compatible with the final project policy. |

Do not assume that a checksum, file path, UUID, GlobalID, or an “unofficial” disclaimer grants redistribution rights.

## Existing repository exposure

The current repository is already public and contains historical commits, APK-derived outputs, and binary payloads. Adding this policy does not retrospectively clear those materials. Before describing the repository as a compliant community release, the owner must review:

1. Current tracked files and Git history, not just the latest working tree.
2. GitHub Releases, Actions artifacts, Pages, and any external copies.
3. Which files are owner-authored, factual metadata, third-party dependencies, or Supercell-controlled materials.
4. Whether any content must be removed from future public releases and whether any historical copy needs remediation.

Do not delete or rewrite existing data/history automatically. Preserve a private verified backup and obtain owner approval before any destructive cleanup or history rewrite.

## Required gates before a community release

- [ ] Written permission or a documented, rights-reviewed basis for each Supercell-controlled content category proposed for public distribution.
- [ ] A separate license decision for original software/code and for any dataset that the project is actually entitled to license.
- [ ] A public-release allowlist. Default-deny all binaries and data whose redistribution status is unclear.
- [ ] A Git history, release, and artifact review. A clean latest commit is not sufficient if earlier commits remain publicly accessible.
- [ ] Provenance for every published data version: source, version/fingerprint, hash, extraction/collection method, rights status, and validation result.
- [ ] A clear notice that this is unofficial fan content, with no claim of Supercell endorsement.
- [ ] Contributor, conduct, and security reporting guidance.
- [ ] CI validation for schemas, manifests, checksums, and reproducible release packages.
- [ ] A release tag and changelog that state known gaps and do not claim complete game coverage.

## Additional repository audit — 26 December 2026

A full repository readiness audit is recorded in [docs/PROJECT-READINESS-AUDIT-2026-12-26.md](docs/PROJECT-READINESS-AUDIT-2026-12-26.md). It confirms that the current catalog remains partial and that the release block is still active.

GitHub Actions currently lists 917 artifacts (844,910,154 bytes, approximately 844.9 MB decimal). This is a metadata-only inventory of artifact names, sizes, expiry and workflow references, not a content-level rights review of every artifact ZIP. None of the listed artifacts had expired at inventory time. Their contents must be reviewed before claiming an open community release; do not delete artifacts or rewrite Git history without an owner-approved remediation plan.

The PWA GitHub Pages PR #15 has been hardened with a visible fan-content notice and disabled in-app direct binary links, and its PR validation passed. This UI measure is not access control: the public repository and GitHub Raw assets remain directly accessible. PR #15 remains open, Pages is not confirmed deployed, and rights clearance is still required.

## Current technical baseline

The APK snapshot is build 19.32.4 with embedded game-data fingerprint 19.32.2. ZIP accounting is complete for the supplied APK, but semantic and asset coverage is still partial. Current unresolved groups include 462 missing SWF binaries, 8,803 movie-clip rows whose bundles are absent, 1,739 sound paths without exact APK files, 1,257 metadata-only 3D references, 781 opaque SWF-texture keys, three ambiguous Town Hall export references, and an artwork registry with zero VERIFIED item-to-artwork mappings.

See [docs/CURRENT-STATUS.md](docs/CURRENT-STATUS.md) and [docs/REMAINING-APK-EXTRACTION.md](docs/REMAINING-APK-EXTRACTION.md) for the evidence-backed technical status.

## Architecture

GitHub is the canonical repository and intended static source for future clients. Do not introduce Cloudflare Worker/KV/D1/R2 as an ID store, proxy, cache, or intermediate mirror. Do not deploy a public data endpoint or publish a new binary bundle as part of this readiness change.

## What can be done now

Community discussion, issue reporting, documentation review, and original tooling improvements can be organized under the governance documents in this repository. Public redistribution of extracted game content remains blocked until the rights and licensing gates are resolved.
