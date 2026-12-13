import { useEffect, useRef, useState } from "react";
import {
  account,
  oracle,
  freshness,
  parameters,
  parseTroves,
  reading,
  render,
  readSource,
  backupReadUsed,
  savings,
  system,
  type Account,
  type Oracle,
  type Freshness,
  type Reading,
  type Savings,
  type System,
} from "./chain";
import { config, type Instance } from "./config";
import { emptySnapshot, loadSnapshot, rememberReading, saveSnapshot, snapshotView } from "./snapshotCache";
import type { Params, Trove } from "./math";
export type Snapshot = {
  oracle: Reading<Oracle>;
  system: Reading<System>;
  freshness: Reading<Freshness>;
  params: Reading<Params>;
  troves: Reading<Trove[]>;
  savings: Reading<Savings>;
  account: Reading<Account>;
};
const blank = emptySnapshot;
export function useChain(
  instance: Instance,
  address: string | null,
  revision: number,
) {
  const cache = useRef(new Map<string, ReturnType<typeof loadSnapshot>>());
  const scope = config.chainId + ":" + instance + ":" + address;
  if (!cache.current.has(scope)) cache.current.set(scope, loadSnapshot(instance, address));
  const [state, setState] = useState<{
    key: string;
    value: Snapshot;
    loading: boolean;
  }>({ key: "", value: blank(), loading: true });
  const key = scope + ":" + revision;
  useEffect(() => {
    const controller = new AbortController();
    const signal = controller.signal;
    const value = blank();
    const jobs = {
      oracle: () => oracle(instance, signal),
      params: () => parameters(instance, signal),
      account: () =>
        address
          ? account(instance, address, signal, (data) => {
              if (signal.aborted) return;
              value.account = { data, error: null };
              rememberReading(cache.current.get(scope)!, "account", value.account);
              saveSnapshot(instance, address, cache.current.get(scope)!);
              setState({ key, value: { ...value }, loading: true });
            })
          : Promise.resolve(null),
      system: () => system(instance, signal),
      troves: async () => parseTroves(await render(instance, "troves", signal)),
      savings: () => savings(instance, signal),
      freshness: () => freshness(instance, signal),
    };
    let pending = Object.keys(jobs).length;
    const run = async <K extends keyof Snapshot>(
      name: K,
      job: () => Promise<NonNullable<Snapshot[K]["data"]> | null>,
    ) => {
      const result = await reading(job);
      if (signal.aborted) return;
      Object.assign(value, { [name]: result });
      pending--;
      rememberReading(cache.current.get(scope)!, name, result as Snapshot[K]);
      saveSnapshot(instance, address, cache.current.get(scope)!);
      setState({ key, value: { ...value }, loading: pending > 0 });
    };
    for (const name of Object.keys(jobs) as (keyof Snapshot)[]) {
      // Each result is assigned only to the matching reading above.
      void run(name, jobs[name]);
    }
    return () => controller.abort();
  }, [instance, address, revision, key, scope]);
  const current =
    state.key === key
      ? { ...state.value, loading: state.loading }
      : { ...blank(), loading: true };
  const saved = cache.current.get(scope)!;
  const view = snapshotView(current, saved);
  return { ...current, cached: saved.value, display: view.value, reused: view.reused,
    updatedAt: saved.updated.oracle, readSource: readSource(), usedBackup: backupReadUsed() };
}
