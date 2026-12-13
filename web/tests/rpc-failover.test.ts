import { beforeEach, afterEach, expect, it, vi } from "vitest";
let chain: typeof import("../src/chain");
beforeEach(async () => {
  vi.resetModules(); vi.useFakeTimers();
  vi.stubGlobal("location", { protocol: "https:", origin: "https://fixture.invalid" });
  chain = await import("../src/chain");
});
afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });
const reply = (result: unknown) => ({ ok: true, json: async () => ({ result }) });
const status = (network = "onyx-1", blockAt = Date.now()) => ({ node_info: { network },
  sync_info: { catching_up: false, latest_block_height: "123", latest_block_time: new Date(blockAt).toISOString() } });

it("fails over a timed-out read to a verified secondary Onyx node", async () => {
  const fetch = vi.fn(async (input: URL) => {
    if (input.pathname.startsWith("/rpc/")) throw Error("primary timed out");
    if (input.pathname.endsWith("/status")) return reply(status());
    return reply({ value: "from secondary" });
  });
  vi.stubGlobal("fetch", fetch);
  const result = chain.rpc("abci_query", { path: '"vm/qeval"', data: "0x12" });
  await vi.advanceTimersByTimeAsync(300);
  await expect(result).resolves.toEqual({ value: "from secondary" });
  expect(chain.readSource()).toBe("ITRocket Onyx RPC");
  expect(fetch.mock.calls.map(([url]) => url.pathname)).toEqual(["/rpc/abci_query", "/rpc-backup/status", "/rpc-backup/abci_query"]);
  expect(fetch.mock.calls.at(-1)![0].searchParams.get("data")).toBe("0x12");
});
it("prefers the working node for following reads without repeating the failed primary", async () => {
  const paths: string[] = [];
  vi.stubGlobal("fetch", vi.fn(async (url: URL) => {
    paths.push(url.pathname);
    if (url.pathname.startsWith("/rpc/")) throw Error("primary down");
    return reply(url.pathname.endsWith("/status") ? status() : { value: true });
  }));
  const first = chain.rpc("abci_query"); await vi.advanceTimersByTimeAsync(300); await first;
  await chain.rpc("abci_query", { data: "different" });
  expect(paths.filter(path => path.startsWith("/rpc/"))).toHaveLength(1);
  expect(paths.filter(path => path === "/rpc-backup/status")).toHaveLength(1);
});
it.each(["gnoland-1", "wrong-chain"])("rejects a secondary node on %s before requesting its realm data", async network => {
  let secondaryData = 0;
  vi.stubGlobal("fetch", vi.fn(async (url: URL) => {
    if (url.pathname.startsWith("/rpc/")) throw Error("primary down");
    if (url.pathname.endsWith("/status")) return reply(status(network));
    secondaryData++; return reply({ invented: true });
  }));
  const result = expect(chain.rpc("abci_query")).rejects.toThrow();
  await vi.advanceTimersByTimeAsync(900); await result;
  expect(secondaryData).toBe(0);
});
it("rejects a stale secondary header rather than treating old reads as current", async () => {
  vi.stubGlobal("fetch", vi.fn(async (url: URL) => {
    if (url.pathname.startsWith("/rpc/")) throw Error("primary down");
    return reply(status("onyx-1", Date.now() - 600000));
  }));
  const result = expect(chain.rpc("abci_query")).rejects.toThrow();
  await vi.advanceTimersByTimeAsync(900); await result;
});
it("shares the secondary identity check across concurrent reads", async () => {
  let checks = 0;
  vi.stubGlobal("fetch", vi.fn(async (url: URL) => {
    if (url.pathname.startsWith("/rpc/")) throw Error("primary down");
    if (url.pathname.endsWith("/status")) { checks++; return reply(status()); }
    return reply({ value: true });
  }));
  const reads = Promise.all([chain.rpc("abci_query", { data: "0x01" }), chain.rpc("abci_query", { data: "0x02" })]);
  await vi.advanceTimersByTimeAsync(300); await reads;
  expect(checks).toBe(1);
});
it("keeps a successful primary read on the primary", async () => {
  const fetch = vi.fn(async () => reply({ value: true })); vi.stubGlobal("fetch", fetch);
  await chain.rpc("abci_query");
  expect(fetch).toHaveBeenCalledTimes(1);
  expect(chain.readSource()).toBe("Onyx testnet RPC");
});
it("only accepts read methods and never exposes a broadcast route", () => {
  expect(() => chain.rpc("broadcast_tx_commit")).toThrow("Unsupported RPC read");
});
it("cancels an obsolete read while a shared secondary identity check is pending", async () => {
  const fetch = vi.fn((url: URL) => url.pathname.startsWith("/rpc/")
    ? Promise.reject(Error("primary down")) : new Promise(() => {}));
  vi.stubGlobal("fetch", fetch);
  const controller = new AbortController();
  const result = expect(chain.rpc("abci_query", {}, controller.signal)).rejects.toThrow();
  await vi.advanceTimersByTimeAsync(300);
  controller.abort(); await result;
  expect(fetch).toHaveBeenCalledTimes(2);
});
