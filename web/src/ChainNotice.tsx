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
  refreshing = false,
  updatedAt,
  details,
}: {
  system: Reading<Oracle>;
  cached?: Oracle | null;
  freshness?: Reading<Freshness>;
  sourceLabel?: string;
  retry: () => void;
  refreshing?: boolean;
  updatedAt?: number;
  details?: string[];
}) {
  const status = chainStatus(system);
  const problems = details?.length ? details : system.error ? [system.error] : [];
  if (status !== "frozen" && (status === "unreachable" || (cached && (refreshing || status === "loading"))))
    return (
      <div className="refreshing-note" role="status">
        <div>
          <strong>Refreshing {config.network === "onyx" ? "Onyx" : "Mainnet"} data…</strong>
          {cached && (
            <p>
              Last successful price read · block {cached.height}{updatedAt ? " · " + new Date(updatedAt).toLocaleString() : ""}: Historical
              price: {cached.available ? "$" + fmt(cached.price, 8, 8) : "—"}.
              {" "}Showing saved values while refreshing. Actions require fresh reads.
            </p>
          )}
          {!cached && <p>Waiting for the first successful read. Retrying the connection.</p>}
          {problems.length > 0 && <details className="fine-print"><summary>Connection details</summary>
            {problems.map((problem, index) => <p key={index}>{problem}</p>)}
          </details>}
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
        {refreshing && <p>Refreshing other chain figures. Saved figures are for reference.</p>}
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
