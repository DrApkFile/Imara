# M5 preparation — not quorum verification

2026-12-08. No attester stake or price submission has been broadcast. M6 remains gated on
a live `GetPrice("GNOT/USD")` response with three attesters and `ok=true`.

## Clarion v3 source read

Realm: `gno.land/r/g1sp8hfpueqz79vydmjya3kzk5rx7pen2pu5nwt0/clarion/oracle/v3`.
Read `oracle.gno`, `params.gno`, `slash.gno`, `money.gno` from the local Onyx module cache,
previously downloaded from the chain (see `spikes/L3-clarion-source.log`).

- `Stake(cur realm)`: attach ugnot; creates the attester record if absent, or tops up an
  existing record. No separate `Register` function exists. Do not invent a registration call.
- `Submit(cur realm, symbol string, price int64)`: caller must be staked, not unbonding,
  stake at least `MinStake`; price positive and at most `1<<62`. Use `GNOT/USD` and USD/GNOT
  scaled by 1e8. First submission creates the feed; caller and height are taken by Clarion.
- Reads: `GetAttester(addr string)`, `GetParams()`, `GetPrice(symbol string)`,
  `GetSubmissions(symbol string)`. Inspect active parameters before staking/submitting.
- Source defaults: MinStake 10,000,000 ugnot (10 GNOT), Quorum 3, FreshBlocks **50**,
  SlashBandBps 1000 (10%), SlashBps 5000 (50%), UnbondBlocks 200, timelock 600 blocks.
  Earlier notes claimed 900 live freshness blocks; this source says 50. A new live
  `GetParams()` query failed with an RPC context deadline (retained in
  `spikes/M5-clarion-params.{json,log}`), so a read-only HTTP GET ABCI query was used successfully afterward.
  **Active params verified live**: FreshBlocks **900**, Quorum **3**, MinStake **10,000,000**,
  SlashBandBps **1000**, SlashBps **5000**, UnbondBlocks **2000**, no pending proposal.
  Exact response and decoded output: `spikes/M5-clarion-params-get.json`.
  `GetPrice("GNOT/USD")` returned `(0 int64), (0 int), (false bool)`; see
  `spikes/M5-clarion-price-before.json`. This is not a successful M5 quorum proof.
- Slashing: anyone calls `Slash(cur, symbol, seq)` after height > sample height + FreshBlocks.
  Compare with the stake-weighted median of at least max(2, Quorum−1) other attesters' latest
  unslashed samples within ±FreshBlocks of the accused sample. Deviation strictly beyond the
  band is slashable. Slash amount is current stake / 10000 × SlashBps, or all stake if that
  rounds to zero. Reporter receives the slashed ugnot; sample is marked slashed.
- `Unbond(cur)` immediately excludes the attester and begins the delay; `Withdraw(cur)`
  returns remaining stake after that delay. Stake remains exposed to slashing while unbonding.

The active 900-block window is about 57 minutes at the measured 3.8212 seconds/block,
so the requested 15-minute schedule is compatible with current parameters. The 50-block
source default has been superseded on-chain. Recheck active parameters before submitting;
do not modify shared oracle governance or relax Imara's fail-closed oracle adapter.
GitHub scheduling can be delayed.

## Public-market source research

CoinGecko's listing and live USD endpoint were queried successfully; asset identity is
`id=gno-land`, `symbol=gnot`, `name=Gno.land`, official homepage `https://gno.land/`.
Raw responses and request timestamps: `spikes/M5-coingecko-{listing,price}.json`.
Never confuse GNOT with Gnosis (GNO).

Kraken's public GNOT/USD AssetPairs and Ticker queries failed DNS resolution in this run;
retain those failures in `spikes/M5-kraken-{pair,ticker}.json`. This is not a second usable
price source. KuCoin symbol and level-one quote checks also failed DNS resolution; retain
`spikes/M5-kucoin-{symbol,price}.json`. Onyx `/status` returned network `onyx-1`, not catching up
(`spikes/M5-onyx-status.json`). Source verification and bot implementation continue after the funding stop.
No collected quote is authorized for later reuse: fetch anew before submitting, require at
least two fresh sources and ≤3% divergence. KuCoin GNOT/USDT requires a real USD conversion;
never silently equate USDT and USD.

## Ordered continuation

1. Create testnet-only keys `imara-attester-1..3`; print public addresses; STOP for funding.
   Default source minimum is 10 GNOT stake per address; fund extra for transactions and
   recurring submissions. Recheck active parameters before broadcasting anything.
2. After funding, stake each key, submit freshly fetched market medians; record transaction
   hashes. Implement the bot, refusing missing quorum, stale source data or >3% divergence.
3. Implement the 15-minute workflow with mnemonic restoration into a temporary keybase,
   cleanup on all exits, and no secret logging. Document exact GitHub Secrets; STOP for user.
4. Verify live price and three fresh attesters; write `M5-oracle.md` with actual output,
   add accurate README attester/source disclosure. Only then proceed to M6.

## Funding checkpoint reached

Three encrypted local keys created. Mnemonic and passphrase backups are mode 0600 in
`~/.config/imara-onyx/attesters/` (directory mode 0700), outside the repository.
Public addresses: [M5-attester-addresses.json](M5-attester-addresses.json).
No stake or price transactions have been sent. STOPPED for user funding.

## 2026-12-09 continuation

Funding completed via two 20 GNOT sends from attester 1. All three stakes and first
GNOT/USD submissions are confirmed; GetPrice returned `(3777106, 3, true)`.
CoinGecko and CoinMarketCap public USD endpoints answered freshly. Kraken and KuCoin
failed DNS resolution; no price was inferred from those failures. Evidence and exact
transaction hashes: M5-funding.md, M5-staking.md, M5-oracle.md.
The bot and 15-minute workflow are ready for review. STOP for GitHub Secrets; no workflow
has been activated and no protocol instance has been deployed. Earlier funding-stop
notes above remain as history.
