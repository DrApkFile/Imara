> Superseded for Demo freshness and funding by the [December13 recovery report](../feed-recovery-20261213/README.md).
> The statuses and ceiling-only calculations below are retained at their original timestamps.

# Design, security, judging feed and Usage — 13 December 2026

No protocol Gno source, mainnet path or deployment runbook was changed.
No funds were transferred and no mainnet transaction was broadcast.
Existing authorized Onyx market-attester jobs continued independently.

## Design and private reporting

- [Design choices and roadmap](../../docs/DESIGN.md), linked from README and app
  footer, covers oracle membership, stale-price liquidation protection and its
  solvency tradeoff, 150% collateral/the loose economic ~$1.50 upper peg bound,
  flat fees/no recovery mode, immediate redemptions, no pause, and review limits.
- Fixed mainnet oracle addresses/quorum have no setters. Changing membership
  needs a new reviewed path. Clarion's open staking/Submit flow can admit
  independent Onyx operators without an Imara code change. Three team keys do
  not establish operator independence.
- [SECURITY.md](../../SECURITY.md) routes private reports from the maintainer's
  GitHub profile to the repository's private advisory form. No personal email.
  `private-reporting.json` verifies GitHub private vulnerability reporting enabled.
  It recommends small mainnet amounts until independent review, not an enforced cap.

## Continuous Onyx feed

The existing dedicated Worker was updated in its existing account; no other
Cloudflare project/Worker was changed. `cloudflare-deploy.log` records version
`b3720c71-a13f-4653-9394-26371e86240e`, cron `7,27,47 * * * *`. A public HTTP200
check (`cloudflare-readiness.json`) confirms configured, active, and exact
exclusive cutoff **2026-12-22T00:00:00.000Z**. The initial urllib HTTP403 is kept
separately; its cause was not established. A subsequent curl read succeeded.

`schedule.py` gives the same uninterrupted cutoff to GitHub window checks,
ephemeral key restoration, every signer submission and the local dispatcher.
GitHub's third-fallback cron stays `17,37,57 * * * *`; local backup stays
`:12/:32/:52`. Cloudflare/GitHub work while the laptop is off. Source consensus,
per-signer 450-block/0.5% skip logic, spending caps and no retry of uncertain
broadcasts remain intact. The user confirmed the installed PAT expires next
year; the old December20 setup suggestion was corrected, without reading or
replacing the token.

`demo_schedule.py` preserves the separately approved local Demo windows. It does
not silently extend imara-dev spending. At the recorded health check, Live was
available with price **0.036358 USD/GNOT**, 3/3 fresh attesters, ages 248–250 blocks
at block 1832375. **DemoFeed was stale**, age 10848 blocks. No claim that Demo was
refreshed by this market-attester task. See `feed-health.json`.

### Funding — gas alone is covered, conservative total cost is not

At **14:14:44 UTC** (`funding.json`), the cutoff had 1211 laptop-independent
Cloudflare/GitHub opportunities and 1816 opportunities including the local backup.
Actual skips cost zero. Each post is capped at 0.025 gas + 0.6 storage GNOT.

| Attester | Bank balance (test GNOT) | Gas-only ceiling to cutoff | Gas + storage, all triggers | Conservative shortfall |
|---|---:|---:|---:|---:|
| 1 — `g1ad2t233d3gqs063zq0l8ktuvz5yu3ccuz7kjdk` | 126.2394 | 45.4 | 1135 | 1008.7606 |
| 2 — `g10z3eszwh5f6plc36fs4qqadv9e98vxlyx7zgun` | 126.238 | 45.4 | 1135 | 1008.762 |
| 3 — `g1ykut7qhdk6v5jf8ze9rn6hp3v8qmdpll8xfz2p` | 122.588 | 45.4 | 1135 | 1012.412 |

The remote-only gas-plus-storage ceiling is 756.875 GNOT/key. All configured
triggers together cap at 135 GNOT/key/day; with the laptop off, the two remote
sources cap at 90/key/day. These assume every opportunity posts and consumes its
full storage allowance; they are not predicted bills. Manual dispatches are extra. Gas-only sufficiency must
not be described as funded uptime through December 22. Funding source/top-ups
remain a user action; no transfer was made or implied by the schedule extension.
Recompute before any transfer:

```sh
python3 scripts/attester/funding.py
python3 scripts/attester/health.py --json
```

## Mainnet preparation

[MAINNET_AUTOMATION.md](../../briefing/MAINNET_AUTOMATION.md) describes a separate,
undeployed Worker configuration and a GitHub cron workflow. Both are explicitly
disabled; `mainnet-workflow-disabled.json` confirms the repository variable is
false. Three mainnet-only attester Secrets were installed through encrypted
GitHub submission from private local backups; `mainnet-secret-metadata.json`
contains **names and addresses only**. No attester keys are in Cloudflare;
imara-dev is not in GitHub.

The planner pins gnoland-1/mainnet RPC, exact package paths, fixed attesters and
quorum 2. Current package checks are absent (`mainnet-disabled-plan.json`). Even
after deployment and flag activation, the prepared workflow is **public plans
only**, with no key restoration or broadcast step. Strict per-transaction typed
yes approval is preserved; cron is not consent to autonomous mainnet spending.

