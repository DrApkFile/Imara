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
proxy["/indexer"] = {
  target: "https://indexer.onyx.testnets.gno.land", changeOrigin: true,
  rewrite: () => "/graphql/query",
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
