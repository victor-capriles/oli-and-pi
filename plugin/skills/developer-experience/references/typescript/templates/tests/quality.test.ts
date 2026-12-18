import { spawnSync } from "node:child_process";
import {
  copyFileSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { join } from "node:path";
import { expect, test } from "vitest";

function runScript(project: string, script: "check" | "format") {
  const result = spawnSync(`pnpm run ${script}`, {
    cwd: project,
    encoding: "utf8",
    shell: true,
    timeout: 15_000,
  });
  if (result.error) {
    throw result.error;
  }
  return { status: result.status, output: result.stdout + result.stderr };
}

test("quality scripts report failures in order and change files only when formatting", () => {
  const root = process.cwd();
  const local = join(root, ".local");
  mkdirSync(local, { recursive: true });
  const project = mkdtempSync(join(local, "quality-"));

  try {
    for (const name of [
      "package.json",
      "tsconfig.json",
      "eslint.config.mjs",
      ".prettierignore",
    ]) {
      copyFileSync(join(root, name), join(project, name));
    }

    const source = join(project, "example.ts");
    writeFileSync(
      join(project, "example.test.ts"),
      `import { expect, test } from "vitest";
import { answer } from "./example.ts";

test("answer", () => {
  expect(answer).toBe(42);
});
`,
    );
    const unformatted = "export const answer=42;\n";
    const formatted = "export const answer = 42;\n";
    writeFileSync(source, unformatted);

    const formatFailure = runScript(project, "check");
    expect(formatFailure.status, formatFailure.output).toBe(1);
    expect(formatFailure.output).toContain("Code style issues");
    expect(formatFailure.output).not.toContain("eslint .");
    expect(formatFailure.output).not.toContain("tsc --noEmit");
    expect(readFileSync(source, "utf8")).toBe(unformatted);

    const format = runScript(project, "format");
    expect(format.status, format.output).toBe(0);
    expect(readFileSync(source, "utf8")).toBe(formatted);
    const check = runScript(project, "check");
    expect(check.status, check.output).toBe(0);
    expect(check.output).toContain("vitest run");
    expect(readFileSync(source, "utf8")).toBe(formatted);

    writeFileSync(source, "export const answer = 41;\n");
    const testFailure = runScript(project, "check");
    expect(testFailure.status, testFailure.output).not.toBe(0);
    expect(testFailure.output).toContain("vitest run");

    const unused = formatted + "const unused = 42;\n";
    writeFileSync(source, unused);
    const lintFailure = runScript(project, "check");
    expect(lintFailure.status, lintFailure.output).toBe(1);
    expect(lintFailure.output).toContain("@typescript-eslint/no-unused-vars");
    expect(lintFailure.output).not.toContain("tsc --noEmit");
    expect(readFileSync(source, "utf8")).toBe(unused);

    const wrongType = 'export const answer: number = "forty-two";\n';
    writeFileSync(source, wrongType);
    const typeFailure = runScript(project, "check");
    expect(typeFailure.status, typeFailure.output).not.toBe(0);
    expect(typeFailure.output).toContain("TS2322");
    expect(typeFailure.output).not.toContain("vitest run");
    expect(readFileSync(source, "utf8")).toBe(wrongType);
  } finally {
    rmSync(project, { recursive: true, force: true });
  }
}, 60_000);
