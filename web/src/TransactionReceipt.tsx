import { useState } from "react";
import { Copy, Check } from "lucide-react";
import { actionNames, type Activity } from "./activity";
import { transactionLink } from "./chain";
import { Outside } from "./components";
import { attempt } from "./math";
import { config } from "./config";
import { instanceLabel } from "./instanceLabel";

export function TransactionReceipt({ entry, compact = false }: { entry: Activity; compact?: boolean }) {
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState(false);
  const link = entry.hash ? attempt(() => transactionLink(entry.hash!)) : null;
  return <article className={"transaction-receipt " + (entry.state === "failed" ? "error" : "")}
    role={compact ? undefined : "status"}>
    <div className="receipt-heading"><strong>{actionNames[entry.action] ?? entry.action}</strong>
      <span className="receipt-state">{instanceLabel(config.network, entry.instance)} · {entry.state === "review" ? "Review in Adena" : entry.state === "unconfirmed" ? "Awaiting confirmation" : entry.state}</span></div>
    <p className="receipt-amount">{entry.amount}</p>
    <p>{entry.message}</p>
    {entry.hash && <div className="receipt-hash"><code>{entry.hash}</code>
      <button className="copy-hash" aria-label="Copy transaction hash" onClick={async () => {
        try { await navigator.clipboard.writeText(entry.hash!); setCopied(true); setCopyError(false); }
        catch { setCopyError(true); }
      }}>{copied ? <Check size={14} /> : <Copy size={14} />}{copied ? "Copied" : "Copy hash"}</button>
      {link && <Outside href={link}>View on GnoScan</Outside>}
      {copyError && <span className="fine-print">Could not copy. Select the hash to copy it.</span>}
    </div>}
    {compact && <time dateTime={entry.at}>{new Date(entry.at).toLocaleString()}</time>}
  </article>;
}
export function RecentActivity({ entries }: { entries: Activity[] }) {
  return <section className="recent-activity" aria-label="Recent activity">
    <h2>Recent activity</h2>
    <p className="fine-print">Transactions from this browser, saved for your connected address.</p>
    {entries.length ? entries.map((entry) => <TransactionReceipt key={entry.id + ":" + entry.hash} entry={entry} compact />)
      : <p className="fine-print">Your next transaction will appear here.</p>}
  </section>;
}
