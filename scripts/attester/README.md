# Clarion attesters (Onyx testnet only)

> **Next version on Onyx.** Imara v3 on Onyx reads its price from Imara's own
> `oracle/v2`, not Clarion. The `oracle-v2` job in `.github/workflows/attester.yml`
> posts there with `onyx_v2_post.py` (plan: `python3 scripts/attester/onyx_v2_plan.py`,
> read-only). oracle/v2's posters are the three team keys used on mainnet; a
> signature covers the chain id, so an onyx-1 post cannot be replayed on mainnet.
> Those three addresses need test GNOT on Onyx. Set the repository variable
> `IMARA_ONYX_V2_FEED` to `false` to stop this job. The Clarion job below keeps
> running for the current testnet app (imara/v2) until the web app switches.

The Imara team controls these three testnet keys. Never reuse them on mainnet.
The bot reads real GNOT market prices; the DEMO instance is the only place for artificial prices.

Run a read-only preview from the repository root:

```sh
python3 scripts/attester/bot.py
```

For a local submission with a visible price-review pause:

```sh
source ~/.gno/env.sh
python3 scripts/attester/bot.py --submit --review
```

The pause accepts `SUBMIT` within 60 seconds. It is a review of the in-memory quotes;
there is no input flag for an arbitrary price, saved quote or price file. Without `--submit`,
no signing or broadcasting occurs. A batch expires after 120 seconds; every transaction
rechecks quote age and consensus. A rejected transaction stops without retrying. When Onyx
drops the broadcast reply (for example `request timeout`), the bot reads Clarion for that key's
new sample at this exact price; if it landed the round goes on, and only if nothing landed is
it sent once more, after rechecking quote age and consensus. A second unknown outcome stops the round.
A rate-limited or briefly unavailable price source (HTTP 429, 5xx, timeout) is asked up to three
times, waiting at most 8 seconds; every answer still passes the identity, freshness, two-source
and 3% rules. A low gas runway after a verified fresh quorum is a warning, not a failed run.

## Sources and refusal rules

- CoinGecko: verify `id=gno-land`, `symbol=gnot`, `name=Gno.land`, official homepage,
  then fetch USD price and `last_updated_at` from `/api/v3/simple/price`.
- CoinMarketCap: public website data endpoint
  `https://api.coinmarketcap.com/data-api/v3/cryptocurrency/detail?slug=gno-land&convertId=2781`
  (USD). Verify ID 40890, slug, symbol, name, active status and official homepage;
  read `statistics.price` and `latestUpdateTime`. This is a public website endpoint;
  schema/access changes fail closed. It requires no API secret.
- Kraken: verify the live GNOT/USD AssetPairs entry, then fetch the latest trade and its
  timestamp. GNO is Gnosis, not GNOT. A stale last trade does not qualify as a fresh quote.

Every run requests new data with no-cache headers and keeps no price cache. A source must
report an update within the last 300 seconds (at most 30 seconds ahead). API failures,
missing fields, wrong asset identity, nonfinite or nonpositive values are excluded and
logged. Every run attempts the three providers above. Compute the median of fresh
quotes, log and drop sources more than 3% from that median, then require two or
more distinct retained providers within 3% of the recomputed final median.
A provider outage may leave two agreeing sources; fewer than two refuses.
A wide two-way split refuses. Provider aggregates may share underlying exchanges.
CryptoCompare was probed but returns HTTP 401 without a subscription; KuCoin
GNOT/USDT was discovered but its API was unreachable locally. Neither is treated
as an invented USD source; USDT is not assumed equal to USD.

Median is the middle price, or arithmetic mean of the two middle prices. Decimal parsing
and arithmetic avoid binary floating-point price conversion; multiply by 1e8 and floor to
an integer. Imara's sane range is enforced. No USDT=USD assumption and no demo prices.
Only public quotes, provider failures, params and transaction results are logged.

## Clarion calls and risks

