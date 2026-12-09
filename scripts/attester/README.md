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
logged. At least two distinct providers must answer freshly; all accepted prices must
satisfy `(highest − lowest) / lowest ≤ 3%`. Any accepted outlier refuses the entire batch;
it is not silently dropped. Provider aggregates can cover the same underlying exchanges.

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

`.github/workflows/attester.yml` runs every 30 minutes only from 2026-12-17 12:00 UTC until 2026-12-22 00:00 UTC; outside that window it requires manual dispatch and supports manual dispatch.
Actions are pinned to verified v6 commit IDs. The workflow builds gnokey from the pinned
Gno v1.8.1 source commit, tests safeguards, restores each
mnemonic with `gnokey add -recover -nobackup` into a new private temporary keybase,
checks all three derived addresses, and encrypts each temporary key using a fresh random
passphrase. Mnemonics are passed only through private subprocess stdin and removed from
the child's environment; restoration output is never printed. Passphrases stay in mode-0600
files under a mode-0700 temporary directory. Cleanup runs in `finally` and an Actions
`if: always()` step removes the temporary directory on failure/cancellation as well.

Runs serialize (`cancel-in-progress: false`) to avoid account-sequence races. No automatic
broadcast retry. Schedules require the workflow on the default branch and can be delayed;
900 blocks is about 57 minutes at the measured testnet pace. An outage can freeze Imara.
Check the bot logs and on-chain `GetPrice` after enabling the workflow, and monitor gas balances.
Each Submit uses 25,000ugnot gas fee plus storage (512,200–512,800ugnot measured). Budget 625,000ugnot per submission, including a 600,000ugnot storage allowance. At less than one day of budget (30 GNOT), submit fresh prices and verify, then fail the workflow loudly. Only an individual key unable to pay for its actual submission is skipped; funded keys continue. Storage is capped to each balance after gas.

Test locally without network or keys:

```sh
python3 -m unittest discover -s scripts/attester -p 'test_*.py' -v
```

The workflow is active at [DrApkFile/Imara](https://github.com/DrApkFile/Imara).
[Manual run 48206867190, attempt 2](https://github.com/DrApkFile/Imara/actions/runs/48206867190/attempts/2)
passed, including temporary-key cleanup and a fresh Clarion quorum. The initial missing-Secret
failure is retained in evidence/M5-oracle.md. The reviewed live v2 and DEMO3 realms are now deployed; see
[evidence/M6-demo3.md](../../evidence/M6-demo3.md) and the
[live proof](../../evidence/T01-live-v2.md). The scheduled-window budget is 135 GNOT per key (216 submissions at 0.625 GNOT), plus manual runs and funding transfer fees.
Current balances and the exact remaining shortfall are in
[evidence/R0-funding-final.md](../../evidence/R0-funding-final.md).

R6 final verification: [manual run 48301836714](https://github.com/DrApkFile/Imara/actions/runs/48301836714)
passed after the new funding plan. The active window starts December 17 at
12:00 UTC. The 135 GNOT/key scheduled-window target and remaining 274.514246
GNOT shortfall are detailed in the funding report above.
