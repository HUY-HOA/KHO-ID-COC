# Contributing

Thank you for helping improve the CoC ID LIO archive.

## Before opening a contribution

Read:
- [Community release status](COMMUNITY-RELEASE-STATUS.md)
- [Community data policy](COMMUNITY-DATA-POLICY.md)
- [Source policy](docs/SOURCE-POLICY.md)
- [License status](LICENSE-STATUS.md)

The repository is publicly visible, but it does not yet have a repository-wide reuse license. Until the owner publishes explicit license terms, do not assume that code or data in this repository may be copied into another project.

## Preferred contributions

- Report reproducible bugs with the exact command, expected result, actual result, and relevant commit.
- Improve original project documentation.
- Propose schema and validator tests using synthetic fixtures.
- Improve original tooling without adding proprietary game files or external datasets.
- Correct source provenance or audit descriptions with verifiable evidence.

## Data and asset submissions

Every data contribution must follow [COMMUNITY-DATA-POLICY.md](COMMUNITY-DATA-POLICY.md). Do not attach APKs, extracted Supercell binaries, game artwork, textures, models, audio, private-server dumps, leaked content, account data, or credentials unless the maintainer has documented permission to accept and redistribute that exact material.

Never turn a candidate into a verified mapping by fuzzy matching or guesswork. Keep ambiguity visible and include exact provenance.

## Pull request checklist

- [ ] The change is original or its source and license are documented.
- [ ] No unauthorized binary, game asset, personal data, credential, or secret is included.
- [ ] Data changes contain exact provenance and do not overwrite raw sources.
- [ ] Tests or validation commands are listed and their results are reproducible.
- [ ] Known limitations and unresolved records are documented.
- [ ] The change does not deploy production or alter external infrastructure.

Do not submit a bulk rebuild when a focused test is sufficient. Do not merge or publish a release without maintainer approval.
