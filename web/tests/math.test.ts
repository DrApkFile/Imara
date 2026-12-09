import { describe, it, expect } from "vitest";
import vectors from "./contract-vectors.json";
import {
  add,
  assetsForShares,
  borrowDebt,
  fee,
  fmt,
  liquidationPrice,
  MAX,
  minCollateral,
  minimumBorrow,
  mulDiv,
  ratio,
  redemption,
  sharesForDeposit,
  U64,
  units,
} from "../src/math";
const p = {
  mcr: 15000n,
  borrowFee: 50n,
  redeemFee: 50n,
  reserve: 500000n,
  minDebt: 2000000n,
};
describe("Exact mirrors of Gno shared vectors (seed 62419)", () => {
  for (const [kind, rows] of Object.entries(vectors))
    for (const [i, row] of rows.entries())
      it(kind + " vector " + i, () => {
        const [a, b, c, result] = row.map(BigInt);
        const actual =
          kind === "mulDiv"
            ? mulDiv(a, b, c)
            : kind === "mulDivUp"
              ? mulDiv(a, b, c, true)
              : kind === "ratio"
                ? ratio(a, b, c)
                : kind === "sharesForDeposit"
                  ? sharesForDeposit(a, b, c)
                  : assetsForShares(a, b, c);
        expect(actual).toBe(result);
      });
});
it("R6 borrow debt includes rounded fee and reserve", () => {
  expect(borrowDebt(2000000n, p)).toBe(2510000n);
  expect(fee(1n, 50n)).toBe(1n);
});
it("rejects negative, overflow, zero divisor and precision loss", () => {
  expect(() => mulDiv(U64, 2n, 1n)).toThrow("ERR_MATH");
  expect(() => mulDiv(-1n, 1n, 1n)).toThrow();
  expect(() => mulDiv(1n, 1n, 0n)).toThrow();
  expect(() => add(MAX, 1n)).toThrow();
  expect(units("1.0000001")).toBeNull();
  expect(units("NaN")).toBeNull();
  expect(units("-1")).toBeNull();
  expect(units("1e6")).toBeNull();
  expect(units("1.000001")).toBe(1000001n);
});
it("minimum collateral and liquidation threshold preserve both floors", () => {
  const debt = 2510000n,
    price = 3756539n;
  const coll = minCollateral(debt, price, p.mcr);
  expect(ratio(coll, debt, price)).toBeGreaterThanOrEqual(p.mcr);
  expect(ratio(coll - 1n, debt, price)).toBeLessThan(p.mcr);
  const threshold = liquidationPrice(coll, debt, p.mcr)!;
  expect(ratio(coll, debt, threshold)).toBeGreaterThanOrEqual(p.mcr);
  expect(ratio(coll, debt, threshold - 1n)).toBeLessThan(p.mcr);
  const borrowed = minimumBorrow(p);
  expect(borrowed + fee(borrowed, p.borrowFee)).toBeGreaterThanOrEqual(
    p.minDebt,
  );
  expect(borrowed - 1n + fee(borrowed - 1n, p.borrowFee)).toBeLessThan(
    p.minDebt,
  );
});
const troves = [
  { owner: "bob", collateral: 100000000n, debt: 50750000n },
  { owner: "alice", collateral: 1000000000n, debt: 302000000n },
];
it("redemption rounds gross per trove and charges one ceil fee", () => {
  const r = redemption(
    20000000n,
    100000000n,
    p,
    troves,
    1100000000n,
    352750000n,
  );
  expect(r.actual).toBe(20000000n);
  expect(r.payout).toBe(19900000n);
  expect(r.steps[0].owner).toBe("bob");
});
it("redemption stops before dust and fully closes only within budget", () => {
  expect(
    redemption(49000000n, 100000000n, p, troves, 1100000000n, 352750000n)
      .actual,
  ).toBe(0n);
  const full = redemption(
    50250000n,
    100000000n,
    p,
    troves,
    1100000000n,
    352750000n,
  );
  expect(full.actual).toBe(50250000n);
  expect(full.steps[0].full).toBe(true);
});
it("redemption enforces TCR and skips troves below MCR", () => {
  expect(() =>
    redemption(1n, 1000000n, p, troves, 1100000000n, 352750000n),
  ).toThrow("ERR_TCR_BELOW_MCR");
  const r = redemption(1000000n, 50000000n, p, troves, 1100000000n, 352750000n);
  expect(r.steps[0].owner).toBe("alice");
});
it("redemption inspects at most 20 index positions, including skipped ones", () => {
  const many = Array.from({ length: 21 }, (_, i) => ({
    owner: String(i),
    collateral: 5000000n,
    debt: 2510000n,
  }));
  expect(
    redemption(100000000n, 100000000n, p, many, 105000000n, 52710000n).steps,
  ).toHaveLength(20);
});

it("displays every payable micro unit and every oracle price digit", () => {
  expect(fmt(1n)).toBe("0.000001");
  expect(fmt(2010002n)).toBe("2.010002");
  expect(fmt(fee(1n, 50n))).toBe("0.000001");
  expect(fmt(2817404n, 8)).toBe("0.02817404");
  expect(fmt(null)).toBe("—");
});
