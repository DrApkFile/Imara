// PKGPATH: gno.land/r/test/imara_storage_probe
package imara_storage_probe

import (
	imara "gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v1"
	"gno.land/r/nt/grc20reg/v0"
)

// A local-only import of the production realm. No transactions are broadcast.
// Run: gno test -v -print-runtime-metrics ./scripts/storage-probe
func main() {
	registered := grc20reg.Get(imara.RegistryKey())
	if registered == nil || registered.ID() != imara.TokenID() {
		panic("IMD registry mismatch")
	}
	if imara.TotalSupply() != 0 {
		panic("expected freshly initialized realm")
	}
}
