import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import {
  runDoctorChecks,
  runUpChecks,
  serviceSettingsError,
} from "./doctor.ts";
import type { CheckResult, DoctorOptions } from "./doctor.ts";
import { readTrace } from "./trace-reader.ts";
import { down, supervise, up } from "./workflow.ts";
import type { ServiceSpec } from "./workflow.ts";

const root = resolve(import.meta.dirname, "..");
const port = Number(process.env.SERVICE_PORT ?? "3000");
const healthPath = process.env.SERVICE_HEALTH_PATH ?? "/health_check";
const serviceEntry = resolve(
  root,
  process.env.SERVICE_ENTRY ?? "src/server.ts",
);
const spec: ServiceSpec = {
  root,
  port,
  healthPath,
  startupTimeout: Number(process.env.SERVICE_START_TIMEOUT ?? "15") * 1_000,
  supervisorEntry: fileURLToPath(import.meta.url),
  // Use the project's foreground Node entry point and the port its caller expects.
  command: process.execPath,
  args: [serviceEntry],
};
const doctor: DoctorOptions = {
  repoName: process.env.AGENTIC_REPO_NAME ?? "typescript-project",
  serviceEntry,
  // environmentCheck: { command: process.execPath, args: ["scripts/check-environment.mjs"] },
};

function report(checks: readonly CheckResult[]): boolean {
  for (const { status, name, detail } of checks) {
    console.log(`${status} ${name}: ${detail}`);
  }
  return checks.some(({ status }) => status === "FAIL");
}

async function main(): Promise<void> {
  const action = process.argv[2];
  if (action === "doctor") {
    if (report(await runDoctorChecks(spec, doctor))) process.exitCode = 1;
    return;
  }
  if (action === "trace") {
    console.log(await readTrace(process.argv.slice(3)));
    return;
  }
  const invalid = serviceSettingsError(spec);
  if (invalid) throw new Error(invalid);

  switch (action) {
    case "up":
      if (report(await runUpChecks())) process.exitCode = 1;
      else console.log(await up(spec));
      return;
    case "down":
      console.log(await down(spec));
      return;
    case "__supervise":
      await supervise(spec);
      return;
    default:
      throw new Error("Run pnpm doctor, pnpm up, pnpm down, or pnpm trace.");
  }
}

try {
  await main();
} catch (error) {
  console.error(
    `FAIL ${error instanceof Error ? error.message : "local run failed"}`,
  );
  process.exitCode = 1;
}
