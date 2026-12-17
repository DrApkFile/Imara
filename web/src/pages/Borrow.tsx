import { useEffect, useState } from "react";
import { ArrowDownUp, ShieldCheck, Leaf } from "lucide-react";
import { config } from "../config";
import { useDraft } from "../persistence";
import { errorText, parseParams, render, system } from "../chain";
import {
  add,
  attempt,
  borrowDebt,
  fee,
  fmt,
  liquidationPrice,
  minCollateral,
  minimumBorrow,
  ratio,
  units,
} from "../math";
import { Amount, Message, Outside, Panel, RatioBar, Row } from "../components";
import type { Action } from "../wallet";
import type { PageProps } from "./types";
import { AccountStatus } from "./shared";
import { fundingHint } from "../fundingHint";

export function Borrow(props: PageProps) {
  const { state, address, busy, submit, connect, instance, changeInstance } =
    props;
  const { data: a } = state.account,
    { data: p } = state.params,
    { data: s } = state.oracle;
  const [draft, setDraft] = useDraft("borrow", instance, {
    coll: "",
    borrow: "2",
    adjust: "",
    action: "AddColl",
  });
  const { coll, borrow, adjust } = draft;
  const action = (
    ["AddColl", "WithdrawColl", "Borrow", "Repay", "CloseTrove"].includes(
      draft.action,
    )
      ? draft.action
      : "AddColl"
  ) as Action;
  const setColl = (coll: string) => setDraft({ coll });
  const setBorrow = (borrow: string) => setDraft({ borrow });
  const setAdjust = (adjust: string) => setDraft({ adjust });
  const setAction = (action: Action) => setDraft({ action });
  const [edited, setEdited] = useState({
    coll: coll !== "",
    borrow: borrow !== "2",
    adjust: adjust !== "",
  });
  const [demoMinimum, setDemoMinimum] = useState<{
    value: bigint | null;
    note: string;
  }>({ value: null, note: "Reading Demo minimum…" });
  const open = !!a?.debt;
  const c = units(coll),
    b = units(borrow),
    n = units(adjust);
  const frozen = s?.available === false && !state.oracle.fromCache;
  const risky = action === "Borrow" || action === "WithdrawColl";
  const preview = attempt(() => {
    if (!p) return null;
    if (!open)
      return c !== null && b !== null && b > 0n
        ? { collateral: c, debt: borrowDebt(b, p), charge: fee(b, p.borrowFee) }
        : null;
    if (!a || a.collateral === null || a.debt === null) return null;
    let collateral = a.collateral,
      debt = a.debt;
    if (action === "CloseTrove")
      return { collateral: 0n, debt: 0n, charge: 0n };
    if (n === null || n <= 0n) return null;
    if (action === "AddColl") collateral = add(collateral, n);
    if (action === "WithdrawColl") {
      if (n > collateral) return null;
      collateral -= n;
    }
    if (action === "Borrow") debt = add(debt, add(n, fee(n, p.borrowFee)));
    if (action === "Repay") {
      if (a.balance === null || n > debt - p.reserve || n > a.balance)
        return null;
      debt -= n;
    }
    return {
      collateral,
      debt,
      charge: action === "Borrow" ? fee(n, p.borrowFee) : 0n,
    };
  });
  const icr =
    preview && s?.available
      ? attempt(() => ratio(preview.collateral, preview.debt, s.price))
      : null;
  const lp =
    preview && p
      ? attempt(() => liquidationPrice(preview.collateral, preview.debt, p.mcr))
      : null;
  const collateral = a?.collateral,
    debt = a?.debt;
  const currentICR =
    collateral != null && debt != null && s?.available
      ? attempt(() => ratio(collateral, debt, s.price))
      : null;
  const needed =
    a?.neededToClose ?? (a?.debt != null && p ? (a.debt ? a.debt - p.reserve : 0n) : null);
  const funding = fundingHint(config.network);
  const min =
    s?.available && p
      ? attempt(() =>
          minCollateral(borrowDebt(minimumBorrow(p), p), s.price, p.mcr),
        )
      : null;
  const expensiveLive =
    instance === "live" && config.network === "onyx" && min !== null && min > 50_000_000n;
  useEffect(() => {
    if (!expensiveLive) return;
    const controller = new AbortController();
    void Promise.all([
      system("demo", controller.signal),
      render("demo", "params", controller.signal).then(parseParams),
    ])
      .then(([demo, params]) => {
        if (controller.signal.aborted) return;
        if (!demo.available) {
          setDemoMinimum({
            value: null,
            note: "Demo is frozen: " + demo.source,
          });
          return;
        }
        const value = attempt(() =>
          minCollateral(
            borrowDebt(minimumBorrow(params), params),
            demo.price,
            params.mcr,
          ),
        );
        setDemoMinimum({
          value,
          note:
            value === null
              ? "Demo minimum unavailable."
              : "Plus gas and storage costs.",
        });
      })
      .catch((error) => {
        if (!controller.signal.aborted)
          setDemoMinimum({
            value: null,
            note: "Demo minimum unavailable: " + errorText(error),
          });
      });
    return () => controller.abort();
  }, [expensiveLive, s?.height]);
  let reason: string | null = !address
    ? "Connect Adena to continue"
    : props.canSubmit && !props.canSubmit(open ? action : "OpenTrove")
      ? frozen && (!open || risky) ? "Frozen: price unavailable" : "Refreshing the reads needed for this action…"
    : !p
      ? "Parameters unavailable — retry the chain read"
      : a?.native == null
        ? "GNOT balance unavailable — retry the chain read"
        : !preview
          ? "Enter a valid positive amount (up to 6 decimals)"
          : null;
  if (!reason && preview && p && a) {
    if ((!open || risky) && !s)
      reason = "Price could not be verified. Retry the " + config.label + " connection.";
    else if ((!open || risky) && frozen) reason = "Frozen: price unavailable";
    else if (
      (!open || action !== "CloseTrove") &&
      preview.debt - p.reserve < p.minDebt
    )
      reason = "Net debt must remain at least " + fmt(p.minDebt) + " IMD";
    else if ((!open || risky) && (icr === null || icr < p.mcr))
      reason =
        "Collateral ratio must meet the " + fmt(p.mcr, 2, 0) + "% minimum";
    else if (
      open &&
      (action === "CloseTrove" || action === "Repay") &&
      a.balance === null
    )
      reason = "IMD balance unavailable — retry the chain read";
    else if (
      open &&
      action === "CloseTrove" &&
      a.balance !== null &&
      needed !== null &&
      a.balance < needed
    )
      reason = "You need " + fmt(needed - a.balance) + " more IMD to close";
    else if (
      (!open && c !== null && a.native !== null && c > a.native) ||
      (open &&
        action === "AddColl" &&
        n !== null &&
        a.native !== null &&
        n > a.native)
    )
      reason = "Insufficient GNOT for collateral";
  }
  const go = async () => {
    if (!address) return connect();
    if (reason) return;
    if (!open && b !== null && c !== null)
      await submit("OpenTrove", [b.toString()], c);
    else if (action === "CloseTrove") await submit(action);
    else if (n !== null)
      await submit(
        action,
        action === "AddColl" ? [] : [n.toString()],
        action === "AddColl" ? n : 0n,
      );
  };
  return (
    <>
      <div className="page-heading">
        <div>
          <span className="eyebrow">YOUR ASSETS, MORE POSSIBILITY</span>
          <p className="hero-intro">
            Lock GNOT, mint IMD — a dollar-pegged stablecoin on Gno.land.
          </p>
          <h1>
            Keep your GNOT.
            <br />
            <em>Find your balance.</em>
          </h1>
          <p>
            Borrow IMD against your collateral, with clear rules
            <br className="desktop-break" /> and room to move at your own pace.
          </p>
        </div>
        <div className="hero-art" aria-hidden="true">
          <div className="art-sun" />
          <div className="art-arch" />
          <div className="art-ground" />
          <span>GNOT in. Possibility out.</span>
        </div>
      </div>
      <div className="two-col borrow-grid">
        <Panel
          id="trove"
          title={open ? "Adjust your trove" : "Make room for more"}
          eyebrow={open ? "YOUR BORROWING POSITION" : "OPEN A TROVE"}
        >
          <AccountStatus state={state} address={address} />
          {state.params.error && (
            <>
              <Message error>Parameters unavailable.</Message>
              <p className="fine-print read-details">
                Read details: {state.params.error}
              </p>
            </>
          )}
          {open ? (
            <>
              <label className="select-label" htmlFor="adjust-action">
                What would you like to do?
                <select
                  id="adjust-action"
                  value={action}
                  onChange={(e) => {
                    setAction(e.target.value as Action);
                    setAdjust("");
                    setEdited((value) => ({ ...value, adjust: false }));
                  }}
                >
                  <option value="AddColl">Add collateral</option>
                  <option value="WithdrawColl">Withdraw collateral</option>
                  <option value="Borrow">Borrow more IMD</option>
                  <option value="Repay">Repay IMD</option>
                  <option value="CloseTrove">Close trove</option>
                </select>
              </label>
              {action !== "CloseTrove" && (
                <Amount
                  label={
                    action === "AddColl" || action === "WithdrawColl"
                      ? "Collateral amount"
                      : "IMD amount"
                  }
                  value={adjust}
                  onChange={(value) => {
                    setAdjust(value);
                    setEdited((previous) => ({ ...previous, adjust: true }));
                  }}
                  unit={
                    action === "AddColl" || action === "WithdrawColl"
                      ? "GNOT"
                      : "IMD"
                  }
                  id="adjust-amount"
                />
              )}
            </>
          ) : (
            <>
              <Amount
                label="Your collateral"
                value={coll}
                onChange={(value) => {
                  setColl(value);
                  setEdited((previous) => ({ ...previous, coll: true }));
                }}
                unit="GNOT"
                id="open-collateral"
              />
              <div className="input-divider">
                <ArrowDownUp size={17} />
              </div>
              <Amount
                label="You borrow"
                value={borrow}
                onChange={(value) => {
                  setBorrow(value);
                  setEdited((previous) => ({ ...previous, borrow: true }));
                }}
                unit="IMD"
                id="open-borrow"
              />
            </>
          )}
          <RatioBar
            value={preview?.debt === 0n ? null : icr}
            minimum={p?.mcr ?? null}
          />
          <div className="details">
            <Row label="One-time borrowing fee">{fmt(preview?.charge)} IMD</Row>
            <Row label="Liquidation below">{fmt(lp, 8, 8)} USD / GNOT</Row>
            <Row label="Total debt after action">{fmt(preview?.debt)} IMD</Row>
            {!open && (
              <Row label="Refundable liquidation reserve">
                {fmt(p?.reserve)} IMD
              </Row>
            )}
          </div>
          {reason &&
            address &&
            (open
              ? action === "CloseTrove" || edited.adjust
              : edited.coll && (borrow !== "" || edited.borrow)) && (
              <p className="form-hint">{reason}</p>
            )}
          <button
            className="primary full"
            disabled={busy || (!!address && !!reason)}
            onClick={() => void go()}
          >
            {busy
              ? "Waiting for Adena…"
              : !address
                ? "Connect Adena"
                : open
                  ? action === "CloseTrove"
                    ? "Close trove"
                    : "Confirm adjustment"
                  : "Open trove"}
          </button>
          <p className="fine-print">
            Collateral stays in the realm. Adena shows gas and storage costs
            before you sign. Leave GNOT for transaction costs.
          </p>
          {!open && config.network === "mainnet" && (
            <p className="fine-print">
              To close later you'll need about 0.5% more IMD than you receive,
              and mainnet has no IMD market yet. Withdrawing collateral needs a
              live price, which is scheduled to stop on 22 December.
            </p>
          )}
        </Panel>
        <div className="stack">
          <Panel
            title="A clear view of your position"
            eyebrow="AT A GLANCE"
            loading={state.loading}
            error={state.account.error}
          >
            <div className="position-head">
              <span className="icon-tile">
                <ShieldCheck size={24} />
              </span>
              <span>
                {a?.debt
                  ? "Your trove is open"
                  : address && a
                    ? "Your next chapter starts here"
                    : "Your position, on your terms"}
              </span>
            </div>
            <div className="details">
              <Row label="Locked collateral">{fmt(a?.collateral)} GNOT</Row>
              <Row label="Current collateral ratio">
                {a?.debt && currentICR !== null
                  ? fmt(currentICR, 2, 2) + "%"
                  : "—"}
              </Row>
              <Row label="IMD needed to close">{fmt(needed)} IMD</Row>
              <Row label="Your IMD balance">{fmt(a?.balance)} IMD</Row>
              <Row label="Shortfall to close">
                {needed !== null && a?.balance != null
                  ? fmt(needed > a.balance ? needed - a.balance : 0n)
                  : "—"}{" "}
                IMD
              </Row>
              <Row label="Available GNOT">{fmt(a?.native)} GNOT</Row>
            </div>
            {needed !== null && a?.balance != null && needed > a.balance && (
              <Message>
                The borrowing fee is part of your debt. Obtain the additional
                IMD before closing.
              </Message>
            )}
            {a?.surplus != null && a.surplus > 0n && (
              <button
                className="secondary full"
                disabled={busy || (props.canSubmit && !props.canSubmit("ClaimSurplus"))}
                onClick={() => void submit("ClaimSurplus")}
              >
                Claim {fmt(a.surplus)} GNOT surplus
              </button>
            )}
          </Panel>
          <div className="soft-card">
            <Leaf size={22} />
            <h3>Start small. Stay in control.</h3>
            <p>
              {funding.lead} The smallest permitted trove
              currently needs {fmt(min, 6, 6)} GNOT collateral, plus transaction
              costs.
            </p>
            {funding.faucet && <Outside href={config.faucet}>Get test GNOT</Outside>}
            {expensiveLive && (
              <div className="demo-suggestion">
                <p>
                  Try it cheaply in Demo (min ~{fmt(demoMinimum.value)} GNOT)
                </p>
                <button
                  className="secondary"
                  disabled={busy}
                  onClick={() => changeInstance("demo")}
                >
                  Switch to Demo
                </button>
                <p className="fine-print">{demoMinimum.note}</p>
              </div>
            )}
            <p className="fine-print">
              The minimum includes borrowing fee and reserve at the chain price.
              Keep a buffer above {p ? fmt(p.mcr, 2, 0) : "—"}%.
            </p>
          </div>
        </div>
      </div>
    </>
  );
}
