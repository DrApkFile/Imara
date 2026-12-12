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
gas_fee="${IMARA_ONYX_GAS_FEE_UGNOT:-10000000}"
gas_wanted="${IMARA_ONYX_GAS_WANTED:-200000000}"
max_deposit="${IMARA_ONYX_MAX_DEPOSIT_UGNOT:-100000000}"
for value in "$gas_fee" "$gas_wanted" "$max_deposit"; do
  [[ "$value" =~ ^[1-9][0-9]{0,8}$ ]] || { echo "invalid Onyx deploy cap" >&2; exit 1; }
done
((gas_fee <= 10000000 && gas_wanted <= 200000000 && max_deposit <= 100000000)) || {
  echo "Onyx deploy caps cannot exceed existing defaults" >&2; exit 1;
}
placeholder="DEPLOYER""_ADDR"
[[ "$pkgpath" != *"$placeholder"* ]] || { echo "run scripts/set-address.sh first" >&2; exit 1; }
gno test "$dir"
# The chain refuses a package whose gnomod.toml keeps a [[replace]] (local test
# wiring only): "development packages are not allowed". Upload a staged copy.
deploy_dir="$dir"
if grep -q '^\[\[replace\]\]' "$dir/gnomod.toml"; then
  stage_root=$(mktemp -d); trap 'rm -rf "$stage_root"' EXIT
  deploy_dir="$stage_root/$(basename "$dir")"
  python3 "$(dirname "$0")/mainnet/stage-deploy.py" "$dir" "$deploy_dir" >/dev/null
fi
command=(gnokey maketx addpkg "${key_flags[@]}" -pkgpath "$pkgpath" -pkgdir "$deploy_dir"
  -gas-fee "${gas_fee}ugnot" -gas-wanted "$gas_wanted" -max-deposit "${max_deposit}ugnot"
  -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast "$key")
printf 'Onyx deployment command: '; printf '%q ' "${command[@]}"; printf '\n'
out=$("${command[@]}" 2>&1) || { echo "$out"; exit 1; }
echo "$out"
{ echo "## $(date -u +%FT%TZ) $pkgpath"; echo '```'; echo "$out"; echo '```'; } >> evidence/DEPLOYMENTS.md
