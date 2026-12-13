import { config, positionURL, readRpcURLs, type Instance } from "./config";
import { mainnetAttesters } from "./networks";
import type { Params, Trove } from "./math";
import { hashHex } from "./hash";
import { indexedHeight, indexedTransaction } from "./indexer";
export { hashHex } from "./hash";
export type Reading<T> = { data: T | null; error: string | null; fromCache?: boolean };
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
const preferredEndpoints = new Map<string, number>();
const readSources = new Map<string, string>();
const usedBackups = new Set<string>();
const backupChecks = new Map<string, Promise<void>>();
const verifiedBackups = new Map<string, { at: number; blockAt: number }>();
export const readSource = () => readSources.get(config.chainId) ?? config.label + " RPC";
export const backupReadUsed = () => usedBackups.has(config.chainId);
function untilAbort<T>(promise: Promise<T>, signal?: AbortSignal): Promise<T> {
  if (!signal) return promise;
  return new Promise((resolve, reject) => {
    const abort = () => reject(signal.reason);
    signal.addEventListener("abort", abort, { once: true });
    promise.then(value => { signal.removeEventListener("abort", abort); resolve(value); },
      error => { signal.removeEventListener("abort", abort); reject(error); });
    if (signal.aborted) abort();
  });
}
async function verifyBackup(url: URL, chainId: string) {
  const statusURL = new URL(url);
  statusURL.pathname = statusURL.pathname.replace(/\/[^/]+$/, "/status");
  statusURL.search = "";
  const key = chainId + ":" + statusURL.href;
  const verified = verifiedBackups.get(key);
  if (verified && Date.now() - verified.at < 30000 && Date.now() - verified.blockAt <= 120000) return;
  const existing = backupChecks.get(key);
  if (existing) return existing;
  const check = (async () => {
    const response = await fetch(statusURL, { cache: "no-store", signal: AbortSignal.timeout(15000) });
    if (!response.ok) throw Error("Secondary Onyx RPC returned HTTP " + response.status);
    const raw = await response.json();
    if (raw.error) throw Error("Secondary Onyx RPC status unavailable");
    validateNodeStatus(raw.result);
    const sync = raw.result.sync_info;
    const blockAt = Date.parse(sync.latest_block_time);
    if (!Number.isFinite(blockAt) || Date.now() - blockAt > 120000 || blockAt - Date.now() > 30000 ||
        !/^\d+$/.test(String(sync.latest_block_height)) || BigInt(sync.latest_block_height) <= 0n)
      throw Error("Secondary Onyx RPC has a stale or invalid block header");
    verifiedBackups.set(key, { at: Date.now(), blockAt });
  })();
  backupChecks.set(key, check);
  try { await check; } finally { backupChecks.delete(key); }
}
let activeReads = 0;
const waitingReads: (() => void)[] = [];
function readSlot(signal?: AbortSignal): Promise<() => void> {
  return new Promise((resolve, reject) => {
    const abort = () => {
      const index = waitingReads.indexOf(start);
      if (index >= 0) waitingReads.splice(index, 1);
      reject(signal?.reason);
    };
    const start = () => {
      signal?.removeEventListener("abort", abort);
      activeReads++;
      resolve(() => {
        activeReads--;
        waitingReads.shift()?.();
      });
    };
    if (signal?.aborted) return reject(signal.reason);
    if (activeReads < 4) start();
    else {
      waitingReads.push(start);
      signal?.addEventListener("abort", abort, { once: true });
    }
  });
}
export function rpc(
  method: string,
  params: Record<string, string> = {},
  signal?: AbortSignal,
): Promise<RpcResult> {
  const urls = readRpcURLs(method);
  for (const url of urls) Object.entries(params).forEach(([k, v]) => url.searchParams.set(k, v));
  const network = config.chainId;
  let scope = signal ? requests.get(signal) : undefined;
  if (signal && !scope) {
    scope = new Map();
    requests.set(signal, scope);
  }
  const existing = scope?.get(urls[0].href);
  if (existing) return existing;
  const request = (async () => {
    const release = await readSlot(signal);
    const first = Math.min(preferredEndpoints.get(network) ?? 0, urls.length - 1);
    try {
      for (let attempt = 0; ; attempt++) {
        signal?.throwIfAborted();
        try {
          const index = (first + attempt) % urls.length;
          const url = urls[index];
          if (index > 0) await untilAbort(verifyBackup(url, network), signal);
          signal?.throwIfAborted();
          const timeout = AbortSignal.timeout(15000);
          const res = await fetch(url, {
            signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
            cache: "no-store",
          });
          if (!res.ok) throw Error(config.label + " RPC returned HTTP " + res.status);
          const raw = await res.json();
          if (raw.error)
            throw Error(
              raw.error.message + (raw.error.data ? ": " + raw.error.data : ""),
            );
          if (!raw.result || typeof raw.result !== "object") throw Error("RPC returned no result");
          preferredEndpoints.set(network, index);
          if (index > 0) usedBackups.add(network);
          readSources.set(network, index > 0 ? "ITRocket Onyx RPC" : config.label + " RPC");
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
    } finally {
      release();
    }
  })();
  scope?.set(urls[0].href, request);
  void request.catch(() => scope?.delete(urls[0].href));
  return request;
}
export async function query(path: string, data: string, signal?: AbortSignal) {
  const bytes = new TextEncoder().encode(data);
  try {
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
  } catch (error) {
    throw Error(path + (data ? " " + data : "") + ": " + errorText(error));
  }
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
export async function parameters(instance: Instance, signal?: AbortSignal) {
  const label = "vm/qrender " + config.realms[instance] + ":params";
  try {
    return parseParams(await render(instance, "params", signal));
  } catch (error) {
    const message = errorText(error);
    throw Error(message.includes(label) ? message : label + ": " + message);
  }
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
export type Oracle = {
  price: bigint;
  available: boolean;
  source: string;
  height: string;
};
export type System = Oracle & {
  collateral: bigint;
  debt: bigint;
  count: bigint;
  bank: bigint;
  assigned: bigint;
  dust: bigint;
  sp: bigint;
  unallocated: bigint;
  supply: bigint;
};
export function validateNodeStatus(status: unknown) {
  if (!status || typeof status !== "object")
    throw Error(config.label + " RPC returned an invalid status response");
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
      config.label + " RPC is syncing at block " +
        String(node.sync_info?.latest_block_height ?? "—") +
        ". Please retry shortly",
    );
  if (syncing !== false && syncing !== "false")
    throw Error(config.label + " RPC returned an unrecognised sync status");
}
export async function oracle(
  instance: Instance,
  signal?: AbortSignal,
): Promise<Oracle> {
  const [price, status] = await Promise.all([
    qeval(instance, "OraclePrice()", signal),
    rpc("status", {}, signal),
  ]);
  validateNodeStatus(status);
  const p = ints(price)[0];
  const sourceMatch = price.match(/\("((?:[^"\\]|\\.)*)" string\)/);
  if (p === undefined || !sourceMatch || !/\((?:true|false) bool\)/.test(price))
    throw Error("Invalid oracle response: OraclePrice()");
  return {
    price: p,
    available: price.includes("(true bool)"),
    source: JSON.parse('"' + sourceMatch[1] + '"'),
    height: String(status.sync_info.latest_block_height),
  };
}
export async function system(
  instance: Instance,
  signal?: AbortSignal,
): Promise<System> {
  const [home, params, price, supply] = await Promise.all([
    render(instance, "", signal),
    render(instance, "params", signal),
    oracle(instance, signal),
    qeval(instance, "TotalSupply()", signal),
  ]);
  return {
    ...price,
    collateral: field(home, "Total collateral (ugnot):"),
    debt: field(home, "debt (micro-IMD):"),
    count: field(home, "troves:"),
    bank: field(home, "Native custody (ugnot):"),
    assigned: field(home, "assigned:"),
    dust: field(home, "protocol dust and unsolicited transfers:"),
    sp: field(home, "SP deposits (micro-IMD):"),
    unallocated: field(params, "UnallocatedRedemptionFees (ugnot):"),
    supply: scalar(supply),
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
export type AccountField =
  | "trove"
  | "close"
  | "balance"
  | "native"
  | "spDeposit"
  | "spGain"
  | "shares"
  | "surplus";
export type Account = {
  address: string;
  collateral: bigint | null;
  debt: bigint | null;
  balance: bigint | null;
  native: bigint | null;
  spDeposit: bigint | null;
  spGain: bigint | null;
  shares: bigint | null;
  surplus: bigint | null;
  errors?: Partial<Record<AccountField, string>>;
  neededToClose?: bigint | null;
  positionSource?: string;
  positionReadAt?: string;
};
export function validAddress(s: string) {
  return /^g1[023456789acdefghjklmnpqrstuvwxyz]{38}$/.test(s);
}
export function parseNative(native: string) {
  const coin = native.match(/(?:^|[",])(\d+)ugnot(?=[",]|$)/);
  if (
    !coin &&
    !/^\s*(?:""|(?:"?\d+[a-z0-9]+(?:,\d+[a-z0-9]+)*"?))?\s*$/.test(native)
  )
    throw Error("Unrecognised native balance");
  return coin ? BigInt(coin[1]) : 0n;
}
export function parseTrove(text: string) {
  const values = ints(text);
  if (values.length !== 2 || values.some((n) => n < 0n))
    throw Error("Unrecognised trove response: " + text);
  return { collateral: values[0], debt: values[1] };
}
export function parsePosition(text: string, address: string): Partial<Account> {
  if (!text.includes("Owner: " + address)) throw Error("Position render returned a different owner");
  const value: Partial<Account> = { errors: {} };
  const read = (key: AccountField, parse: () => Partial<Account>) => {
    try { Object.assign(value, parse()); }
    catch (error) { value.errors![key] = errorText(error); }
  };
  read("trove", () => ({ collateral: field(text, "Collateral (ugnot):"), debt: field(text, "debt (micro-IMD):") }));
  read("balance", () => ({ balance: field(text, "owner's IMD balance (micro-IMD):") }));
  read("close", () => ({ neededToClose: field(text, "IMD needed to close (micro-IMD):") }));
  read("surplus", () => ({ surplus: field(text, "Surplus (ugnot):") }));
  return value;
}
async function position(instance: Instance, address: string, signal?: AbortSignal) {
  const release = await readSlot(signal);
  try {
    const timeout = AbortSignal.timeout(15000);
    const response = await fetch(positionURL(instance, address), {
      headers: { Accept: "text/markdown" }, cache: "no-store",
      signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
    });
    if (!response.ok) throw Error(config.label + " gnoweb Render returned HTTP " + response.status);
    const text = await response.text();
    if (text.length > 100000 || !text.startsWith("# Imara")) throw Error("Invalid " + config.label + " position render");
    const value = parsePosition(text, address);
    return { ...value, positionSource: config.label + " gnoweb Render · :trove/" + address,
      positionReadAt: new Date().toISOString() };
  } finally { release(); }
}
export async function account(
  instance: Instance,
  address: string,
  signal?: AbortSignal,
  update?: (value: Account) => void,
): Promise<Account> {
  if (!validAddress(address)) throw Error("Invalid wallet address");
  const value: Account = {
    address,
    collateral: null,
    debt: null,
    balance: null,
    native: null,
    spDeposit: null,
    spGain: null,
    shares: null,
    surplus: null,
    errors: {},
  };
  const publish = () => update?.({ ...value, errors: { ...value.errors } });
  publish();
  const expression = (fn: string) =>
    fn + "(address(" + JSON.stringify(address) + "))";
  const jobs: [AccountField, string, () => Promise<Partial<Account>>][] = [
    ["trove", config.label + " gnoweb Render :trove/" + address, () => position(instance, address, signal)],
    [
      "native",
      "bank/balances/" + address,
      async () => ({
        native: parseNative(
          await query("bank/balances/" + address, "", signal),
        ),
      }),
    ],
    ...(
      [
        ["shares", "SavingsSharesOf"],
        ["spDeposit", "SPDepositOf"],
        ["spGain", "SPGainOf"],
      ] as const
    ).map(
      ([key, fn]) =>
        [
          key,
          expression(fn),
          async () => ({
            [key]: scalar(await qeval(instance, expression(fn), signal)),
          }),
        ] as [AccountField, string, () => Promise<Partial<Account>>],
    ),
  ];
  await Promise.all(
    jobs.map(async ([key, label, job]) => {
      try {
        const { errors, ...data } = await job();
        Object.assign(value, data);
        Object.assign(value.errors!, errors);
      } catch (error) {
        value.errors![key] = label + ": " + errorText(error);
      }
      publish();
    }),
  );
  return value;
}
export const transactionLink = (hash: string) =>
  config.scan + "?txhash=" + hashHex(hash) + "&chainId=" + config.chainId;
export async function confirmTransaction(hash: string) {
  if (config.network === "mainnet") {
    const result = await rpc("tx", { hash: "0x" + hashHex(hash) });
    if (hashHex(result.hash) !== hashHex(hash)) throw Error("RPC returned a different transaction hash");
    const response = result.tx_result ?? result.TxResult;
    const delivery = response?.ResponseBase ?? response;
    if (!delivery || typeof delivery !== "object" ||
      !("Error" in delivery || "error" in delivery || "code" in delivery))
      throw Error("Mainnet transaction receipt is unavailable");
    if (delivery.Error || delivery.error || Number(delivery.code ?? 0) !== 0)
      throw Error("Mainnet transaction reverted");
    if (!/^\d+$/.test(String(result.height)) || BigInt(result.height) <= 0n)
      throw Error("Invalid mainnet transaction height");
    return String(result.height);
  }
  return indexedTransaction(hash);
}
export async function waitForNextBlock(height: string, signal?: AbortSignal) {
  if (!/^\d+$/.test(height) || BigInt(height) === 0n)
    throw Error("Invalid transaction height");
  for (let attempt = 0; attempt < 30; attempt++) {
    signal?.throwIfAborted();
    if (config.network === "mainnet") {
      const status = await rpc("status", {}, signal);
      validateNodeStatus(status);
      if (BigInt(status.sync_info.latest_block_height) > BigInt(height)) return;
    } else if (await indexedHeight(signal) > BigInt(height)) return;
    await new Promise((resolve) => setTimeout(resolve, 2000));
  }
  throw Error(
    "Transaction confirmed; waiting for a later " + config.label + " block. Refresh to read the latest balances",
  );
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
  } else if (config.network === "mainnet") {
    const [age, ...samples] = await Promise.all([
      query("vm/qeval", config.clarion + ".MaxAgeBlocks", signal),
      ...mainnetAttesters.map(address => query("vm/qeval", config.clarion + '.GetAttestation(address("' + address + '"))', signal)),
    ]);
    window = ints(age)[0];
    required = 2;
    heights = samples.filter(sample => sample.includes("(true bool)")).map(sample => {
      const height = ints(sample)[1];
      if (height === undefined || height <= 0n) throw Error("Invalid Imara oracle attestation");
      return height;
    });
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
