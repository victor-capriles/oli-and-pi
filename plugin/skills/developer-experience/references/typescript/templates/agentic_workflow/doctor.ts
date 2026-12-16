import { spawnSync } from "node:child_process";
import { accessSync, constants, statSync } from "node:fs";
import {
  agenticConfigPath,
  readAgenticConfig,
  reportGit,
} from "./agentic-config.ts";
import type { RepoEntry } from "./agentic-config.ts";
import { checkLangfuseAuth } from "./trace-reader.ts";
import { probeHealth } from "./workflow.ts";
import type { ServiceSpec } from "./workflow.ts";

/** One actionable readiness result. Only FAIL blocks doctor. */
export interface CheckResult {
  readonly name: string;
  readonly status: "PASS" | "WARN" | "FAIL";
  readonly detail: string;
}

/** Project-specific settings for the service readiness checks. */
export interface DoctorOptions {
  readonly repoName: string;
  readonly serviceEntry: string;
  readonly environmentCheck?: {
    readonly command: string;
    readonly args: readonly string[];
  };
}

interface Dependency {
  readonly repoName?: string;
  readonly url: URL;
  readonly required: boolean;
}

const DEPENDENCY_SETTINGS = [
  { key: "REQUIRED_DEPENDENCIES", named: true, required: true },
  { key: "OPTIONAL_DEPENDENCIES", named: true, required: false },
  { key: "REQUIRED_HEALTH_URLS", named: false, required: true },
  { key: "OPTIONAL_HEALTH_URLS", named: false, required: false },
] as const;

