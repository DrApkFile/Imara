package imara

import "chain/banker"

// Native bank transfers can arrive without invoking any realm function. The
// dust view includes these unsolicited transfers; they never become user credit.
func NativeCustody() (bank, assigned, dust uint64) {
	bank = uint64(banker.NewReadonlyBanker().GetCoin(realmAddress, "ugnot"))
	assigned = add(add(totalCollateral, spCollateral), totalSurplus)
	if bank < assigned || bank-assigned < protocolDust {
		panic(ErrMath)
	}
	return bank, assigned, bank - assigned
}
