/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
import { mockPlugin } from "./dev/mockPlugin.ts";

// Where the page server runs while working on the page: Mantella itself, or tools/dev_page.py
const SERVER = process.env.LW_SERVER ?? "http://127.0.0.1:4999";

export default defineConfig(({ mode }) => ({
  base: "/living-world/",
  plugins: [react(), ...(mode === "mock" ? [mockPlugin()] : [])],
  build: { target: "chrome120", chunkSizeWarningLimit: 700 },
  server: {
    port: 7822,
    strictPort: true,
    proxy: mode === "mock" ? undefined : { "/living-world/api": { target: SERVER, changeOrigin: true, headers: { origin: SERVER } } },
  },
  test: {
    dir: "tests",
    environment: "jsdom",
    setupFiles: "tests/setup.ts",
    server: { deps: { inline: [/@refinedev/, /react-router/] } }, // one copy of the router for the page and for Refine
  },
}));
