import { spawnSync } from "node:child_process";
import {
  copyFileSync,
  cpSync,
  existsSync,
  mkdirSync,
  mkdtempSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { once } from "node:events";
import { createServer } from "node:http";
import { join } from "node:path";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { runDoctorChecks } from "../agentic_workflow/doctor.ts";
import type { ServiceSpec } from "../agentic_workflow/workflow.ts";

let project: string;
let config: string;
let serviceEntry: string;
beforeEach(() => {
  const root = process.cwd();
  const local = join(root, ".local");
  mkdirSync(local, { recursive: true });
  project = mkdtempSync(join(local, "doctor-"));
  config = join(project, "config.yaml");
  serviceEntry = join(project, "service.mjs");
  copyFileSync(join(root, "package.json"), join(project, "package.json"));
  cpSync(join(root, "agentic_workflow"), join(project, "agentic_workflow"), {
    recursive: true,
  });
  writeFileSync(serviceEntry, "// Service fixture entry.\n");
  writeFileSync(
    config,
    "repos: { fixture: { path: ~/fixture, base_branch: main } }\n",
  );
  vi.stubEnv("AGENTIC_CONFIG_PATH", config);
  vi.stubEnv("GIT_CEILING_DIRECTORIES", local);
  for (const setting of [
    "REQUIRED_DEPENDENCIES",
    "OPTIONAL_DEPENDENCIES",
    "REQUIRED_HEALTH_URLS",
    "OPTIONAL_HEALTH_URLS",
    "LANGFUSE_HOST",
    "LANGFUSE_PUBLIC_KEY",
    "LANGFUSE_SECRET_KEY",
  ]) {
    vi.stubEnv(setting, "");
  }
});
afterEach(() => {
  vi.unstubAllEnvs();
  rmSync(project, { recursive: true, force: true });
});

function doctor(settings: NodeJS.ProcessEnv = {}): {
  status: number | null;
  output: string;
} {
  const result = spawnSync("pnpm run doctor", {
    cwd: project,
    encoding: "utf8",
    timeout: 15_000,
    shell: true,
    env: {
      ...process.env,
      AGENTIC_REPO_NAME: "fixture",
      SERVICE_PORT: "3010",
      SERVICE_ENTRY: "service.mjs",
      ...settings,
    },
  });
  if (result.error) throw result.error;
  return { status: result.status, output: result.stdout + result.stderr };
}

test("doctor reports readiness and exits successfully with warnings", () => {
  const result = doctor();
  expect(result.status, result.output).toBe(0);
  expect(result.output).toContain("PASS node:");
  expect(result.output).toContain("WARN environment:");
  expect(result.output).toContain(
    "PASS service: readiness endpoint http://127.0.0.1:3010/health_check",
  );
  expect(result.output).toContain("PASS agentic config:");
  expect(result.output).toContain("WARN git:");
  expect(result.output).not.toContain("langfuse:");
  expect(existsSync(join(project, ".local"))).toBe(false);
});

test("doctor authenticates only when tracing is configured and keeps failures private", async () => {
  const authorization = `Basic ${Buffer.from("fixture-public:fixture-secret").toString("base64")}`;
  const requests: string[] = [];
  const server = createServer((request, response) => {
    requests.push(request.url ?? "");
    response.writeHead(
      request.headers.authorization === authorization ? 200 : 403,
    );
    response.end("fixture-secret");
  });
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  try {
    const address = server.address();
    if (!address || typeof address === "string")
      throw new Error("Missing fixture address.");
    const spec: ServiceSpec = {
      root: project,
      port: 3010,
      healthPath: "/health_check",
      startupTimeout: 15_000,
      supervisorEntry: "unused.ts",
      command: process.execPath,
      args: [serviceEntry],
    };
    const check = () =>
      runDoctorChecks(spec, { repoName: "fixture", serviceEntry });
    expect(await check()).not.toContainEqual(
      expect.objectContaining({ name: "langfuse" }),
    );
    vi.stubEnv("LANGFUSE_HOST", `http://127.0.0.1:${address.port}`);
    expect(await check()).toContainEqual(
      expect.objectContaining({ name: "langfuse", status: "FAIL" }),
    );
    expect(requests).toEqual([]);
    vi.stubEnv("LANGFUSE_PUBLIC_KEY", "fixture-public");
    vi.stubEnv("LANGFUSE_SECRET_KEY", "fixture-secret");
    expect(await check()).toContainEqual({
      name: "langfuse",
      status: "PASS",
      detail: "authentication succeeded",
    });
    vi.stubEnv("LANGFUSE_SECRET_KEY", "wrong-fixture-secret");
    const rejected = await check();
    expect(rejected).toContainEqual(
      expect.objectContaining({ name: "langfuse", status: "FAIL" }),
    );
    expect(JSON.stringify(rejected)).not.toContain("fixture-secret");
    expect(requests).toEqual(["/api/public/projects", "/api/public/projects"]);
  } finally {
    const closed = once(server, "close");
    server.close();
    await closed;
  }
});

test("doctor returns failure for invalid settings or a missing required registry entry", () => {
  const result = doctor({
    SERVICE_PORT: "70000",
    AGENTIC_REPO_NAME: "missing",
  });
  expect(result.status, result.output).toBe(1);
  expect(result.output).toContain("FAIL service: Set SERVICE_PORT");
  expect(result.output).toContain(
    "FAIL agentic config: Add the missing repo entry",
  );
  const missingFile = doctor({
    AGENTIC_CONFIG_PATH: join(project, "absent.yaml"),
  });
  expect(missingFile.status, missingFile.output).toBe(1);
  expect(missingFile.output).toContain("FAIL agentic config: Could not read");
  writeFileSync(config, "repos: [\n");
  const malformed = doctor();
  expect(malformed.status, malformed.output).toBe(1);
  expect(malformed.output).toContain("FAIL agentic config: Invalid YAML");
});

test("doctor fails invalid required URLs and only warns for invalid optional entries", () => {
  const result = doctor({
    REQUIRED_HEALTH_URLS:
      "http://fixture:fixture-secret@127.0.0.1:3010/health_check",
    OPTIONAL_DEPENDENCIES: "broken-entry",
  });
  expect(result.status, result.output).toBe(1);
  expect(result.output).toContain("FAIL REQUIRED_HEALTH_URLS entry 1");
  expect(result.output).toContain("WARN OPTIONAL_DEPENDENCIES entry 1");
  expect(result.output).not.toContain("fixture-secret");
  const optionalOnly = doctor({
    OPTIONAL_HEALTH_URLS: "file:///not-an-http-service",
  });
  expect(optionalOnly.status, optionalOnly.output).toBe(0);
  expect(optionalOnly.output).toContain("WARN OPTIONAL_HEALTH_URLS entry 1");
});

test("the project readiness hook receives literal arguments and keeps its output private", async () => {
  const spec: ServiceSpec = {
    root: project,
    port: 3010,
    healthPath: "/health_check",
    startupTimeout: 15_000,
    supervisorEntry: "unused.ts",
    command: process.execPath,
    args: [serviceEntry],
  };
  const checked = (program: string, value: string) =>
    runDoctorChecks(spec, {
      repoName: "fixture",
      serviceEntry,
      environmentCheck: {
        command: process.execPath,
        args: ["-e", program, "--", value],
      },
    });
  const literal = 'with spaces & "quotes"';
  expect(
    await checked(
      `process.exit(process.argv[1] === ${JSON.stringify(literal)} ? 0 : 7)`,
      literal,
    ),
  ).toContainEqual({
    name: "environment",
    status: "PASS",
    detail: "project readiness check passed",
  });
  const failed = await checked(
    'console.error("fixture-secret"); process.exit(7)',
    literal,
  );
  expect(failed).toContainEqual(
    expect.objectContaining({ name: "environment", status: "FAIL" }),
  );
  expect(JSON.stringify(failed)).not.toContain("fixture-secret");
});
