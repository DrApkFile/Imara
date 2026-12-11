import { useEffect, useRef, useState } from "react";
import {
  account,
  oracle,
  freshness,
  emptyReading,
  parameters,
  parseTroves,
  reading,
  render,
  savings,
  system,
  type Account,
  type Oracle,
  type Freshness,
  type Reading,
  type Savings,
  type System,
} from "./chain";
import type { Instance } from "./config";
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
const blank = (): Snapshot => ({
  oracle: emptyReading(),
  system: emptyReading(),
  freshness: emptyReading(),
  params: emptyReading(),
  troves: emptyReading(),
  savings: emptyReading(),
  account: emptyReading(),
});
export function useChain(
  instance: Instance,
  address: string | null,
  revision: number,
) {
  const cache = useRef(new Map<string, Snapshot>());
  const scope = instance + ":" + address;
  const [state, setState] = useState<{
    key: string;
    value: Snapshot;
    loading: boolean;
  }>({ key: "", value: blank(), loading: true });
  const key = instance + ":" + address + ":" + revision;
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
      if (
        pending === 0 &&
        value.oracle.data &&
        value.params.data &&
        !value.oracle.error
      )
        cache.current.set(scope, { ...value });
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
  return { ...current, cached: cache.current.get(scope) ?? null };
}