Realm: `gno.land/r/g1sp8hfpueqz79vydmjya3kzk5rx7pen2pu5nwt0/clarion/oracle/v3`.
`Stake(cur)` with 10,000,000ugnot creates the attester record; no separate Register API exists.
`Submit(cur, "GNOT/USD", price)` associates it with the symbol. Bot runs only Submit,
never Stake, Unbond, Withdraw, Slash, or governance calls. It verifies each key's public
address, current stake and unbonding state and that the RPC reports `onyx-1` before posting.

Read current parameters before posting. At setup: quorum 3, minimum stake 10 GNOT,
freshness 900 blocks, 10% slash band, 50% of stake slashed per proven bad sample,
unbond wait 2000 blocks. Pending rule changes stop the bot for review.
`Slash(cur, symbol, seq)` opens after sample height + FreshBlocks, using the stake-weighted
median of at least max(2, Quorum−1) other attesters' latest samples within ±FreshBlocks.
Anyone can report and receive the slashed GNOT. Full details and retained source research:
[evidence/M5-preparation.md](../../evidence/M5-preparation.md).

## GitHub Actions setup

Add these **repository Actions secrets** (names only):

- `IMARA_ATTESTER_1_MNEMONIC`
- `IMARA_ATTESTER_2_MNEMONIC`
- `IMARA_ATTESTER_3_MNEMONIC`

Values come from the matching local `.mnemonic` files in
`~/.config/imara-onyx/attesters/`; do not paste them into chat, commits, issues or logs.
The workflow does not need local encryption passphrases or an exchange API key.
These three repository Secrets are configured using GitHub public-key encryption.
Their plaintext values are never logged or committed.

`.github/workflows/attester.yml` runs continuously from the existing December 11
start through **2027-01-31 00:00 UTC**, excluding the cutoff (restarted 2026-12-28 after a December 26 stop) (moved from December 22
on 2026-12-18 for Live and Demo). There is no December
16–17 pause. The workflow, key restoration and every submission enforce the
same window using `schedule.py`. Read-only previews remain available afterward.
Cloudflare and GitHub keep running while the laptop is off; the local dispatcher
is only a backup. Demo uses `demo_schedule.py` with the same continuous cutoff, while keeping its
key local.
These keys and this workflow remain testnet-only.
Cloudflare7,27,47 is primary; local systemd12,32,52 is backup; GitHub cron
`17,37,57 * * * *` is the third fallback. See[trigger setup](../cloudflare/README.md).
Actions are pinned to verified v6 commit IDs. The workflow builds gnokey from the pinned
Gno v1.8.1 source commit, tests safeguards, restores each
mnemonic with `gnokey add -recover -nobackup` into a new private temporary keybase,
checks all three derived addresses, and encrypts each temporary key using a fresh random
passphrase. Mnemonics are passed only through private subprocess stdin and removed from
the child's environment; restoration output is never printed. Passphrases stay in mode-0600
files under a mode-0700 temporary directory. Cleanup runs in `finally` and an Actions
`if: always()` step removes the temporary directory on failure/cancellation as well.

Runs serialize (`cancel-in-progress: false`) to avoid account-sequence races. At most one
broadcast retry, only after an unknown outcome and a chain read. Read-only RPC requests retry three times with 1s/2s backoff;
status, params and all three attester records are fetched concurrently and fully
validated before signing. Schedules require the workflow on the default branch and can be delayed;
the December11 measurement put900 blocks at54m06s. A20-minute external trigger
has delay headroom, while the450-block per-signer heartbeat and0.5% deviation
check avoid unnecessary posts. This is an observation, not an uptime guarantee.
An outage can freeze Imara.
Check the bot logs and on-chain `GetPrice` after enabling the workflow, and monitor gas balances.
Each Submit uses 50,000ugnot gas fee plus storage (512,200–512,800ugnot measured
initially). Enforce at most 600,000ugnot storage: 650,000ugnot per submission,
up to140.4 GNOT/day/key,421.2 total if every independent trigger requires a post.
There are216 daily dispatch opportunities; stable-market skips cost zero. Below
one conservative maximum day of budget(140.4 GNOT),
submit fresh prices and verify, then fail the workflow loudly. Only an individual
key unable to pay for its actual submission is skipped; funded keys continue.
Storage is also capped to each balance after gas. If actual storage exceeds the
ceiling, the transaction is refused rather than raising the budget automatically.

