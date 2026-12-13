# Onyx IMD / wrapped GNOT pool

Created 13 December 2026. Network: **onyx-1**. No Imara contract code changes or mainnet transactions.

Pool: `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2.IMD:gno.land/r/gnoland/wugnot.wugnot:3000`

[Position #31](https://onyx.testnets.gno.land/r/gnoswap/position:id/31) is active, owned by the Onyx imara-dev test account. It contains **1 IMD + 25.945587 GNOT** (wrapped), liquidity **5093681**, full aligned tick range **-887220 to 887220**, fee **0.3%**. This is deliberately small initial liquidity.

IMD registration is verified in `source/registry-live.txt`: Live v2 token, 6 decimals. Demo3 is a different asset and is not paired here. wugnot has registry decimals 0: its unit is **one ugnot**, so 1 displayed GNOT is 1,000,000 wugnot units.

## Measured cost

All **14 successful transactions** were checked against actual Onyx block bytes and deliver results: SHA-256 hash, exact caller/realm/function/args/send, gas fee/limit, maximum storage deposit, successful result and storage deposit/refund events. See `verified-transactions.json` and each `*-block.json` / `*-results.json`. Canonical RPC reads timed out; the independently verified ITRocket `onyx-1` node provided the reads and broadcasts.

- Gas used: **461934522** across all calls.
- Paid gas fees: **1.4 GNOT**.
- Net storage deposits (refunds included): **4.9286 GNOT**.
- Total transaction cost: **6.3286 GNOT**.
- Bought **100 net GNS** for **25.284626 wrapped GNOT**; the 100 GNS pool creation fee was then paid on-chain. The swap includes 0.3% pool and 15 bps output router fees.
- Thus transaction costs plus acquiring the creation fee consumed **31.613226 GNOT**. The **25.945587 GNOT + 1 IMD** LP principal is separate and represented by the owned NFT.
- Wrapped 55 GNOT; **3.769787 GNOT** remains wrapped in the account, plus **1 IMD**. Native balance after these operations: **158.299654 GNOT**, above the protected 100 GNOT reserve. Final reads are retained separately.
- Unused position approvals and leftover router/pool allowances were cleared to zero.

| Step | Hash (hex) | Height | Gas used | Gas fee GNOT | Net storage GNOT | Total tx GNOT |
|---|---|---:|---:|---:|---:|---:|
| wrap | `7b082cf0aea6137123b319918c34d26520e204343d3851dbe26313137394b68a` | 1819637 | 10746121 | 0.025 | 0.2078 | 0.2328 |
| approve-swap | `7c5a1e1a43e7d24bf7c8f6288e9cfbed5e031afce4f98bf10885f6eaa4f7c71d` | 1819647 | 8651703 | 0.025 | 0.2157 | 0.2407 |
| swap | `ecd63578078442890288e01649efb252007d9df8fb1d2cf03f653d261154e1fd` | 1819665 | 166645767 | 0.375 | 0.4736 | 0.8486 |
| approve-fee | `c21a6c431fea7fb1e061610440175a0074bda0863331df31d0fe7ca6019b9de5` | 1819675 | 9229063 | 0.025 | 0.2145 | 0.2395 |
| create | `171054111e8af7cf54fd9511bf8fad049fafde579bdf98ee2f821fe6fc0f5ac3` | 1819677 | 76605485 | 0.375 | 1.1935 | 1.5685 |
| approve-imd | `b5f018f01986ecce0aeb30413eb8f29d6428e60fc83f87feda5d6997bb2f7ec7` | 1819685 | 6147255 | 0.025 | 0.1083 | 0.1333 |
| approve-lp | `cd4c7cc10ccade9ba9b6eb945e0ca14964ace98aff77926ad42e493c3e138afe` | 1819687 | 8677963 | 0.025 | 0.2158 | 0.2408 |
| approve-pool-imd | `c9805446e172cba938fd6d25533a06c0d2c64f09fb14db14aaa9ad60411415d8` | 1819709 | 6388580 | 0.025 | 0.2133 | 0.2383 |
| approve-pool-lp | `9fb411c48bf46fe5a3f5118c771454eed29ea5f9359576a9fafdad3bcd678465` | 1819711 | 8677947 | 0.025 | 0.2151 | 0.2401 |
| mint-final | `bc6e4a4950050eae9cf8a6bf88a2bbf99cf237c1266a68cafccc65a587751c46` | 1819713 | 128293250 | 0.375 | 1.8716 | 2.2466 |
| revoke-position-imd | `48d0de61c0f2df7e37a9728ddde7f0eff857189259cad56d8ba0eaced422bbe6` | 1819735 | 6311195 | 0.025 | -0.0006 | 0.0244 |
| revoke-position-lp | `54b95e1086a87d4cdbf6a0f5616b56490f058535514494657069ceba62c12cff` | 1819737 | 8520109 | 0.025 | 0 | 0.025 |
| revoke-router | `5bcde8e6308dc5738856535ca3f96b98b09bcfd5bc6f2479b3c35f6b750d66bc` | 1819739 | 8520126 | 0.025 | 0 | 0.025 |
| revoke-pool-lp | `9ab8be77937644f3e059a8d5e8626994909b31c403d3064be9e019a588486a96` | 1819741 | 8519958 | 0.025 | 0 | 0.025 |

Every base64 hash, expanded command, maximum cap and receipt is also in its step JSON. The create transaction is `FxBUER6K989U/ZURv4+tBJ+v3leb35juL4If5vwPWsM=`; liquidity mint is `vG5KSVAFDq6c+Ka/iKK7+ZzyN8EmamjK/MxlpYd1HEY=`.

## Retained failure and correction

The first mint simulation returned insufficient allowance at height 0, with no transaction hash and no broadcast. GnoSwap pulls both tokens from the **pool** realm, not the NFT position realm. Read-only reconciliation verified unchanged native/IMD balances, zero pool liquidity and next NFT ID still 31 before new signing. `mint-simulation-failed.json` and `mint-run.log` preserve this failure; the corrected `mint-final.json` is the actual successful transaction. Earlier wrong-spender approvals were cleared. The complete 6.3286 GNOT total includes their cost and cleanup; a clean repeat does not need those four extra transactions.

Off-chain verification helper corrections (Amino signed gas encoding, storage-event coin encoding and storage refunds), a rate-limited read and initial fixture expected-digit/lint errors are retained as failed logs. They are not additional broadcasts. No failed/uncertain broadcast was automatically retried.

## Price and app

Opening Q96 square-root price: **403562992171650690108994391053**, taken from the recorded real market median **$0.038542201485734373 per GNOT** (CoinGecko and CoinMarketCap agreed; Kraken lookup failed). Three independent sources were attempted and two agreed within the existing 3% guard. The initialization targets $1 per IMD; it is not an executed trade at $1. No price was posted to Clarion.

The app reads the actual pool Q96 price and nonzero liquidity using its resilient RPC transport, then shows GNOT per IMD beside the $1 target peg. USD appears only with fresh pool and protocol oracle reads; if the oracle is frozen, the GNOT rate remains available and USD is explicitly unavailable. The pool does not feed the protocol oracle. Cached readings carry a historical block/time and refreshing label. The link uses GnoSwap’s actual `from` / `to` query fields; the host is pinned to `onyx.gnoswap.io` for Onyx and `gnoswap.io` for mainnet. Demo never displays this as a Demo IMD market.

## Mainnet preparation

Read-only mainnet fee and route simulation confirm **100 GNS**, quoted at **24.585840 GNOT** to acquire. The live planning run at 2026-12-13T01:59:27.861838+00:00 used a fresh GNOT/USD median of 0.038358218575227262 and estimated **26.070039 GNOT per 1 IMD**. These are current estimates, not mainnet receipts. `mainnet-reviewed-commands.txt` applies measured Onyx storage limits plus margin to that dated snapshot; `mainnet-plan.log` retains the initial, larger planning caps. The launcher always obtains new quotes before execution.

Reserve **60 mainnet GNOT + 1 IMD** if buying GNS, or **100 GNS + 35 mainnet GNOT + 1 IMD** if already holding the fee token. This is additional to protocol deployment/attester funding and does not include collateral needed to mint the IMD. See [LAUNCH_DAY.md](../../briefing/LAUNCH_DAY.md). The launcher pins gnoland-1, real mainnet paths and imara-dev; each separate command needs terminal yes. We ran only its read-only planning path.

## Validation

- Full Gno suite: **379 passed** (`gno-tests.log`, exit code 0); no Gno files changed.
- Web: **225 tests passed**, ESLint zero warnings, TypeScript/Vite production build passed.
- Pool scripts: **12 tests passed**, including exact-yes gate, no broadcast in planning/declined modes, pending-intent refusal, pinned chain/key, correct allowance spender and real receipt encodings.
- `local-browser.json` and desktop/mobile screenshots use actual Onyx reads, no wallet shim or signing.
- Deployed app verification is recorded after the code push.

## Source provenance

Files under `source/` are public on-chain GnoSwap code/render responses or public upstream interface research, retained as evidence rather than imported into Imara. GnoSwap contract source is from [gnoswap-labs/gnoswap](https://github.com/gnoswap-labs/gnoswap) (AGPL-3.0); interface source is from [gnoswap-labs/gnoswap-interface](https://github.com/gnoswap-labs/gnoswap-interface) (GPL-3.0). These upstream materials retain their upstream licensing and are not relicensed by Imara’s MIT license. The deployed chain code, not a moving upstream branch, determined the calls.

## Public deployment and link verification

The first deployed build (`6b3d588`) passed four actual-chain UI checks on Vercel and matched the local assets byte for byte. A separate check showed that `gnoswap.io` is a mainnet-only build and therefore cannot preselect the Onyx token. Inspection of GnoSwap’s public network configuration identified the dedicated Onyx host, `https://onyx.gnoswap.io`. Its deployed client explicitly selects `onyx-1` and canonical Onyx RPC (`gnoswap-onyx-network.json`). The app link was corrected to this network-specific host and tested for both networks. Earlier mainnet-host observations remain in `gnoswap-link-check.json`; they are not evidence of an Onyx pool problem.

The dedicated Onyx GnoSwap page was then verified read-only: **IMD and wugnot were preselected** with the exact Live token paths (`gnoswap-onyx-link-check.json`, no wallet connected and no transactions). The matching chain was verified independently from the deployed client configuration.
