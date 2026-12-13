import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { config } from "./src/config";
const onyxProxy: import("vite").ProxyOptions = {
  target: "https://rpc.onyx.testnets.gno.land",
  changeOrigin: true,
  rewrite: (path) => path.replace(/^\/rpc/, ""),
  configure: (server) =>
    server.on("proxyRes", (response) => {
      response.headers["cache-control"] = "no-store";
    }),
};
const proxy = Object.fromEntries(
  ["status", "abci_query", "tx"].map((method) => ["/rpc/" + method, onyxProxy]),
);
for (const method of ["status", "abci_query", "tx"]) proxy["/mainnet-rpc/" + method] = { ...onyxProxy, target: "https://rpc.gno.land", rewrite: path => path.replace(/^\/mainnet-rpc/, "") };
for (const method of ["status", "abci_query", "tx"]) proxy["/rpc-backup/" + method] = { ...onyxProxy, target: "https://gnoland-testnet-rpc.itrocket.net", rewrite: path => path.replace(/^\/rpc-backup/, "") };
proxy["/mainnet-indexer"] = { target: "https://indexer.gno.land", changeOrigin: true, rewrite: () => "/graphql/query" };
proxy["/indexer"] = {
  target: "https://indexer.onyx.testnets.gno.land", changeOrigin: true,
  rewrite: () => "/graphql/query",
};
proxy["^/api/position\\?(?:.*&)?network=mainnet(?:&|$)"] = {
  target: "https://gno.land", changeOrigin: true,
  rewrite: (path) => {
    const url = new URL(path, "http://localhost"), address = url.searchParams.get("address");
    if (url.searchParams.get("instance") !== "live" || !address || !/^g1[023456789acdefghjklmnpqrstuvwxyz]{38}$/.test(address)) return "/invalid-position";
    return "/" + config.realms.live.replace("gno.land/", "") + ":trove/" + address;
  },
};
proxy["/api/position"] = {
  target: config.web, changeOrigin: true,
  rewrite: (path) => {
    const url = new URL(path, "http://localhost"), instance = url.searchParams.get("instance"), address = url.searchParams.get("address");
    if ((instance !== "demo" && instance !== "live") || !address || !/^g1[023456789acdefghjklmnpqrstuvwxyz]{38}$/.test(address)) return "/invalid-position";
    return "/" + config.realms[instance].replace("gno.land/", "") + ":trove/" + address;
  },
};
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true, proxy },
  preview: { proxy },
  test: { environment: "node", include: ["tests/**/*.test.{ts,tsx}"] },
} as import("vite").UserConfig);
