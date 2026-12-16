import { mkdtemp, rm, rmdir, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { setTimeout as delay } from "node:timers/promises";

const FIELDS =
  "core,basic,time,io,metadata,model,usage,prompt,metrics,trace_context";
const LOOKBACK_MS = 7 * 86_400_000;
const SETTINGS = [
  "LANGFUSE_HOST",
  "LANGFUSE_PUBLIC_KEY",
  "LANGFUSE_SECRET_KEY",
] as const;
const KEY = /^[a-z0-9_-]+$/i;
const ISO_DATE =
  /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/;

interface LangfuseSettings {
  readonly host: string;
  readonly publicKey: string;
  readonly secretKey: string;
  readonly authorization: string;
}

interface Observation extends Record<string, unknown> {
  readonly id: string;
  readonly traceId: string;
  readonly startTime: string;
}

interface Trace {
  readonly id: string;
  readonly name: string | undefined;
  readonly environment: string | undefined;
  readonly sessionId: string | undefined;
  readonly timestamp: string;
  readonly observations: Observation[];
}

function settings(): LangfuseSettings {
  const missing = SETTINGS.filter((name) => !process.env[name]);
  if (missing.length)
    throw new Error(`Set ${missing.join(", ")} in the project environment.`);
  const [host = "", publicKey = "", secretKey = ""] = SETTINGS.map(
    (name) => process.env[name],
  );
  const parsed = URL.parse(host);
  if (
    !parsed ||
    !/^https?:\/\/[^\s]+$/i.test(host) ||
    parsed.username ||
    parsed.password ||
    parsed.search ||
    parsed.hash
  ) {
    throw new Error(
      "Set LANGFUSE_HOST to an HTTP(S) base URL without credentials, a query, or a fragment.",
    );
  }
  if (!KEY.test(publicKey) || !KEY.test(secretKey)) {
    throw new Error(
      "Check the format of LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY.",
    );
  }
  return {
    host: parsed.href.replace(/\/+$/, ""),
    publicKey,
    secretKey,
    authorization: `Basic ${Buffer.from(`${publicKey}:${secretKey}`).toString("base64")}`,
  };
}

async function request(
  config: LangfuseSettings,
  endpoint: string,
  signal: AbortSignal,
  query?: URLSearchParams,
): Promise<Response> {
  const url = new URL(`${config.host}/api/public/${endpoint}`);
  if (query) url.search = query.toString();
  try {
    return await fetch(url, {
      headers: { authorization: config.authorization },
      redirect: "manual",
      signal,
    });
  } catch {
    throw new Error(
      "Could not reach Langfuse. Check LANGFUSE_HOST and network access.",
    );
  }
}

function apiError(status: number): string {
  if (status === 401 || status === 403)
    return "Langfuse credentials rejected or missing read access.";
  return `Langfuse request failed (HTTP ${status}).`;
}

/** Check Langfuse authentication only when the project configured tracing. */
export async function checkLangfuseAuth(): Promise<
  { status: "PASS" | "FAIL"; detail: string } | undefined
> {
  if (!SETTINGS.some((name) => process.env[name])) return;
  try {
    const response = await request(
      settings(),
      "projects",
      AbortSignal.timeout(5_000),
    );
    await response.body?.cancel();
    if (response.status !== 200)
      return { status: "FAIL", detail: apiError(response.status) };
    return { status: "PASS", detail: "authentication succeeded" };
  } catch (error) {
    return {
      status: "FAIL",
      detail:
        error instanceof Error
          ? error.message
          : "Langfuse authentication failed.",
    };
  }
}

function selector(
  args: readonly string[],
): readonly ["sessionId" | "traceId", string] {
  const [flag, id] = args;
  if (
    args.length !== 2 ||
    (flag !== "--session" && flag !== "--trace") ||
    !id.trim() ||
    id.startsWith("--")
  ) {
    throw new Error(
      "Provide exactly one selector with pnpm trace --session ID or pnpm trace --trace ID.",
    );
  }
  return [flag === "--session" ? "sessionId" : "traceId", id];
}

function seconds(name: string, fallback: number, max: number): number {
  const value = process.env[name];
  if (!value) return fallback;
  const count = Number(value);
  if (!/^[1-9]\d*$/.test(value) || count > max)
    throw new Error(`Set ${name} to 1 through ${max} seconds.`);
  return count;
}

function bound(name: string, fallback: number): string {
  const value = process.env[name] || new Date(fallback).toISOString();
  if (!ISO_DATE.test(value) || Number.isNaN(Date.parse(value))) {
    throw new Error(`Set ${name} to an ISO 8601 timestamp with a time zone.`);
  }
  return value;
}

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function observation(value: unknown): value is Observation {
  return (
    record(value) &&
    typeof value.id === "string" &&
    !!value.id &&
    typeof value.traceId === "string" &&
    !!value.traceId &&
    typeof value.startTime === "string" &&
    Number.isFinite(Date.parse(value.startTime))
  );
}

async function observations(
  config: LangfuseSettings,
  query: URLSearchParams,
  signal: AbortSignal,
): Promise<Observation[]> {
  const nextQuery = new URLSearchParams(query);
  const rows: Observation[] = [];
  const cursors = new Set<string>();
  while (true) {
    const response = await request(
      config,
      "v2/observations",
      signal,
      nextQuery,
    );
    if (response.status !== 200) {
      await response.body?.cancel();
      if (response.status === 404)
        throw new Error(
          "Observations API v2 is unavailable. Check that the Langfuse deployment supports it.",
        );
      if (response.status === 422)
        throw new Error(
          "Langfuse could not read this window. Try a narrower TRACE_FROM and TRACE_TO range.",
        );
      throw new Error(apiError(response.status));
    }
    let page: unknown;
    try {
      page = await response.json();
    } catch {
      throw new Error("Langfuse returned unexpected JSON.");
    }
    if (
      !record(page) ||
      !Array.isArray(page.data) ||
      !page.data.every(observation)
    ) {
      throw new Error("Langfuse returned unexpected observation data.");
    }
    for (const row of page.data) rows.push(row);
    const cursor: unknown = record(page.meta) ? page.meta.cursor : undefined;
    if (cursor === undefined || cursor === null || cursor === "") return rows;
    if (typeof cursor !== "string")
      throw new Error("Langfuse returned an invalid observation cursor.");
    if (cursors.has(cursor))
      throw new Error("Langfuse returned a repeated observation cursor.");
    cursors.add(cursor);
    nextQuery.set("cursor", cursor);
  }
}

async function poll(
  config: LangfuseSettings,
  query: URLSearchParams,
  wait: number,
  interval: number,
): Promise<Observation[]> {
  const signal = AbortSignal.timeout(wait);
  let latest: Observation[] = [];
  let previousIds = new Set<string>();
  try {
    while (!signal.aborted) {
      const current = await observations(config, query, signal);
      const ids = new Set(
        current.map(({ traceId, id }) => `${traceId}\0${id}`),
      );
      if (current.length) {
        latest = current;
        if (
          ids.size === previousIds.size &&
          [...ids].every((id) => previousIds.has(id))
        )
          return latest;
      }
      previousIds = ids;
      await delay(interval, undefined, { signal });
    }
  } catch (error) {
    if (!signal.aborted) throw error;
  }
  if (latest.length) return latest;
  throw new Error(
    "No matching Langfuse observations arrived before the deadline. Check the ID and observation window.",
  );
}

function field(row: Observation, name: string): string | undefined {
  const value = row[name];
  return typeof value === "string" && value ? value : undefined;
}

function group(rows: Observation[]): Trace[] {
  const traces = new Map<string, Observation[]>();
  rows.sort((a, b) => Date.parse(a.startTime) - Date.parse(b.startTime));
  for (const row of rows) {
    const steps = traces.get(row.traceId);
    if (steps) steps.push(row);
    else traces.set(row.traceId, [row]);
  }
  return [...traces].map(([id, steps]) => ({
    id,
    name: steps.map((step) => field(step, "traceName")).find(Boolean),
    environment: steps.map((step) => field(step, "environment")).find(Boolean),
    sessionId: steps.map((step) => field(step, "sessionId")).find(Boolean),
    timestamp: steps[0].startTime,
    observations: steps,
  }));
}

function redactor(config: LangfuseSettings): (text: string) => string {
  const secretValues = [
    config.publicKey,
    config.secretKey,
    config.authorization.slice("Basic ".length),
  ];
  const escaped = secretValues
    .sort((a, b) => b.length - a.length)
    .map((text) => text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const pattern = new RegExp(
    ["(?:pk|sk)-lf-[a-zA-Z0-9_-]+", ...escaped].join("|"),
    "g",
  );
  return (text) => text.replace(pattern, "***");
}

function redact(value: unknown, mask: (text: string) => string): unknown {
  if (typeof value === "string") return mask(value);
  if (Array.isArray(value)) return value.map((item) => redact(item, mask));
  if (record(value))
    return Object.fromEntries(
      Object.entries(value).map(([key, item]) => [
        mask(key),
        redact(item, mask),
      ]),
    );
  return value;
}

function render(traces: readonly Trace[]): string[] {
  const lines: string[] = [];
  let flagged = 0;
  for (const trace of traces) {
    lines.push(
      `trace ${trace.name ?? "(unnamed)"} id=${trace.id} env=${trace.environment ?? "default"} ${trace.timestamp}`,
    );
    const ids = new Set(trace.observations.map(({ id }) => id));
    const children = new Map<string, Observation[]>();
    const roots: Observation[] = [];
    const visited = new Set<string>();
    for (const step of trace.observations) {
      const parent = field(step, "parentObservationId");
      if (!parent || !ids.has(parent)) roots.push(step);
      else {
        const siblings = children.get(parent);
        if (siblings) siblings.push(step);
        else children.set(parent, [step]);
      }
    }
    for (const root of [...roots, ...trace.observations]) {
      const pending = [{ step: root, depth: 1 }];
      for (let next = pending.pop(); next; next = pending.pop()) {
        const { step, depth } = next;
        if (visited.has(step.id)) continue;
        visited.add(step.id);
        const pad = "  ".repeat(depth);
        const elapsed =
          Date.parse(field(step, "endTime") ?? "") - Date.parse(step.startTime);
        const duration = Number.isFinite(elapsed)
          ? `${Number((elapsed / 1_000).toFixed(2))}s`
          : "no duration";
        const model = field(step, "model");
        const level = field(step, "level");
        const issue = level === "ERROR" || level === "WARNING";
        lines.push(
          `${pad}${field(step, "type") ?? "STEP"} ${field(step, "name") ?? "(unnamed)"} ${duration}${model ? ` model=${model}` : ""}${issue ? ` ${level}` : ""}`,
        );
        if (issue) {
          flagged++;
          for (const line of field(step, "statusMessage")?.split(/\r?\n/) ?? [])
            lines.push(`${pad}  status: ${line}`);
        }
        for (const child of (children.get(step.id) ?? []).toReversed())
          pending.push({ step: child, depth: depth + 1 });
      }
    }
  }
  lines.push(`Flagged steps: ${flagged}`);
  return lines;
}

function printable(line: string): string {
  return [...line]
    .filter((character) => {
      const code = character.charCodeAt(0);
      return code >= 32 && (code < 127 || code > 159);
    })
    .join("");
}

/** Read one trace or session, export a redacted JSON file, and return a step summary. */
export async function readTrace(args: readonly string[]): Promise<string> {
  const [parameter, id] = selector(args);
  const config = settings();
  const wait = seconds("TRACE_WAIT_SECONDS", 60, 999) * 1_000;
  const interval = seconds("TRACE_POLL_SECONDS", 5, 99) * 1_000;
  const now = Date.now();
  const from = bound("TRACE_FROM", now - LOOKBACK_MS);
  const to = bound("TRACE_TO", now + wait);
  if (Date.parse(from) >= Date.parse(to))
    throw new Error("TRACE_FROM must be earlier than TRACE_TO.");
  const query = new URLSearchParams({
    [parameter]: id,
    fields: FIELDS,
    fromStartTime: from,
    toStartTime: to,
    limit: "100",
  });
  const traces = group(await poll(config, query, wait, interval));
  const mask = redactor(config);
  const summary = render(traces).map((line) => mask(printable(line)));
  let directory: string | undefined;
  let path: string | undefined;
  try {
    directory = await mkdtemp(join(tmpdir(), "langfuse-trace-"));
    path = join(directory, "trace.json");
    await writeFile(
      path,
      JSON.stringify(redact(traces, mask), null, 2) + "\n",
      { mode: 0o600, flag: "wx" },
    );
  } catch {
    if (path) await rm(path, { force: true }).catch(() => undefined);
    if (directory) await rmdir(directory).catch(() => undefined);
    throw new Error(
      "Could not write the temporary Langfuse export. Check the temporary directory.",
    );
  }
  return [...summary, `Observation export: ${mask(printable(path))}`].join(
    "\n",
  );
}
