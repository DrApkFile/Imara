#!/usr/bin/env bash
# Replace the DEPLOYER_ADDR placeholder in every gnomod.toml and import path.
# Usage: scripts/set-address.sh g1yourdeployeraddress
set -euo pipefail
addr="${1:?usage: set-address.sh <g1address>}"
[[ "$addr" =~ ^g1[0-9a-z]{38}$ ]] || { echo "not a g1 address: $addr" >&2; exit 1; }
grep -rl "DEPLOYER_ADDR" gno scripts web 2>/dev/null | grep -v set-address.sh | while read -r f; do
  sed -i.bak "s/DEPLOYER_ADDR/$addr/g" "$f" && rm -f "$f.bak"
done
echo "deployer address set to $addr"
