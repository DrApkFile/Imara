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