## Usage

The new `/usage` route/nav item has independent Live/Demo metrics from successful
transaction events in the official chain indexer. Initial complete snapshots
were produced by `node scripts/usage/snapshot.mjs`, not hand-entered. The browser
incrementally refreshes, retains complete prior totals on indexer/RPC failure,
and displays coverage and lag. Future mainnet uses its own indexer/cache and
activation metadata behind the existing mainnet availability gate.

Through indexed block **1830709**:

| Instance | Troves opened | Gross IMD minted | Cumulative SP deposits | Actual IMD redeemed | Participating addresses |
|---|---:|---:|---:|---:|---:|
| Live | 1 | 2.51 | 0 (0 calls) | 0 (0 calls) | 1 |
| Demo3 | 4 | 87.425 | 26 (2 calls) | 10 (1 call) | 3 |

Gross minting includes fees/reserves and IMD since burned. Opens include closed
positions; deposits count repeated use of the same IMD. Addresses include team
operators/keepers, not unique humans. Metrics do not imply current supply/TVL,
adoption, price stability or real-time coverage. The indexer lagged the chain at
this check; the UI shows that explicitly.

Onyx ignored nested realm filters in the retained probe. A compound cursor also
returned an empty result incorrectly. The scanner therefore uses validated
simple height ranges, finishes each boundary block, and filters exact package
and token identities locally. Partial scans never replace complete totals.
Failure probes and initial validation failures are retained.

## Validation

- **405 Gno tests passed**, full `gno test -v ./gno/...`; full Gno lint passed
  (`gno-checks.json`). No Gno source was modified.
- **238 web unit tests passed**; web lint and production build passed. Tests
  include boundary-block pagination, failures/partial scans, failed transaction
  exclusion, amount/token/realm validation, cache scope and baseline display
  during RPC failure (`web-*-final.log`).
- **139 Python tests passed**: 112 attester/operations, 5 mainnet preparation,
  8 payments, 12 GnoSwap, 2 Cloudflare log filters. **12 Worker tests passed**,
  including uninterrupted dates/exact cutoff, disabled mainnet and public status.
- Chromium, Firefox and WebKit passed real-chain Usage/footer checks, separate
  Demo totals, mobile, reload and an induced indexer outage (9 checks total).
  See `browser-local/verification.json`. WebKit initially lacked host ICU; the
  pre-existing isolated `/tmp/imara-webkit-run.sh` wrapper resolved it, with no
  host package installation. Initial errors are retained in browser logs. Visual review also caught a
  sibling-key collision that left orphaned market cards after instance changes.
  Usage now has a distinct key, and browser assertions require exactly one Live
  market card and none on Demo. Earlier screenshots/checks are preserved in
  `browser-before-key-fix`; final screenshots are in `browser-local`.

Screenshots in `browser-local/`:

- `chromium-usage-live-desktop.png`, `chromium-usage-demo-mobile.png`
- `firefox-usage-live-desktop.png`, `firefox-usage-demo-mobile.png`
- `webkit-usage-live-desktop.png`, `webkit-usage-demo-mobile.png`

The browser checks have no connected wallet or signing capability. No mainnet
transaction, manual Clarion price, fund transfer or protocol deployment occurred.


## Deployed Vercel verification

The app commit `30aadadeac8d4ec0e865947f47f931e2e0258c49` deployed successfully
and served the new Usage JSON and route at https://imara-omega.vercel.app.
Chromium, Firefox and WebKit each passed all three real hosted scenarios:
Live metrics/footer, separate Demo mobile metrics, and indexer outage/reload
retaining totals and instance. Exact-one Live market card / zero Demo card
assertions also passed. The hosted checks used no wallet or transactions.
See `browser-vercel/verification.json` and its six desktop/mobile screenshots.

The initial hosted WebKit run failed the strict page-error check despite passing
all metric assertions. Diagnostics recorded no unhandled promise rejection;
WPE emitted same-origin fetch access-control messages while cancelling old reads
during reload. The check now records only these known read-path messages during
navigation as `navigationWarnings`; runtime errors, foreign origins, asset
failures and unhandled promise rejections still fail. The successful hosted
record preserves four WebKit navigation warnings rather than hiding them.
Original failure/diagnostic: `browser-vercel-initial/`. Current stricter URL
classification was replayed against those real warnings and negative cases in
`navigation-warning-classification.json`. This required no production app change.

The required full Gno suite was rerun before this evidence commit: **405 passed**
(`gno-final-evidence-exit.json`); web lint passed again after the browser-check
change. The 238 web unit tests / build, 139 Python and 12 Worker results above
remain unchanged. The temporary local preview server was stopped.

`funding-final.json` and `health-final.json` retain the later read-only checks.
Live remained available with three fresh attesters; Demo remained stale. Bank
balances still did not cover the remaining scheduled gas-plus-storage ceiling.
The earlier funding table is time-stamped; recompute before any transfer.
