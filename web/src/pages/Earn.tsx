import { Droplets, Leaf, ShieldCheck } from "lucide-react";
import { config } from "../config";
import {
  assetsForShares,
  attempt,
  fmt,
  sharesForDeposit,
  units,
} from "../math";
import { Amount, Message, Panel, Row, Stat } from "../components";
import type { PageProps } from "./types";
import { AccountStatus } from "./shared";
import { useDraft } from "../persistence";

export function Earn({
  state,
  address,
  busy,
  submit,
  connect,
  instance,
  canSubmit,
}: PageProps) {
  const a = state.account.data,
    vault = state.savings.data;
  const rate = vault?.rate.match(/^(\d+(?:\.\d+)?%)/)?.[1];
  const [draft, setDraft] = useDraft("earn", instance, {
    spMode: "deposit",
    spAmount: "",
    saveMode: "deposit",
    saveAmount: "",
  });
  const { spAmount, saveAmount } = draft;
  const spMode = draft.spMode === "withdraw" ? "withdraw" : "deposit";
  const saveMode = draft.saveMode === "withdraw" ? "withdraw" : "deposit";
  const setSPMode = (spMode: string) => setDraft({ spMode });
  const setSPAmount = (spAmount: string) => setDraft({ spAmount });
  const setSaveMode = (saveMode: string) => setDraft({ saveMode });
  const setSaveAmount = (saveAmount: string) => setDraft({ saveAmount });
  const sp = units(spAmount),
    sv = units(saveAmount);
  const shares =
    vault && sv !== null
      ? attempt(() =>
          saveMode === "deposit"
            ? sharesForDeposit(sv, vault.assets, vault.shares)
            : assetsForShares(sv, vault.assets, vault.shares),
        )
      : null;
  const spValid =
    (!canSubmit || canSubmit(spMode === "deposit" ? "DepositSP" : "WithdrawSP")) &&
    !!a &&
    sp !== null &&
    sp > 0n &&
    (spMode === "deposit"
      ? a.balance !== null && sp <= a.balance
      : a.spDeposit !== null && a.spDeposit > 0n);
  const svValid =
    (!canSubmit || canSubmit(saveMode === "deposit" ? "DepositSavings" : "WithdrawSavings")) &&
    !!a &&
    !!vault &&
    sv !== null &&
    sv > 0n &&
    shares !== null &&
    (saveMode === "deposit"
      ? a.balance !== null && sv <= a.balance && shares > 0n
      : a.shares !== null && sv <= a.shares);
  return (
    <>
      <div className="page-heading compact">
        <div>
          <span className="eyebrow">PUT YOUR IMD TO WORK</span>
          <h1>
            Steady by design.
            <br />
            <em>Shared by everyone.</em>
          </h1>
          <p>Two ways to participate. Every balance comes from the chain.</p>
          <p className="fine-print">
            No lockup. You can withdraw any time, even while the price is frozen.
          </p>
        </div>
      </div>
      <AccountStatus state={state} address={address} />
      <div className="two-col">
        <Panel
          id="stability-pool"
          title="The Stability Pool"
          eyebrow="STABILITY, TOGETHER"
          loading={state.loading}
          error={state.account.error || state.system.error}
        >
          <div className="feature-intro">
            <span className="icon-tile">
              <ShieldCheck />
            </span>
            <p>
              Your IMD absorbs liquidated debt. In return, you receive GNOT
              collateral. Deposits can decrease during liquidations.
            </p>
          </div>
          <div className="stat-pair">
            <Stat
              label="Your compounded deposit"
              value={fmt(a?.spDeposit)}
              unit="IMD"
            />
            <Stat
              label="Pending GNOT gains"
              value={fmt(a?.spGain)}
              unit="GNOT"
            />
          </div>
          <Row label="Total pool deposits">
            {fmt(state.system.data?.sp)} IMD
          </Row>
          {a && a.spDeposit === 0n && (
            <Message>
              You have no current IMD deposit. Any pending GNOT gains can still
              be claimed.
            </Message>
          )}
          <div className="segmented action-tabs">
            <button
              aria-pressed={spMode === "deposit"}
              onClick={() => setSPMode("deposit")}
            >
              Deposit
            </button>
            <button
              aria-pressed={spMode === "withdraw"}
              onClick={() => setSPMode("withdraw")}
            >
              Withdraw
            </button>
          </div>
          <Amount
            label={
              spMode === "deposit"
                ? "IMD to deposit"
                : "IMD to withdraw (up to your deposit)"
            }
            value={spAmount}
            onChange={setSPAmount}
            unit="IMD"
            id="sp-amount"
          />
          <Row label="Your available IMD">{fmt(a?.balance)} IMD</Row>
          <p className="fine-print">
            Withdrawals are capped to your compounded deposit. Both deposits and
            withdrawals also pay pending GNOT gains.
          </p>
          <button
            className="primary full"
            disabled={busy || (!!address && !spValid)}
            onClick={() =>
              address
                ? sp !== null &&
                  void submit(
                    spMode === "deposit" ? "DepositSP" : "WithdrawSP",
                    [sp.toString()],
                  )
                : void connect()
            }
          >
            {address
              ? spMode === "deposit"
                ? "Deposit IMD"
                : "Withdraw IMD"
              : "Connect Adena"}
          </button>
          <button
            className="secondary full"
            disabled={busy || a?.spGain == null || a.spGain === 0n || (canSubmit && !canSubmit("ClaimSPGains"))}
            onClick={() => void submit("ClaimSPGains")}
          >
            Claim GNOT gains
          </button>
        </Panel>
        <Panel
          id="savings"
          title="Savings, simply"
          eyebrow="THE sIMD VAULT"
          loading={state.loading}
          error={state.account.error || state.savings.error}
        >
          <div className="feature-intro">
            <span className="icon-tile clay">
              <Leaf />
            </span>
            <p>
              Deposit IMD for sIMD shares. Borrowing fees accrue to the vault
              and increase the value of each share.
            </p>
          </div>
          <div className="stat-pair">
            <Stat
              label="Your savings shares"
              value={fmt(a?.shares)}
              unit="sIMD"
            />
            <Stat
              label="Share price"
              value={fmt(vault?.sharePrice, 6, 6)}
              unit="IMD"
            />
          </div>
          <div className="details">
            <Row label="Vault assets">{fmt(vault?.assets)} IMD</Row>
            <Row label="Borrow fees to savers">{fmt(vault?.fees)} IMD</Row>
            <Row label="Realised annualised rate">{rate ?? "—"}</Row>
            <p className="fine-print rate-note">
              {!rate &&
                (vault?.rate.split(";")[0] ??
                  "Rate unavailable: waiting for chain data") + ". "}
              Realised, not a promise. Simple rate since launch; 22,600
              estimated blocks/day, 8,249,000/year. Block times vary. Includes
              rounding and donations. No rate is shown before 22,600 blocks.
            </p>
          </div>
          {a && a.shares === 0n && (
            <Message>No savings shares yet. Deposit IMD to begin.</Message>
          )}
          <div className="segmented action-tabs">
            <button
              aria-pressed={saveMode === "deposit"}
              onClick={() => setSaveMode("deposit")}
            >
              Deposit
            </button>
            <button
              aria-pressed={saveMode === "withdraw"}
              onClick={() => setSaveMode("withdraw")}
            >
              Withdraw
            </button>
          </div>
          <Amount
            label={
              saveMode === "deposit"
                ? "IMD to deposit"
                : "sIMD shares to withdraw"
            }
            value={saveAmount}
            onChange={setSaveAmount}
            unit={saveMode === "deposit" ? "IMD" : "sIMD"}
            id="savings-amount"
          />
          <Row
            label={
              saveMode === "deposit" ? "Shares you receive" : "IMD you receive"
            }
          >
            {fmt(shares, 6, 6)} {saveMode === "deposit" ? "sIMD" : "IMD"}
          </Row>
          <button
            className="primary full"
            disabled={busy || (!!address && !svValid)}
            onClick={() =>
              address
                ? sv !== null &&
                  void submit(
                    saveMode === "deposit"
                      ? "DepositSavings"
                      : "WithdrawSavings",
                    [sv.toString()],
                  )
                : void connect()
            }
          >
            {address
              ? saveMode === "deposit"
                ? "Deposit into savings"
                : "Withdraw from savings"
              : "Connect Adena"}
          </button>
        </Panel>
      </div>
      <div className="info-strip">
        <Droplets size={20} />
        <p>
          Stability Pool and Savings remain available when the oracle is frozen.
          {config.network !== "mainnet" &&
            " All funds and returns are testnet assets."}
        </p>
      </div>
    </>
  );
}
