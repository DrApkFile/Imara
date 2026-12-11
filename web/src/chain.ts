import { config, type Instance } from "./config";
import type { Params, Trove } from "./math";
export type Reading<T> = { data: T | null; error: string | null };
export const emptyReading = <T>(): Reading<T> => ({ data: null, error: null });
export function errorText(e: unknown) {
  if (
    typeof e === "object" &&
    e !== null &&
    "message" in e &&
    typeof e.message === "string"
  )
    return e.message;
  return String(e);
}
export async function reading<T>(fn: () => Promise<T>): Promise<Reading<T>> {
  try {
    return { data: await fn(), error: null };
  } catch (e) {
    return { data: null, error: errorText(e) };
  }
}
// RPC envelopes vary by Tendermint method; parsers below validate their fields.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type RpcResult = any;
const requests = new WeakMap<AbortSignal, Map<string, Promise<RpcResult>>>();
export function rpc(
  method: string,
  params: Record<string, string> = {},
  signal?: AbortSignal,
): Promise<RpcResult> {
  const url = new URL(config.rpc + "/" + method);
  Object.entries(params).forEach(([k, v]) => url.searchParams.set(k, v));
  let scope = signal ? requests.get(signal) : undefined;
  if (signal && !scope) {
    scope = new Map();
    requests.set(signal, scope);
  }
  const existing = scope?.get(url.href);
  if (existing) return existing;
  const request = (async () => {
    for (let attempt = 0; ; attempt++) {
      signal?.throwIfAborted();
      try {
        const timeout = AbortSignal.timeout(15000);
        const res = await fetch(url, {
          signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
          cache: "no-store",
        });
        if (!res.ok) throw Error("Onyx RPC returned HTTP " + res.status);
        const raw = await res.json();
        if (raw.error)
          throw Error(
            raw.error.message + (raw.error.data ? ": " + raw.error.data : ""),
          );
        return raw.result;
      } catch (error) {
        if (signal?.aborted || attempt === 2) throw error;
        await new Promise<void>((resolve, reject) => {
          const abort = () => {
            clearTimeout(timer);
            reject(signal?.reason);
          };
          const timer = setTimeout(
            () => {
              signal?.removeEventListener("abort", abort);
              resolve();
            },
            300 * 2 ** attempt,
          );
          signal?.addEventListener("abort", abort, { once: true });
          if (signal?.aborted) abort();
        });
      }
    }
  })();
  scope?.set(url.href, request);
  void request.catch(() => scope?.delete(url.href));
  return request;
}
export async function query(path: string, data: string, signal?: AbortSignal) {
  const bytes = new TextEncoder().encode(data);
  const result = await rpc(
    "abci_query",
    {
      path: JSON.stringify(path),
      data:
        "0x" +
        Array.from(bytes, (v) => v.toString(16).padStart(2, "0")).join(""),
    },
    signal,
  );
  const response = result.response.ResponseBase ?? result.response;
  if (response.Error || response.error || response.code)
    throw Error(
      "Chain read failed: " +
        (response.Log ||
          response.log ||
          JSON.stringify(response.Error || response.error)),
    );
  const encoded = response.Data ?? response.data;
  if (typeof encoded !== "string") throw Error("Chain returned no data");
  return new TextDecoder().decode(
    Uint8Array.from(atob(encoded), (c) => c.charCodeAt(0)),
  );
}
export const qeval = (
  instance: Instance,
  expression: string,
  signal?: AbortSignal,
) => query("vm/qeval", config.realms[instance] + "." + expression, signal);
export const render = (
  instance: Instance,
  page: string,
  signal?: AbortSignal,
) => query("vm/qrender", config.realms[instance] + ":" + page, signal);
export function ints(text: string) {
  return [...text.matchAll(/\((-?\d+) (?:u?int64|int)\)/g)].map((v) =>
    BigInt(v[1]),
  );
}
export function scalar(text: string) {
  const values = ints(text);
  if (values.length !== 1 || values[0] < 0n)
    throw Error("Invalid chain amount");
  return values[0];
}
export function field(text: string, label: string) {
  const escaped = label.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const m = text.match(new RegExp(escaped + "\\s*(\\d+)"));
  if (!m) throw Error("Missing chain field: " + label);
  return BigInt(m[1]);
}
export function parseParams(text: string): Params {
  return {
    mcr: field(text, "MCR bps:"),
    borrowFee: field(text, "borrow fee bps:"),
    redeemFee: field(text, "redemption fee bps:"),
    reserve: field(text, "reserve micro-IMD:"),
    minDebt: field(text, "minimum net debt (micro-IMD):"),
  };
}
export function parseTroves(text: string): Trove[] {
  if (!text.includes("Troves (ascending NICR)"))
    throw Error("Trove ledger format unavailable");
  const rows = [
    ...text.matchAll(/\| \[(g1[a-z0-9]+)\]\([^\n]+?\) \| (\d+) \| (\d+) \|/g),
  ].map((m) => ({ owner: m[1], collateral: BigInt(m[2]), debt: BigInt(m[3]) }));
  const count = text
    .split("\n")
    .filter((line) => line.startsWith("| [")).length;
  if (rows.length !== count) throw Error("Unrecognised trove ledger row");
  return rows;
}
export type System = {
  collateral: bigint;
  debt: bigint;
  count: bigint;
  bank: bigint;
  assigned: bigint;
  dust: bigint;
  sp: bigint;
  unallocated: bigint;
  supply: bigint;
  price: bigint;
  available: boolean;
  source: string;
  height: string;
};
export function validateNodeStatus(status: unknown) {
  if (!status || typeof status !== "object")
    throw Error("Onyx RPC returned an invalid status response");
  const node = status as {
    node_info?: { network?: unknown };
    sync_info?: { catching_up?: unknown; latest_block_height?: unknown };
  };
  const network = node.node_info?.network;
  if (network !== config.chainId)
    throw Error(
      "RPC network mismatch: expected " +
        config.chainId +
        ", received " +
        (typeof network === "string" ? network : "an unrecognised network") +
        ". This is the app's RPC connection, not your wallet setting",
    );
  const syncing = node.sync_info?.catching_up;
  if (syncing === true || syncing === "true")
    throw Error(
      "Onyx RPC is syncing at block " +
        String(node.sync_info?.latest_block_height ?? "—") +
        ". Please retry shortly",
    );
  if (syncing !== false && syncing !== "false")
    throw Error("Onyx RPC returned an unrecognised sync status");
}
export async function system(
  instance: Instance,
  signal?: AbortSignal,
): Promise<System> {
  const [home, params, price, status, supply] = await Promise.all([
    render(instance, "", signal),
    render(instance, "params", signal),
    qeval(instance, "OraclePrice()", signal),
    rpc("status", {}, signal),
    qeval(instance, "TotalSupply()", signal),
  ]);
  validateNodeStatus(status);
  const p = ints(price)[0];
  const sourceMatch = price.match(/\("((?:[^"\\]|\\.)*)" string\)/);
  if (p === undefined || !sourceMatch || !/\((?:true|false) bool\)/.test(price))
    throw Error("Invalid oracle response");
  return {
    collateral: field(home, "Total collateral (ugnot):"),
    debt: field(home, "debt (micro-IMD):"),
    count: field(home, "troves:"),
    bank: field(home, "Native custody (ugnot):"),
    assigned: field(home, "assigned:"),
    dust: field(home, "protocol dust and unsolicited transfers:"),
    sp: field(home, "SP deposits (micro-IMD):"),
    unallocated: field(params, "UnallocatedRedemptionFees (ugnot):"),
    supply: scalar(supply),
    price: p,
    available: price.includes("(true bool)"),
    source: JSON.parse('"' + sourceMatch[1] + '"'),
    height: status.sync_info.latest_block_height,
  };
}
export type Savings = {
  assets: bigint;
  shares: bigint;
  offset: bigint;
  sharePrice: bigint;
  fees: bigint;
  rate: string;
};
export async function savings(
  instance: Instance,
  signal?: AbortSignal,
): Promise<Savings> {
  const text = await render(instance, "savings", signal);
  const rate = text.match(
    /Realised annualised rate since launch: (.*?)\. Estimate:/,
  )?.[1];
  if (!rate) throw Error("Savings rate field unavailable");
  return {
    assets: field(text, "Vault assets (micro-IMD):"),
    shares: field(text, "shares:"),
    offset: field(text, "virtual assets and shares:"),
    sharePrice: field(
      text,
      "Share price (micro-IMD per 1e6 shares, including virtual offset):",
    ),
    fees: field(text, "Total fees to savers (micro-IMD):"),
    rate,
  };
}
export type Account = {
  address: string;
  collateral: bigint;
  debt: bigint;
  balance: bigint;
  native: bigint;
  spDeposit: bigint;
  spGain: bigint;
  shares: bigint;
  surplus: bigint;
};
export function validAddress(s: string) {
  return /^g1[023456789acdefghjklmnpqrstuvwxyz]{38}$/.test(s);
}
export async function account(
  instance: Instance,
  address: string,
  signal?: AbortSignal,
): Promise<Account> {
  if (!validAddress(address)) throw Error("Invalid wallet address");
  const expressions = [
    "GetTrove",
    "BalanceOf",
    "SPDepositOf",
    "SPGainOf",
    "SavingsSharesOf",
    "SurplusOf",
  ];
  const [trove, balance, spDeposit, spGain, shares, surplus, native] =
    await Promise.all([
      ...expressions.map((fn) =>
        qeval(
          instance,
          fn + "(address(" + JSON.stringify(address) + "))",
          signal,
        ),
      ),
      query("bank/balances/" + address, "", signal),
    ]);
  // GetTrove is a value struct with Collateral and Debt, emitted in field order.
  const tr = ints(trove);
  if (tr.length !== 2) throw Error("Unrecognised trove response: " + trove);
  const coin = native.match(/(\d+)ugnot/);
  if (
    !coin &&
    !/^\s*(?:""|(?:"?\d+[a-z0-9]+(?:,\d+[a-z0-9]+)*"?))?\s*$/.test(native)
  )
    throw Error("Unrecognised native balance");
  const values = [balance, spDeposit, spGain, shares, surplus].map((v) => {
    const n = ints(v);
    if (n.length !== 1) throw Error("Invalid account response");
    return n[0];
  });
  return {
    address,
    collateral: tr[0],
    debt: tr[1],
    balance: values[0],
    native: coin ? BigInt(coin[1]) : 0n,
    spDeposit: values[1],
    spGain: values[2],
    shares: values[3],
    surplus: values[4],
  };
}
export function hashHex(hash: string) {
  if (/^[a-fA-F0-9]{64}$/.test(hash)) return hash.toUpperCase();
  const bytes = Uint8Array.from(atob(hash), (c) => c.charCodeAt(0));
  if (bytes.length !== 32) throw Error("Unrecognised transaction hash");
  return Array.from(bytes, (n) => n.toString(16).padStart(2, "0"))
    .join("")
    .toUpperCase();
}
export const transactionLink = (hash: string) =>
  config.scan + "?txhash=" + hashHex(hash) + "&chainId=onyx-1";
