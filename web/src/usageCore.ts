// Shared by the browser and the read-only snapshot builder. No wallet APIs.
export type UsageSnapshot = {
  version: 1; chainId: string; realm: string; fromHeight: number; throughHeight: number;
  updatedAt: string; trovesOpened: number; minted: string; spDeposits: string;
  spDepositCount: number; redeemed: string; redemptionCount: number; users: string[];
};
export type IndexedUsageTx = {
  hash: string; index: number; block_height: number; success: boolean;
  messages: { value: { __typename?: string; caller?: string; pkg_path?: string } }[] | null;
  response: { error: string; events: {
    __typename: string; type?: string; pkg_path?: string;
    attrs?: { key: string; value: string }[] | null;
  }[] | null };
};
const addressPattern = /^g1[023456789acdefghjklmnpqrstuvwxyz]{38}$/;
function integer(value: unknown): asserts value is number {
  if (!Number.isSafeInteger(value) || (value as number) < 0) throw Error("Invalid usage block or count");
}
function amount(value: unknown): bigint {
  if (typeof value !== "string" || !/^(0|[1-9]\d*)$/.test(value) || value.length > 80)
    throw Error("Invalid indexed usage amount");
  return BigInt(value);
}
export function emptyUsage(chainId: string, realm: string, fromHeight: number): UsageSnapshot {
  integer(fromHeight);
  if (!fromHeight) throw Error("Activation block is required");
  return { version: 1, chainId, realm, fromHeight, throughHeight: fromHeight - 1,
    updatedAt: "", trovesOpened: 0, minted: "0", spDeposits: "0", spDepositCount: 0,
    redeemed: "0", redemptionCount: 0, users: [] };
}
export function validateUsage(raw: unknown, chainId: string, realm: string): UsageSnapshot {
  const s = raw as UsageSnapshot;
  if (!s || s.version !== 1 || s.chainId !== chainId || s.realm !== realm)
    throw Error("Usage snapshot belongs to another network or realm");
  for (const value of [s.fromHeight, s.throughHeight, s.trovesOpened, s.spDepositCount, s.redemptionCount]) integer(value);
  if (!s.fromHeight || s.throughHeight < s.fromHeight - 1) throw Error("Invalid usage coverage");
  amount(s.minted); amount(s.spDeposits); amount(s.redeemed);
  if (!Array.isArray(s.users) || s.users.some(user => typeof user !== "string" || !addressPattern.test(user)) || new Set(s.users).size !== s.users.length)
    throw Error("Invalid usage participants");
  if (s.throughHeight >= s.fromHeight && (!s.updatedAt || !Number.isFinite(Date.parse(s.updatedAt)))) throw Error("Invalid usage timestamp");
  return structuredClone(s);
}
export function addUsage(s: UsageSnapshot, txs: IndexedUsageTx[]): UsageSnapshot {
  const next = structuredClone(s), users = new Set(s.users);
  for (const tx of txs) {
    if (typeof tx.success !== "boolean" || !tx.response || typeof tx.response.error !== "string") throw Error("Invalid usage transaction result");
    if (!tx.success || tx.response.error) continue;
    for (const { value } of tx.messages ?? []) {
      if (value.__typename === "MsgCall" && value.pkg_path === s.realm) {
        if (!value.caller || !addressPattern.test(value.caller)) throw Error("Invalid indexed caller");
        users.add(value.caller);
      }
    }
    for (const event of tx.response.events ?? []) {
      if (event.__typename !== "GnoEvent") continue;
      const entries = event.attrs ?? [];
      if (new Set(entries.map(a => a.key)).size !== entries.length) throw Error("Duplicate usage event attribute");
      const attrs = Object.fromEntries(entries.map(a => [a.key, a.value]));
      if (event.pkg_path === "gno.land/p/nt/grc20/v0" && event.type === "Transfer" &&
          attrs.token === s.realm + ".IMD.0000000" && attrs.from === "")
        next.minted = (amount(next.minted) + amount(attrs.value)).toString();
      if (event.pkg_path !== s.realm) continue;
      if (event.type === "trove_open") next.trovesOpened++;
      if (event.type === "sp_deposit") {
        next.spDepositCount++; next.spDeposits = (amount(next.spDeposits) + amount(attrs.amount)).toString();
      }
      if (event.type === "redeem") {
        next.redemptionCount++; next.redeemed = (amount(next.redeemed) + amount(attrs.redeemed)).toString();
      }
      // Includes owners/keepers in indirect realm calls; addresses, not people.
      if (/^(trove_|sp_|savings_|redeem$|surplus_claim$)/.test(event.type ?? "")) {
        for (const key of ["owner", "redeemer", "liquidator"]) {
          if (attrs[key]) {
            if (!addressPattern.test(attrs[key])) throw Error("Invalid indexed participant");
            users.add(attrs[key]);
          }
        }
      }
    }
  }
  next.users = [...users].sort();
  return next;
}
export type UsageReader = <T>(query: string, signal?: AbortSignal) => Promise<T>;
export const usageFields = `hash index block_height success messages{value{__typename ...on MsgCall{caller pkg_path}}} response{error events{__typename ...on GnoEvent{type pkg_path attrs{key value}}}}`;
export async function scanUsage(seed: UsageSnapshot, read: UsageReader, signal?: AbortSignal,
  progress?: (pages: number, height: number) => void, maxPages = 400): Promise<UsageSnapshot> {
  const { latestBlockHeight: tip } = await read<{ latestBlockHeight: number }>("{latestBlockHeight}", signal);
  integer(tip);
  if (!tip || tip < seed.throughHeight) throw Error("Usage indexer is behind the last verified snapshot");
  let result = structuredClone(seed), height = seed.throughHeight;
  const hashes = new Set<string>();
  for (let page = 0; page < maxPages; page++) {
    signal?.throwIfAborted();
    // Nested realm filters and compound cursors are unreliable on Onyx. Use
    // simple height filters and explicitly finish the boundary block instead.
    const data = await read<{ getTransactions: IndexedUsageTx[] | null }>(`{getTransactions(where:{block_height:{gt:${height},lt:${tip + 1}}},order:{heightAndIndex:ASC},limit:500){${usageFields}}}`, signal);
    if (data.getTransactions !== null && !Array.isArray(data.getTransactions)) throw Error("Usage indexer returned an incomplete page");
    let txs = data.getTransactions ?? [];
    if (!txs.length) {
      result.throughHeight = tip; result.updatedAt = new Date().toISOString();
      return result;
    }
    const last = txs[txs.length - 1].block_height;
    integer(last);
    const boundary = await read<{ getTransactions: IndexedUsageTx[] | null }>(`{getTransactions(where:{block_height:{eq:${last}}},order:{heightAndIndex:ASC},limit:10000){${usageFields}}}`, signal);
    const tail = boundary.getTransactions;
    if (!Array.isArray(tail) || !tail.length || tail.length >= 10000 ||
        tail.some((tx, i) => tx.block_height !== last || tx.index !== i) ||
        txs.filter(tx => tx.block_height === last).some(tx => !tail.some(b => b.hash === tx.hash)))
      throw Error("Usage boundary block is incomplete");
    txs = [...txs.filter(tx => tx.block_height !== last), ...tail];
    let previousHeight = height, previousIndex = -1;
    for (const tx of txs) {
      integer(tx.block_height); integer(tx.index);
      if (tx.block_height > tip || tx.block_height < seed.fromHeight || tx.block_height <= height ||
          tx.block_height < previousHeight || (tx.block_height === previousHeight && tx.index <= previousIndex) ||
          !tx.hash || hashes.has(tx.hash)) throw Error("Usage indexer did not advance its verified cursor");
      hashes.add(tx.hash); previousHeight = tx.block_height; previousIndex = tx.index;
    }
    result = addUsage(result, txs); height = last;
    progress?.(page + 1, height);
  }
  throw Error("Usage scan incomplete; keeping the last fully covered snapshot");
}
