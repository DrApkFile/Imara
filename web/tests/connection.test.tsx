import { afterEach, expect, it, vi } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { ChainNotice, chainStatus } from "../src/ChainNotice";
import { rpc, type System } from "../src/chain";
afterEach(() => {
  vi.unstubAllGlobals();
  vi.useRealTimers();
});
const snapshot: System = {
  available: true,
  price: 100000000n,
  height: "123",
  source: "test fixture",
  collateral: 1000000n,
  debt: 0n,
  count: 0n,
  bank: 0n,
  assigned: 0n,
  dust: 0n,
  sp: 0n,
  unallocated: 0n,
  supply: 0n,
};
it.each([true, false])(
  "only freezes on a successful negative oracle response (%s)",
  (available) => {
    const system = { data: { ...snapshot, available }, error: null };
    expect(chainStatus(system)).toBe(available ? "available" : "frozen");
    expect(
      renderToStaticMarkup(
        <ChainNotice system={system} retry={() => {}} />,
      ).includes("Frozen:"),
    ).toBe(!available);
  },
);
it("distinguishes a timeout from frozen and marks cached values as historical", () => {
  const system = { data: null, error: "The operation timed out." };
  expect(chainStatus(system)).toBe("unreachable");
  const html = renderToStaticMarkup(
    <ChainNotice system={system} cached={snapshot} retry={() => {}} />,
  );
  expect(html).toContain("Refreshing Onyx data");
  expect(html).toContain("Showing saved values while refreshing");
  expect(html).not.toContain("connection-error");
  expect(html).toContain("block 123");
  expect(html).not.toContain("Frozen:");
  expect(html).not.toContain("are paused");
});
it("does not call a pending read frozen", () => {
  expect(chainStatus({ data: null, error: null })).toBe("loading");
});
it("retries transient RPC failure with backoff and shares identical snapshot reads", async () => {
  vi.useFakeTimers();
  const fetch = vi
    .fn()
    .mockRejectedValueOnce(Error("timeout"))
    .mockRejectedValueOnce(Error("timeout"))
    .mockResolvedValue({
      ok: true,
      json: async () => ({ result: { healthy: true } }),
    });
  vi.stubGlobal("fetch", fetch);
  const signal = new AbortController().signal;
  const first = rpc("status", {}, signal),
    second = rpc("status", {}, signal);
  expect(first).toBe(second);
  await vi.advanceTimersByTimeAsync(299);
  expect(fetch).toHaveBeenCalledTimes(1);
  await vi.advanceTimersByTimeAsync(1);
  expect(fetch).toHaveBeenCalledTimes(2);
  await vi.advanceTimersByTimeAsync(600);
  await expect(first).resolves.toEqual({ healthy: true });
  expect(fetch).toHaveBeenCalledTimes(3);
});
it("stops after three failed RPC attempts", async () => {
  vi.useFakeTimers();
  const fetch = vi.fn().mockRejectedValue(Error("unreachable"));
  vi.stubGlobal("fetch", fetch);
  const result = expect(rpc("status")).rejects.toThrow("unreachable");
  await vi.advanceTimersByTimeAsync(900);
  await result;
  expect(fetch).toHaveBeenCalledTimes(3);
});
it("cancels obsolete retries immediately", async () => {
  vi.useFakeTimers();
  const fetch = vi.fn().mockRejectedValue(Error("timeout"));
  vi.stubGlobal("fetch", fetch);
  const controller = new AbortController();
  const result = expect(rpc("status", {}, controller.signal)).rejects.toThrow();
  await vi.advanceTimersByTimeAsync(0);
  controller.abort();
  await result;
  await vi.advanceTimersByTimeAsync(1000);
  expect(fetch).toHaveBeenCalledTimes(1);
});

it.each([false, "false"])(
  "accepts a synced Onyx node with an explicit false flag (%s)",
  async (catching_up) => {
    const { validateNodeStatus } = await import("../src/chain");
    expect(() =>
      validateNodeStatus({
        node_info: { network: "onyx-1" },
        sync_info: { catching_up },
      }),
    ).not.toThrow();
  },
);
it.each([true, "true"])(
  "reports syncing explicitly (%s)",
  async (catching_up) => {
    const { validateNodeStatus } = await import("../src/chain");
    expect(() =>
      validateNodeStatus({
        node_info: { network: "onyx-1" },
        sync_info: { catching_up, latest_block_height: "123" },
      }),
    ).toThrow("syncing at block 123");
  },
);
it("reports the actual wrong network and rejects an unknown sync flag", async () => {
  const { validateNodeStatus } = await import("../src/chain");
  expect(() =>
    validateNodeStatus({ node_info: { network: "wrong-chain" } }),
  ).toThrow("expected onyx-1, received wrong-chain");
  expect(() =>
    validateNodeStatus({ node_info: { network: "onyx-1" }, sync_info: {} }),
  ).toThrow("unrecognised sync status");
});

it("shows the measured oracle quorum instead of making the user guess why it is frozen", () => {
  const html = renderToStaticMarkup(
    <ChainNotice
      system={{ data: { ...snapshot, available: false }, error: null }}
      freshness={{
        data: {
          window: 900n,
          required: 3,
          fresh: 0,
          youngest: null,
          oldest: null,
          height: "123",
        },
        error: null,
      }}
      retry={() => {}}
    />,
  );
  expect(html).toContain("0 of 3 required fresh attestations");
  expect(html).toContain("900");
});

it.each([
  [3, 3],
  [2, 3],
  [5, 5],
])(
  "reads the live required quorum from Clarion params (%s)",
  async (quorum, required) => {
    const { freshness } = await import("../src/chain");
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: URL) => {
        const url = new URL(input);
        if (url.pathname === "/status")
          return {
            ok: true,
            json: async () => ({
              result: { sync_info: { latest_block_height: "123" } },
            }),
          };
        const expression = Buffer.from(
          (url.searchParams.get("data") ?? "").slice(2),
          "hex",
        ).toString();
        const text = expression.includes("GetParams")
          ? `(900 int64),(${quorum} int)`
          : "( string)\n(true bool)";
        return {
          ok: true,
          json: async () => ({
            result: { response: { ResponseBase: { Data: btoa(text) } } },
          }),
        };
      }),
    );
    await expect(freshness("live")).resolves.toMatchObject({
      window: 900n,
      fresh: 0,
      required,
    });
  },
);
