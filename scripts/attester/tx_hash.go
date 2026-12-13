// Verify a public signed Onyx document and compute its hash before broadcast.
package main

import (
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"strconv"

	_ "github.com/gnolang/gno/gno.land/pkg/sdk/vm"
	"github.com/gnolang/gno/tm2/pkg/amino"
	_ "github.com/gnolang/gno/tm2/pkg/sdk/bank"
	"github.com/gnolang/gno/tm2/pkg/std"
)

func main() {
	if len(os.Args) < 4 || len(os.Args) > 5 {
		panic("document account-number sequence [binary]")
	}
	data, err := os.ReadFile(os.Args[1])
	if err != nil {
		panic(err)
	}
	var tx std.Tx
	if len(os.Args) == 5 && os.Args[4] == "binary" {
		err = amino.Unmarshal(data, &tx)
	} else {
		err = amino.UnmarshalJSON(data, &tx)
	}
	if err != nil {
		panic(err)
	}
	number, err := strconv.ParseUint(os.Args[2], 10, 64)
	if err != nil {
		panic(err)
	}
	sequence, err := strconv.ParseUint(os.Args[3], 10, 64)
	if err != nil {
		panic(err)
	}
	if len(tx.Msgs) != 1 || len(tx.Signatures) != 1 || len(tx.GetSigners()) != 1 {
		panic("expected one message and signer")
	}
	sign, err := tx.GetSignBytes("onyx-1", number, sequence)
	if err != nil {
		panic(err)
	}
	sig := tx.Signatures[0]
	if sig.PubKey == nil || sig.PubKey.Address() != tx.GetSigners()[0] || !sig.PubKey.VerifyBytes(sign, sig.Signature) {
		panic("signature does not match Onyx account and sequence")
	}
	raw, err := amino.Marshal(tx)
	if err != nil {
		panic(err)
	}
	sum := sha256.Sum256(raw)
	report := map[string]interface{}{"chain": "onyx-1", "account_number": number, "account_sequence": sequence,
		"signer": tx.GetSigners()[0].String(), "hash_base64": base64.StdEncoding.EncodeToString(sum[:]), "hash_hex": hex.EncodeToString(sum[:]), "signature_verified": true}
	output, err := json.Marshal(report)
	if err != nil {
		panic(err)
	}
	fmt.Println(string(output))
}
