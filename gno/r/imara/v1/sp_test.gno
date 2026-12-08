package imara

import (
	"chain"
	"chain/banker"
	"testing"
)

func assertCustody(t *testing.T) {
	bank := uint64(banker.NewReadonlyBanker().GetCoin(realmAddress, "ugnot"))
	if bank != totalCollateral+spCollateral+protocolDust+totalSurplus {
		t.Fatalf("INV-2 custody: bank %d coll %d SP %d dust %d", bank, totalCollateral, spCollateral, protocolDust)
	}
	if BalanceOf(spAddress) != spTotal {
		t.Fatal("SP IMD custody mismatch")
	}
	var deposits, gains uint64
	for i := 0; i < spDepositors.Size(); i++ {
		key, _ := spDepositors.GetByIndex(i)
		deposits += SPDepositOf(address(key))
		gains += SPGainOf(address(key))
	}
	if deposits > spTotal || gains > spCollateral {
		t.Fatal("depositor entitlements exceed pool custody")
	}
	assertCore(t)
}

func TestT02_liquidation_pays_SP_GNOT_bonus_and_burns_Q1_reserve(cur realm, t *testing.T) {
	fixture(cross(cur))
	testing.SetRealm(testing.NewUserRealm(alice))
	fundNative(10000000000)
	OpenTrove(cross(cur), 1000000000)
	testing.SetOriginSend(chain.Coins{})
	Transfer(cross(cur), carol, 50000000)
	DepositSP(cross(cur), 50000000)
	testing.SetRealm(testing.NewUserRealm(carol))
	DepositSP(cross(cur), 50000000)
	testing.SetRealm(testing.NewUserRealm(bob))
	fundNative(40000000)
	OpenTrove(cross(cur), 20000000)
	testing.SetOriginSend(chain.Coins{})
	priceSource = testFeed{50000000, true}
	before := banker.NewReadonlyBanker().GetCoin(bob, "ugnot")
	supply := TotalSupply()
	Liquidate(cross(cur), bob)
	if banker.NewReadonlyBanker().GetCoin(bob, "ugnot")-before != 200000 {
		t.Fatal("liquidator GNOT bonus")
	}
	if TotalSupply() != supply-22100000 || BalanceOf(reserveAddress) != LiquidationReserve {
		t.Fatal("Q1 reserve must burn with deleted debt")
	}
	if SPGainOf(alice) != 19900000 || SPGainOf(carol) != 19900000 || SPDepositOf(alice) != 39950000 {
		t.Fatal("T02 payout")
	}
	expect(t, ErrAmountZero, func() { WithdrawSP(cross(cur), 1) })
	testing.SetRealm(testing.NewUserRealm(carol))
	before = banker.NewReadonlyBanker().GetCoin(carol, "ugnot")
	if WithdrawSP(cross(cur), 50000000) != 39950000 {
		t.Fatal("withdraw exceeds compounded deposit")
	}
	if banker.NewReadonlyBanker().GetCoin(carol, "ugnot")-before != 19900000 {
		t.Fatal("withdraw did not pay GNOT gain first")
	}
	testing.SetRealm(testing.NewUserRealm(alice))
	ClaimSPGains(cross(cur))
	assertCustody(t)
}

func TestSP_epoch_depletion_preserves_gains_and_new_deposits_get_no_past_gain(cur realm, t *testing.T) {
	fixture(cross(cur))
	testing.SetRealm(testing.NewUserRealm(alice))
	fundNative(10000000000)
	OpenTrove(cross(cur), 1000000000)
	testing.SetOriginSend(chain.Coins{})
	DepositSP(cross(cur), 20100000)
	testing.SetRealm(testing.NewUserRealm(bob))
	fundNative(40000000)
	OpenTrove(cross(cur), 20000000)
	testing.SetOriginSend(chain.Coins{})
	priceSource = testFeed{50000000, true}
	Liquidate(cross(cur), bob)
	if spEpoch != 1 || spTotal != 0 || SPDepositOf(alice) != 0 || SPGainOf(alice) > 39800000 || SPGainOf(alice) < 39799999 {
		t.Fatal("epoch depletion")
	}
	testing.SetRealm(testing.NewUserRealm(alice))
	DepositSP(cross(cur), 10000000)
	if SPGainOf(alice) != 0 || SPDepositOf(alice) != 10000000 {
		t.Fatal("new snapshot inherited past gains")
	}
	priceSource = testFeed{0, false}
	WithdrawSP(cross(cur), 10000000)
	assertCustody(t)
}

