import { execFileSync } from "node:child_process";
import {
  mkdtempSync,
  readFileSync,
  rmSync,
  utimesSync,
  writeFileSync,
} from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, expect, test } from "vitest";
import {
  readAgenticConfig,
  reportGit,
} from "../agentic_workflow/agentic-config.ts";

let root: string;
beforeEach(() => {
  root = mkdtempSync(join(tmpdir(), "oli-registry-"));
});
afterEach(() => {
  rmSync(root, { force: true, recursive: true });
});

test("reads the shared registry and expands home-relative checkouts", () => {
  const config = join(root, "config.yaml");
  writeFileSync(
    config,
    `repos:
  app:
    path: ~/App Checkout
    base_branch: main
    legacy_setting: ignored
  other:
    path: C:/Work/Another Checkout
    base_branch: integration
`,
  );
  const entries = readAgenticConfig(config);
  expect(entries.get("app")).toEqual({
    path: join(homedir(), "App Checkout"),
    baseBranch: "main",
  });
  expect(entries.get("other")).toEqual({
    path: "C:/Work/Another Checkout",
    baseBranch: "integration",
  });
  expect(entries.get("unknown")).toBeUndefined();
  expect(() => readAgenticConfig(join(root, "missing.yaml"))).toThrow(
    "Could not read",
  );
});

test.each([
  "repos: []",
  "repos: { app: { path: true, base_branch: main } }",
  "repos: { app: { path: checkout, base_branch: null } }",
  "repos: { app: { path: checkout } }",
  'repos: { app: { path: checkout, base_branch: " " } }',
  "repos: { app: { path: checkout, base_branch: main }, broken: [] }",
  "repos: [",
])("rejects malformed or invalid config %s", (contents) => {
  const config = join(root, "config.yaml");
  writeFileSync(config, contents);
  expect(() => readAgenticConfig(config)).toThrow(/Invalid (YAML|registry)/);
});

function git(...args: string[]): string {
  return execFileSync(
    "git",
    [
      "-C",
      root,
      "-c",
      "user.name=Recipe fixture",
      "-c",
      "user.email=fixture@example.test",
      "-c",
      "commit.gpgsign=false",
      ...args,
    ],
    {
      encoding: "utf8",
      timeout: 5_000,
      windowsHide: true,
      stdio: ["ignore", "pipe", "pipe"],
      env: {
        ...process.env,
        GIT_CONFIG_GLOBAL: join(root, "missing-gitconfig"),
        GIT_CONFIG_NOSYSTEM: "1",
      },
    },
  ).trim();
}

test("reports local Git divergence and fetch age without changing refs or files", () => {
  git("init", "-q", "--template=", "-b", "main");
  git("commit", "-qm", "Initial commit", "--allow-empty");
  git("update-ref", "refs/remotes/origin/main", "HEAD");
  const now = new Date("2026-01-03T00:00:00Z");
  const fetchHead = join(root, ".git", "FETCH_HEAD");
  writeFileSync(fetchHead, "fixture fetch record\n");
  utimesSync(fetchHead, now, now);
  expect(reportGit(root, "main", now.getTime())).toEqual({
    status: "PASS",
    detail:
      "main (base main), 0 uncommitted, 0 ahead, 0 behind origin/main, last fetch 0m ago",
  });

  git("commit", "-qm", "Remote commit", "--allow-empty");
  git("update-ref", "refs/remotes/origin/main", "HEAD");
  git("switch", "-qc", "feature", "HEAD^");
  git("commit", "-qm", "Feature commit", "--allow-empty");
  writeFileSync(join(root, "untracked.txt"), "keep this file\n");
  const remote = git("rev-parse", "refs/remotes/origin/main");
  const head = git("rev-parse", "HEAD");
  expect(reportGit(root, "main", now.getTime() + 172_800_000)).toEqual({
    status: "WARN",
    detail:
      "feature (base main), 1 uncommitted, 1 ahead, 1 behind origin/main, last fetch 2d ago",
  });
  expect(git("rev-parse", "refs/remotes/origin/main")).toBe(remote);
  expect(git("rev-parse", "HEAD")).toBe(head);
  expect(git("status", "--porcelain")).toBe("?? untracked.txt");
  expect(readFileSync(fetchHead, "utf8")).toBe("fixture fetch record\n");
  rmSync(fetchHead);
  expect(reportGit(root, "missing").detail).toContain(
    "origin/missing not found locally, never fetched",
  );
});
