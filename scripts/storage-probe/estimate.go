// Run from the installed Gno source checkout:
// go run /path/to/imara/scripts/storage-probe/estimate.go /path/to/imara /path/to/gno
// Reads initialization storage deltas in a fresh in-memory store. No node or broadcast.
package main

import (
	"encoding/json"
	"io"
	"os"

	"github.com/gnolang/gno/gnovm/pkg/packages"
	"github.com/gnolang/gno/gnovm/pkg/test"
)

func main() {
	if len(os.Args) != 3 {
		panic("usage: estimate.go PROJECT GNOROOT")
	}
	if err := os.Chdir(os.Args[1]); err != nil {
		panic(err)
	}
	pkgs, err := packages.Load(packages.LoadConfig{Deps: true, GnoRoot: os.Args[2], Out: os.Stderr}, "./gno/r/imara/v1")
	if err != nil {
		panic(err)
	}
	_, store := test.TestStore(os.Args[2], io.Discard, pkgs)
	for _, pkg := range pkgs {
		if len(pkg.Match) == 0 {
			continue
		}
		store.GetPackage(pkg.ImportPath, true)
		realm := store.GetPackageRealm(pkg.ImportPath)
		if realm == nil {
			panic("missing realm: " + pkg.ImportPath)
		}
		if err := json.NewEncoder(os.Stdout).Encode(map[string]any{
			"realm":                                 pkg.ImportPath,
			"initialized_storage_bytes":             store.RealmStorageDiffs()[pkg.ImportPath],
			"keeper_storage_counter_before_charges": realm.Storage,
			"method":                                "local Gno test store, production files only; fresh initialization RealmStorageDiffs, before keeper charges",
			"on_chain_deployment":                   false,
		}); err != nil {
			panic(err)
		}
	}
}
