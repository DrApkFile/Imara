import { Message } from "../components";
import type { PageProps } from "./types";

export function AccountStatus({
  state,
  address,
}: Pick<PageProps, "state" | "address">) {
  return !address ? (
    <Message>
      Connect Adena to see your balances and manage your position.
    </Message>
  ) : !state.account.data && !state.account.error ? (
    <Message>Reading your position from Onyx…</Message>
  ) : (
    <>
      {state.account.data?.positionSource && (
        <p className="fine-print read-details">Position and IMD balance: {state.account.data.positionSource}.</p>
      )}
      {state.account.error && (
        <p className="fine-print read-details">
          Read details: {state.account.error}
        </p>
      )}
      {Object.entries(state.account.data?.errors ?? {}).map(
        ([field, error]) => (
          <p className="fine-print read-details" key={field}>
            Read details: {error}
          </p>
        ),
      )}
    </>
  );
}
