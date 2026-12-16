import { execFileSync } from "node:child_process";
import { readFileSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve } from "node:path";
import { parseDocument } from "yaml";

const DAY_MS = 86_400_000;

/** A checkout entry in the shared registry. */
export interface RepoEntry {
  readonly path: string;
  readonly baseBranch: string;
}

/** Registry path for this runtime, with the same override as the Make recipe. */
export function agenticConfigPath(): string {
  return (
    process.env.AGENTIC_CONFIG_PATH ||
    join(homedir(), ".config", "agentic", "config.yaml")
  );
}

function validString(value: unknown): value is string {
  return (
    typeof value === "string" &&
    value.trim().length > 0 &&
    !/[\r\n\0]/.test(value)
  );
}

/** Read the registry and validate every repository entry before using it. */
export function readAgenticConfig(
  path = agenticConfigPath(),
): ReadonlyMap<string, RepoEntry> {
  let contents: string;
  try {
    contents = readFileSync(path, "utf8");
  } catch {
    throw new Error(
      `Could not read ${path}. Add or check the shared registry.`,
    );
  }

  const invalidYaml = `Invalid YAML in ${path}. Check the shared registry syntax.`;
  let registry: unknown;
  try {
    const document = parseDocument(contents);
    if (document.errors.length || document.warnings.length)
      throw new Error(invalidYaml);
    registry = document.toJS({ mapAsMap: true });
  } catch {
    throw new Error(invalidYaml);
  }

  const repos: unknown =
    registry instanceof Map ? registry.get("repos") : undefined;
  const invalidEntry = `Invalid registry in ${path}. Each repos entry needs non-empty path and base_branch strings.`;
  if (!(repos instanceof Map)) throw new Error(invalidEntry);
  const entries = new Map<string, RepoEntry>();
  for (const [name, entry] of repos) {
    if (!validString(name) || !(entry instanceof Map))
      throw new Error(invalidEntry);
    const checkout: unknown = entry.get("path");
    const baseBranch: unknown = entry.get("base_branch");
    if (!validString(checkout) || !validString(baseBranch))
      throw new Error(invalidEntry);
    const expanded = /^~[/\\]/.test(checkout)
      ? join(homedir(), checkout.slice(2))
      : checkout;
    entries.set(name, { path: expanded, baseBranch });
  }
  return entries;
}

function readGit(root: string, ...args: string[]): string | undefined {
  try {
    return execFileSync(
      "git",
      ["-C", root, "-c", "core.fsmonitor=false", ...args],
      {
        encoding: "utf8",
        timeout: 5_000,
        windowsHide: true,
        stdio: ["ignore", "pipe", "pipe"],
        env: {
          ...process.env,
          GIT_OPTIONAL_LOCKS: "0",
          GIT_NO_LAZY_FETCH: "1",
        },
      },
    ).trim();
  } catch {
    return undefined;
  }
}

function fetchAge(path: string, now: number): number | undefined {
  try {
    return Math.max(0, now - statSync(path).mtimeMs);
  } catch {
    return undefined;
  }
}

function formatAge(age: number): string {
  if (age < 3_600_000) return `${Math.floor(age / 60_000)}m ago`;
  if (age < DAY_MS) return `${Math.floor(age / 3_600_000)}h ago`;
  return `${Math.floor(age / DAY_MS)}d ago`;
}

/** Compare the checkout with its locally recorded origin ref. */
export function reportGit(
  root: string,
  baseBranch: string,
  now = Date.now(),
): { status: "PASS" | "WARN"; detail: string } {
  const branch = readGit(root, "rev-parse", "--abbrev-ref", "HEAD");
  const changes = readGit(root, "status", "--porcelain=v1");
  const fetchHead = readGit(root, "rev-parse", "--git-path", "FETCH_HEAD");
  if (!branch || changes === undefined || !fetchHead) {
    return {
      status: "WARN",
      detail:
        "Could not read Git state. Check that Git is installed and this is a checkout with a commit.",
    };
  }

  const remoteBase = `origin/${baseBranch}`;
  const counts = readGit(
    root,
    "rev-list",
    "--left-right",
    "--count",
    `HEAD...refs/remotes/${remoteBase}`,
    "--",
  );
  const [ahead, behind] = counts?.split(/\s+/) ?? [];
  const dirty = changes ? changes.split(/\r?\n/).length : 0;
  const age = fetchAge(resolve(root, fetchHead), now);
  const divergence =
    counts === undefined
      ? `${remoteBase} not found locally`
      : `${ahead} ahead, ${behind} behind ${remoteBase}`;
  const freshness =
    age === undefined ? "never fetched" : `last fetch ${formatAge(age)}`;
  const current =
    branch === baseBranch &&
    dirty === 0 &&
    ahead === "0" &&
    behind === "0" &&
    age !== undefined &&
    age < DAY_MS;
  return {
    status: current ? "PASS" : "WARN",
    detail: `${branch} (base ${baseBranch}), ${dirty} uncommitted, ${divergence}, ${freshness}`,
  };
}
