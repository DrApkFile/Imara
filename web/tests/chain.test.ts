import { afterEach, expect, it, vi } from "vitest";
import {
  confirmTransaction,
  field,
  hashHex,
  ints,
  parseParams,
  parseTroves,
  query,
  validAddress,
  transactionLink,
} from "../src/chain";
import { config } from "../src/config";
afterEach(() => vi.unstubAllGlobals());
it("parses Gno tuple and struct scalar encodings without Number precision loss", () => {
  expect(
    ints("(struct{(133633646 uint64),(2510000 uint64)} realm.Trove)"),
  ).toEqual([133633646n, 2510000n]);
  expect(ints("(9223372036854775807 uint64)")).toEqual([9223372036854775807n]);
  expect(validAddress(config.deployer)).toBe(true);
  expect(validAddress('g1");Bad()')).toBe(false);
});
it("decodes RPC ResponseBase Data and rejects all chain errors", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValue({
        ok: true,
        json: async () => ({
          result: {
            response: { ResponseBase: { Data: btoa("hello"), Error: null } },
          },
        }),
      }),
  );
  expect(await query("vm/qrender", "path:")).toBe("hello");
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValue({
        ok: true,
        json: async () => ({
          result: {
            response: {
              ResponseBase: {
                Data: btoa("ignored"),
                Error: { message: "no realm" },
                Log: "not active",
              },
            },
          },
        }),
      }),
  );
  await expect(query("vm/qrender", "path:")).rejects.toThrow("not active");
});
it("rejects missing fields rather than using fallback parameters", () => {
  expect(() => field("Nothing", "price:")).toThrow();
  expect(() => parseParams("")).toThrow();
  expect(() => parseTroves("bad ledger")).toThrow();
});
it("keeps index order from rendered effective troves", () => {
  const rows =
    "## Troves (ascending NICR)\n| [g1aaa](:trove/g1aaa) | 100000000 | 50750000 |\n| [g1bbb](:trove/g1bbb) | 1000000000 | 302000000 |";
  expect(parseTroves(rows)).toEqual([
    { owner: "g1aaa", collateral: 100000000n, debt: 50750000n },
    { owner: "g1bbb", collateral: 1000000000n, debt: 302000000n },
  ]);
});
it("normalizes the real live open hash and detects reverted inclusion", async () => {
  const hash = "o+YBf1zk23Rau5lH40xpSHYR05D0qhs4JpoUekXrj3A=";
  expect(transactionLink(hash)).toContain("&chainId=onyx-1");
  expect(hashHex(hash)).toHaveLength(64);
  expect(hashHex(hashHex(hash))).toBe(hashHex(hash));
  expect(() => hashHex("bad")).toThrow();
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValue({
        ok: true,
        json: async () => ({
          result: {
            height: "1733503",
            tx_result: {
              ResponseBase: {
                Error: { message: "revert" },
                Log: "ERR_ORACLE_UNAVAILABLE",
              },
            },
          },
        }),
      }),
  );
  await expect(confirmTransaction(hash)).rejects.toThrow(
    "ERR_ORACLE_UNAVAILABLE",
  );
});
