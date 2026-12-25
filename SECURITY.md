# Security policy

## Scope

This policy covers vulnerabilities in original repository tooling, integration clients, schemas, workflows, and community-facing project documentation. It does not authorize testing against Supercell services, other users' accounts, or infrastructure you do not own.

## Reporting a vulnerability

Please do not publish exploit details, access tokens, account credentials, private player data, or proof-of-concept files in a public issue.

If GitHub displays **Report a vulnerability** in the repository's Security tab, use the private vulnerability reporting flow. Otherwise, contact the repository owner privately through their GitHub profile and provide:
- A concise description and affected path/commit.
- Reproduction steps in a controlled environment.
- Potential impact and any safe mitigation.
- Whether the issue is known to be actively exploited.

Do not test a suspected issue against live third-party systems without authorization.

## Response and disclosure

The maintainer should acknowledge receipt, assess severity, coordinate a fix, and publish a security note after a remediation is available. Avoid disclosing sensitive details before a fix or mitigation has been prepared.

## Supported versions

Until a formal release process exists, the active PR branch and the current default branch are reviewed on a best-effort basis. Do not assume old artifacts or historical commits receive security fixes.
