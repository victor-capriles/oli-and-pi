import { exec } from "node:child_process";
import { randomUUID } from "node:crypto";
import { once } from "node:events";
import {
  copyFileSync,
  cpSync,
  existsSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { createServer } from "node:http";
import { join } from "node:path";
import { setTimeout as delay } from "node:timers/promises";
import { expect, test } from "vitest";

const HOST = "127.0.0.1";

async function listen(
  server: ReturnType<typeof createServer>,
): Promise<number> {
  server.listen(0, HOST);
  await once(server, "listening");
  const address = server.address();
  if (!address || typeof address === "string")
    throw new Error("Could not allocate a test port.");
  return address.port;
}

async function close(server: ReturnType<typeof createServer>): Promise<void> {
  const closed = once(server, "close");
  server.close();
  await closed;
}

async function availablePort(): Promise<number> {
  const server = createServer();
  const port = await listen(server);
  await close(server);
  return port;
}

function probe(port: number): Promise<Response> {
  return fetch(`http://${HOST}:${port}/health_check`, {
    signal: AbortSignal.timeout(1_000),
  });
}

async function waitForFile(path: string): Promise<void> {
  for (let attempt = 0; attempt < 50; attempt++) {
    if (existsSync(path)) return;
    await delay(50);
  }
  throw new Error(`Timed out waiting for fixture state at ${path}`);
}

function fixture(port: number, settings: NodeJS.ProcessEnv = {}) {
  const root = process.cwd();
  const local = join(root, ".local");
  mkdirSync(local, { recursive: true });
  const project = mkdtempSync(join(local, "workflow-"));
  const state = join(project, ".local/typescript-workflow");
  const record = join(state, "service.json");
  const log = join(state, "service.log");
  const lock = join(state, "lock");
  const hold = join(project, "hold-worker");
  const ready = join(project, "ready");

  copyFileSync(join(root, "package.json"), join(project, "package.json"));
  copyFileSync(
    join(root, "tests/fixtures/service.mjs"),
    join(project, "service.mjs"),
  );
  cpSync(join(root, "agentic_workflow"), join(project, "agentic_workflow"), {
    recursive: true,
  });

  async function run(
    action: "up" | "down" | "doctor",
  ): Promise<{ status: number; output: string }> {
    return new Promise((resolve, reject) => {
      exec(
        `pnpm run ${action}`,
        {
          cwd: project,
          env: {
            ...process.env,
            LANGFUSE_HOST: "",
            LANGFUSE_PUBLIC_KEY: "",
            LANGFUSE_SECRET_KEY: "",
            REQUIRED_DEPENDENCIES: "",
            OPTIONAL_DEPENDENCIES: "",
            REQUIRED_HEALTH_URLS: "",
            OPTIONAL_HEALTH_URLS: "",
            SERVICE_PORT: String(port),
            SERVICE_ENTRY: "service.mjs",
            ...settings,
          },
          timeout: 25_000,
        },
        (error, stdout, stderr) => {
          if (error && typeof error.code !== "number") {
            reject(error);
            return;
          }
          resolve({ status: error?.code ?? 0, output: stdout + stderr });
        },
      );
    });
  }

  async function command(
    action: "up" | "down" | "doctor",
    outcome: string,
    exit = 0,
  ): Promise<string> {
    const result = await run(action);
    expect(result.status, result.output).toBe(exit);
    expect(result.output).toContain(outcome);
    return result.output;
  }

  async function cleanup(): Promise<void> {
    rmSync(hold, { force: true });
    if (existsSync(record)) {
      const result = await run("down");
      if (result.status !== 0)
        throw new Error(`Could not clean up ${project}\n${result.output}`);
    }
    rmSync(project, { recursive: true, force: true });
  }

  return { project, state, record, log, lock, hold, ready, command, cleanup };
}

test("an offline required dependency warns in doctor and blocks startup until it is healthy", async () => {
  let followed = 0;
  const dependency = createServer((request, response) => {
    if (request.url === "/redirect") {
      response.writeHead(302, { location: "/redirect-target" }).end();
      return;
    }
    if (request.url === "/redirect-target") followed++;
    if (request.url === "/hang") return;
    response.writeHead(200).end("healthy");
  });
  const dependencyPort = await listen(dependency);
  await close(dependency);
  const dependencyRoot = `http://${HOST}:${dependencyPort}`;
  const optionalPort = await availablePort();
  const appPort = await availablePort();
  const settings: NodeJS.ProcessEnv = {
    REQUIRED_DEPENDENCIES: `auth=${dependencyRoot}/health_check`,
    REQUIRED_HEALTH_URLS: `${dependencyRoot}/generic?tag=fixture-private`,
    OPTIONAL_DEPENDENCIES: `extras=http://${HOST}:${optionalPort}/health_check`,
    OPTIONAL_HEALTH_URLS: `${dependencyRoot}/redirect ${dependencyRoot}/hang`,
    AGENTIC_REPO_NAME: "app",
  };
  const service = fixture(appPort, settings);
  const registry = join(service.project, "config.yaml");
  settings.AGENTIC_CONFIG_PATH = registry;
  try {
    writeFileSync(
      registry,
      "repos: { app: { path: app, base_branch: main }, auth: { path: dependency-checkout, base_branch: main } }\n",
    );
    const doctor = await service.command("doctor", "WARN dependency auth");
    expect(doctor).toContain("startup instructions in dependency-checkout");
    expect(doctor).toContain("WARN dependency extras");
    expect(doctor).not.toContain("fixture-private");
    const blocked = await service.command("up", "FAIL dependency auth", 1);
    expect(blocked).toContain(`FAIL dependency ${dependencyRoot}/generic`);
    expect(existsSync(service.log)).toBe(false);
    expect(existsSync(service.record)).toBe(false);
    await expect(probe(appPort)).rejects.toThrow();

    dependency.listen(dependencyPort, HOST);
    await once(dependency, "listening");
    writeFileSync(
      registry,
      "repos: { app: { path: app, base_branch: main } }\n",
    );
    const incomplete = await service.command(
      "doctor",
      "FAIL agentic config: Add the auth repo entry",
      1,
    );
    expect(incomplete).toContain("PASS dependency auth");

    const started = await service.command("up", "STARTED");
    expect(started).toContain("PASS dependency auth");
    expect(started).toContain("WARN dependency extras");
    expect(started).toContain(`WARN dependency ${dependencyRoot}/redirect`);
    expect(started).toContain(`WARN dependency ${dependencyRoot}/hang`);
    expect(followed).toBe(0);
    expect((await probe(appPort)).status).toBe(200);
    await service.command("down", "STOPPED");
  } finally {
    await service.cleanup();
    if (dependency.listening) await close(dependency);
  }
}, 30_000);

test("the package scripts start, probe and stop a local HTTP service", async () => {
  const port = await availablePort();
  const service = fixture(port);
  try {
    await service.command("up", "STARTED");
    const ownership = readFileSync(service.record, "utf8");
    await service.command("up", "ALREADY RUNNING");
    expect(readFileSync(service.record, "utf8")).toBe(ownership);
    const response = await probe(port);
    expect(response.status).toBe(200);
    expect(await response.json()).toEqual({ status: "ok" });
    expect(readFileSync(service.log, "utf8")).toContain(
      "Sample service listening",
    );
    await service.command("down", "STOPPED");
    await expect(probe(port)).rejects.toThrow();
    await service.command("down", "NOT RUNNING");
  } finally {
    await service.cleanup();
  }
}, 60_000);

test("an occupied port and a stale ownership record leave the external service alone", async () => {
  const methods: string[] = [];
  const external = createServer((request, response) => {
    methods.push(request.method ?? "unknown");
    response.writeHead(200).end("external");
  });
  const port = await listen(external);
  const service = fixture(port);
  try {
    mkdirSync(service.state, { recursive: true });
    writeFileSync(
      service.record,
      JSON.stringify({
        key: randomUUID(),
        controlPort: port,
        pid: process.pid,
      }),
    );
    await service.command("up", "already in use", 1);
    expect(existsSync(service.log)).toBe(false);
    await service.command("down", "EXTERNAL SERVICE");
    expect(existsSync(service.record)).toBe(false);
    expect(await (await probe(port)).text()).toBe("external");
    expect(methods).toContain("GET");
    expect(methods).not.toContain("POST");
  } finally {
    await service.cleanup();
    await close(external);
  }
}, 30_000);

test.each(["unhealthy", "early-exit"])(
  "a failed %s start cleans its service and ownership",
  async (mode) => {
    const port = await availablePort();
    const service = fixture(port, {
      FIXTURE_MODE: mode,
      SERVICE_START_TIMEOUT: "2",
    });
    try {
      const expected =
        mode === "early-exit"
          ? "exited before becoming healthy"
          : "did not become healthy";
      expect(await service.command("up", expected, 1)).toContain(service.log);
      expect(readFileSync(service.log, "utf8")).toContain(
        mode === "early-exit"
          ? "Sample service exiting early"
          : "Sample service listening",
      );
      await expect(probe(port)).rejects.toThrow();
      expect(existsSync(service.record)).toBe(false);
      expect(existsSync(service.lock)).toBe(false);
      await service.command("down", "NOT RUNNING");
    } finally {
      await service.cleanup();
    }
  },
  30_000,
);

test("another checkout cannot stop a service with a copied ownership record", async () => {
  const port = await availablePort();
  const owner = fixture(port);
  const other = fixture(port);
  try {
    await owner.command("up", "STARTED");
    mkdirSync(other.state, { recursive: true });
    copyFileSync(owner.record, other.record);
    await other.command("down", "EXTERNAL SERVICE");
    expect((await probe(port)).status).toBe(200);
    await owner.command("down", "STOPPED");
  } finally {
    await other.cleanup();
    await owner.cleanup();
  }
}, 30_000);

test("an overlapping start or stop cannot take over an active start", async () => {
  const port = await availablePort();
  const service = fixture(port, { FIXTURE_MODE: "wait-ready" });
  const starting = service.command("up", "STARTED");
  try {
    await waitForFile(service.record);
    await Promise.all([
      service.command("up", "Another lifecycle operation", 1),
      service.command("down", "Another lifecycle operation", 1),
    ]);
    writeFileSync(service.ready, "");
    await starting;
    await service.command("up", "ALREADY RUNNING");
    await service.command("down", "STOPPED");
    await service.command("down", "NOT RUNNING");
  } finally {
    writeFileSync(service.ready, "");
    await Promise.allSettled([starting]);
    await service.cleanup();
  }
}, 60_000);

test.skipIf(process.platform === "win32").each(["unhealthy", "early-exit"])(
  "a failed %s start cleans a non-detached POSIX worker",
  async (mode) => {
    const port = await availablePort();
    const workerPort = await availablePort();
    const service = fixture(port, {
      FIXTURE_MODE: mode,
      WORKER_PORT: String(workerPort),
      SERVICE_START_TIMEOUT: "3",
    });
    try {
      await service.command(
        "up",
        mode === "early-exit"
          ? "exited before becoming healthy"
          : "did not become healthy",
        1,
      );
      expect(readFileSync(service.log, "utf8")).toContain(
        "Sample worker listening",
      );
      await expect(probe(workerPort)).rejects.toThrow();
      expect(existsSync(service.record)).toBe(false);
    } finally {
      await service.cleanup();
    }
  },
  30_000,
);

test.skipIf(process.platform === "win32")(
  "POSIX stop keeps a live worker's ownership for retry",
  async () => {
    const port = await availablePort();
    const workerPort = await availablePort();
    const service = fixture(port, { WORKER_PORT: String(workerPort) });
    try {
      writeFileSync(service.hold, "");
      await service.command("up", "STARTED");
      expect((await probe(workerPort)).status).toBe(200);
      const ownership = readFileSync(service.record, "utf8");
      await service.command("down", "did not stop", 1);
      expect(readFileSync(service.record, "utf8")).toBe(ownership);
      expect((await probe(workerPort)).status).toBe(200);
      rmSync(service.hold);
      await service.command("down", "STOPPED");
      await expect(probe(workerPort)).rejects.toThrow();
      await service.command("down", "NOT RUNNING");
    } finally {
      await service.cleanup();
    }
  },
  30_000,
);
