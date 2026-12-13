import { config, type Instance } from "./config";
import { stored, store } from "./persistence";
import type { Account, Reading } from "./chain";
import type { Snapshot } from "./useChain";
import type { Action } from "./wallet";

export const snapshotFields = ["oracle", "system", "params", "account", "savings", "troves", "freshness"] as const;
type Field = typeof snapshotFields[number];
export type SavedSnapshot = { value: Snapshot; updated: Partial<Record<Field, number>> };
export const emptySnapshot = (): Snapshot => ({
  oracle: { data: null, error: null }, system: { data: null, error: null },
  params: { data: null, error: null }, account: { data: null, error: null },
  savings: { data: null, error: null }, troves: { data: null, error: null },
  freshness: { data: null, error: null },
});
const accountAmounts = ["native", "balance", "collateral", "debt", "spDeposit", "spGain", "shares", "surplus", "neededToClose"] as const;
const scopeKey = (instance: Instance, address: string | null) =>
  "imara.snapshot.v1." + config.chainId + "." + instance + "." + (address ?? "public");
const isObject = (value: unknown): value is Record<string, unknown> => !!value && typeof value === "object" && !Array.isArray(value);
const unsigned = (value: unknown) => typeof value === "bigint" && value >= 0n && value <= 18446744073709551615n;
function valid(field: Field, value: unknown, address: string | null): boolean {
  if (field === "troves") return Array.isArray(value) && value.length <= 20 && value.every(t =>
    isObject(t) && typeof t.owner === "string" && /^g1[023456789acdefghjklmnpqrstuvwxyz]{38}$/.test(t.owner) && unsigned(t.collateral) && unsigned(t.debt));
  if (!isObject(value)) return false;
  if (field === "oracle" || field === "system") {
    if (!unsigned(value.price) || typeof value.available !== "boolean" || typeof value.source !== "string" ||
        value.source.length > 2000 || typeof value.height !== "string" || !/^\d{1,20}$/.test(value.height) || BigInt(value.height) <= 0n ||
        (value.available && ((value.price as bigint) < 10000n || (value.price as bigint) > 1000000000000n))) return false;
    return field === "oracle" || ["collateral", "debt", "count", "bank", "assigned", "dust", "sp", "unallocated", "supply"].every(k => unsigned(value[k]));
  }
  if (field === "params") return ["mcr", "borrowFee", "redeemFee", "reserve", "minDebt"].every(k => unsigned(value[k]));
  if (field === "savings") return ["assets", "shares", "offset", "sharePrice", "fees"].every(k => unsigned(value[k])) && typeof value.rate === "string" && value.rate.length <= 2000;
  if (field === "account") return !!address && value.address === address && accountAmounts.every(k =>
    value[k] === null || value[k] === undefined || unsigned(value[k]));
  return unsigned(value.window) && (value.youngest === null || unsigned(value.youngest)) &&
    (value.oldest === null || unsigned(value.oldest)) && Number.isInteger(value.fresh) && Number(value.fresh) >= 0 &&
    Number.isInteger(value.required) && Number(value.required) > 0 && typeof value.height === "string" && /^\d{1,20}$/.test(value.height);
}
export function loadSnapshot(instance: Instance, address: string | null): SavedSnapshot {
  const saved: SavedSnapshot = { value: emptySnapshot(), updated: {} };
  // Public protocol readings may be reused across accounts; balances never are.
  if (address) {
    const common = loadSnapshot(instance, null);
    Object.assign(saved.value, common.value); Object.assign(saved.updated, common.updated);
  }
  try {
    const text = stored(scopeKey(instance, address));
    if (typeof text !== "string" || text.length > 200000) return saved;
    const decoded = JSON.parse(text, (_key, value) => {
      if (isObject(value) && Object.keys(value).length === 1 && typeof value.$imdInteger === "string") {
        if (!/^\d{1,20}$/.test(value.$imdInteger)) throw Error("Invalid cached integer");
        return BigInt(value.$imdInteger);
      }
      return value;
    });
    if (!isObject(decoded) || decoded.network !== config.chainId || decoded.realm !== config.realms[instance] || decoded.instance !== instance || decoded.address !== address ||
        !isObject(decoded.data) || !isObject(decoded.updated)) return saved;
    for (const field of snapshotFields) {
      const at = decoded.updated[field], data = decoded.data[field];
      if (typeof at === "number" && at > 0 && at <= Date.now() + 30000 && Date.now() - at <= 7 * 86400000 && valid(field, data, address)) {
        Object.assign(saved.value, { [field]: { data, error: null } }); saved.updated[field] = at;
      }
    }
  } catch { /* Damaged/blocked storage must not interrupt live reads. */ }
  return saved;
}
export function saveSnapshot(instance: Instance, address: string | null, saved: SavedSnapshot) {
  const data = Object.fromEntries(snapshotFields.map(field => [field, saved.value[field].data]));
  const write = (owner: string | null, entries: typeof data) => store(scopeKey(instance, owner), JSON.stringify({
    network: config.chainId, realm: config.realms[instance], instance, address: owner, data: entries, updated: saved.updated,
  }, (_key, value) => typeof value === "bigint" ? { $imdInteger: value.toString() } : value));
  write(address, data);
  if (address) write(null, { ...data, account: null });
}
function displayAccount(current: Account, previous: Account | null) {
  if (!previous || previous.address !== current.address) return current;
  const data = { ...current };
  for (const field of accountAmounts) {
    if (field === "neededToClose" && current.debt !== null && current.debt !== previous.debt) continue;
    if (data[field] == null && previous[field] != null) data[field] = previous[field];
  }
  if (accountAmounts.some(field => data[field] !== current[field])) data.errors = {};
  return data;
}
export function rememberReading<K extends Field>(saved: SavedSnapshot, field: K, reading: Snapshot[K]) {
  if (reading.error || reading.fromCache || reading.data === null) return;
  const data = field === "account" ? displayAccount(reading.data as Account, saved.value.account.data) : reading.data;
  Object.assign(saved.value, { [field]: { data, error: null } }); saved.updated[field] = Date.now();
}
export function snapshotView(current: Snapshot, saved: SavedSnapshot) {
  const value = emptySnapshot(), reused: Field[] = [];
  for (const field of snapshotFields) {
    const fresh = current[field], last = saved.value[field];
    if (fresh.data === null && last.data !== null) {
      Object.assign(value, { [field]: { data: last.data, error: null, fromCache: true } }); reused.push(field);
    } else if (field === "account" && fresh.data) {
      const data = displayAccount(fresh.data as Account, saved.value.account.data);
      const fromCache = accountAmounts.some(k => data[k] !== (fresh.data as Account)[k]);
      Object.assign(value, { account: { data, error: fresh.error, fromCache } });
      if (fromCache) reused.push(field);
    } else Object.assign(value, { [field]: fresh });
  }
  return { value, reused };
}
const hasReading = <T>(reading: Reading<T>) => reading.data !== null && !reading.error && !reading.fromCache;
export function freshForAction(state: Snapshot, action: Action): boolean {
  const a = state.account.data;
  const account = (...fields: (keyof Account)[]) => hasReading(state.account) && !!a && fields.every(field => a[field] != null);
  const params = hasReading(state.params);
  const price = hasReading(state.oracle) && state.oracle.data!.available;
  switch (action) {
    case "OpenTrove": return params && price && account("native");
    case "AddColl": return params && account("native", "collateral", "debt");
    case "WithdrawColl": case "Borrow": return params && price && account("collateral", "debt");
    case "Repay": case "CloseTrove": return params && account("balance", "debt");
    case "DepositSP": return account("balance");
    case "WithdrawSP": return account("spDeposit");
    case "ClaimSPGains": return account("spGain");
    case "DepositSavings": return hasReading(state.savings) && account("balance");
    case "WithdrawSavings": return hasReading(state.savings) && account("shares");
    case "ClaimSurplus": return account("surplus");
    case "Redeem": return params && hasReading(state.system) && state.system.data!.available && hasReading(state.troves) && account("balance");
    case "Liquidate": return price && hasReading(state.troves);
    default: return false;
  }
}
