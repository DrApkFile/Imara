import type { IncomingMessage, ServerResponse } from "node:http";

// Standalone Node entry point: do not import the browser's Bundler-mode modules.
// Tests check these fixed public paths against the client configuration.
const onyxWeb = "https://onyx.testnets.gno.land";
const owner = "g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh";
const realms = {
  live: "r/" + owner + "/imara/v2",
  demo: "r/" + owner + "/imara/demo3",
};

// Fixed Onyx/mainnet Render reads only; never forwards a wallet key or a transaction.
export default async function position(req: IncomingMessage, res: ServerResponse) {
  res.setHeader("Cache-Control", "no-store");
  res.setHeader("Content-Type", "text/plain; charset=utf-8");
  res.setHeader("X-Content-Type-Options", "nosniff");
  if (req.method !== "GET") { res.statusCode = 405; res.end("GET only"); return; }
  const url = new URL(req.url ?? "/", "https://imara.invalid");
  const mainnet = url.searchParams.get("network") === "mainnet";
  const instance = url.searchParams.get("instance"), address = url.searchParams.get("address");
  if ((mainnet && instance !== "live") || (instance !== "live" && instance !== "demo") || !address || !/^g1[023456789acdefghjklmnpqrstuvwxyz]{38}$/.test(address)) {
    res.statusCode = 400; res.end("Invalid instance or address"); return;
  }
  try {
    const response = await fetch((mainnet ? "https://gno.land" : onyxWeb) + "/" + realms[instance] + ":trove/" + address, {
      headers: { Accept: "text/markdown" }, cache: "no-store", signal: AbortSignal.timeout(12000),
    });
    if (!response.ok) throw Error("Position Render HTTP " + response.status);
    const text = await response.text();
    if (text.length > 100000 || !text.startsWith("# Imara") || !text.includes("Owner: " + address))
      throw Error("Invalid position render");
    res.statusCode = 200; res.end(text);
  } catch {
    res.statusCode = 502; res.end((mainnet ? "Mainnet" : "Onyx") + " position Render unavailable. Retry shortly.");
  }
}
