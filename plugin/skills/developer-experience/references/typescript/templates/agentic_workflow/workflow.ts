import { spawn } from "node:child_process";
import { createHmac, randomUUID } from "node:crypto";
import { once } from "node:events";
import {
  lstat,
  mkdir,
  open,
  readFile,
  rename,
  rm,
  rmdir,
  writeFile,
} from "node:fs/promises";
import { createServer } from "node:http";
import { createConnection } from "node:net";
import { join } from "node:path";
import { setTimeout as delay } from "node:timers/promises";

const HOST = "127.0.0.1";
const PROBE_TIMEOUT = 500;
const STOP_TIMEOUT = 5_000;
const SUPERVISOR_KEY = "OLI_LOCAL_SUPERVISOR_KEY";
const IS_WINDOWS = process.platform === "win32";
const KEY_PATTERN = /^[a-f0-9-]{36}$/;

/** Local settings for one foreground service. Timeouts are in milliseconds. */
export interface ServiceSpec {
  readonly root: string;
  readonly port: number;
  readonly healthPath: string;
  readonly startupTimeout: number;
  readonly supervisorEntry: string;
  readonly command: string;
  readonly args: readonly string[];
}

interface Instance {
  readonly key: string;
  readonly controlPort: number;
}

function statePaths(root: string) {
  const local = join(root, ".local");
  const state = join(local, "typescript-workflow");
  return {
    local,
    state,
    lock: join(state, "lock"),
    record: join(state, "service.json"),
    log: join(state, "service.log"),
  };
}

function errorCode(error: unknown): unknown {
  return error instanceof Error && "code" in error ? error.code : undefined;
}

async function locked(
  spec: ServiceSpec,
  work: () => Promise<string>,
): Promise<string> {
  const paths = statePaths(spec.root);
  for (const dir of [paths.local, paths.state]) {
    await mkdir(dir, { recursive: true, mode: 0o700 });
    if (!(await lstat(dir)).isDirectory()) {
      throw new Error(`Use a real directory for local state at ${dir}.`);
    }
  }
  try {
    await mkdir(paths.lock);
  } catch (error) {
    if (errorCode(error) === "EEXIST") {
      throw new Error(`Another lifecycle operation holds ${paths.lock}.`);
    }
    throw error;
  }
  try {
    return await work();
  } finally {
    await rmdir(paths.lock);
  }
}

async function readInstance(path: string): Promise<Instance | undefined> {
  try {
    const data: unknown = JSON.parse(await readFile(path, "utf8"));
    if (
      typeof data === "object" &&
      data !== null &&
      "key" in data &&
      typeof data.key === "string" &&
      KEY_PATTERN.test(data.key) &&
      "controlPort" in data &&
      typeof data.controlPort === "number" &&
      Number.isInteger(data.controlPort) &&
      data.controlPort > 0 &&
      data.controlPort <= 65_535
    ) {
      return { key: data.key, controlPort: data.controlPort };
    }
  } catch (error) {
    if (errorCode(error) !== "ENOENT" && !(error instanceof SyntaxError))
      throw error;
  }
}

function healthUrl(spec: ServiceSpec): string {
  return `http://${HOST}:${spec.port}${spec.healthPath}`;
}

/** Probe current HTTP readiness with a bounded request and without following redirects. */
export async function probeHealth(url: string | URL): Promise<boolean> {
  try {
    const response = await fetch(url, {
      redirect: "manual",
      signal: AbortSignal.timeout(PROBE_TIMEOUT),
    });
    await response.body?.cancel();
    return response.status === 200;
  } catch {
    return false;
  }
}

async function portOpen(port: number): Promise<boolean> {
  return new Promise((resolve) => {
    const socket = createConnection({
      host: HOST,
      port,
      timeout: PROBE_TIMEOUT,
    });
    socket.once("connect", () => {
      socket.destroy();
      resolve(true);
    });
    socket.once("timeout", () => {
      socket.destroy();
      resolve(false);
    });
    socket.once("error", () => resolve(false));
  });
}

async function waitFor(
  timeout: number,
  ready: () => Promise<boolean>,
): Promise<boolean> {
  const deadline = performance.now() + timeout;
  do {
    if (await ready()) return true;
    await delay(100);
  } while (performance.now() < deadline);
  return false;
}

function proof(
  key: string,
  root: string,
  direction: "request" | "response",
  method: string,
  nonce: string,
): string {
  return createHmac("sha256", key)
    .update(root)
    .update("\0")
    .update(`${direction}:${method}:${nonce}`)
    .digest("hex");
}

