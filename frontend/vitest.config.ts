import { defineConfig } from "vitest/config";
import { fileURLToPath, URL } from "node:url";

export default defineConfig({
  resolve: { alias: { "~": fileURLToPath(new URL("./", import.meta.url)) } },
  test: {
    environment: "happy-dom",
    include: ["tests/**/*.spec.ts"],
    coverage: {
      provider: "istanbul",
      include: ["lib/**/*.ts", "utils/**/*.ts", "composables/**/*.ts"],
      reporter: ["text", "cobertura", "html"],
      reportsDirectory: "../reports/frontend",
    },
  },
});
