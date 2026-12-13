# Mainnet price-feed preparation — disabled

No mainnet transaction is authorized or broadcast by this preparation.
The existing deployment runbook and all protocol/oracle source remain unchanged.

| Layer | Prepared configuration | Current status |
|---|---|---|
| Cloudflare | Separate `imara-mainnet-attester-trigger`, `scripts/cloudflare/wrangler-mainnet.toml`; cron `7,27,47 * * * *` UTC | Not deployed; `IMARA_MAINNET_ENABLED=false` |
| GitHub fallback | `.github/workflows/mainnet-attester.yml`; cron `17,37,57 * * * *` UTC | Repository variable `IMARA_MAINNET_ATTESTERS_ENABLED=false`; jobs skipped |
| Public planner | `python3 scripts/attester/mainnet_plan.py` | Read-only; rejects CLI signing/submit arguments; cannot broadcast |
| Signing material | Three `IMARA_MAINNET_ATTESTER_1_MNEMONIC`, `_2_`, `_3_` repository Secrets | Stored encrypted; not loaded by this workflow; backups stay local |
| Price source | Existing bot's fresh CoinGecko/CMC/Kraken median/outlier checks | No saved, invented or manually entered market price |
| Chain | `gnoland-1`, `https://rpc.gno.land:443` | Checked before every planning read |
| Oracle | `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/oracle/v1` | No deployment claimed; planner refuses absent/inert dependencies |

The configured signer addresses are:

1. `imara-mainnet-attester-1`: `g1nvjgkpzak2kuc732zehp9zs9jczc288q9lprur`
2. `imara-mainnet-attester-2`: `g1wtew5qxgqzt99qspldctzlk4y8mkmzv9dla677`
3. `imara-mainnet-attester-3`: `g16zdeexk6qhtc5vp9vuwh5sjyx6nlw8l7ckgal5`

These are not Onyx attesters and do not include imara-dev. No private key belongs
in Cloudflare. A future separate Worker may use a repository-scoped Actions PAT;
the currently deployed Onyx Worker is unchanged except its authorized cutoff.

The prepared oracle counts the median of three fresh posts, or the integer
midpoint of two; quorum is **2 of 3**, with a 900-block freshness bound. Addresses
and quorum are constants, with no membership setter. The planner checks all
three exact math/oracle/protocol paths are live, verifies the configured
membership, reads each signer's own sample, and applies the existing
450-block/0.5% posting decision against fresh market consensus. It prints exact
proposed commands and their digest, with 20M gas, 0.025 GNOT gas fee and 0.1 GNOT
maximum storage deposit per proposed post. These are proposed caps, not a claim
about mainnet fees actually paid.

**Strict approval boundary:** enabling flags or a cron dispatch must not sign.
The user must first see the exact current commands, gas and maximum deposit and
type yes before each mainnet transaction. No signing step is wired into the
prepared workflow. Autonomous mainnet spending would require a separately
approved change to that per-transaction rule; it is not implied here. The three
Secrets are reserved for that later reviewed integration, not consumed now.

Both prepared trigger layers retain the exclusive December 22 00:00 UTC cutoff.
Onyx's existing workflow is the one that continues posting without a laptop.
See [the design](../docs/DESIGN.md) and [judging evidence](../evidence/judging-readiness/README.md).