async function control(
  root: string,
  instance: Instance,
  method: "GET" | "POST",
): Promise<number | undefined> {
  const nonce = randomUUID();
  try {
    const response = await fetch(`http://${HOST}:${instance.controlPort}/`, {
      method,
      headers: {
        "x-oli-nonce": nonce,
        "x-oli-proof": proof(instance.key, root, "request", method, nonce),
      },
      redirect: "manual",
      signal: AbortSignal.timeout(
        method === "POST" ? STOP_TIMEOUT + 1_000 : PROBE_TIMEOUT,
      ),
    });
    await response.body?.cancel();
    if (
      response.headers.get("x-oli-proof") ===
      proof(instance.key, root, "response", method, nonce)
    ) {
      return response.status;
    }
  } catch {
    // A vanished or unrelated control endpoint cannot authorize a stop.
  }
}

/** Start this checkout's service and wait until its health endpoint answers. */
export async function up(spec: ServiceSpec): Promise<string> {
  return locked(spec, async () => {
    const paths = statePaths(spec.root);
    const existing = await readInstance(paths.record);
    const existingStatus =
      existing && (await control(spec.root, existing, "GET"));
    if (existingStatus !== undefined) {
      if (existingStatus === 200 && (await probeHealth(healthUrl(spec))))
        return `ALREADY RUNNING ${healthUrl(spec)}`;
      throw new Error(
        `Managed service is unhealthy. See ${paths.log} and run pnpm down.`,
      );
    }
    if (await portOpen(spec.port)) {
      throw new Error(
        `Port ${spec.port} is already in use. Check the process on the documented port.`,
      );
    }
    await rm(paths.record, { force: true });
    const key = randomUUID();
    const log = await open(paths.log, "a", 0o600);
    let supervisor: ReturnType<typeof spawn>;
    let launchError: Error | undefined;
    let exited = false;
    let serviceExited = false;
    try {
      supervisor = spawn(
        process.execPath,
        [spec.supervisorEntry, "__supervise"],
        {
          cwd: spec.root,
          detached: true,
          windowsHide: true,
          stdio: ["ignore", log.fd, log.fd, "ipc"],
          env: { ...process.env, [SUPERVISOR_KEY]: key },
        },
      );
      supervisor.once("error", (error) => {
        launchError = error;
      });
      supervisor.once("exit", () => {
        exited = true;
      });
      supervisor.on("message", (message) => {
        if (message === "service-exited") serviceExited = true;
      });
      supervisor.unref();
    } finally {
      await log.close();
    }

    try {
      const ready = await waitFor(spec.startupTimeout, async () => {
        if (launchError || exited || serviceExited) return true;
        const recorded = await readInstance(paths.record);
        return (
          recorded?.key === key &&
          (await control(spec.root, recorded, "GET")) === 200 &&
          (await probeHealth(healthUrl(spec)))
        );
      });
      if (launchError) throw new Error("Could not launch the service.");
      if (exited || serviceExited)
        throw new Error("Service exited before becoming healthy.");
      if (!ready) throw new Error("Service did not become healthy.");
      // The supervisor cancels startup if this channel closes before adoption.
      await new Promise<void>((resolve, reject) => {
        supervisor.send("adopt", (error) =>
          error ? reject(error) : resolve(),
        );
      });
    } catch (error) {
      if (supervisor.connected) supervisor.disconnect();
      const stopped = await waitFor(
        STOP_TIMEOUT + PROBE_TIMEOUT,
        async () => exited || !!launchError,
      );
      if (stopped && (await readInstance(paths.record))?.key === key) {
        await rm(paths.record, { force: true });
      }
      const message =
        error instanceof Error ? error.message : "Could not start the service.";
      throw new Error(
        `${message} See ${paths.log}.${stopped ? "" : " Retry cleanup with pnpm down."}`,
      );
    }
    if (supervisor.connected) supervisor.disconnect();
    return `STARTED ${healthUrl(spec)} (log ${paths.log})`;
  });
}

/** Stop the authenticated supervisor for this checkout, if present. */
export async function down(spec: ServiceSpec): Promise<string> {
  return locked(spec, async () => {
    const paths = statePaths(spec.root);
    const instance = await readInstance(paths.record);
    if (instance && (await control(spec.root, instance, "GET")) !== undefined) {
      if ((await control(spec.root, instance, "POST")) !== 200)
        throw new Error(`Managed service did not stop. See ${paths.log}.`);
      await rm(paths.record, { force: true });
      return "STOPPED";
    }
    await rm(paths.record, { force: true });
    if (await portOpen(spec.port))
      return `EXTERNAL SERVICE on port ${spec.port}. Stop it where it was started.`;
    return "NOT RUNNING";
  });
}

