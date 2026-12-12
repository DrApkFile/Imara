#!/usr/bin/env bash
# Local-node rehearsal of the mainnet deploy order, as run on 2026-12-12.
# LOCAL ONLY: every transaction goes to 127.0.0.1:26657, chain rehearsal-local.
# No mainnet or Onyx key, RPC or transaction is involved.
#
# Prerequisites (see evidence/local-rehearsal/README.md):
#  - gno v1.8.1 (commit 296f29ac) gnoland + gnokey on PATH
#  - throwaway keybase at $IMARA_LOCAL_KEYS with keys rh-dev, rh-att1..3,
#    rh-approver, rh-borrower2, rh-liquidator, funded in the local genesis
#  - genesis vm params set to mainnet's, with code_submission_policy "inert"
#    and pkg_approvers = [rh-approver]
#  - $PKGS holding copies of gno/p/imara/mathx, gno/r/imara/oracle and
#    gno/r/imara/mainnet with the deployer and attester addresses replaced by
#    the local keys' (same length; no other change)
set -euo pipefail
: "${IMARA_LOCAL_KEYS:?}" "${IMARA_LOCAL_PW:?}" "${IMARA_LOCAL_EVIDENCE:?}" "${PKGS:?}"
HERE=$(cd "$(dirname "$0")" && pwd); S="$HERE/run_step.py"; Q="$HERE/qeval.py"
D=$(gnokey list -home "$IMARA_LOCAL_KEYS" | grep ' rh-dev ' | grep -o 'g1[a-z0-9]\{38\}' | head -1)
B=gno.land/r/$D/imara; P=$B/v2; M=gno.land/p/$D/imara/mathx/v1
height() { tail -1 "$IMARA_LOCAL_EVIDENCE/receipts.jsonl" | python3 -c 'import json,sys;print(json.load(sys.stdin)["height"])'; }

export IMARA_WATCH=rh-dev
python3 "$S" 01-addpkg-mathx rh-dev addpkg -pkgpath "$M" -pkgdir "$PKGS/p/imara/mathx" -gas-fee 25000ugnot -gas-wanted 20000000 -max-deposit 2000000ugnot
python3 "$S" 02-enable-mathx rh-approver enablepkg -pkgpath "$M" -pkgdir "$PKGS/p/imara/mathx" -pkg-height "$(height)" -gas-fee 25000ugnot -gas-wanted 20000000
python3 "$S" 03-addpkg-oracle rh-dev addpkg -pkgpath "$B/oracle/v1" -pkgdir "$PKGS/r/imara/oracle" -gas-fee 25000ugnot -gas-wanted 20000000 -max-deposit 2000000ugnot
python3 "$S" 04-enable-oracle rh-approver enablepkg -pkgpath "$B/oracle/v1" -pkgdir "$PKGS/r/imara/oracle" -pkg-height "$(height)" -gas-fee 25000ugnot -gas-wanted 20000000
# As committed (gnomod.toml still has [[replace]]): the chain refuses it.
python3 "$S" 05-addpkg-protocol-as-committed rh-dev addpkg -pkgpath "$P" -pkgdir "$PKGS/r/imara/mainnet" -gas-fee 250000ugnot -gas-wanted 200000000 -max-deposit 20000000ugnot || true
python3 "$HERE/../mainnet/stage-deploy.py" "$PKGS/r/imara/mainnet" "$PKGS/r/imara/mainnet-staged"
python3 "$S" 06-addpkg-protocol-staged rh-dev addpkg -pkgpath "$P" -pkgdir "$PKGS/r/imara/mainnet-staged" -gas-fee 250000ugnot -gas-wanted 200000000 -max-deposit 20000000ugnot
python3 "$S" 07-enable-protocol rh-approver enablepkg -pkgpath "$P" -pkgdir "$PKGS/r/imara/mainnet-staged" -pkg-height "$(height)" -gas-fee 250000ugnot -gas-wanted 200000000
export IMARA_WATCH=

# Local test prices (8 decimals), modelled on the last recorded market median; NOT live quotes.
post() { python3 "$S" "$1" "$2" call -pkgpath "$B/oracle/v1" -func Submit -args GNOT/USD -args "$3" -gas-fee 25000ugnot -gas-wanted 20000000 -max-deposit 100000ugnot; }
post 08-oracle-first-post-att1 rh-att1 4358165
post 09-oracle-first-post-att2 rh-att2 4357900
post 10-oracle-first-post-att3 rh-att3 4358400

C=(-gas-fee 37500ugnot -gas-wanted 30000000 -max-deposit 2000000ugnot)
python3 "$S" 11-open-trove rh-dev call -pkgpath "$P" -func OpenTrove -args 2000000 -send 100000000ugnot "${C[@]}"
python3 "$S" 12-add-coll rh-dev call -pkgpath "$P" -func AddColl -send 1000000ugnot "${C[@]}"
python3 "$S" 13-sp-deposit rh-dev call -pkgpath "$P" -func DepositSP -args 500000 "${C[@]}"
python3 "$S" 14-savings-deposit rh-dev call -pkgpath "$P" -func DepositSavings -args 500000 "${C[@]}"
SH=$(python3 "$Q" "$P" "SavingsSharesOf(address(\"$D\"))" | grep -o '[0-9]\+' | head -1)
python3 "$S" 15-savings-withdraw rh-dev call -pkgpath "$P" -func WithdrawSavings -args "$SH" "${C[@]}"
python3 "$S" 16-redeem rh-dev call -pkgpath "$P" -func Redeem -args 10000 -args 100 "${C[@]}"
python3 "$S" 17-open-trove-borrower2 rh-borrower2 call -pkgpath "$P" -func OpenTrove -args 2300000 -send 100000000ugnot "${C[@]}"
post 18-oracle-overwrite-att1 rh-att1 4100000
post 19-oracle-overwrite-att2 rh-att2 4099800
post 20-oracle-overwrite-att3 rh-att3 4100300
B2=$(gnokey list -home "$IMARA_LOCAL_KEYS" | grep ' rh-borrower2 ' | grep -o 'g1[a-z0-9]\{38\}' | head -1)
python3 "$S" 21-liquidate-borrower2 rh-liquidator call -pkgpath "$P" -func Liquidate -args "$B2" "${C[@]}"
python3 "$S" 22-claim-sp-gains rh-dev call -pkgpath "$P" -func ClaimSPGains "${C[@]}"
python3 "$HERE/summarize.py" "$IMARA_LOCAL_EVIDENCE"
