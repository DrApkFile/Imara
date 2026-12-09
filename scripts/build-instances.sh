#!/usr/bin/env bash
# Write a fresh demo instance; never overwrite the already deployed demo path.
# Portable (no GNU-only sed/grep flags).
set -euo pipefail
src=gno/r/imara/v2
instance="${1:-demo3}"
case "$instance" in demo3) ;; *) echo "expected demo3" >&2; exit 1;; esac
dst="gno/r/imara/$instance"
rm -rf "$dst" && cp -r "$src" "$dst"
# Gno requires the package name to match the final non-version path element.
for source_file in "$dst"/*.gno; do
  sed "s/^package imara$/package $instance/" "$source_file" > "$source_file.tmp"
  mv "$source_file.tmp" "$source_file"
done
cat > "$dst/config.gno" <<GNO
package $instance

// Demo instance: price comes from a deployer-set DemoFeed. Every page says DEMO.
const (
	InstanceKind  = "demo"
	ClarionSymbol = "GNOT/USD"
)
GNO
modline=$(head -n1 "$src/gnomod.toml")
case "$modline" in *"/imara/v2\"") ;; *) echo "unexpected module line: $modline" >&2; exit 1;; esac
{ echo "${modline%/imara/v2\"}/imara/$instance\""; tail -n +2 "$src/gnomod.toml"; } > "$dst/gnomod.toml"
echo "demo instance written to $dst"
