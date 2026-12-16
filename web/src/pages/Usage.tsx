import { useEffect, useState } from "react";
import { config, realmLink } from "../config";
import { instanceLabel } from "../instanceLabel";
import { fmt } from "../math";
import { Message, Outside, Panel, Row, Stat } from "../components";
import { cachedUsage, refreshUsage } from "../usage";
import type { UsageSnapshot } from "../usageCore";
import type { PageProps } from "./types";

export function UsageMetrics({ snapshot }: { snapshot: UsageSnapshot | null }) {
  const s = snapshot;
  return <div className="metrics-grid usage-metrics">
    <Stat label="Troves opened" value={s?.trovesOpened.toLocaleString() ?? "—"} note="Lifetime opens, including positions since closed" />
    <Stat label="IMD minted" value={s ? fmt(BigInt(s.minted), 6, 6) : "—"} unit="IMD" note="Gross minting, including fees and reserves; not current supply" />
    <Stat label="Stability Pool deposits" value={s ? fmt(BigInt(s.spDeposits), 6, 6) : "—"} unit="IMD" note={s ? s.spDepositCount + " successful deposits; cumulative, not current TVL" : "Cumulative successful deposits"} />
    <Stat label="Redemptions" value={s ? fmt(BigInt(s.redeemed), 6, 6) : "—"} unit="IMD" note={s ? s.redemptionCount + " successful calls; actual IMD redeemed" : "Actual redeemed amount, not requested amount"} />
    <Stat label="Unique users" value={s?.users.length.toLocaleString() ?? "—"} note="Distinct participating addresses, including operators; not unique people" />
  </div>;
}
export function Usage({ instance, state }: PageProps) {
  const [snapshot, setSnapshot] = useState<UsageSnapshot | null>(() => cachedUsage(instance));
  const [status, setStatus] = useState({ loading: true, error: "", progress: "" });
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    void refreshUsage(instance, controller.signal, setSnapshot, (pages, height) => {
      if (!controller.signal.aborted) setStatus({ loading: true, error: "", progress: "Read " + pages + " pages through block " + height });
    }).then(value => {
      if (!controller.signal.aborted) { setSnapshot(value); setStatus({ loading: false, error: "", progress: "" }); }
    }).catch(error => {
      if (!controller.signal.aborted) setStatus({ loading: false, error: error instanceof Error ? error.message : "Usage read unavailable", progress: "" });
    });
    return () => controller.abort();
  }, [instance, revision, state.oracle.data?.height]);
  const height = state.system.data?.height ?? state.oracle.data?.height;
  const behind = snapshot && height && BigInt(height) > BigInt(snapshot.throughHeight)
    ? (BigInt(height) - BigInt(snapshot.throughHeight)).toString() : null;
  return <>
    <div className="page-heading compact"><div>
      <span className="eyebrow">ACTIVITY YOU CAN VERIFY</span>
      <h1>Usage,<br /><em>on the record.</em></h1>
      <p>Successful chain activity on {config.label} · {instanceLabel(config.network, instance)}. Each instance has separate totals.</p>
    </div><button className="secondary" onClick={() => { setStatus({ loading: true, error: "", progress: "" }); setRevision(v => v + 1); }}>Refresh usage</button></div>
    {(status.loading || status.error) && <Message>{snapshot
      ? "Refreshing indexed activity. Showing the last verified totals."
      : status.loading ? "Reading indexed chain activity…" : "Usage is unavailable. Retry shortly."}</Message>}
    {status.progress && <p className="fine-print" role="status">{status.progress}</p>}
    {status.error && <p className="fine-print">Read details: {status.error}</p>}
    <UsageMetrics snapshot={snapshot} />
    <Panel title="Where these numbers come from" eyebrow="CHAIN COVERAGE">
      <Row label="Network">{config.label} · {config.chainId}</Row>
      <Row label="Verified block range">{snapshot ? snapshot.fromHeight + "–" + snapshot.throughHeight : "—"}</Row>
      <Row label="Last complete read">{snapshot?.updatedAt ? new Date(snapshot.updatedAt).toISOString() : "—"}</Row>
      <Row label="Behind observed chain head">{behind ? behind + " blocks" : snapshot && height ? "0 blocks" : "—"}</Row>
      <p className="fine-print">The public {config.network === "mainnet" ? "mainnet" : "Onyx"} indexer supplies successful transaction results and emitted events. Failed transactions are excluded. Counts cover complete block ranges; an indexer can lag the chain. Partial scans never replace complete totals. Initial public snapshots were built from the same chain reads.</p>
      <p className="fine-print">An open is an event, not a currently open position. Minting includes IMD later burned. Deposits can include the same IMD deposited again. Participating addresses include callers, position owners and keepers; they are not a count of customers or people.</p>
      <Outside href={realmLink(instance)}>Inspect this realm</Outside>
    </Panel>
  </>;
}
