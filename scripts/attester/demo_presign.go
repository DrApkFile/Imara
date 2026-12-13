// Local-only creation of bounded, fixed Onyx Demo signatures. No broadcasts.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"os"
	"strconv"
	"strings"

	"github.com/gnolang/gno/gno.land/pkg/sdk/vm"
	"github.com/gnolang/gno/tm2/pkg/amino"
	"github.com/gnolang/gno/tm2/pkg/crypto/keys"
	"github.com/gnolang/gno/tm2/pkg/std"
)

func main() {
	if os.Getenv("GITHUB_ACTIONS") == "true" || len(os.Args) != 6 {
		panic("local only: keybase output account-number start-sequence count")
	}
	number, err := strconv.ParseUint(os.Args[3], 10, 64)
	if err != nil {
		panic("invalid account number")
	}
	start, err := strconv.ParseUint(os.Args[4], 10, 64)
	if err != nil {
		panic("invalid sequence")
	}
	count, err := strconv.ParseUint(os.Args[5], 10, 64)
	if err != nil || count < 1 || count > 1000 || start > ^uint64(0)-count {
		panic("invalid count")
	}
	kb, err := keys.NewKeyBaseFromDir(os.Args[1])
	if err != nil {
		panic("cannot open local keybase")
	}
	defer kb.CloseDB()
	info, err := kb.GetByName("imara-dev")
	if err != nil || info.GetAddress().String() != "g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh" {
		panic("unexpected local signer")
	}
	password, err := bufio.NewReader(os.Stdin).ReadString('\n')
	if err != nil {
		panic("private stdin required")
	}
	// The decrypted key exists only in this local process's memory. It is never
	// serialized, written to disk, printed or sent to a hosted runner.
	private, err := kb.ExportPrivKey("imara-dev", strings.TrimSpace(password))
	if err != nil {
		panic("local key unlock failed")
	}
	rows := make([]json.RawMessage, 0, count)
	for sequence := start; sequence < start+count; sequence++ {
		tx := std.Tx{Msgs: []std.Msg{vm.MsgCall{
			Caller:     info.GetAddress(),
			MaxDeposit: std.NewCoins(std.NewCoin("ugnot", 10000)),
			PkgPath:    "gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/demo3",
			Func:       "SetDemoPrice", Args: []string{"100000000"},
		}}, Fee: std.NewFee(20000000, std.NewCoin("ugnot", 25000))}
		bytes, err := tx.GetSignBytes("onyx-1", number, sequence)
		if err != nil {
			panic("cannot construct Onyx sign bytes")
		}
		signature, err := private.Sign(bytes)
		if err != nil || !private.PubKey().VerifyBytes(bytes, signature) {
			panic("signature verification failed")
		}
		tx.Signatures = []std.Signature{{PubKey: private.PubKey(), Signature: signature}}
		encoded, err := amino.MarshalJSON(tx)
		if err != nil {
			panic("cannot encode signed Demo call")
		}
		rows = append(rows, encoded)
	}
	output, err := os.OpenFile(os.Args[2], os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		panic("private output must be new")
	}
	if err := json.NewEncoder(output).Encode(rows); err != nil {
		panic("cannot save signed calls")
	}
	if err := output.Sync(); err != nil {
		panic("cannot sync signed calls")
	}
	if err := output.Close(); err != nil {
		panic("cannot close signed calls")
	}
	fmt.Println("Locally signed and verified fixed Onyx Demo calls:", count)
}
