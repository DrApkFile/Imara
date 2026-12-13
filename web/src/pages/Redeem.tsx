import { ArrowDownUp } from "lucide-react";
import { realmLink } from "../config";
import { errorText } from "../chain";
import { fmt, redemption, units } from "../math";
import {
  Amount,
  Message,
  Outside,
  Panel,
  Row,
  shortAddress,
} from "../components";
import type { PageProps } from "./types";
import { AccountStatus } from "./shared";
import { useDraft } from "../persistence";

export function Redeem({
  state,
  address,
  busy,
  submit,
  connect,
  instance,
  canSubmit,
}: PageProps) {
  const [draft, setDraft] = useDraft("redeem", instance, { amount: "" });
  const amount = draft.amount;
  const setAmount = (amount: string) => setDraft({ amount });
  const n = units(amount);
  const s = state.system.data,
    p = state.params.data,
    troves = state.troves.data,
    a = state.account.data;
  let preview: ReturnType<typeof redemption> | null = null,
    problem: string | null = null;
  try {
    if (n !== null && n > 0n && s?.available && p && troves)
      preview = redemption(n, s.price, p, troves, s.collateral, s.debt);
  } catch (e) {
    problem = errorText(e);
  }
  const valid =
    (!canSubmit || canSubmit("Redeem")) &&
    !!preview &&
    preview.actual > 0n &&
    a?.balance != null &&
    a.balance >= preview.actual;
  return (
    <>
      <div className="page-heading compact">
        <div>
          <span className="eyebrow">THE DOLLAR ANCHOR</span>
          <h1>
            One IMD.
            <br />
            <em>A dollar of possibility.</em>
          </h1>
          <p>
            Redeem against the lowest-ratio eligible troves at the oracle price.
          </p>
        </div>
      </div>
      <div className="two-col">
        <Panel title="Redeem your IMD" eyebrow="IMD TO GNOT">
          <AccountStatus state={state} address={address} />
          {state.troves.error && <Message error>{state.troves.error}</Message>}
          {state.params.error && <Message error>{state.params.error}</Message>}
          <Amount
            label="IMD to redeem"
            value={amount}
            onChange={setAmount}
            unit="IMD"
            id="redeem-amount"
          />
          <div className="payout">
            <span>You receive after fee</span>
            <strong>
              {fmt(preview?.payout, 6, 6)} <small>GNOT</small>
            </strong>
          </div>
          <div className="details">
            <Row label="IMD actually redeemed">{fmt(preview?.actual)} IMD</Row>
            <Row label="Redemption fee">{fmt(preview?.fee, 6, 6)} GNOT</Row>
            <Row label="Oracle price">
              {s?.available ? fmt(s.price, 8, 8) : "—"} USD / GNOT
            </Row>
            <Row label="Your IMD balance">{fmt(a?.balance)} IMD</Row>
          </div>
          {problem && <Message error>{problem}</Message>}
          {preview && n && preview.actual < n && (
            <Message>
              The remaining amount cannot be redeemed in this call because of
              minimum debt, eligibility or the 20-trove limit.
            </Message>
          )}
          {preview && a?.balance != null && a.balance < preview.actual && (
            <Message error>Insufficient IMD balance.</Message>
          )}
          <button
            className="primary full"
            disabled={busy || !s?.available || (!!address && !valid)}
            onClick={() =>
              address
                ? n !== null &&
                  p &&
                  void submit("Redeem", [n.toString(), p.redeemFee.toString()])
                : void connect()
            }
          >
            {address ? "Redeem IMD" : "Connect Adena"}
          </button>
          <p className="fine-print">
            The preview follows the on-chain index and integer rounding,
            inspecting at most 20 troves. Prices and positions may change before
            execution; the transaction sets the fee limit shown above.
          </p>
        </Panel>
        <Panel
          title="The path of your redemption"
          eyebrow="TRANSPARENT BY DEFAULT"
        >
          {state.loading ? (
            <Message>Reading eligible troves…</Message>
          ) : state.troves.error ? (
            <Message error>{state.troves.error}</Message>
          ) : !s ? (
            <Message>
              Price could not be verified. Retry the Onyx connection.
            </Message>
          ) : !s.available ? (
            <Message>
              Frozen: price unavailable. A redemption needs a fresh oracle
              price.
            </Message>
          ) : preview?.steps.length ? (
            <ol className="redemption-path">
              {preview.steps.map((t) => (
                <li key={t.owner}>
                  <span className="path-dot" />
                  <div>
                    <Outside href={realmLink(instance) + ":trove/" + t.owner}>
                      {shortAddress(t.owner)}
                    </Outside>
                    <p>
                      {fmt(t.amount)} IMD · {fmt(t.collateral, 6, 6)} GNOT ·{" "}
                      {t.full ? "Full redemption" : "Partial redemption"}
                    </p>
                  </div>
                </li>
              ))}
            </ol>
          ) : (
            <div className="empty-state">
              <ArrowDownUp size={32} />
              <h3>
                {troves?.length === 0
                  ? "No troves to redeem against"
                  : preview
                    ? "No eligible redemption in this call"
                    : "See exactly where it goes"}
              </h3>
              <p>
                {troves?.length === 0
                  ? "There are no open troves available in this instance."
                  : preview
                    ? "Minimum debt, collateral ratios or the 20-trove limit prevented a redemption."
                    : "Enter an amount to see the troves your redemption would touch."}
              </p>
            </div>
          )}
          <div className="soft-note">
            <h3>A floor with clear boundaries</h3>
            <p>
              Troves below the minimum collateral ratio are skipped. Redemptions
              pause when the system ratio is below that minimum. Small partial
              redemptions stop before creating dust debt.
            </p>
          </div>
        </Panel>
      </div>
    </>
  );
}
