import { Message } from "../components";
import type { PageProps } from "./types";

export function AccountStatus({
  state,
  address,
}: Pick<PageProps, "state" | "address">) {
  return state.loading ? (
    <Message>Reading your position from Onyx…</Message>
  ) : !address ? (
    <Message>
      Connect Adena to see your balances and manage your position.
    </Message>
  ) : state.account.error ? (
    <Message error>{state.account.error}</Message>
  ) : null;
}
