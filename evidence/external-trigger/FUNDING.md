# Onyx funding ceiling — proposal only, no transfer

Last verified balances at 12:08 UTC:140.704800 /140.704200 /139.898800 GNOT.
The135 GNOT/key/day ceiling covers only about1.04 days at that extreme; it does not guarantee funding to December 16. Stable-price skips spend zero, so this is not an expected daily bill.

To cover the remaining4.035764 primary days at that ceiling: add 405 / 405 / 405 GNOT respectively. Source would be imara-dev, after a separate faucet top-up; current deployer funds cannot cover this while retaining100 GNOT and the rehearsal budget. Re-query every balance and active RPC state before proposing execution. No funds moved by this plan.

Exact proposed Onyx transfers (2M gas,0.0025 GNOT fee each; no storage field for MsgSend):

```sh
gnokey maketx send -to g1ad2t233d3gqs063zq0l8ktuvz5yu3ccuz7kjdk -send 405000000ugnot -gas-wanted 2000000 -gas-fee 2500ugnot -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev
gnokey maketx send -to g10z3eszwh5f6plc36fs4qqadv9e98vxlyx7zgun -send 405000000ugnot -gas-wanted 2000000 -gas-fee 2500ugnot -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev
gnokey maketx send -to g1ykut7qhdk6v5jf8ze9rn6hp3v8qmdpll8xfz2p -send 405000000ugnot -gas-wanted 2000000 -gas-fee 2500ugnot -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev
```

The separate December 17–18 fallback window is36 hours:202.5 GNOT/key at the full ceiling. Recalculate then, do not pre-spend its allowance now. Mainnet balances and its oracle are separate.
