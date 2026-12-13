import { afterEach, expect, it, vi } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { addUsage, emptyUsage, scanUsage, validateUsage, type IndexedUsageTx, type UsageReader } from "../src/usageCore";
import { UsageMetrics } from "../src/pages/Usage";
import { cachedUsage, refreshUsage, usageKey, usageRead } from "../src/usage";
import { store } from "../src/persistence";
import { config } from "../src/config";
import * as chain from "../src/chain";
const realm = config.realms.live, user = config.deployer;
const seed = () => emptyUsage("onyx-1", realm, 10);
const event = (type: string, attrs: Record<string, string>, pkg_path: string = realm) => ({
  __typename: "GnoEvent", type, pkg_path, attrs: Object.entries(attrs).map(([key, value]) => ({ key, value })),
});
function tx(height = 10, index = 0): IndexedUsageTx {
  return { hash: "tx" + height + ":" + index, index, block_height: height, success: true,
    messages: [{ value: { __typename: "MsgCall", caller: user, pkg_path: realm } }],
    response: { error: "", events: [event("trove_open", { owner: user }),
      event("Transfer", { token: realm + ".IMD.0000000", from: "", value: "2510000" }, "gno.land/p/nt/grc20/v0"),
      event("sp_deposit", { owner: user, amount: "1000000" }),
      event("redeem", { redeemer: user, requested: "5000000", redeemed: "2000000" })] } };
}
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); store(usageKey("live"), null); });
it("counts gross canonical mints, actual redemptions, cumulative deposits and distinct addresses", () => {
  const s = addUsage(seed(), [tx()]);
  expect(s).toMatchObject({ trovesOpened: 1, minted: "2510000", spDeposits: "1000000", spDepositCount: 1, redeemed: "2000000", redemptionCount: 1, users: [user] });
  expect(seed().trovesOpened).toBe(0);
});
it("excludes reverted transactions and events even when they contain successful-looking payloads", () => {
  const failed = tx(); failed.success = false;
  const error = tx(); error.response.error = "panic";
  expect(addUsage(seed(), [failed, error])).toEqual(seed());
});
it("isolates Demo, unrelated packages, counterfeit token IDs and ordinary transfers", () => {
  const t = tx(); t.messages = [];
  t.response.events = [event("trove_open", { owner: user }, config.realms.demo),
    event("Transfer", { token: config.realms.demo + ".IMD.0000000", from: "", value: "999" }, "gno.land/p/nt/grc20/v0"),
    event("Transfer", { token: realm + ".IMD.0000000", from: user, value: "999" }, "gno.land/p/nt/grc20/v0")];
  expect(addUsage(seed(), [t])).toEqual(seed());
});
it("refuses malformed amounts and duplicate event attributes rather than turning them into zero", () => {
  for (const amount of ["-1", "NaN", "1.5", ""]) {
    const t = tx(); t.response.events = [event("sp_deposit", { amount })];
    expect(() => addUsage(seed(), [t])).toThrow("amount");
  }
  const t = tx(); t.response.events = [event("sp_deposit", { amount: "1" })];
  t.response.events[0].attrs!.push({ key: "amount", value: "2" });
  expect(() => addUsage(seed(), [t])).toThrow("Duplicate");
});
it("finishes a truncated boundary block without losing or double counting transactions", async () => {
  const first = tx(10), second = tx(10, 1), queries: string[] = [];
  const read = vi.fn(async (query: string) => {
    queries.push(query);
    if (query === "{latestBlockHeight}") return { latestBlockHeight: 12 };
    if (query.includes("eq:10")) return { getTransactions: [first, second] };
    return { getTransactions: query.includes("gt:9,") ? [first] : null };
  }) as UsageReader;
  const result = await scanUsage(seed(), read);
  expect(result).toMatchObject({ trovesOpened: 2, minted: "5020000", throughHeight: 12, users: [user] });
  expect(queries.some(query => query.includes("messages:{value"))).toBe(false);
});
it("rejects missing boundary data and does not mutate a verified seed", async () => {
  const original = seed();
  const read = vi.fn(async (q: string) => q === "{latestBlockHeight}" ? { latestBlockHeight: 12 } : { getTransactions: q.includes("eq:10") ? null : [tx()] }) as UsageReader;
  await expect(scanUsage(original, read)).rejects.toThrow("boundary block is incomplete");
  expect(original).toEqual(seed());
});
it("does not publish partial totals after a mid-scan failure or page cap", async () => {
  const original = seed();
  const read = vi.fn(async (q: string) => q === "{latestBlockHeight}" ? { latestBlockHeight: 12 } : { getTransactions: [tx()] }) as UsageReader;
  await expect(scanUsage(original, read, undefined, undefined, 1)).rejects.toThrow("incomplete");
  expect(original).toEqual(seed());
});
it("accepts an empty verified range as zero activity, without inventing transactions", async () => {
  const read = vi.fn(async (q: string) => q === "{latestBlockHeight}" ? { latestBlockHeight: 12 } : { getTransactions: null }) as UsageReader;
  expect(await scanUsage(seed(), read)).toMatchObject({ throughHeight: 12, trovesOpened: 0, minted: "0" });
});
it("rejects wrong-network snapshots and indexers behind verified coverage", async () => {
  expect(() => validateUsage(seed(), "gnoland-1", realm)).toThrow("another network");
  const original = { ...seed(), throughHeight: 20 };
  await expect(scanUsage(original, vi.fn(async () => ({ latestBlockHeight: 19 })) as UsageReader)).rejects.toThrow("behind");
});
it("stores caches per chain and realm and ignores corrupt data", () => {
  const s = { ...seed(), throughHeight: 12, updatedAt: new Date().toISOString() };
  store(usageKey("live"), s); expect(cachedUsage("live")).toEqual(s);
  expect(cachedUsage("demo")).toBeNull();
  store(usageKey("live"), { ...s, minted: "made up" }); expect(cachedUsage("live")).toBeNull();
});
it("renders missing metrics as dashes, and labels counts without overstating adoption or current TVL", () => {
  const absent = renderToStaticMarkup(<UsageMetrics snapshot={null} />);
  expect(absent).toContain("—"); expect(absent).not.toContain("0 successful");
  const html = renderToStaticMarkup(<UsageMetrics snapshot={addUsage(seed(), [tx()])} />);
  expect(html).toContain("2.51"); expect(html).toContain("not current supply");
  expect(html).toContain("not unique people"); expect(html).toContain("not current TVL");
});
it("does not turn indexer GraphQL failures into empty success", async () => {
  vi.useFakeTimers();
  vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify({ errors: [{ message: "timeout" }], data: { getTransactions: null } }))));
  const result = expect(usageRead("{getTransactions}")).rejects.toThrow("could not verify");
  await vi.runAllTimersAsync(); await result; vi.useRealTimers();
});

it("shows a complete chain-derived baseline before a live RPC outage and keeps it cached", async () => {
  const baseline = { ...addUsage(seed(), [tx()]), throughHeight: 12, updatedAt: new Date().toISOString() };
  vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify(baseline))));
  vi.spyOn(chain, "rpc").mockRejectedValueOnce(Error("RPC offline"));
  const show = vi.fn();
  await expect(refreshUsage("live", new AbortController().signal, show)).rejects.toThrow("offline");
  expect(show).toHaveBeenCalledWith(baseline);
  expect(cachedUsage("live")).toEqual(baseline);
});
