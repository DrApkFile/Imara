import { useState } from "react";
import { X } from "lucide-react";
import { config, type Instance } from "./config";

const storageKey = "imara.start-here.dismissed.v1";
export function StartHere({ instance }: { instance: Instance }) {
  const [dismissed, setDismissed] = useState(() => {
    try {
      return localStorage.getItem(storageKey) === "true";
    } catch {
      return false;
    }
  });
  if (dismissed || config.network === "mainnet") return null;
  const query = instance === "demo" ? "?instance=demo" : "";
  return (
    <section className="start-here" aria-label="Start here">
      <div className="start-here-heading">
        <strong>Start here</strong>
        <button
          aria-label="Dismiss Start here"
          className="text-button"
          onClick={() => {
            setDismissed(true);
            try {
              localStorage.setItem(storageKey, "true");
            } catch {
              // Dismiss for this visit when storage is unavailable.
            }
          }}
        >
          <X size={16} />
        </button>
      </div>
      <ol>
        <li>
          <a href={config.faucet} target="_blank" rel="noreferrer">
            Get test GNOT
          </a>
        </li>
        <li>
          <a href={"/borrow" + query + "#trove"}>Open a trove</a>
        </li>
        <li>
          <a href={"/earn" + query + "#stability-pool"}>
            Deposit IMD to the Stability Pool
          </a>
        </li>
        <li>
          <a href={"/earn" + query + "#savings"}>Earn in Savings</a>
        </li>
      </ol>
    </section>
  );
}
