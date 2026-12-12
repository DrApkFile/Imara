# Clarion attesters (Onyx testnet only)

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
rechecks quote age and consensus. A failed or uncertain transaction stops without retrying.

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

`.github/workflows/attester.yml` runs every 30 minutes in two approved UTC windows:

- Primary: December 11 approval (2026-12-11 21:47 UTC) to **2026-12-16 13:00 UTC**.
- Onyx fallback: **2026-12-17 12:00 UTC to 2026-12-19 00:00 UTC**, covering December 17–18.

Both windows include their start and exclude their end. The bot pauses between
and after them. Dispatch does not bypass the schedule: the workflow, key restoration,
and every submission enforce the window using `schedule.py`. A read-only preview
remains available outside the windows. Final judging targets mainnet per the
user's December 11 update; these keys and this workflow remain testnet-only.
The cron expression `0,30 * * * *` provides 48 rounds/day.
Actions are pinned to verified v6 commit IDs. The workflow builds gnokey from the pinned
Gno v1.8.1 source commit, tests safeguards, restores each
mnemonic with `gnokey add -recover -nobackup` into a new private temporary keybase,
checks all three derived addresses, and encrypts each temporary key using a fresh random
passphrase. Mnemonics are passed only through private subprocess stdin and removed from
the child's environment; restoration output is never printed. Passphrases stay in mode-0600
files under a mode-0700 temporary directory. Cleanup runs in `finally` and an Actions
`if: always()` step removes the temporary directory on failure/cancellation as well.

Runs serialize (`cancel-in-progress: false`) to avoid account-sequence races. No automatic
broadcast retry. Read-only RPC requests retry three times with 1s/2s backoff;
status, params and all three attester records are fetched concurrently and fully
validated before signing. Schedules require the workflow on the default branch and can be delayed;
the December 11 measurement put 900 blocks at 54m06s, leaving 24m06s over the
30-minute cadence (about four minutes execution margin after a 20-minute delay). This is an observation, not an uptime guarantee. An outage can freeze Imara.
Check the bot logs and on-chain `GetPrice` after enabling the workflow, and monitor gas balances.
Each Submit uses 25,000ugnot gas fee plus storage (512,200–512,800ugnot measured
initially). Enforce at most 600,000ugnot storage: 625,000ugnot per submission,
30 GNOT/day/key, 90 GNOT/day total. At less than one day of budget (30 GNOT),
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
143.125 GNOT/key. At the new ceiling it covers about 4.77 days. Recompute future
slots and manual-run allowance before top-ups; the old 45-minute funding target
is not a claim of full primary+fallback coverage at the new cadence. See the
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

## DemoFeed workflow

`demo_ci.py` can call only the labelled Onyx `demo3.SetDemoPrice(100000000)`.
It checks chain ID and window before key import and checks the window again
before signing. It never calls Clarion. The step is independent of a failed
market quorum. It is gated by repository variable `IMARA_DEMO_REFRESH_ENABLED`
being `true`, after explicit approval of deployer-key CI access.

It requires `IMARA_DEMO_KEY_BUNDLE`, an encrypted private-key armor and its unlock
password in one encrypted repository Secret. No mnemonic is needed. Restoration
uses an ephemeral keybase with a new random password, validates the exact public
deployer address, strips secrets from child environments and cleans up on exit.
Because this key is also the user's mainnet deployer, CI custody is a separate
pending approval; the workflow does not silently export or upload it.

Current command cap: 0.025 gas + 0.6 storage = **0.625 GNOT/refresh**, maximum
**30 GNOT/day** at 48 runs. This is deliberately a cap, not measured spend.
Initial local refresh attempts failed in the account query before signing;
actual successful overwrite storage cost remains unmeasured. Reduce the storage
cap only after observing it; do not claim zero storage from the source design.
900 blocks lasts ~54 minutes in the latest Onyx measurement; 30 minutes is the
cheapest tested cron cadence here that retains ~20 minutes queue-delay margin.
Both the Demo and market schedules pause at the approved UTC cutoffs.
