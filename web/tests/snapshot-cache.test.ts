import { beforeEach, afterEach, expect, it, vi } from "vitest";
import type { Snapshot } from "../src/useChain";
let cache: typeof import("../src/snapshotCache");
let config: typeof import("../src/config")["config"];
beforeEach(async () => {
  vi.resetModules();
  const values = new Map<string, string>();
  vi.stubGlobal("localStorage", { getItem: (key: string) => values.get(key) ?? null,
    setItem: (key: string, value: string) => values.set(key, value), removeItem: (key: string) => values.delete(key) });
  cache = await import("../src/snapshotCache");
  config = (await import("../src/config")).config;
});
afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); vi.useRealTimers(); });
function fixture(): Snapshot {
  const state = cache.emptySnapshot();
  state.oracle = { data: { price: 100000000n, available: true, source: "verified fixture", height: "123" }, error: null };
  state.params = { data: { mcr: 15000n, borrowFee: 50n, redeemFee: 50n, reserve: 500000n, minDebt: 2000000n }, error: null };
  state.account = { data: { address: config.deployer, collateral: 0n, debt: 0n, native: 6000000n, balance: 0n,
    spDeposit: 0n, spGain: 0n, shares: 0n, surplus: 0n }, error: null };
  return state;
}
it("retains successful values during refresh and after a failed read", () => {
  const saved = cache.loadSnapshot("demo", null), fresh = fixture();
  cache.rememberReading(saved, "oracle", fresh.oracle);
  for (const error of [null, "timeout"]) {
    const current = cache.emptySnapshot(); current.oracle.error = error;
    const view = cache.snapshotView(current, saved);
    expect(view.value.oracle).toEqual({ ...fresh.oracle, fromCache: true });
    expect(view.reused).toContain("oracle");
    expect(current.oracle.data).toBeNull();
  }
});
it("saves partial successes even when unrelated fields fail", () => {
  const saved = cache.loadSnapshot("live", null), current = fixture();
  cache.rememberReading(saved, "oracle", current.oracle);
  cache.rememberReading(saved, "system", { data: null, error: "RPC failed" });
  expect(saved.value.oracle.data?.height).toBe("123");
  expect(saved.value.system.data).toBeNull();
});
it("restores BigInt values after browser reload with their observation time", async () => {
  const saved = cache.loadSnapshot("demo", null);
  cache.rememberReading(saved, "oracle", fixture().oracle);
  cache.saveSnapshot("demo", null, saved);
  vi.resetModules();
  const reloaded = await import("../src/snapshotCache");
  const restored = reloaded.loadSnapshot("demo", null);
  expect(restored.value.oracle.data?.price).toBe(100000000n);
  expect(restored.updated.oracle).toBe(saved.updated.oracle);
});
it("isolates Live/Demo and chain IDs", () => {
  const saved = cache.loadSnapshot("demo", null);
  cache.rememberReading(saved, "oracle", fixture().oracle); cache.saveSnapshot("demo", null, saved);
  expect(cache.loadSnapshot("live", null).value.oracle.data).toBeNull();
  vi.spyOn(config, "chainId", "get").mockReturnValue("gnoland-1");
  expect(cache.loadSnapshot("demo", null).value.oracle.data).toBeNull();
});
it("rejects another immutable realm's cache even with the same instance name", async () => {
  const saved = cache.loadSnapshot("demo", null);
  cache.rememberReading(saved, "oracle", fixture().oracle); cache.saveSnapshot("demo", null, saved);
  const { store, stored } = await import("../src/persistence");
  const key = "imara.snapshot.v1.onyx-1.demo.public";
  const encoded = JSON.parse(stored(key) as string); encoded.realm = config.realms.demo.replace("demo3", "demo4");
  store(key, JSON.stringify(encoded));
  expect(cache.loadSnapshot("demo", null).value.oracle.data).toBeNull();
});
it("shares public protocol values across accounts without sharing balances", () => {
  const saved = cache.loadSnapshot("demo", config.deployer), state = fixture();
  cache.rememberReading(saved, "oracle", state.oracle); cache.rememberReading(saved, "account", state.account);
  cache.saveSnapshot("demo", config.deployer, saved);
  const other = cache.loadSnapshot("demo", "g18m7y7a9kdq08k07pcv9jfa7p8s24jk4ha54yrf");
  expect(other.value.oracle.data?.price).toBe(100000000n);
  expect(other.value.account.data).toBeNull();
  expect(cache.loadSnapshot("demo", null).value.account.data).toBeNull();
});
it("rejects malformed, mismatched and expired browser cache entries", async () => {
  const { store } = await import("../src/persistence");
  const key = "imara.snapshot.v1.onyx-1.demo.public";
  for (const value of ["invalid", JSON.stringify({ network: "gnoland-1" }),
    JSON.stringify({ network: "onyx-1", instance: "demo", address: null,
      data: { oracle: { price: { $imdInteger: "invented" } } }, updated: { oracle: Date.now() } })]) {
    store(key, value);
    expect(cache.loadSnapshot("demo", null).value.oracle.data).toBeNull();
  }
  const saved = cache.loadSnapshot("demo", null);
  cache.rememberReading(saved, "oracle", fixture().oracle);
  saved.updated.oracle = Date.now() - 8 * 86400000; cache.saveSnapshot("demo", null, saved);
  expect(cache.loadSnapshot("demo", null).value.oracle.data).toBeNull();
});
it("keeps this visit usable when browser storage is blocked", () => {
  vi.stubGlobal("localStorage", { getItem() { throw Error("blocked"); }, setItem() { throw Error("blocked"); } });
  const saved = cache.loadSnapshot("demo", null);
  cache.rememberReading(saved, "oracle", fixture().oracle);
  expect(() => cache.saveSnapshot("demo", null, saved)).not.toThrow();
  expect(cache.loadSnapshot("demo", null).value.oracle.data?.price).toBe(100000000n);
});
it("a verified frozen result replaces a previously available price", () => {
  const saved = cache.loadSnapshot("demo", null), current = fixture();
  cache.rememberReading(saved, "oracle", current.oracle);
  current.oracle = { data: { ...current.oracle.data!, available: false, price: 0n }, error: null };
  cache.rememberReading(saved, "oracle", current.oracle);
  expect(cache.snapshotView(current, saved).value.oracle.data?.available).toBe(false);
});
it("never promotes a cached reading into a new observation or action permission", () => {
  const current = fixture(), saved = cache.loadSnapshot("demo", null);
  cache.rememberReading(saved, "oracle", current.oracle);
  const at = saved.updated.oracle;
  current.oracle = { data: null, error: "timeout" };
  const view = cache.snapshotView(current, saved).value;
  cache.rememberReading(saved, "oracle", view.oracle);
  expect(saved.updated.oracle).toBe(at);
  expect(cache.freshForAction(view, "OpenTrove")).toBe(false);
});
it("does not turn a cached or frozen oracle into permission to borrow, while SP remains usable", () => {
  const current = fixture(); current.oracle.data!.available = false;
  expect(cache.freshForAction(current, "OpenTrove")).toBe(false);
  expect(cache.freshForAction(current, "DepositSP")).toBe(true);
});
it("cached values cannot enable borrowing while nonessential failures do not block fresh OpenTrove reads", () => {
  const current = fixture(), saved = cache.loadSnapshot("demo", config.deployer);
  cache.rememberReading(saved, "oracle", current.oracle);
  current.savings.error = "unavailable"; current.troves.error = "unavailable";
  expect(cache.freshForAction(current, "OpenTrove")).toBe(true);
  current.oracle = { data: null, error: "timeout" };
  expect(cache.snapshotView(current, saved).value.oracle.data?.price).toBe(100000000n);
  expect(cache.freshForAction(current, "OpenTrove")).toBe(false);
});
it("retains a failed balance for display without enabling spending or blocking unrelated collateral", () => {
  const saved = cache.loadSnapshot("demo", config.deployer), current = fixture();
  cache.rememberReading(saved, "account", current.account);
  current.account = { data: { ...current.account.data!, balance: null, errors: { balance: "timeout" } }, error: null };
  const view = cache.snapshotView(current, saved);
  expect(view.value.account.data?.balance).toBe(0n);
  expect(view.reused).toContain("account");
  expect(cache.freshForAction(current, "DepositSP")).toBe(false);
  expect(cache.freshForAction(current, "OpenTrove")).toBe(true);
});
it("does not pair an old close amount with a newly changed debt", () => {
  const saved = cache.loadSnapshot("demo", config.deployer), current = fixture();
  current.account.data!.neededToClose = 2000000n;
  cache.rememberReading(saved, "account", current.account);
  current.account = { data: { ...current.account.data!, debt: 3500000n, neededToClose: null }, error: null };
  expect(cache.snapshotView(current, saved).value.account.data?.neededToClose).toBeNull();
});
