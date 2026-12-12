# External trigger and MN1: final checkpoint, 2026-12-12

Implementation is pushed and tested. The live price was verified on Vercel,
but the continuous healthy-hour criterion did **not** pass. MN1's on-chain
rehearsal is blocked by package approval, rather than a completed rehearsal.
No mainnet transaction was signed or broadcast.

## External delivery and actual cost

The separate `imara-attester-trigger` Worker uses the existing Cloudflare
account and cron `7,27,47 * * * *` UTC. Its fixed GitHub dispatch returned204
manually and on the scheduled events below. Cloudflare holds only the scoped
GitHub dispatch credential and a separate manual-trigger credential, not chain
keys. Onyx signing remains in GitHub; imara-dev and new mainnet keys stay local.
No other Cloudflare project was changed.

| Nominal UTC slot | Actual Worker start | Dispatch | Workflow | Decision / measured cost |
|---|---|---:|---|---|
|14:47:00|14:47:26.948|204|[48987470169](https://github.com/DrApkFile/Imara/actions/runs/48987470169)|Success;3 skips;0 GNOT|
|15:07:00|15:07:26.829|204|[48989469969](https://github.com/DrApkFile/Imara/actions/runs/48989469969)|Success;3 posts;1.622400 GNOT|
|15:27:00|15:27:26.884|204|[48991514389](https://github.com/DrApkFile/Imara/actions/runs/48991514389)|RPC preflight timed out; no submission intent;0 GNOT|

These are three consecutive Cloudflare deliveries, **not three consecutive
successful attester rounds**. Later15:47 and16:07 rounds both succeeded with
three posts each,1.622400 GNOT per round. Scheduled starts were about27 seconds
after the nominal minute, rather than15–20 minutes late. Native GitHub cron
delivery has not been established by this evidence.

The25 completed runs in the bounded observation set contain **27 confirmed
market posts costing13.372800 testnet GNOT**. This excludes earlier task rounds,
Demo refreshes and rehearsal transactions. See [every run](RUNS.md),
[machine-readable total](final-cost-summary.json), and individual
`run-reports/<id>.json` for every hash, height, gas, storage fee, market quote,
drop and signer decision. Confirmed posts are counted even if readback later
failed. No unmeasured broadcast is treated as zero.

The bot attempts CoinGecko, CoinMarketCap and Kraken concurrently. At15:47 all
three fresh sources agreed:0.03852623,0.0384933505992954 and0.038590000 USD,
respectively; median posted3852623. At16:07 fresh CoinGecko/CoinMarketCap
consensus posted3913584; source errors/exclusions remain in that run's JSON.
Stale/down sources and quotes outside the3% guard cannot supply invented prices.
Each signer skips only when its own sample is strictly younger than450 blocks
and the new median moves strictly less than0.5%. Boundary tests cover both.

The local key-free backup timer is enabled at12,32,52 UTC with Persistent=true,
and rechecks current sample/market state before deciding whether a completed
Cloudflare round still covers the next slot. GitHub cron is17,37,57. All layers
enforce the December16 13:00 UTC stop and the December17–18 fallback window.

```sh
systemctl --user status imara-attester-trigger.timer imara-attester-trigger.service
systemctl --user list-timers imara-attester-trigger.timer
systemctl --user disable --now imara-attester-trigger.timer
```

Units are in `scripts/systemd/`; the dispatch log is
`~/.local/state/imara/attester-trigger/dispatch.log`. The existing separate
Demo timer remains unchanged. [Funding](FUNDING.md) distinguishes actual spend
from the405 GNOT/day aggregate worst-case cap; proposed top-ups were not sent.

## Actual Vercel observations

The independent, read-only GitHub observer
[48986443740](https://github.com/DrApkFile/Imara/actions/runs/48986443740)
ran for90 minutes. Of90 samples,31 were unhealthy, with five healthy-segment
resets. Its final continuous healthy segment was386.909 seconds, below3600.
The separate local observer also failed to establish a continuous healthy hour.
Complete successes and failures remain in `public-observer/`, `live-hour/` and
`live-hour-resumed/`. The attester's independent GitHub preflight also experienced
RPC timeouts, so the evidence does not support blaming only the local browser.

At16:07:25 UTC, the observer's final screenshots successfully showed actual
Vercel Live price **$0.03852623/GNOT**,3 fresh samples, observed block1809799,
sample ages317–319 blocks. This is a positive price observation, not an hour
uptime claim. The UI distinguishes RPC reachability from an oracle quorum freeze.
[Screenshot list](SCREENSHOTS.md) includes desktop/mobile and retained failures.

The production JavaScript asset `/assets/index-C3aGmEEa.js` exactly matched the
local production build by SHA256 at16:13 UTC; see
`../mn1/vercel-final-asset.json`. Chromium, Firefox and WebKit each passed13
hosted browser scenarios with no real broadcasts. Native Adena signing is not
simulated by those browser fixtures; earlier real Chromium Adena receipts remain
in DEPLOYMENTS.md. Actual mainnet-gate checks on Vercel passed with no wallet or
transaction form exposed while the paths are undeployed.

## MN1 implementation and remaining rehearsal

The minimal oracle has three fixed local mainnet attesters, overwrite-only
samples, a two-of-three median,900-block freshness and Clarion-compatible
GetPrice. Authentication checks the immediate user caller and rejects attached
coins. The generated mainnet protocol preserves v2 logic apart from the approved
oracle import, quorum and labels. All eight invariants pass. Separate mainnet
and throwaway Onyx keys have private, recovery-checked backups outside the repo;
only their public names/addresses are recorded in MAINNET_RUNBOOK.md.

The Onyx rehearsal oracle addpkg succeeded at1805481, hash
`n5E3E/kLish/tj2vb5F+vxYYWIRDakLDXYrQu+Lh++Y=`, gas used13,547,043,
gas fee0.025 GNOT, max deposit2 GNOT. At16:08 UTC its metadata still reported
**inert, waiting for a package approver, pending=true**. Actual activation
storage remains **—**. Three rehearsal keys received0.25 testnet GNOT each,
with0.0075 total transfer fees. Commands and exact receipts are in
`../mn1/receipts.jsonl`; the first insufficient-gas simulation is retained.

Real oracle posts, protocol deployment, OpenTrove, SP, Savings deposit/withdraw
and redemption are **pending activation**. Do not repeat the confirmed addpkg
or funding. Ordered continuation and no-repeat journals are documented in
`../mn1/REHEARSAL_PLAN.md`; mainnet commands and each-transaction approval gates
are in `../../briefing/MAINNET_RUNBOOK.md`.

The provisional deploy-only estimate is22.219210 GNOT including30% buffer,
rounded to**23 GNOT**. Because activation has not been measured, reserve
**32 GNOT** against the actual command caps plus30%, or**36 GNOT** including
three1-GNOT startup attester transfers and their fees. Collateral and ongoing
oracle fees are separate. Mainnet imara-dev balance at16:08 was0 GNOT;
Onyx balance219.828254 GNOT. No mainnet deployment or funding is authorized.

## Validation and changed files

- Full Gno suite:379 passed, including13 oracle unit tests,2 storage filetests,
  53 mainnet protocol tests and generated rehearsal copies.
- Web:193 unit tests; lint and production build passed.
- Bot:83 Python tests; preparation:3; tail sanitizer:2; Worker:7 Node tests.
- Hosted browser suite:39 scenarios across Chromium, Firefox and WebKit.
- Gno lint passed. Storage filetests compare3 posts (+21 bytes) with300
  overwrites (+30 bytes) in the local VM; these are not chain storage invoices.

Exact commands/results and retained failed attempts are in the adjacent logs.
[Changed file list](CHANGED_FILES.md) covers the external-trigger and MN1 commits
since ae57c38. Secret scans compare repository files against local private
material without displaying it; keys, passwords and tokens remain uncommitted.
