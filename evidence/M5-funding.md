# M5 attester funding

2026-12-09T00:40:50.040737+00:00. Onyx testnet (`onyx-1`); no mainnet funds.

Commands shown in chat before broadcasting; signing passphrase supplied through private stdin.

| Destination | Amount | Tx hash |
|---|---:|---|
| imara-attester-2 | 20 GNOT | `8vZH4+wHgob2QmtgNybBIoxUiUP5D1/o/Lbl6yh655E=` |
| imara-attester-3 | 20 GNOT | `wEw/SP47xEQ7QziW8nHvC2RyWokHBbuosiIIsXN/eew=` |

```sh
gnokey maketx send -to g10z3eszwh5f6plc36fs4qqadv9e98vxlyx7zgun -send 20000000ugnot -insecure-password-stdin -gas-fee 100000ugnot -gas-wanted 20000000 -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-attester-1
gnokey maketx send -to g1ykut7qhdk6v5jf8ze9rn6hp3v8qmdpll8xfz2p -send 20000000ugnot -insecure-password-stdin -gas-fee 100000ugnot -gas-wanted 20000000 -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-attester-1
```

Balances immediately after both confirmed transfers:

| Key | ugnot |
|---|---:|
| imara-attester-1 | 259800000 |
| imara-attester-2 | 20000000 |
| imara-attester-3 | 20000000 |

Raw commands, outputs, timestamps and balance responses: [m5/](m5/).
Gas settings: 100000ugnot fee and 20000000 gas wanted, matching earlier call spikes.

Balances after staking and the first price submission (2026-12-09T00:52 UTC):

| Key | Available ugnot | Staked ugnot |
|---|---:|---:|
| imara-attester-1 | 248851100 | 10000000 |
| imara-attester-2 | 9163600 | 10000000 |
| imara-attester-3 | 9059900 | 10000000 |

Raw balance queries are `m5/balance-after-first-attestation-*.json`.
At the configured 0.1 GNOT fee every 15 minutes, each key needs at least 9.6 GNOT/day
plus actual storage charges. Keys 2 and 3 need additional gas funding for continuous operation.
