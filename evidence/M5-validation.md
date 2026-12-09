# M5 validation

2026-12-09. Bot safeguard tests: **15 passed**. Full `gno test -v ./gno/...`:
**87 passing executions** (38 per realm configuration, 8 maths and 3 spike tests).
The protocol source did not change in M5. Raw runs and source hashes: [m5/validation.json](m5/validation.json).

`actionlint` v1.7.7 passes for the final workflow. Its first run caught an invalid
job-level runner context; that failure remains in `m5/workflow-validation.log`, and
subsequent passes are retained. All Actions are pinned to verified v6 commit IDs.

The pinned Gno v1.8.1 source commit built gnokey successfully locally and its call
version command ran successfully. The original help smoke check returned exit 1 after
printing usage; its output is retained and the workflow uses `version` instead.
Separately, actual gnokey restored all three mnemonic backups
into a new private temporary keybase, verified each expected address, ran the bot in
dry-run mode, and removed the temporary keybase. No mnemonic values were logged;
no extra price submissions were made by that test. Details:
[m5/ci-key-restore-check.json](m5/ci-key-restore-check.json).

Live verification: both 20 GNOT funding transactions, three 10 GNOT Stake calls and
three GNOT/USD submissions confirmed. GetPrice returned `(3777106, 3, true)`;
source prices and median were displayed before the review gate permitted signing.
See [funding](M5-funding.md), [staking](M5-staking.md), [oracle](M5-oracle.md).

A content scan of task files against the actual local mnemonic and passphrase values
passed. Private backups remain outside the repository; Python cache files are ignored.

The hosted GitHub Actions run has not been executed. User must add the three repository
Actions Secrets listed in scripts/attester/README.md. No workflow activation or M6
protocol deployment is part of this checkpoint. Feed freshness will expire without posting.
