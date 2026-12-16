import { defineConfig, globalIgnores } from "eslint/config";
import tseslint from "typescript-eslint";

export default defineConfig([
  globalIgnores([".local/", "coverage/", "dist/"]),
  {
    files: ["**/*.{ts,mts,cts}"],
    extends: [tseslint.configs.recommended],
  },
]);
