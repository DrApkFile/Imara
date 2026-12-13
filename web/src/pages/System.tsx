import { useEffect, useRef, useState } from "react";
import { ShieldCheck } from "lucide-react";
import { config, realmLink } from "../config";
import { parseTroves, reading, render, type Reading } from "../chain";
import { attempt, fmt, ratio, type Trove } from "../math";
import {
  Message,
  Outside,
  Panel,
  Row,
  shortAddress,
  Stat,
} from "../components";
import type { PageProps } from "./types";

export function System({ state, instance, address, busy, submit, canSubmit }: PageProps) {
  const [offset, setOffset] = useState(0);
  const previousPages = useRef(new Map<string, Trove[]>());
  const [page, setPage] = useState<{ key: string; reading: Reading<Trove[]> }>({
    key: "",
    reading: { data: null, error: null },
  });
  const pageKey = instance + ":" + offset + ":" + state.system.data?.height;
  const pageScope = config.chainId + ":" + instance + ":" + offset;
  useEffect(() => {
    if (offset === 0) return;
    const controller = new AbortController();
    void reading(async () =>
      parseTroves(
        await render(instance, "troves/" + offset, controller.signal),
      ),
    ).then((result) => {
      if (!controller.signal.aborted) {
        if (result.data) {
          previousPages.current.set(pageScope, result.data);
          if (previousPages.current.size > 10) previousPages.current.delete(previousPages.current.keys().next().value!);
        }
        setPage({ key: pageKey, reading: result });
      }
    });
    return () => controller.abort();
  }, [instance, offset, pageKey, pageScope]);
  const currentList =
    offset === 0
      ? state.troves
      : page.key === pageKey
        ? page.reading
        : { data: null, error: null };
  const previousList = offset > 0 ? previousPages.current.get(pageScope) : null;
  const staleList = !currentList.data && !!previousList;
  const list = staleList ? { data: previousList!, error: null } : currentList;
  const s = state.system.data,
    p = state.params.data,
    o = state.oracle.data;
  const tcr = s?.available
    ? attempt(() => ratio(s.collateral, s.debt, s.price))
    : null;
  return (
    <>
      <div className="page-heading compact">
        <div>
          <span className="eyebrow">OPEN RULES. OPEN BOOKS.</span>
          <h1>
            Trust starts
            <br />
            <em>with a clear view.</em>
          </h1>
          <p>
            Every total, every trove, every unit in custody. Read directly from
            {config.label}.
          </p>
        </div>
        <Outside href={realmLink(instance)}>Explore the realm</Outside>
      </div>
      {state.system.error && <Message error>{state.system.error}</Message>}
      {staleList && <p className="fine-print" role="status">Refreshing this trove list. Showing the last successful page.</p>}
      <div className="metrics-grid">
        <Stat
          label="GNOT / USD"
          value={o?.available ? "$" + fmt(o.price, 8, 8) : "—"}
          note={
            o?.available
              ? "Freshness enforced by the oracle"
              : "Fresh price unavailable"
          }
        />
        <Stat
          label="System collateral ratio"
          value={tcr !== null && s?.debt ? fmt(tcr, 2, 2) + "%" : "—"}
        />
        <Stat
          label="Collateral locked"
          value={fmt(s?.collateral)}
          unit="GNOT"
        />
        <Stat label="Outstanding debt" value={fmt(s?.debt)} unit="IMD" />
      </div>
      <div className="two-col">
        <Panel
          title="The source of truth"
          eyebrow="ORACLE & PARAMETERS"
          loading={state.loading}
          error={state.params.error || state.oracle.error}
        >
          <Row label="Price source">
            <span className="rate">{o?.source ?? "—"}</span>
          </Row>
          <Row label="Observed block">{o?.height ?? "—"}</Row>
          <Row label="Fresh samples">
            {state.freshness.data
              ? state.freshness.data.fresh +
                " / " +
                state.freshness.data.required +
                " required"
              : "—"}
          </Row>
          <Row label="Freshness window">
            {state.freshness.data
              ? state.freshness.data.window.toString() + " blocks"
              : "—"}
          </Row>
          <Row label="Youngest / oldest sample age">
            {state.freshness.data?.youngest !== null &&
            state.freshness.data?.youngest !== undefined
              ? state.freshness.data.youngest.toString() +
                " / " +
                state.freshness.data.oldest?.toString() +
                " blocks"
              : "—"}
          </Row>
          {state.freshness.error && (
            <Message error>
              Freshness detail unavailable: {state.freshness.error}
            </Message>
          )}
          <Row label="Minimum collateral ratio">
            {p ? fmt(p.mcr, 2, 0) + "%" : "—"}
          </Row>
          <Row label="Minimum net debt">{fmt(p?.minDebt)} IMD</Row>
          <Row label="Liquidation reserve">{fmt(p?.reserve)} IMD</Row>
          <Row label="Borrow / redemption fee">
            {p
              ? fmt(p.borrowFee, 2, 2) + "% / " + fmt(p.redeemFee, 2, 2) + "%"
              : "—"}
          </Row>
          <p className="fine-print">
            {config.network === "mainnet" ? "Live prices: Imara oracle, quorum two of three fixed team-operated attesters; samples expire after 900 blocks. Mainnet funds have real value. Oracle availability is checked at query time." : <>Live prices: Clarion, with at least three fresh attesters. The Imara
            team operates three testnet attesters. Automated checks run every
            20 minutes; posts depend on market moves and a block-height heartbeat.
            Posting pauses December 16, 13:00 UTC. Onyx fallback: December 17, 12:00
            UTC–December 19, 00:00 UTC. DemoFeed expires after 900 blocks.
            Oracle reads enforce freshness at query time.</>}
          </p>
        </Panel>
        <Panel
          title="Every unit accounted for"
          eyebrow="CUSTODY & SUPPLY"
          loading={state.loading}
          error={state.system.error}
        >
          <Row label="Realm bank balance">{fmt(s?.bank, 6, 6)} GNOT</Row>
          <Row label="Assigned collateral & gains">
            {fmt(s?.assigned, 6, 6)} GNOT
          </Row>
          <Row label="Dust / unsolicited transfers">
            {fmt(s?.dust, 6, 6)} GNOT
          </Row>
          <Row label="Unallocated redemption fees">
            {fmt(s?.unallocated, 6, 6)} GNOT
          </Row>
          <Row label="IMD total supply">{fmt(s?.supply)} IMD</Row>
          <Row label="Stability Pool deposits">{fmt(s?.sp)} IMD</Row>
          {s && (
            <div
              className={
                "custody-check " +
                (s.bank < s.assigned || s.supply !== s.debt ? "error" : "")
              }
            >
              <ShieldCheck size={18} />
              {s.bank < s.assigned
                ? "CUSTODY MISMATCH: deficit " +
                  fmt(s.assigned - s.bank, 6, 6) +
                  " GNOT"
                : s.supply !== s.debt
                  ? "Supply / debt mismatch; refresh to reconcile reads"
                  : "Custody covers assigned balances · Supply matches debt"}
            </div>
          )}
          <p className="fine-print">
            Unallocated fees are included in assigned custody. Future SP
            depositors cannot claim fees earned while the pool was empty.
          </p>
        </Panel>
      </div>
      <Panel
        title="The trove ledger"
        eyebrow="ASCENDING NOMINAL COLLATERAL RATIO"
        className="ledger"
      >
        {list.error ? (
          <Message error>{list.error}</Message>
        ) : !list.data ? (
          <Message>Loading troves…</Message>
        ) : list.data.length === 0 ? (
          <div className="empty-state">
            <ShieldCheck size={28} />
            <h3>No open troves on this page</h3>
            <p>Open a trove in Borrow to begin.</p>
          </div>
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Owner</th>
                  <th>Collateral</th>
                  <th>Total debt</th>
                  <th>Collateral ratio</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {list.data.map((t) => {
                  const icr = o?.available
                    ? attempt(() => ratio(t.collateral, t.debt, o.price))
                    : null;
                  const unsafe = icr !== null && p && icr < p.mcr;
                  return (
                    <tr key={t.owner}>
                      <td>
                        <Outside
                          href={realmLink(instance) + ":trove/" + t.owner}
                        >
                          {shortAddress(t.owner)}
                        </Outside>
                        {address === t.owner && (
                          <span className="you-tag">You</span>
                        )}
                      </td>
                      <td>{fmt(t.collateral)} GNOT</td>
                      <td>{fmt(t.debt)} IMD</td>
                      <td>{icr === null ? "—" : fmt(icr, 2, 2) + "%"}</td>
                      <td>
                        {unsafe ? (
                          <button
                            className="text-button"
                            disabled={!address || busy || staleList || (canSubmit && !canSubmit("Liquidate"))}
                            onClick={() => void submit("Liquidate", [t.owner])}
                          >
                            Liquidate
                          </button>
                        ) : (
                          <span className="status-pill">
                            {icr === null
                              ? "Price unavailable"
                              : "Above minimum"}
                          </span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
        <div className="pagination">
          <button
            className="secondary"
            disabled={offset === 0}
            onClick={() => setOffset((v) => Math.max(0, v - 20))}
          >
            Previous
          </button>
          <span>
            Page {Math.floor(offset / 20) + 1} · Up to 20 troves per read
          </span>
          <button
            className="secondary"
            disabled={!s || BigInt(offset + 20) >= s.count}
            onClick={() => setOffset((v) => v + 20)}
          >
            Next
          </button>
        </div>
      </Panel>
    </>
  );
}
