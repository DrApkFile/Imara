package imara

import (
	"chain"

	"gno.land/p/nt/avl/v0"
)

const SavingsVirtualOffset uint64 = 1000000

var savingsShares avl.Tree
var totalSavingsShares uint64

func SavingsAssets() uint64 { return BalanceOf(savingsAddress) }
func SavingsShares() uint64 { return totalSavingsShares }
func SavingsSharesOf(who address) uint64 {
	v := savingsShares.Get(string(who))
	if v == nil {
		return 0
	}
	return v.(uint64)
}

func sharesForDeposit(amount, assets, shares uint64) uint64 {
	return mulDiv(amount, addUint(shares, SavingsVirtualOffset), addUint(assets, SavingsVirtualOffset))
}

func assetsForShares(amount, assets, shares uint64) uint64 {
	return mulDiv(amount, addUint(assets, SavingsVirtualOffset), addUint(shares, SavingsVirtualOffset))
}

func setSavingsShares(who address, shares uint64) {
	if shares == 0 {
		savingsShares.Remove(string(who))
		return
	}
	savingsShares.Set(string(who), shares)
}

func DepositSavings(cur realm, amount uint64) uint64 {
	noSend(cur)
	positive(amount)
	who := cur.Previous().Address()
	requireIMD(who, amount)
	assets := SavingsAssets()
	shares := sharesForDeposit(amount, assets, totalSavingsShares)
	if shares == 0 {
		panic(ErrAmountZero)
	}
	next := add(SavingsSharesOf(who), shares)
	total := add(totalSavingsShares, shares)
	add(assets, amount)
	setSavingsShares(who, next)
	totalSavingsShares = total
	moveIMD(who, savingsAddress, amount)
	chain.Emit("savings_deposit", "owner", string(who), "assets", u(amount), "shares", u(shares), "total_assets", u(SavingsAssets()), "total_shares", u(totalSavingsShares))
	return shares
}

// The argument is sIMD shares, not assets. Both conversions round down in
// the vault's favour. ERR_INSUFFICIENT_IMD also denotes insufficient shares.
func WithdrawSavings(cur realm, shares uint64) uint64 {
	noSend(cur)
	positive(shares)
	who := cur.Previous().Address()
	owned := SavingsSharesOf(who)
	if shares > owned {
		panic(ErrInsufficientIMD)
	}
	assets := assetsForShares(shares, SavingsAssets(), totalSavingsShares)
	if assets > SavingsAssets() {
		panic(ErrMath)
	}
	setSavingsShares(who, owned-shares)
	totalSavingsShares -= shares
	moveIMD(savingsAddress, who, assets)
	chain.Emit("savings_withdraw", "owner", string(who), "assets", u(assets), "shares", u(shares), "total_assets", u(SavingsAssets()), "total_shares", u(totalSavingsShares))
	return assets
}
