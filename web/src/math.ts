// Integer mirrors of v2. All token/native units are 1e6; prices are 1e8.
export const U64 = (1n << 64n) - 1n;
export const MAX = (1n << 63n) - 1n;
export type Params = {
  mcr: bigint;
  borrowFee: bigint;
  redeemFee: bigint;
  reserve: bigint;
  minDebt: bigint;
};
export type Trove = { owner: string; collateral: bigint; debt: bigint };
export function mulDiv(a: bigint, b: bigint, d: bigint, up = false): bigint {
  if (a < 0n || a > U64 || b < 0n || b > U64 || d <= 0n || d > U64)
    throw Error("ERR_MATH");
  const v = (a * b + (up ? d - 1n : 0n)) / d;
  if (v > U64) throw Error("ERR_MATH");
  return v;
}
export function add(a: bigint, b: bigint, limit = MAX) {
  const n = a + b;
  if (a < 0n || b < 0n || n > limit) throw Error("ERR_MATH");
  return n;
}
export function units(s: string): bigint | null {
  if (!/^\d+(\.\d{0,6})?$/.test(s.trim())) return null;
  const [w, f = ""] = s.trim().split(".");
  const n = BigInt(w) * 1000000n + BigInt(f.padEnd(6, "0"));
  return n <= MAX ? n : null;
}
export function fmt(
  n: bigint | null | undefined,
  decimals = 6,
  digits = decimals,
) {
  if (n == null) return "—";
  const unit = 10n ** BigInt(decimals);
  const w = (n / unit).toLocaleString("en-US");
  const fraction = (n % unit)
    .toString()
    .padStart(decimals, "0")
    .slice(0, digits)
    .replace(/0+$/, "");
  return w + (fraction ? "." + fraction : "");
}
export const fee = (amount: bigint, bps: bigint) =>
  mulDiv(amount, bps, 10000n, true);
export const ratio = (coll: bigint, debt: bigint, price: bigint) =>
  debt === 0n ? U64 : mulDiv(mulDiv(coll, price, 100000000n), 10000n, debt);
export const liquidationPrice = (coll: bigint, debt: bigint, mcr: bigint) =>
  coll === 0n
    ? null
    : mulDiv(mulDiv(debt, mcr, 10000n, true), 100000000n, coll, true);
export function borrowDebt(amount: bigint, p: Params) {
  return add(add(amount, fee(amount, p.borrowFee)), p.reserve);
}
export function minimumBorrow(p: Params) {
  // Smallest amount whose amount + ceil(fee) reaches minimum net debt.
  let lo = 1n,
    hi = p.minDebt;
  while (lo < hi) {
    const mid = (lo + hi) / 2n;
    if (mid + fee(mid, p.borrowFee) >= p.minDebt) hi = mid;
    else lo = mid + 1n;
  }
  return lo;
}
export const minCollateral = (debt: bigint, price: bigint, mcr: bigint) =>
  mulDiv(mulDiv(debt, mcr, 10000n, true), 100000000n, price, true);
export const sharesForDeposit = (n: bigint, assets: bigint, shares: bigint) =>
  mulDiv(n, add(shares, 1000000n, U64), add(assets, 1000000n, U64));
export const assetsForShares = (n: bigint, assets: bigint, shares: bigint) =>
  mulDiv(n, add(assets, 1000000n, U64), add(shares, 1000000n, U64));
export function redemption(
  amount: bigint,
  price: bigint,
  p: Params,
  troves: Trove[],
  totalColl: bigint,
  totalDebt: bigint,
) {
  if (price <= 0n) throw Error("ERR_ORACLE_UNAVAILABLE");
  if (ratio(totalColl, totalDebt, price) < p.mcr)
    throw Error("ERR_TCR_BELOW_MCR");
  let actual = 0n,
    gross = 0n;
  const steps: {
    owner: string;
    amount: bigint;
    collateral: bigint;
    full: boolean;
  }[] = [];
  // The supplied page must be the first 20 troves, in the chain index's order.
  for (const t of troves.slice(0, 20)) {
    if (actual >= amount) break;
    if (ratio(t.collateral, t.debt, price) < p.mcr) continue;
    const net = t.debt - p.reserve;
    const take = amount - actual < net ? amount - actual : net;
    if (take < net && net - take < p.minDebt) break;
    const coll = mulDiv(take, 100000000n, price);
    if (!coll) break;
    if (coll > t.collateral) throw Error("ERR_MATH");
    actual = add(actual, take);
    gross = add(gross, coll);
    steps.push({
      owner: t.owner,
      amount: take,
      collateral: coll,
      full: take === net,
    });
  }
  const charge = fee(gross, p.redeemFee);
  return { actual, gross, fee: charge, payout: gross - charge, steps };
}
export function attempt<T>(fn: () => T): T | null {
  try {
    return fn();
  } catch {
    return null;
  }
}
