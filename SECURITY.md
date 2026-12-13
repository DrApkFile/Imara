# Security

## Report a vulnerability privately

Contact the maintainer through the GitHub account
**[@DrApkFile](https://github.com/DrApkFile)**. From that profile, open **Imara →
Security → Advisories → Report a vulnerability**, or use the
[private report form](https://github.com/DrApkFile/Imara/security/advisories/new).
GitHub sends the report privately to the repository maintainers; this is not a
public issue or a GitHub direct message. No personal email address is needed.

Include the affected network and immutable realm path, a short impact
description, reproducible steps or a minimal test, and public transaction hashes
if relevant. Never include mnemonics, private keys, wallet passwords or tokens.
Please keep exploit details out of public issues and comments while we assess
the report. Do not move other users' funds to demonstrate a bug.

Private vulnerability reporting is enabled for this repository. See
[GitHub's reporting instructions](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/report-privately).
There is no promised response deadline, bug bounty or reimbursement program.

## Scope and amounts

Imara is **unaudited**. Onyx deployments use test funds. Mainnet preparation does
not establish mainnet safety. If a mainnet deployment becomes available, use
**small amounts you can afford to lose until an independent review**. This is a
recommendation, not an enforced deposit limit or a guarantee against loss.

Live protocol paths are immutable and have no administrative pause or upgrade
key. A confirmed issue may require public guidance and an opt-in migration to a
new path. See [Design choices and roadmap](docs/DESIGN.md) for oracle control,
staleness behavior and the limits of the peg mechanisms.
