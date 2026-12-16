import { spawn } from "node:child_process";
import { once } from "node:events";
import { existsSync } from "node:fs";
import { createServer } from "node:http";

const mode = process.env.FIXTURE_MODE;
const workerPort = Number(process.env.WORKER_PORT);
const worker = process.argv[2] === "worker";

if (process.env.OLI_LOCAL_SUPERVISOR_KEY !== undefined) {
  throw new Error("The application inherited the supervisor credential");
}

if (!worker && workerPort) {
  const child = spawn(process.execPath, [import.meta.filename, "worker"], {
    stdio: ["ignore", "inherit", "inherit", "ipc"],
  });
  await Promise.race([
    once(child, "message"),
    once(child, "exit").then(() => {
      throw new Error("Sample worker exited before listening");
    }),
  ]);
  child.disconnect();
}

if (!worker && mode === "early-exit") {
  console.log("Sample service exiting early");
  process.exit(7);
}

const server = createServer((request, response) => {
  if (request.url !== "/health_check") {
    response.writeHead(404).end();
    return;
  }
  const healthy =
    worker ||
    (mode !== "unhealthy" && (mode !== "wait-ready" || existsSync("ready")));
  response.writeHead(healthy ? 200 : 503, {
    "content-type": "application/json",
  });
  response.end(JSON.stringify({ status: healthy ? "ok" : "starting" }));
});

if (worker) {
  process.on("SIGTERM", () => {
    if (!existsSync("hold-worker")) server.close();
  });
}

server.listen(
  worker ? workerPort : Number(process.env.PORT),
  "127.0.0.1",
  () => {
    console.log(
      worker ? "Sample worker listening" : "Sample service listening",
    );
    if (worker) process.send?.("listening");
  },
);
