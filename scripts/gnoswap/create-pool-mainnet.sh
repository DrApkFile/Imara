#!/usr/bin/env bash
set -euo pipefail
# Mainnet is permanently pinned in mainnet.py. Default invocation only plans.
# --execute STEP prints one exact gnokey command, amounts, gas and max deposit,
# then requires a literal yes from /dev/tty before calling gnokey.
# Imara: gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2.IMD
# Counterasset: gno.land/r/gnoland/wugnot.wugnot; pool: gno.land/r/gnoswap/pool
exec python3 "$(dirname "${BASH_SOURCE[0]}")/mainnet.py" "$@"
