import { fileURLToPath } from "node:url";

import { defineConfig } from "vitest/config";

export default defineConfig({
  // Next applies the automatic JSX runtime through its own compiler; Vitest has
  // to be told, or every component test fails with "React is not defined".
  esbuild: { jsx: "automatic", jsxImportSource: "react" },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./tests/setup.ts"],
    include: ["tests/**/*.test.{ts,tsx}"],
    // Playwright owns the e2e directory and uses a different runner.
    exclude: ["tests/e2e/**", "node_modules/**"],
  },
  resolve: {
    alias: {
      "@": fileURLToPath(new URL(".", import.meta.url)),
      "@wholesale-os/ui": fileURLToPath(new URL("../../packages/ui/src", import.meta.url)),
      "@wholesale-os/api-client": fileURLToPath(
        new URL("../../packages/api-client/src", import.meta.url),
      ),
      "@wholesale-os/config-ui-metadata": fileURLToPath(
        new URL("../../packages/config-ui-metadata/src", import.meta.url),
      ),
    },
  },
});
