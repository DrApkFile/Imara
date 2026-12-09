# M5 oracle verification

Recorded 2026-12-09T00:50:25.477195+00:00. Onyx testnet (`onyx-1`).

Clarion realm: `gno.land/r/g1sp8hfpueqz79vydmjya3kzk5rx7pen2pu5nwt0/clarion/oracle/v3`.

The fetched source prices, median and integer value below were shown in chat before
the review gate was released. No cached quote file or arbitrary price was accepted.

| Source | USD/GNOT | Quote update time (UTC) |
|---|---:|---|
| CoinGecko | 0.03777499 | 2026-12-09T00:46:59+00:00 |
| CoinMarketCap | 0.03776713431230976 | 2026-12-09T00:45:04.524000+00:00 |

Fetched at: 2026-12-09T00:47:41+00:00.
Median: **0.03777106215615488 USD/GNOT**. Multiply by 1e8 and floor: **3777106**.
Source spread: 0.020800327674529252234135900% of the lower price (limit 3%).
Kraken failed DNS resolution and was excluded, as logged; two fresh public providers answered.

| Attester | Submit transaction hash |
|---|---|
| imara-attester-1 | `WcbzP/Y/i3/ttKxCbuzLAkv+j3fBLqr0WQZ4XTYA/Bo=` |
| imara-attester-2 | `+6WdVQTQZkO4vv/9oPrlTS+q6TKFbOu8cfL8rLbZMMk=` |
| imara-attester-3 | `Df2wso0oBoYbzBeiqWuk4Ji6H06pxoHoO2KPoTLrM0A=` |

Actual readback after all three confirmed submissions:

```text
GetPrice("GNOT/USD")
(3777106 int64)
(3 int)
(true bool)

GetSubmissions("GNOT/USD")
("g10z3eszwh5f6plc36fs4qqadv9e98vxlyx7zgun=3777106@1723683#10000000,g1ad2t233d3gqs063zq0l8ktuvz5yu3ccuz7kjdk=3777106@1723682#10000000,g1ykut7qhdk6v5jf8ze9rn6hp3v8qmdpll8xfz2p=3777106@1723685#10000000" string)
(true bool)
```

All three keys hold 10 GNOT stake, and their fresh sample heights and weights appear above.
Evidence is a point-in-time proof. The 900-block feed expires without new successful posts.
The scheduled workflow has not been activated; STOP for GitHub Secrets. M6 has not started.

Raw public bot output: [m5/bot-live-first.log](m5/bot-live-first.log).
Funding: [M5-funding.md](M5-funding.md). Staking: [M5-staking.md](M5-staking.md).

## 2026-12-09 pre-activation source audit

The exact provider URLs and recorded raw price fields behind submission 3777106 were:

| Provider | URL | Quote | Recorded raw USD/GNOT |
|---|---|---|---:|
| CoinGecko | `https://api.coingecko.com/api/v3/simple/price?ids=gno-land&vs_currencies=usd&include_last_updated_at=true` | GNOT/USD aggregate | 0.03777499 |
| CoinMarketCap | `https://api.coinmarketcap.com/data-api/v3/cryptocurrency/detail?slug=gno-land&convertId=2781` | GNOT/USD aggregate (USD currency ID 2781) | 0.03776713431230976 |

These are aggregate provider quotes, not prices from a single exchange execution.
The original bot log retains those raw numeric price fields and update timestamps;
complete historical exchange-level contributor quotes were not captured.
CoinGecko's current `/coins/gno-land/tickers` metadata lists KuCoin GNOT/USDT and
Kraken GNOT/USD; those current exchange prices were not used retroactively to reconstruct
the historical median. Both provider identity checks match Gno.land / GNOT and the
`https://gno.land/` homepage. Neither is GNO/Gnosis or another token.

Fresh CoinGecko comparison, fetched 2026-12-09T01:26:54Z:
`id=gno-land`, USD **0.03777835**, last_updated_at **1796779609**.
Historical median **0.03777106215615488** differs by **0.01929105915192166942177199375%**
relative to the fresh CoinGecko quote. The user's 5% stop threshold passes.
Raw audit responses and calculation: `m5/source-audit-*.json`.

Workflow activation is currently pending GitHub access: this checkout has no remote,
no authenticated GitHub CLI and no installed GitHub integration. A repository URL and
GitHub connection have been requested. No workflow activation, manual run success,
or M6 deployment is being claimed before it can be verified.


## Workflow publication and first hosted attempt

Repository: https://github.com/DrApkFile/Imara (default branch main).
The M5 commits were pushed, the workflow was enabled and a manual dispatch accepted.
First run: https://github.com/DrApkFile/Imara/actions/runs/48206867190 .
Attempt 1 passed checkout, the pinned gnokey build and all 15 safeguards tests, then failed
with `all three 24-word mnemonic secrets are required`; cleanup succeeded. Repository,
environment, Codespaces and Dependabot Secret listings were empty at inspection.
The failed run and logs are retained as `m5/github-manual-48206867190*`.

To complete the authorized GitHub Actions setup, the existing three local testnet mnemonic
backups were sent only as GitHub public-key-encrypted repository Secrets using PyNaCl's
libsodium sealed box. No plaintext values were printed, recorded or committed. Only the
three expected names and API status codes are saved in `m5/github-secrets-configuration.json`.
A rerun was requested. Success and post-run oracle readback remain to be verified below.


## Successful hosted manual rerun and post-run oracle proof

Manual run **48206867190, attempt 2** completed with **success**:
https://github.com/DrApkFile/Imara/actions/runs/48206867190/attempts/2 .
Checkout, source-pinned gnokey build, all 15 safeguard tests, restoration of all three
expected keys, fresh market quorum, three Submit transactions and keybase cleanup passed.
The first failed attempt is retained above; it is not presented as a successful run.

Actual GetPrice("GNOT/USD") queried after the successful hosted run:

```text
(3777539 int64)
(3 int)
(true bool)
```

Raw run metadata: `m5/github-manual-48206867190-attempt-2.json`.
Sanitised logs: `m5/github-manual-48206867190-attempt-2.log`.
Deduplicated source prices, computed median, transaction hashes and oracle readback:
`m5/github-manual-success-events.json`.
Post-run on-chain query: `m5/github-manual-success-oracle-readback.json`.
The 15-minute workflow remains active. No live protocol realm has been deployed.


## Verification after the user's Secret updates

The user's Secret updates at 2026-12-09T02:15:14Z through 02:15:18Z were detected by name
and timestamp only (`m5/github-secret-names-user-confirmed.json`). A fresh manual run
**48212029200** on commit **7c2a7233fc0ff7899bd950a52729abfdcd820708** completed with **success**:
https://github.com/DrApkFile/Imara/actions/runs/48212029200 .

Actual post-run GetPrice("GNOT/USD"):

```text
(3778543 int64)
(3 int)
(true bool)
```

Run metadata and sanitised logs: `m5/github-manual-user-secrets-success.{json,log}`.
Post-run query: `m5/github-user-secrets-success-oracle-readback.json`.
This verifies the user's current Secret values rather than relying solely on the earlier run.

The workflow is active with a 15-minute cron on the default branch. Manual execution is
verified above; no cron-triggered execution had been observed in the saved schedule checks
(`m5/github-runs-scheduled-check.json` and `m5/github-schedule-watch.json`).
