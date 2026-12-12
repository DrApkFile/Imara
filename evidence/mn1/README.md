# MN1 preparation and Onyx rehearsal checkpoint

No mainnet transaction was signed or broadcast. New mainnet keys were created
locally with private backups; only names/addresses are recorded here. All three
backups passed recovery into a temporary isolated keybase. Separate rehearsal
keys received0.25 testnet GNOT each; three successful MsgSend fees total0.0075.
A 1M-gas attempt failed in simulation (height0, empty hash, zero chain fee) and
was reconciled before the corrected2M-gas transfer. Its failed log is retained.

Validation:375 actual Gno tests in gno-before-preparation-commit.log, including
13 oracle tests and 53 mainnet protocol tests plus their generated rehearsal
copies. Existing protocol invariants pass. Web lint/build and 193 tests pass;
3 Python preparation tests pass. Initial failed Gno/web builds are retained,
including the test-context fix for a same-address MsgRun caller and a rejected
Vite proxy configuration. See browser logs for actual per-engine outcomes.

Rehearsal oracle addpkg succeeded at 1805481,13,547,043 gas,0.025 GNOT fee,
2 GNOT max deposit. It remains inert at this checkpoint; no initial realm
storage exists yet. GPAS reports degraded, last checker pass05:11:28 UTC.
Consequently oracle prices, protocol deployment/actions and measured activation/
overwrite storage are **pending**, not failed protocol actions or zero costs.
The ordered rehearsal will resume only after activation. Never repeat confirmed
funding/deployment steps or retry an unknown pending broadcast.

`receipts.jsonl` records successful actual transactions and public commands.
Private signing journals/keybases/passwords stay outside the repo. The scanner
checked20 local private values and found no matching project files. The mainnet
runbook and provisional budgets distinguish measured gas, historical storage,
allowances and maximum command caps. No fully measured rehearsal budget is
claimed while the package approver is unavailable.

Final local validation:379 Gno tests,193 web tests,83 attester tests,3 preparation
tests. Chromium/Firefox/WebKit each passed 13 hosted scenarios with zero errors
and zero real broadcasts. Earlier local WebKit dependency/aborted-read failures
remain in their original logs. Actual Vercel mainnet gate verification and
desktop/mobile screenshots are in mainnet-gate-vercel/. Serialized oracle
storage checks (3 versus300 calls) are local VM evidence only; activation
charges and the ordered Onyx protocol rehearsal still await package approval.

Final operating results and remaining external blockers: [verification report](../external-trigger/VERIFICATION.md).
