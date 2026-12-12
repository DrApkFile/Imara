import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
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
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true, proxy },
  preview: { proxy },
  test: { environment: "node", include: ["tests/**/*.test.{ts,tsx}"] },
} as import("vite").UserConfig);