export async function confirmTransaction(hash: string) {
  const result = await rpc("tx", { hash: "0x" + hashHex(hash) });
  const tx = result.tx_result.ResponseBase ?? result.tx_result;
  if (tx.Error || tx.error || tx.code)
    throw Error(
      "Transaction reverted: " +
        (tx.Log || tx.log || JSON.stringify(tx.Error || tx.error)),
    );
  if (!result.height || result.height === "0")
    throw Error("Transaction is not included yet");
  return String(result.height);
}
export type Freshness = {
  window: bigint;
  youngest: bigint | null;
  oldest: bigint | null;
  fresh: number;
  required: number;
  height: string;
};
export async function freshness(
  instance: Instance,
  signal?: AbortSignal,
): Promise<Freshness> {
  let window: bigint, heights: bigint[];
  let required = 1;
  if (instance === "demo") {
    const [oracle, age] = await Promise.all([
      qeval(instance, "OraclePrice()", signal),
      qeval(instance, "DemoPriceMaxAgeBlocks", signal),
    ]);
    window = ints(age)[0];
    const at = oracle.match(/set at height (\d+)/);
    heights = at ? [BigInt(at[1])] : [];
  } else {
    const [params, submissions] = await Promise.all([
      query("vm/qeval", config.clarion + ".GetParams()", signal),
      query("vm/qeval", config.clarion + '.GetSubmissions("GNOT/USD")', signal),
    ]);
    const active = ints(params);
    window = active[0];
    if (active[1] === undefined || active[1] < 1n || active[1] > 128n)
      throw Error("Oracle quorum unavailable");
    required = Math.max(3, Number(active[1]));
    heights = [...submissions.matchAll(/@(\d+)#\d+/g)].map((m) => BigInt(m[1]));
  }
  if (window === undefined || window <= 0n)
    throw Error("Oracle freshness window unavailable");
  const status = await rpc("status", {}, signal);
  const height = BigInt(status.sync_info.latest_block_height);
  const ages = heights
    .filter((h) => h <= height)
    .map((h) => height - h)
    .sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  return {
    window,
    youngest: ages[0] ?? null,
    oldest: ages.at(-1) ?? null,
    fresh: ages.filter((a) => a <= window).length,
    required,
    height: height.toString(),
  };
}
