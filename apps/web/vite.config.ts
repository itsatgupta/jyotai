import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import packageJson from "./package.json" with { type: "json" };

// NEXT-V170: the only variables of the build's environment the app reads, and the version. What is
// set here is public: it is in the page every visitor loads. Read from the process only, never
// from a file.
const fromEnvironment = (name: "CONSULT_WHATSAPP" | "CONSULT_EMAIL" | "OWNER_FEEDBACK_EMAIL") => JSON.stringify(process.env[name] ?? "");

export default defineConfig({
  plugins: [react()],
  define: {
    __APP_VERSION__: JSON.stringify(packageJson.version),
    __CONSULT_WHATSAPP__: fromEnvironment("CONSULT_WHATSAPP"),
    __CONSULT_EMAIL__: fromEnvironment("CONSULT_EMAIL"),
    __OWNER_FEEDBACK_EMAIL__: fromEnvironment("OWNER_FEEDBACK_EMAIL"),
  },
  build: {
    rollupOptions: { input: { main: "index.html", preview: "preview.html" } },
  },
  server: {
    proxy: {
      "/api": "http://localhost:8000",
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    globals: true,
  },
});
