#!/usr/bin/env bash
# Write the demo instance from live source; rename its package to match /demo.
# Portable (no GNU-only sed/grep flags).
set -euo pipefail
src=gno/r/imara/v1
dst=gno/r/imara/demo
rm -rf "$dst" && cp -r "$src" "$dst"
# Gno requires the package name to match the final non-version path element.
for source_file in "$dst"/*.gno; do
  sed 's/^package imara$/package demo/' "$source_file" > "$source_file.tmp"
  mv "$source_file.tmp" "$source_file"
done
cat > "$dst/config.gno" <<'GNO'
package demo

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