function parseHealthUrl(value: string): URL | undefined {
  if (!/^https?:\/\//i.test(value)) return;
  const url = URL.parse(value);
  if (url && !url.username && !url.password && !url.hash) return url;
}

function readDependencies(): {
  dependencies: Dependency[];
  problems: CheckResult[];
} {
  const dependencies: Dependency[] = [];
  const problems: CheckResult[] = [];
  for (const { key, named, required } of DEPENDENCY_SETTINGS) {
    const values = process.env[key]?.match(/\S+/g) ?? [];
    for (const [index, value] of values.entries()) {
      const parts = named ? /^([a-z0-9._-]+)=(.+)$/i.exec(value) : undefined;
      const url = parseHealthUrl(named ? (parts?.[2] ?? "") : value);
      if (url) {
        dependencies.push({ repoName: parts?.[1], url, required });
      } else {
        problems.push({
          name: `${key} entry ${index + 1}`,
          status: required ? "FAIL" : "WARN",
          detail: `Use ${named ? "repo=" : "an "}HTTP(S) health URL without credentials or a fragment.`,
        });
      }
    }
  }
  return { dependencies, problems };
}

async function checkDependencies(
  dependencies: readonly Dependency[],
  repos: ReadonlyMap<string, RepoEntry> | undefined,
  requiredStatus: "WARN" | "FAIL",
): Promise<CheckResult[]> {
  return Promise.all(
    dependencies.map(
      async ({ repoName, url, required }): Promise<CheckResult> => {
        const name = `dependency ${repoName ?? `${url.origin}${url.pathname}`}`;
        if (await probeHealth(url))
          return { name, status: "PASS", detail: "healthy" };
        const checkout = repoName ? repos?.get(repoName)?.path : undefined;
        return {
          name,
          status: required ? requiredStatus : "WARN",
          detail: checkout
            ? `Unavailable. See the startup instructions in ${checkout}.`
            : "Unavailable. Follow its documented startup instructions.",
        };
      },
    ),
  );
}

/** Check startup dependencies. The registry supplies hints when available. */
export async function runUpChecks(): Promise<CheckResult[]> {
  const { dependencies, problems } = readDependencies();
  let repos: ReadonlyMap<string, RepoEntry> | undefined;
  if (dependencies.some(({ repoName }) => repoName !== undefined)) {
    try {
      repos = readAgenticConfig();
    } catch {
      // The dependency probe still decides startup when the registry is unavailable.
    }
  }
  return [
    ...problems,
    ...(await checkDependencies(dependencies, repos, "FAIL")),
  ];
}

/** Validate the settings shared by doctor and service commands. */
export function serviceSettingsError(spec: ServiceSpec): string | undefined {
  if (!Number.isInteger(spec.port) || spec.port < 1 || spec.port > 65_535) {
    return "Set SERVICE_PORT to the project's documented port.";
  }
  if (!spec.healthPath.startsWith("/") || spec.healthPath.startsWith("//")) {
    return "Set SERVICE_HEALTH_PATH to a local readiness path beginning with /.";
  }
  const seconds = spec.startupTimeout / 1_000;
  if (!Number.isInteger(seconds) || seconds < 1 || seconds > 999) {
    return "Set SERVICE_START_TIMEOUT to 1 through 999 seconds.";
  }
}

function checkService(spec: ServiceSpec, entry: string): CheckResult {
  const detail = serviceSettingsError(spec);
  if (detail) return { name: "service", status: "FAIL", detail };
  try {
    if (!statSync(entry).isFile())
      throw new Error("Service entry is not a file.");
    accessSync(entry, constants.R_OK);
  } catch {
    return {
      name: "service",
      status: "FAIL",
      detail: `Cannot read ${entry}. Set the foreground service entry in local-run.ts or SERVICE_ENTRY.`,
    };
  }
  return {
    name: "service",
    status: "PASS",
    detail: `readiness endpoint http://127.0.0.1:${spec.port}${spec.healthPath}`,
  };
}

function checkNode(): CheckResult {
  const [major, minor] = process.versions.node.split(".").map(Number);
  if (major < 24 || (major === 24 && minor < 12)) {
    return {
      name: "node",
      status: "FAIL",
      detail: `Node ${process.versions.node}. Use Node 24.12 or newer.`,
    };
  }
  return {
    name: "node",
    status: "PASS",
    detail: `Node ${process.versions.node}`,
  };
}

function checkEnvironment(
  root: string,
  hook: DoctorOptions["environmentCheck"],
): CheckResult {
  if (!hook) {
    return {
      name: "environment",
      status: "WARN",
      detail:
        "Project environment check is unconfigured. Follow the project setup instructions.",
    };
  }
  const result = spawnSync(hook.command, hook.args, {
    cwd: root,
    stdio: "ignore",
    timeout: 5_000,
    windowsHide: true,
  });
  if (!result.error && result.status === 0) {
    return {
      name: "environment",
      status: "PASS",
      detail: "project readiness check passed",
    };
  }
  return {
    name: "environment",
    status: "FAIL",
    detail:
      "Run the project readiness check directly and follow its setup instructions.",
  };
}

/** Collect all readiness results without starting services or updating the checkout. */
export async function runDoctorChecks(
  spec: ServiceSpec,
  options: DoctorOptions,
): Promise<CheckResult[]> {
  const { dependencies, problems } = readDependencies();
  const checks = [
    checkNode(),
    checkEnvironment(spec.root, options.environmentCheck),
    checkService(spec, options.serviceEntry),
  ];
  const path = agenticConfigPath();
  let repos: ReadonlyMap<string, RepoEntry> | undefined;
  try {
    const registry = readAgenticConfig(path);
    repos = registry;
    const required = new Set([options.repoName]);
    for (const dependency of dependencies) {
      if (dependency.required && dependency.repoName)
        required.add(dependency.repoName);
    }
    const missing = [...required].filter((name) => !registry.has(name));
    checks.push(
      missing.length
        ? {
            name: "agentic config",
            status: "FAIL",
            detail: `Add the ${missing.join(", ")} repo ${missing.length === 1 ? "entry" : "entries"} to ${path}.`,
          }
        : { name: "agentic config", status: "PASS", detail: path },
    );
    const entry = registry.get(options.repoName);
    if (entry)
      checks.push({ name: "git", ...reportGit(spec.root, entry.baseBranch) });
  } catch (error) {
    checks.push({
      name: "agentic config",
      status: "FAIL",
      detail: error instanceof Error ? error.message : `Check ${path}.`,
    });
  }
  const langfuse = await checkLangfuseAuth();
  if (langfuse) checks.push({ name: "langfuse", ...langfuse });
  return [
    ...checks,
    ...problems,
    ...(await checkDependencies(dependencies, repos, "WARN")),
  ];
}