func TestLiquidation_batch_preflights_coverage_is_bounded_and_frozen(cur realm, t *testing.T) {
	fixture(cross(cur))
	testing.SetRealm(testing.NewUserRealm(alice))
	fundNative(10000000000)
	OpenTrove(cross(cur), 1000000000)
	testing.SetOriginSend(chain.Coins{})
	DepositSP(cross(cur), 30000000)
	for _, who := range []address{bob, carol} {
		testing.SetRealm(testing.NewUserRealm(who))
		fundNative(40000000)
		OpenTrove(cross(cur), 20000000)
	}
	testing.SetRealm(testing.NewUserRealm(alice))
	testing.SetOriginSend(chain.Coins{})
	priceSource = testFeed{50000000, true}
	oldDebt, oldColl, oldP := totalDebt, totalCollateral, spP
	expect(t, ErrSPInsufficient, func() { LiquidateBatch(cross(cur), 2) })
	if totalDebt != oldDebt || totalCollateral != oldColl || spP != oldP {
		t.Fatal("insufficient batch mutated state")
	}
	DepositSP(cross(cur), 30000000)
	priceSource = testFeed{0, false}
	expect(t, ErrOracleUnavailable, func() { Liquidate(cross(cur), bob) })
	expect(t, ErrOracleUnavailable, func() { LiquidateBatch(cross(cur), 10) })
	priceSource = testFeed{50000000, true}
	if LiquidateBatch(cross(cur), 1000) != 2 {
		t.Fatal("batch must stop at healthy trove")
	}
	expect(t, ErrNotLiquidatable, func() { Liquidate(cross(cur), alice) })
	assertCustody(t)
}

func TestSP_pure_scale_rescaling_keeps_remainders_and_old_epoch_is_zero(t *testing.T) {
	p, scales := offsetProduct(spPrecision, 1000000000000, 999999999999)
	if scales != 1 || p != 1000000000000000 {
		t.Fatal("scale rescale")
	}
	s := spSnapshot{1000000000000, spPrecision, 0, 0, 0}
	if compounded(s, p, 0, 1) != 1 || compounded(s, p, 1, 0) != 0 {
		t.Fatal("scaled principal or epoch")
	}
	p, scales = offsetProduct(1000000001, 9000000000000000000, 8999999999999999999)
	if scales != 3 || p != 111111111222222222 {
		t.Fatalf("extreme exact scale: %d %d", p, scales)
	}
	// Intermediate a*b/d is larger than uint64; final result is representable.
	if mulDivScaled(9000000000000000000, spPrecision, 1000000000, spPrecision) != 9000000000 {
		t.Fatal("scaled division overflow")
	}
}

