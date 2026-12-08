#!/usr/bin/env bash
# Deploy one package dir to Onyx. Usage: scripts/deploy-onyx.sh <dir> <keyname>
# Run `gno test <dir>` first. Records the result in evidence/DEPLOYMENTS.md.
set -euo pipefail
dir="${1:?dir}"; key="${2:?keyname}"
[[ "$dir" = /* || "$dir" = ./* ]] || dir="./$dir"
key_flags=()
if [[ "${IMARA_SPIKE_PASSWORD_STDIN:-0}" = 1 ]]; then
  key_flags=(-insecure-password-stdin)
fi
pkgpath=$(sed -n 's/^module = "\(.*\)"/\1/p' "$dir/gnomod.toml")
placeholder="DEPLOYER""_ADDR"
[[ "$pkgpath" != *"$placeholder"* ]] || { echo "run scripts/set-address.sh first" >&2; exit 1; }
gno test "$dir"
out=$(gnokey maketx addpkg "${key_flags[@]}" -pkgpath "$pkgpath" -pkgdir "$dir" \
  -gas-fee 10000000ugnot -gas-wanted 200000000 -max-deposit 100000000ugnot \
  -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast "$key" 2>&1) || { echo "$out"; exit 1; }
echo "$out"
{ echo "## $(date -u +%FT%TZ) $pkgpath"; echo '```'; echo "$out"; echo '```'; } >> evidence/DEPLOYMENTS.md
