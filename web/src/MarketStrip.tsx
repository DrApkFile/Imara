import { useEffect, useState } from "react";
import { config, type Instance } from "./config";
import { errorText, type Oracle, type Reading } from "./chain";
import { Outside } from "./components";
import { fmt } from "./math";
import { stored, store } from "./persistence";
import { gnotPerImd8, imdPool, imdUsd8, readPoolQuote, tradeLink, validQuote, type PoolQuote } from "./gnoswap";

export function MarketStrip({ instance, revision, oracle }: { instance: Instance; revision: number; oracle: Reading<Oracle> }) {
  const key = "imara.gnoswap.v1." + config.chainId + "." + imdPool();
  const [quote, setQuote] = useState<PoolQuote | null>(() => {
    const saved = stored(key); return validQuote(saved) ? saved : null;
  });
  const [state, setState] = useState<{ revision: number; error: string | null }>({ revision: -1, error: null });
  const hasPool = config.gnoswapPool;
  useEffect(() => {
    if (instance !== "live" || !hasPool) return;
    const controller = new AbortController();
    const timer = setTimeout(() => { void readPoolQuote(controller.signal).then(value => {
      if (controller.signal.aborted) return;
      store(key, value); setQuote(value); setState({ revision, error: null });
    }).catch(error => {
      if (!controller.signal.aborted) setState({ revision, error: errorText(error) });
    }); }, 0);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [key, instance, revision, hasPool]);
  if (instance !== "live") return null;
  if (!hasPool) return <section className="market-strip" aria-label="IMD market price">
    <div><span>IMD on GnoSwap</span><strong>No pool yet</strong>
      <small>There is no IMD pool on {config.label} GnoSwap yet.</small></div>
    <div><span>Target peg</span><strong>$1</strong><small>Imara's target for 1 IMD</small></div>
    <p className="fine-print">IMD trades on GnoSwap on Onyx testnet only for now. The protocol price comes from the Imara oracle, not from a pool.</p>
  </section>;
  const refreshing = state.revision !== revision || !!state.error;
  const freshUsd = !refreshing && oracle.data?.available && !oracle.fromCache && !oracle.error;
  const sqrt = quote ? BigInt(quote.sqrtPriceX96) : null;
  return <section className="market-strip" aria-label="IMD market price">
    <div><span>IMD on GnoSwap</span><strong>{sqrt !== null && freshUsd ? "$" + fmt(imdUsd8(sqrt, oracle.data!.price), 8, 6) : sqrt !== null ? fmt(gnotPerImd8(sqrt), 8, 8) + " GNOT" : "—"}</strong>
      <small>{sqrt !== null ? freshUsd ? fmt(gnotPerImd8(sqrt), 8, 8) + " GNOT / IMD" : "GNOT per IMD · USD unavailable" : state.error ? "Pool quote unavailable" : "Reading pool price…"}{refreshing && quote ? " · refreshing" : ""}</small></div>
    <div><span>Target peg</span><strong>$1</strong><small>Pool spot price · 0.3% fee · small initial position{config.network === "onyx" ? " · Onyx testnet" : ""}</small></div>
    <div><Outside href={tradeLink()}>Trade on GnoSwap</Outside><small>Opens {config.label} on GnoSwap.</small></div>
    <p className="fine-print">{quote ? (refreshing ? "Last pool read" : "Observed pool") + " · block " + quote.height + " · " + new Date(quote.at).toLocaleString() + ". " : ""}
      {freshUsd ? "USD uses the current protocol GNOT/USD oracle. " : "USD conversion needs fresh pool and GNOT/USD oracle reads. "}
      Thin liquidity; execution includes fees and slippage. This price does not set the protocol oracle.</p>
    {state.error && <details className="fine-print"><summary>Pool read details</summary>{state.error}</details>}
  </section>;
}
