import { hashBase64, hashHex } from "./hash";

async function indexed<T>(query: string, signal?: AbortSignal): Promise<T> {
  const url = typeof location !== "undefined" && /^https?:$/.test(location.protocol)
    ? new URL("/indexer", location.origin).href
    : "https://indexer.onyx.testnets.gno.land/graphql/query";
  const timeout = AbortSignal.timeout(15000);
  const response = await fetch(url, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query }), cache: "no-store",
    signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
  });
  if (!response.ok) throw Error("Onyx indexer returned HTTP " + response.status);
  const raw = await response.json();
  if (raw.errors || !raw.data) throw Error("Onyx indexer could not verify this read");
  return raw.data;
}
export async function indexedTransaction(hash: string) {
  const expected = hashHex(hash);
  const data = await indexed<{ getTransactions: {
    hash: string; block_height: number; success: boolean;
    response: { error: string; log: string };
  }[] | null }>(`{getTransactions(where:{hash:{eq:${JSON.stringify(hashBase64(hash))}}},limit:1){hash block_height success response{error log}}}`);
  const tx = data.getTransactions?.[0];
  if (!tx) throw Error("Transaction is not indexed yet");
  if (hashHex(tx.hash) !== expected) throw Error("Indexer returned a different transaction hash");
  if (!Number.isSafeInteger(tx.block_height) || tx.block_height < 1 || typeof tx.success !== "boolean")
    throw Error("Unrecognised indexed transaction");
  if (!tx.success || tx.response.error)
    throw Error("Transaction reverted: " + (tx.response.error || tx.response.log));
  return String(tx.block_height);
}
export async function indexedHeight(signal?: AbortSignal) {
  const data = await indexed<{ latestBlockHeight: number }>("{latestBlockHeight}", signal);
  if (!Number.isSafeInteger(data.latestBlockHeight) || data.latestBlockHeight < 1)
    throw Error("Invalid indexed Onyx height");
  return BigInt(data.latestBlockHeight);
}
