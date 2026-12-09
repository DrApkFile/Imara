import { useEffect, useState } from "react";
import {
  account,
  freshness,
  emptyReading,
  parseParams,
  parseTroves,
  reading,
  render,
  savings,
  system,
  type Account,
  type Freshness,
  type Reading,
  type Savings,
  type System,
} from "./chain";
import type { Instance } from "./config";
import type { Params, Trove } from "./math";
export type Snapshot = {
  system: Reading<System>;
  freshness: Reading<Freshness>;
  params: Reading<Params>;
  troves: Reading<Trove[]>;
  savings: Reading<Savings>;
  account: Reading<Account>;
};
const blank = (): Snapshot => ({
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
  const [state, setState] = useState<{
    key: string;
    value: Snapshot;
    loading: boolean;
  }>({ key: "", value: blank(), loading: true });
  const key = instance + ":" + address + ":" + revision;
  useEffect(() => {
    const controller = new AbortController();
    const signal = controller.signal;
    const load = async () => {
      const [sys, params, troves, vault, user, age] = await Promise.all([
        reading(() => system(instance, signal)),
        reading(async () =>
          parseParams(await render(instance, "params", signal)),
        ),
        reading(async () =>
          parseTroves(await render(instance, "troves", signal)),
        ),
        reading(() => savings(instance, signal)),
        address
          ? reading(() => account(instance, address, signal))
          : Promise.resolve(emptyReading<Account>()),
        reading(() => freshness(instance, signal)),
      ]);
      if (!signal.aborted)
        setState({
          key,
          value: {
            system: sys,
            freshness: age,
            params,
            troves,
            savings: vault,
            account: user,
          },
          loading: false,
        });
    };
    void load();
    return () => controller.abort();
  }, [instance, address, revision, key]);
  return state.key === key
    ? { ...state.value, loading: state.loading }
    : { ...blank(), loading: true };
}
