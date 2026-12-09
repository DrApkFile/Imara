import type { ReactNode } from "react";
import { AlertCircle, ExternalLink } from "lucide-react";
import { fmt } from "./math";
export function Panel({
  title,
  eyebrow,
  children,
  className = "",
  loading = false,
  error = null,
  id,
}: {
  title: string;
  eyebrow?: string;
  children: ReactNode;
  className?: string;
  loading?: boolean;
  error?: string | null;
  id?: string;
}) {
  return (
    <section
      id={id}
      className={"panel " + className}
      aria-busy={loading || undefined}
    >
      <header className="panel-head">
        {eyebrow && <span className="eyebrow">{eyebrow}</span>}
        <h2>{title}</h2>
      </header>
      {loading && <Message>Reading chain data…</Message>}
      {error && <Message error>{error}</Message>}
      {children}
    </section>
  );
}
export function Message({
  children,
  error = false,
}: {
  children: ReactNode;
  error?: boolean;
}) {
  return (
    <p
      className={"message " + (error ? "error" : "")}
      role={error ? "alert" : "status"}
    >
      {error && <AlertCircle size={16} />} {children}
    </p>
  );
}
export function Stat({
  label,
  value,
  unit,
  note,
}: {
  label: string;
  value: ReactNode;
  unit?: string;
  note?: string;
}) {
  return (
    <div className="stat">
      <span>{label}</span>
      <strong>
        {value} {unit && <small>{unit}</small>}
      </strong>
      {note && <p>{note}</p>}
    </div>
  );
}
export function Row({
  label,
  children,
}: {
  label: string;
  children: ReactNode;
}) {
  return (
    <div className="detail-row">
      <span>{label}</span>
      <strong>{children}</strong>
    </div>
  );
}
export function Amount({
  label,
  value,
  onChange,
  unit,
  id,
}: {
  label: string;
  value: string;
  onChange: (s: string) => void;
  unit: string;
  id: string;
}) {
  return (
    <label className="amount-label" htmlFor={id}>
      {label}
      <div className="amount-input">
        <input
          id={id}
          inputMode="decimal"
          autoComplete="off"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder="0.00"
          aria-describedby={id + "-unit"}
        />
        <span id={id + "-unit"}>{unit}</span>
      </div>
    </label>
  );
}
export const shortAddress = (s: string) => s.slice(0, 7) + "…" + s.slice(-5);
export function Outside({
  href,
  children,
}: {
  href: string;
  children: ReactNode;
}) {
  return (
    <a href={href} target="_blank" rel="noreferrer">
      {children}
      <ExternalLink size={13} />
    </a>
  );
}
export function RatioBar({
  value,
  minimum,
}: {
  value: bigint | null;
  minimum: bigint | null;
}) {
  const bounded = value === null ? 0 : Number(value > 30000n ? 30000n : value);
  const healthy = value !== null && minimum !== null && value >= minimum;
  return (
    <div className="ratio-block">
      <div className="ratio-label">
        <span>Collateral ratio</span>
        <strong className={healthy ? "" : "warning-text"}>
          {value === null
            ? "—"
            : value > 1000000n
              ? ">10,000"
              : fmt(value, 2, 2)}
          {value !== null && "%"}
        </strong>
      </div>
      <div
        className="ratio-track"
        role="meter"
        aria-label="Collateral ratio"
        aria-valuenow={bounded / 100}
        aria-valuemin={0}
        aria-valuemax={300}
      >
        <div
          className={healthy ? "" : "warning-fill"}
          style={{ width: bounded / 300 + "%" }}
        />
        <i
          style={{
            left: minimum === null ? "50%" : Number(minimum) / 300 + "%",
          }}
        />
      </div>
      <div className="ratio-ticks">
        <span>0%</span>
        <span>{minimum === null ? "—" : fmt(minimum, 2, 0) + "%"} minimum</span>
        <span>300%+</span>
      </div>
    </div>
  );
}
