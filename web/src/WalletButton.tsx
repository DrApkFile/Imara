import { useEffect, useRef, useState } from "react";
import { ChevronDown, Copy, LogOut, Wallet } from "lucide-react";
import type { Account, Reading } from "./chain";
import { fmt } from "./math";
import { shortAddress } from "./components";

export function WalletButton({
  address,
  busy,
  account,
  connect,
  disconnect,
}: {
  address: string | null;
  busy: boolean;
  account: Reading<Account>;
  connect: () => Promise<void>;
  disconnect: () => void;
}) {
  const [open, setOpen] = useState(false);
  const [copyStatus, setCopyStatus] = useState("");
  const container = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!open) return;
    const outside = (event: PointerEvent) => {
      if (!container.current?.contains(event.target as Node)) setOpen(false);
    };
    const escape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setOpen(false);
        trigger.current?.focus();
      }
    };
    document.addEventListener("pointerdown", outside);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("keydown", escape);
    };
  }, [open]);
  const copy = async () => {
    if (!address) return;
    try {
      await navigator.clipboard.writeText(address);
      setCopyStatus("Address copied");
    } catch {
      setCopyStatus("Copy unavailable. Select the address above to copy it.");
    }
  };
  return (
    <div className="wallet-control" ref={container}>
      <button
        className="wallet-button"
        ref={trigger}
        disabled={busy}
        aria-expanded={address ? open : undefined}
        aria-controls={address ? "wallet-details" : undefined}
        onClick={() => (address ? setOpen((value) => !value) : void connect())}
      >
        <Wallet size={16} />
        {busy
          ? "Please wait…"
          : address
            ? shortAddress(address)
            : "Connect Adena"}
        {address && <ChevronDown size={14} />}
      </button>
      {address && open && (
        <div className="wallet-dropdown" id="wallet-details">
          <span className="eyebrow">YOUR WALLET · ONYX</span>
          <p className="wallet-address">{address}</p>
          <dl>
            <div>
              <dt>GNOT balance</dt>
              <dd>{fmt(account.data?.native)} GNOT</dd>
            </div>
            <div>
              <dt>IMD balance</dt>
              <dd>{fmt(account.data?.balance)} IMD</dd>
            </div>
          </dl>
          {account.error && <p className="fine-print">{account.error}</p>}
          {(["native", "balance"] as const).map(
            (field) =>
              account.data?.errors?.[field] && (
                <p className="fine-print read-details" key={field}>
                  Read details: {account.data.errors[field]}
                </p>
              ),
          )}
          <button className="text-button" onClick={() => void copy()}>
            <Copy size={15} />
            Copy address
          </button>
          <p className="fine-print" role="status">
            {copyStatus}
          </p>
          <button className="text-button" disabled={busy} onClick={disconnect}>
            <LogOut size={15} />
            Disconnect
          </button>
        </div>
      )}
    </div>
  );
}
