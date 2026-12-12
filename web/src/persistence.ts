import { useEffect, useState } from "react";
import { config, type Instance } from "./config";

const memory = new Map<string, unknown>();
export function stored(key: string): unknown {
  if (memory.has(key)) return memory.get(key);
  try {
    const value = localStorage.getItem(key);
    return value === null ? null : JSON.parse(value);
  } catch {
    return null;
  }
}
export function store(key: string, value: unknown) {
  memory.set(key, value);
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Keep this visit working when browser storage is unavailable.
  }
}
export const instanceKey = "imara.instance.v1";
export const walletKey = "imara.wallet.v1";
export function initialInstance(search: string): Instance {
  if (config.network === "mainnet") return "live";
  const url = new URLSearchParams(search);
  if (url.has("instance"))
    return url.get("instance") === "demo" ? "demo" : "live";
  return stored(instanceKey) === "demo" ? "demo" : "live";
}
export const draftKey = (page: string, instance: Instance) =>
  "imara.draft.v1." + (config.network === "mainnet" ? "gnoland-1." : "") + instance + "." + page;
export function clearDraft(page: string, instance: Instance) {
  store(draftKey(page, instance), null);
}
export function useDraft<T extends Record<string, string>>(
  page: string,
  instance: Instance,
  defaults: T,
) {
  const key = draftKey(page, instance);
  const [value, setValue] = useState<T>(() => {
    const saved = stored(key);
    if (!saved || typeof saved !== "object") return defaults;
    const fields = { ...defaults };
    for (const name of Object.keys(defaults) as (keyof T)[]) {
      const field = (saved as Record<string, unknown>)[name as string];
      if (typeof field === "string" && field.length <= 100)
        fields[name] = field as T[keyof T];
    }
    return fields;
  });
  useEffect(() => store(key, value), [key, value]);
  return [
    value,
    (patch: Partial<T>) => setValue((previous) => ({ ...previous, ...patch })),
  ] as const;
}
