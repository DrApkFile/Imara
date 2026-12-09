#!/usr/bin/env bash
# PROPOSAL ONLY. Do not execute without fresh balances, a 500 GNOT faucet
# top-up to imara-dev, and the user's explicit confirmation.
# Each signing command prompts locally. Never put a passphrase in argv.
set -euo pipefail
rpc=https://rpc.onyx.testnets.gno.land:443
# Expected dev balance after faucet: 660316400ugnot.
# Dev -> attester 1: 519.352 GNOT, plus .025 fee; dev retains 140.9394.
gnokey maketx send -to g1ad2t233d3gqs063zq0l8ktuvz5yu3ccuz7kjdk \
  -send 519352000ugnot -gas-fee 25000ugnot -gas-wanted 20000000 \
  -chainid onyx-1 -remote "$rpc" -broadcast imara-dev
# Attester 1 -> 2: 242.0618 GNOT; attester 2 reaches 250 GNOT.
gnokey maketx send -to g10z3eszwh5f6plc36fs4qqadv9e98vxlyx7zgun \
  -send 242061800ugnot -gas-fee 25000ugnot -gas-wanted 20000000 \
  -chainid onyx-1 -remote "$rpc" -broadcast imara-attester-1
# Attester 1 -> 3: 242.1661 GNOT; attesters 1 and 3 each reach 250 GNOT.
gnokey maketx send -to g1ykut7qhdk6v5jf8ze9rn6hp3v8qmdpll8xfz2p \
  -send 242166100ugnot -gas-fee 25000ugnot -gas-wanted 20000000 \
  -chainid onyx-1 -remote "$rpc" -broadcast imara-attester-1
