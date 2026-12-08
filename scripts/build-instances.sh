#!/usr/bin/env bash
# Write the demo instance from the live source. Only config.gno and gnomod.toml differ.
# Portable (no GNU-only sed/grep flags).
set -euo pipefail
src=gno/r/imara/v1
dst=gno/r/imara/demo
rm -rf "$dst" && cp -r "$src" "$dst"
cat > "$dst/config.gno" <<'GNO'
package imara

// Demo instance: price comes from a deployer-set DemoFeed. Every page says DEMO.
const (
	InstanceKind  = "demo"
	ClarionSymbol = "GNOT/USD"
)
GNO
modline=$(head -n1 "$src/gnomod.toml")
case "$modline" in *"/imara/v1\"") ;; *) echo "unexpected module line: $modline" >&2; exit 1;; esac
{ echo "${modline%/imara/v1\"}/imara/demo\""; tail -n +2 "$src/gnomod.toml"; } > "$dst/gnomod.toml"
echo "demo instance written to $dst"