async function ownGroupMembers(): Promise<string[]> {
  const ownPid = String(process.pid);
  // The probe must stay outside the managed group so it does not count as a worker.
  const listing = spawn(
    "ps",
    ["-A", "-o", "pid=", "-o", "pgid=", "-o", "stat="],
    {
      detached: true,
      stdio: ["ignore", "pipe", "ignore"],
      timeout: 1_000,
    },
  );
  let output = "";
  listing.stdout.setEncoding("utf8").on("data", (text: string) => {
    output += text;
  });
  const [status] = await once(listing, "close");
  if (status !== 0) throw new Error("Could not inspect local process groups.");
  const rows = output
    .trim()
    .split("\n")
    .map((row) => row.trim().split(/\s+/));
  if (!rows.some(([pid, group]) => pid === ownPid && group === ownPid)) {
    throw new Error("Could not verify the supervisor's process group.");
  }
  return rows
    .filter(
      ([pid, group, state]) =>
        group === ownPid && pid !== ownPid && !state?.startsWith("Z"),
    )
    .map(([pid]) => pid);
}

/** Own the foreground process and serve authenticated control requests on loopback. */
export async function supervise(spec: ServiceSpec): Promise<void> {
  const key = process.env[SUPERVISOR_KEY];
  delete process.env[SUPERVISOR_KEY];
  if (!key || !KEY_PATTERN.test(key) || !process.connected)
    throw new Error("The local supervisor must be launched by pnpm up.");

  let running = false;
  let stopping: Promise<boolean> | undefined;
  const server = createServer((request, response) => {
    const nonce = request.headers["x-oli-nonce"];
    const method = request.method;
    if (
      request.url !== "/" ||
      (method !== "GET" && method !== "POST") ||
      typeof nonce !== "string" ||
      !KEY_PATTERN.test(nonce) ||
      request.headers["x-oli-proof"] !==
        proof(key, spec.root, "request", method, nonce)
    ) {
      response.writeHead(404).end();
      return;
    }
    response.setHeader(
      "x-oli-proof",
      proof(key, spec.root, "response", method, nonce),
    );
    if (method === "POST") {
      void stopChild().then((stopped) => {
        response.writeHead(stopped ? 200 : 503).end();
        if (stopped) server.close();
      });
    } else {
      response.writeHead(running && !stopping ? 200 : 503).end();
    }
  });
  const paths = statePaths(spec.root);
  const pending = `${paths.record}.${randomUUID()}.tmp`;
  let adopted = false;
  let abandoned = false;
  let childExited = false;
  let child: ReturnType<typeof spawn> | undefined;
  async function terminate(): Promise<boolean> {
    try {
      if (IS_WINDOWS) {
        if (!childExited) child?.kill();
      } else if ((await ownGroupMembers()).length) {
        process.kill(-process.pid, "SIGTERM");
      }
      if (
        await waitFor(STOP_TIMEOUT, async () =>
          IS_WINDOWS
            ? !child || childExited
            : (await ownGroupMembers()).length === 0,
        )
      ) {
        return true;
      }
      console.error("FAIL managed service or workers did not stop");
    } catch (error) {
      console.error(
        `FAIL could not stop the managed service (${errorCode(error) ?? "process check"})`,
      );
    }
    return false;
  }

  function stopChild(): Promise<boolean> {
    stopping ??= terminate().finally(() => {
      stopping = undefined;
    });
    return stopping;
  }

  function closeAfterStopping(): void {
    void stopChild().then((stopped) => {
      if (stopped) server.close();
    });
  }

  if (!IS_WINDOWS) process.on("SIGTERM", closeAfterStopping);
  process.on("message", (message) => {
    if (message === "adopt") adopted = true;
  });
  process.once("disconnect", () => {
    if (adopted) return;
    abandoned = true;
    if (child) closeAfterStopping();
  });

  try {
    if (!IS_WINDOWS) await ownGroupMembers();
    if (abandoned) return;
    server.listen(0, HOST);
    await once(server, "listening");
    const address = server.address();
    if (!address || typeof address === "string") {
      throw new Error("Could not open the local control endpoint.");
    }
    await writeFile(
      pending,
      JSON.stringify({ key, controlPort: address.port }),
      { mode: 0o600, flag: "wx" },
    );
    await rename(pending, paths.record);
    if (abandoned) {
      server.close();
      return;
    }
    child = spawn(spec.command, spec.args, {
      cwd: spec.root,
      env: { ...process.env, PORT: String(spec.port) },
      stdio: ["ignore", "inherit", "inherit"],
      windowsHide: true,
    });
    child.once("spawn", () => {
      running = true;
    });
    child.once("exit", () => {
      running = false;
      childExited = true;
      if (process.connected) process.send?.("service-exited", () => {});
      closeAfterStopping();
    });
    child.once("error", (error) => {
      childExited = true;
      if (process.connected) process.send?.("service-exited", () => {});
      console.error(
        `FAIL service launch failed (${errorCode(error) ?? "spawn"})`,
      );
      closeAfterStopping();
    });
  } catch (error) {
    server.close();
    await rm(pending, { force: true });
    throw error;
  }
}
