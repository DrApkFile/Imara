import { config } from "./config";
import type { Freshness, Oracle, Reading } from "./chain";
import { fmt } from "./math";

export function chainStatus(system: Reading<Oracle>) {
  return system.error
    ? "unreachable"
    : system.data
      ? system.data.available
        ? "available"
        : "frozen"
      : "loading";
}

export function ChainNotice({
  system,
  cached,
  freshness,
  sourceLabel = "GNOT/USD",
  retry,
}: {
  system: Reading<Oracle>;
  cached?: Oracle | null;
  freshness?: Reading<Freshness>;
  sourceLabel?: string;
  retry: () => void;
}) {
  const status = chainStatus(system);
  if (status === "unreachable")
    return (
      <div className="frozen-banner connection-error" role="status">
        <div>
          <strong>
            {system.error?.startsWith("RPC network mismatch")
              ? "RPC network mismatch — Retry"
              : system.error?.startsWith(config.label + " RPC is syncing")
                ? config.label + " node is syncing — Retry"
                : "Can't reach " + (config.network === "onyx" ? "Onyx" : "Mainnet") + " right now — Retry"}
          </strong>
          <p>{system.error}. Oracle status could not be verified.</p>
          {cached && (
            <p>
              Last successful snapshot · block {cached.height}: Historical
              price: {cached.available ? "$" + fmt(cached.price, 8, 8) : "—"}.
              Cached data is for reference; transaction previews require fresh
              reads.
            </p>
          )}
          <button className="secondary" onClick={retry}>
            Retry
          </button>
        </div>
      </div>
    );
  if (status !== "frozen") return null;
  return (
    <div className="frozen-banner" role="status">
      <div>
        <strong>Frozen: price unavailable</strong>
        {freshness?.data && (
          <p>
            {sourceLabel}: {freshness.data.fresh} of {freshness.data.required}{" "}
            required fresh attestations. Freshness window:{" "}
            {freshness.data.window.toString()} blocks.
          </p>
        )}
        <p>
          {system.data!.source}. Borrowing, collateral withdrawal, liquidation
          and redemption are paused. Repay, Add collateral, Close, Stability
          Pool and Savings remain available.
        </p>
      </div>
    </div>
  );
}