Test locally without network or keys:

```sh
python3 -m unittest discover -s scripts/attester -p 'test_*.py' -v
```

The workflow is active at [DrApkFile/Imara](https://github.com/DrApkFile/Imara).
[Manual run 48206867190, attempt 2](https://github.com/DrApkFile/Imara/actions/runs/48206867190/attempts/2)
passed, including temporary-key cleanup and a fresh Clarion quorum. The initial missing-Secret
failure is retained in evidence/M5-oracle.md. The reviewed live v2 and DEMO3 realms are now deployed; see
[evidence/M6-demo3.md](../../evidence/M6-demo3.md) and the
[live proof](../../evidence/T01-live-v2.md). The previously funded balance is
143.125 GNOT/key was historical funding. Recompute current balances, actual
paid-post rate and all216 daily trigger opportunities before top-ups. The earlier
45/30-minute funding totals do not guarantee coverage under deviation posting. See the
[current operations report](../../evidence/oracle-robustness/README.md).

R6 final verification: [manual run 48301836714](https://github.com/DrApkFile/Imara/actions/runs/48301836714)
passed under the prior December 9 funding plan, preserved in
[funding history](../../evidence/attester-start-forward/funding-before.md).
The December 11 plan supersedes that schedule and shortfall.

## Automatic Vercel price proof

After a successful market-only round and keybase cleanup, the workflow checks
`https://imara-omega.vercel.app/system?instance=live` against real RPC responses.
It requires an available price and 3/3 fresh samples, then captures System and
Borrow desktop screenshots and a Borrow mobile screenshot. The pinned artifact
action retains `imara-live-price-<run-id>-<attempt>` for seven days, with
`vercel-live-price.json` and `live-price-vercel-*.png`. Browser verification has
no wallet or signing capability. A failed public-site check retains its diagnostic
screenshot and marks the run failed; it never changes a price or resubmits a tx.

The December 11 third attempt passed funded-key/RPC preflight but refused
CoinGecko/CMC disagreement over 3%. The workflow remains armed and collects new
quotes each round. Until a batch passes and the three keys submit successfully,
there is no new live price proof to claim. Raw runs: `evidence/attester-start-forward/`.

## DemoFeed operation

The current Demo3 setter requires imara-dev. **That key must never enter GitHub.**
The disabled dev-key workflow proposal was removed; no private key was uploaded.
Demo refresh stays local. Its measured cost is0.025 GNOT with no net storage
charge; at 72 rounds/day this is1.8 GNOT/day. Keep 20M gas and a0.01 GNOT deposit
cap: at most0.035 per call,2.52/day. No cheaper gas fee has been validated.

The user approved the existing Demo3 local systemd timer, every20 minutes,
Persistent=true, through December22 00:00 UTC without a gap, with per-run logs and no duplicate unresolved
broadcast. It is installed and enabled. See
[Demo operation](../../briefing/DEMO_FRESHNESS.md) for units and check/stop commands.
The longer-window option is deferred until after mainnet; no replacement realm
or feeder key was created. The market-only workflow uses its three existing
Onyx attester Secrets.

Onyx Submit explicitly skips the CLI's additional vm simulation, which timed out
in hosted run 48929591121 after successful preflight/market checks. Gas is 40M:
Clarion Submit grew from 15.13M (December 12) to over 20M on December 16, when the old
20M limit ran posts out of gas and froze Live. Fee0.05 GNOT, max storage0.6 GNOT. Each exact command
and cap is logged first. This does not enable retries of unknown broadcasts,
relax market validation or change mainnet signing policy.
## Check before judging (read-only)

```sh
python3 scripts/attester/health.py
python3 scripts/attester/health.py --json
```

These commands use public Onyx reads only: no key files, wallet, password,
signing or transaction submission. They report Live and Demo independently,
the observed block, sample ages in blocks, freshness window and fresh count.
Live requires at least3 fresh Clarion attesters; Demo has one DemoFeed post,
not an independent market-attester quorum. Stored Demo height remains readable
when its price has expired, so a stale price still has a real age.

Exit0 means both are available; exit1 means a verified oracle is frozen/unset;
exit2 means at least one required read is unavailable/unverifiable. An RPC
timeout is **UNREACHABLE**, never evidence of an oracle freeze. Failed reads
include their exact field/query. Transport reads retry3 times with2/4-second
backoff. One failed instance does not hide the other one's result.


## Extended judging funding and mainnet preparation

Run `python3 scripts/attester/funding.py` for read-only gas **and storage** coverage
to January 31. Gas-only coverage does not establish total transaction coverage.
The December 13 report finds enough for gas alone, but not for the conservative
all-trigger gas-plus-storage ceiling. See
[judging readiness](../../evidence/judging-readiness/README.md) for balances and
shortfalls. No top-up transfer was made by this update.

Mainnet has three separate encrypted repository Secrets and a workflow whose
`sign` job (`mainnet_post.py`) runs only when both `IMARA_MAINNET_ATTESTERS_ENABLED`
and `IMARA_MAINNET_SIGNING` are `true`; neither is set. The fixed oracle requires
two fresh samples out of three, and membership cannot be changed through params.
See [mainnet automation](../../briefing/MAINNET_AUTOMATION.md). No mainnet signing
is enabled and no mainnet transaction was made.


## Hosted Demo handover

[December14 capacity/buffer audit](../../evidence/demo-capacity-20261214/README.md):
the active batch covers all hosted trigger opportunities plus20% signature
reserve, separately from the normal paid-post estimate. health.py prints the
dev buffer, protected funds and review-only Live top-up priorities. Incoming
GNOT is reflected on the next public balance read; no transfer runs automatically.

Demo3 now has a hosted submission job alongside Live, using the existing
Cloudflare dispatch and GitHub cron fallback. The imara-dev key remains local:
GitHub receives only a finite batch of fixed Onyx Demo-call signatures, never
the wallet key or its password. See [the hosted design](../../briefing/HOSTED_DEMO.md).
Local Demo/dispatch timers remain stopped for the hosted handover proof.

## December 13 receipt-based Demo recovery and funding

[The recovery report](../../evidence/feed-recovery-20261213/README.md) supersedes
the earlier cap-only funding estimate. It verifies155 feed receipts over48h,
including actual gas fees, storage deposits/refunds and per-account averages.
Live demand is floored at the measured450-block heartbeat rate, so an outage in
the measurement period does not make a healthy future feed look free. Demo is
budgeted at72 refreshes/day, with a20% reserve. This is a forecast; volatility
can cause additional posts. Native bank balances exclude stake/collateral.

```sh
# Public reads only; refresh the measured profile if health says it is stale:
python3 scripts/attester/receipts.py --install-profile
python3 scripts/attester/health.py
python3 scripts/attester/health.py --json
```

Health now includes all three Live accounts and the one local Demo signer,
imara-dev. SHORTFALL means projected exhaustion before December22; LOW_RESERVE
means expected cost is covered but the20% buffer is not. Both return exit1.
Unverifiable balances or cost data older than48h return exit2 without inventing
zero balances; other readable accounts still appear. Oracle freshness remains
separate from funding status.

Demo reads now use the verified ITRocket Onyx endpoint, with read-only retry/
fallback to canonical Onyx. The local runner prepares an unsigned fixed$1 Demo
call, signs with an explicit Onyx account/sequence, verifies its signature/hash
using the matching local Gno checkout, and persists that hash **before** the one
broadcast. An uncertain result keeps the known hash and blocks new signing.
Reconciliation verifies the exact included receipt where available; it never
blindly resends a transaction. imara-dev is refused in CI, including by the
signing helper. No key was put in GitHub or Cloudflare by this task.

The earlier local recovery installed a20-minute Persistent=true timer through
**2026-12-22 00:00 UTC**. The hosted handover above supersedes it; local timers
remain disabled. Keep this host awake/online only if deliberately using local
recovery. Feed expiry remains900 blocks. No protocol realm or mainnet
transaction was changed.
