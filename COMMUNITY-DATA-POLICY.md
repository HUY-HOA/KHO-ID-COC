# Community data policy

**Version:** 1.0  
**Effective review date:** 25 December 2026

## Purpose

Keep community contributions traceable, reproducible, safe, and honest about their rights status. This policy applies to new data, mappings, previews, code, documentation, release bundles, and issue attachments proposed for HUY-HOA/KHO-ID-COC.

## Source and provenance requirements

Every proposed data record must identify, where applicable:

- Exact source name and source location/URL.
- Source version, release date, APK build, or game-data fingerprint.
- Collection method and tool/version.
- Exact source row, field, key, or file path.
- File size and SHA-256 for binary files.
- Rights/license/permission status and evidence.
- Mapping status: verified, exact metadata-only, candidate, ambiguous, unresolved, or opaque.

Never infer a relationship from a similar filename, basename-only match, equal record counts, visual resemblance, or a guessed UUID. Preserve unresolved and opaque states.

## Accepted contribution categories

- Original code and documentation written by the contributor.
- Publicly documented information from sources that explicitly permit the intended use.
- User-created content submitted by its owner with an explicit statement that they have the right to share it under the proposed project terms.
- Bug reports, reproducible test cases, and schema corrections that do not contain unauthorized game files or private information.

## Restricted or excluded submissions

Do not submit or publish:

- Full APKs, extracted Supercell binaries, game client code, SC/SCTX/GLB assets, textures, sounds, videos, or other game resources unless documented permission covers redistribution.
- Leaked, unpublished, unreleased, or access-controlled content.
- Private-server dumps, cheat/mod/hack tools, bots intended to modify or automate game play, or instructions to bypass game protections.
- Account credentials, access tokens, private player data, personal information, or secret configuration.
- Third-party assets or datasets with unclear origin or license.

A source being downloadable or publicly visible does not mean it is licensed for reuse.

## Dataset integrity

- Keep source payloads immutable.
- Store derived indexes separately from original source files.
- Use exact joins only and retain the evidence chain.
- Validate manifests, schemas, file sizes, and hashes before release.
- Keep unavailable binaries as metadata-only; never fabricate replacement files.
- Version each dataset by its source fingerprint. Do not overwrite previous versions.
- Report partial coverage honestly.

## Unofficial fan-content notice

This is an independent, unofficial fan project and is not endorsed by Supercell. Any use of Supercell marks or assets must comply with the current [Supercell Fan Content Policy](https://supercell.com/en/fan-content-policy/) and applicable terms. This notice does not create permission to redistribute Supercell content.

## Review and takedown

The maintainers may quarantine a submission while provenance or rights are checked. Reports of unauthorized content should identify the exact repository path and commit or release. Do not republish the disputed material in an issue. Removal from the latest tree does not automatically remove historical Git objects, releases, or downloaded copies; any remediation must be reviewed separately.
