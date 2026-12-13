# Launch day

Follow [MAINNET_RUNBOOK.md](MAINNET_RUNBOOK.md) for the required protocol launch:
fund imara-dev, submit mathx and the oracle, wait for activation, deploy the
protocol, then verify registrations, oracle quorum and normal protocol actions.
That runbook remains authoritative for the mainnet deployment and attester budget.
Every mainnet broadcast requires the exact command, gas and maximum storage
deposit to be displayed, followed by a separate explicit yes. No mainnet
transaction was performed for the GnoSwap preparation task.

## Optional last step: IMD / wrapped GNOT on GnoSwap

Do this **after** the protocol is active, the oracle is fresh, core launch funding
is secured and at least 1 spendable IMD has been minted through ordinary borrowing.
It is optional and must not delay the protocol launch or consume attester funding.
Onyx rehearsal: [pool receipts, costs and position #31](../evidence/gnoswap/README.md).

Mainnet paths:

- IMD: `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2.IMD`
- Wrapped GNOT: `gno.land/r/gnoland/wugnot.wugnot`
- GNS: `gno.land/r/gnoswap/gns.GNS`
- Pool / router / positions: `gno.land/r/gnoswap/pool`, `gno.land/r/gnoswap/router`, `gno.land/r/gnoswap/position`
- Network: `gnoland-1`, RPC `https://rpc.gno.land:443`. Signer: local `imara-dev` only.

### Funds

The real mainnet creation fee read on 13 December is **100 GNS**, separate from
gas and storage. A real read-only mainnet exact-output quote required
**24.585840 GNOT** for 100 net GNS, including router/pool swap fees; the script
sets a 2% input cap, **25.077557 GNOT** at that quote. This is a quote, not a receipt.
Requote at launch; the script refuses failed/insufficient-liquidity quotes.

Initial liquidity plan: **1 IMD** plus about **26.070039 GNOT** at the fresh market
median used in [mainnet-plan.json](../evidence/gnoswap/mainnet-plan.json).
The native side is capped at **27 GNOT**. Wrap GNOT first: wugnot's unit is one
ugnot despite its registry decimals being zero. This is an LP initialization
ratio targeting the $1 peg, not evidence that a trade executed at $1. Use the
0.3% tier and tick range -887220 to 887220. Pool spot prices are manipulable;
they do not change Imara's protocol oracle.

Reserve **60 mainnet GNOT + 1 IMD** for this optional step if buying GNS, or
**100 GNS + 35 mainnet GNOT + 1 IMD** if GNS is already available. These are
additional to protocol/attester funding. The first budget covers the quoted
GNS acquisition cap, 27 GNOT liquidity cap and 7.62 GNOT summed gas/storage
ceilings (including allowance cleanup). Fresh balances reduce unnecessary
wrapping and GNS acquisition. Existing wugnot is reusable; liquidity remains
an owned position rather than a transaction fee. Retain native GNOT to pay gas
and storage; wrapped GNOT cannot pay those charges.

If no IMD exists yet, the 1 IMD LP budget does **not** include the trove's
collateral. The minimum 2 IMD borrow creates 2.51 IMD debt including fee/reserve;
150% MCR at the recorded market quote needs approximately 98.16 GNOT collateral,
plus its separate opening costs. Recompute from the live mainnet parameters and
oracle; do not silently add that collateral to the pool or reuse attester funds.

### Review and execute one command at a time

```sh
# Read-only current market/fee/swap plan; no key access, signing or broadcast.
scripts/gnoswap/create-pool-mainnet.sh

# Only after review and explicit authorization, run ONE step at a time:
scripts/gnoswap/create-pool-mainnet.sh --execute wrap
# Then approve-swap → swap → approve-fee → create → approve-imd → approve-lp → mint
# Finish clear-router and clear-lp to remove leftover spending allowances.
```

Each `--execute STEP` checks the exact chain, active package paths, IMD
registration, real fee and balances; create/mint also require a fresh protocol
oracle agreeing with the market within 3%. It prints the complete immutable
`gnokey` command, asset amounts, gas fee/limit and max deposit before requiring
literal **yes** from the terminal. No piped confirmation, automatic approvals,
key export, CI key access or alternate chain is supported. The mint uses
0.99 IMD minimum and 99% of the current pool's GNOT requirement for slippage
protection. Liquidity approvals go to the **pool**, which pulls both tokens;
the position realm mints the NFT and is not the spending allowance recipient.

The script retains a private pending intent after any attempted broadcast.
Do not remove it or rerun an uncertain command. Record the returned hash, then
verify it read-only before proceeding:

```sh
scripts/gnoswap/create-pool-mainnet.sh --reconcile wrap --hash '<returned hash>'
```

Reconciliation checks the included transaction bytes against the authorized
caller, realm, function, arguments, send, gas fee/limit and max deposit, as well
as its hash and successful result. A failed simulation has no included hash;
inspect the output and account state explicitly before archiving that intent.
Never treat a timeout as permission to submit again. Save all mainnet receipts
separately; no mainnet hash, cost or pool is claimed by the Onyx rehearsal.