// Reference state recomputes each user's exact pro-rata balance independently
// after each offset. It has no product, epoch, scale, or snapshot accounting.
func poolSequence(cur realm, t *testing.T) {
	fixture(cross(cur))
	testing.SetRealm(testing.NewUserRealm(alice))
	fundNative(10000000000)
	OpenTrove(cross(cur), 1000000000)
	testing.SetOriginSend(chain.Coins{})
	Transfer(cross(cur), carol, 300000000)
	users := []address{alice, carol}
	deposits := [2]uint64{0, 0}
	gains := [2]uint64{0, 0}
	paid := [2]uint64{0, 0}
	seed := uint64(73981)
	liquidations := uint64(0)
	for step := 0; step < 100; step++ {
		idx := nextRandom(&seed) % 2
		who := users[idx]
		testing.SetRealm(testing.NewUserRealm(who))
		testing.SetOriginSend(chain.Coins{})
		switch nextRandom(&seed) % 3 {
		case 0:
			amount := uint64(1000000 + nextRandom(&seed)%10000000)
			before := banker.NewReadonlyBanker().GetCoin(who, "ugnot")
			DepositSP(cross(cur), amount)
			paid[idx] += uint64(banker.NewReadonlyBanker().GetCoin(who, "ugnot") - before)
			deposits[idx] += amount
		case 1:
			if SPDepositOf(who) > 1000000 {
				before := banker.NewReadonlyBanker().GetCoin(who, "ugnot")
				WithdrawSP(cross(cur), 1000000)
				paid[idx] += uint64(banker.NewReadonlyBanker().GetCoin(who, "ugnot") - before)
				deposits[idx] -= 1000000
			}
		case 2:
			if spTotal >= 10050000 {
				priceSource = testFeed{100000000, true}
				testing.SetRealm(testing.NewUserRealm(bob))
				fundNative(20000000)
				OpenTrove(cross(cur), 10000000)
				testing.SetOriginSend(chain.Coins{})
				priceSource = testFeed{50000000, true}
				pool := spTotal
				for j := 0; j < 2; j++ {
					gains[j] += mulDiv(deposits[j], 19900000, pool)
					deposits[j] = mulDiv(deposits[j], pool-10050000, pool)
				}
				Liquidate(cross(cur), bob)
				liquidations++
			}
		}
		for j := 0; j < 2; j++ {
			d := SPDepositOf(users[j])
			g := SPGainOf(users[j]) + paid[j]
			if distance(d, deposits[j]) > uint64(step+1) || distance(g, gains[j]) > uint64(step+1) {
				t.Fatalf("T04 step %d user %d: principal %d/%d gain %d/%d offsets %d", step, j, d, deposits[j], g, gains[j], liquidations)
			}
		}
		assertCustody(t)
	}
	t.Logf("T04: seed 73981, 100 operations, %d liquidations; tolerance <= one base unit per operation, entitlements <= custody", liquidations)
	if liquidations < 5 {
		t.Fatal("seed did not exercise offsets")
	}
}

func distance(a, b uint64) uint64 {
	if a > b {
		return a - b
	}
	return b - a
}
func TestT04_product_sum_matches_naive_seeded_model(cur realm, t *testing.T) {
	poolSequence(cross(cur), t)
}
func TestINV2_custody_after_every_seeded_pool_operation(cur realm, t *testing.T) {
	poolSequence(cross(cur), t)
}

func TestSP_real_offset_crosses_scale_and_keeps_claims_bounded(cur realm, t *testing.T) {
	fixture(cross(cur))
	testing.SetRealm(testing.NewUserRealm(alice))
	fundNative(10000000000000)
	OpenTrove(cross(cur), 2000000000000)
	testing.SetOriginSend(chain.Coins{})
	DepositSP(cross(cur), 1005000000001)
	testing.SetRealm(testing.NewUserRealm(bob))
	fundNative(2000000000000)
	OpenTrove(cross(cur), 1000000000000)
	testing.SetOriginSend(chain.Coins{})
	priceSource = testFeed{50000000, true}
	Liquidate(cross(cur), bob)
	if spScale != 1 || spTotal != 1 || SPDepositOf(alice) > 1 {
		t.Fatal("real scale offset")
	}
	assertCustody(t)
	testing.SetRealm(testing.NewUserRealm(alice))
	ClaimSPGains(cross(cur))
	assertCustody(t)
}

func TestLiquidateBatch_never_touches_more_than_ten_troves(cur realm, t *testing.T) {
	fixture(cross(cur))
	testing.SetRealm(testing.NewUserRealm(alice))
	fundNative(10000000000)
	OpenTrove(cross(cur), 1000000000)
	testing.SetOriginSend(chain.Coins{})
	DepositSP(cross(cur), 500000000)
	for i := 0; i < 11; i++ {
		who := chain.PackageAddress("gno.land/r/test/batch/" + u(uint64(i)))
		testing.SetRealm(testing.NewUserRealm(who))
		fundNative(40000000)
		OpenTrove(cross(cur), 20000000)
	}
	testing.SetRealm(testing.NewUserRealm(alice))
	testing.SetOriginSend(chain.Coins{})
	priceSource = testFeed{50000000, true}
	if LiquidateBatch(cross(cur), 100) != 10 || troves.Size() != 2 {
		t.Fatal("batch bound")
	}
	assertCustody(t)
}
