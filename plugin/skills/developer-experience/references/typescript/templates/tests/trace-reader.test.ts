import { exec } from "node:child_process";
import { once } from "node:events";
import {
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  statSync,
} from "node:fs";
import { createServer } from "node:http";
import type { RequestListener } from "node:http";
import { join } from "node:path";
import { expect, test } from "vitest";

const PUBLIC = "fixture-public";
const SECRET = "fixture-secret";
const AUTH = Buffer.from(`${PUBLIC}:${SECRET}`).toString("base64");

async function fixture(handler: RequestListener) {
  const root = process.cwd();
  const local = join(root, ".local");
  mkdirSync(local, { recursive: true });
  const temp = mkdtempSync(join(local, "trace-"));
  const server = createServer(handler);
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  const address = server.address();
  if (!address || typeof address === "string")
    throw new Error("Could not bind the trace fixture.");
  const port = address.port;

  function run(
    args: string,
    env: NodeJS.ProcessEnv = {},
  ): Promise<{ status: number; output: string }> {
    return new Promise((resolve, reject) => {
      exec(
        `pnpm trace ${args}`,
        {
          cwd: root,
          timeout: 15_000,
          env: {
            ...process.env,
            LANGFUSE_HOST: `http://127.0.0.1:${port}/langfuse`,
            LANGFUSE_PUBLIC_KEY: PUBLIC,
            LANGFUSE_SECRET_KEY: SECRET,
            TRACE_WAIT_SECONDS: "5",
            TRACE_POLL_SECONDS: "1",
            TRACE_FROM: "",
            TRACE_TO: "",
            TMP: temp,
            TEMP: temp,
            TMPDIR: temp,
            ...env,
          },
        },
        (error, stdout, stderr) => {
          if (error && typeof error.code !== "number") return reject(error);
          resolve({ status: error?.code ?? 0, output: stdout + stderr });
        },
      );
    });
  }

  async function close(): Promise<void> {
    const closed = once(server, "close");
    server.close();
    await closed;
    rmSync(temp, { force: true, recursive: true });
  }

  return { run, close };
}

test("the trace command paginates empty and nonempty pages and exports a redacted hierarchy", async () => {
  const seen: Array<{ url: URL; auth: string | undefined }> = [];
  const times = {
    startTime: "2026-01-02T10:00:00.100Z",
    endTime: "2026-01-02T10:00:00.350Z",
  };
  const mock = await fixture((request, response) => {
    const url = new URL(request.url ?? "/", "http://127.0.0.1");
    seen.push({ url, auth: request.headers.authorization });
    const cursor = url.searchParams.get("cursor");
    const page =
      cursor === "last"
        ? {
            data: [
              {
                id: "child",
                traceId: "one",
                ...times,
                parentObservationId: "root",
                name: "call",
                type: "GENERATION",
                level: "WARNING",
                model: "fixture",
                statusMessage: `first line\n${SECRET}\nfixture-\u001bsecret`,
              },
            ],
            meta: { cursor: null },
          }
        : cursor === "opaque+next"
          ? {
              data: [
                {
                  id: "root",
                  traceId: "one",
                  ...times,
                  startTime: "2026-01-02T10:00:00Z",
                  type: "SPAN",
                  name: "root",
                  traceName: "demo",
                  sessionId: "session+one",
                  metadata: {
                    [SECRET]: [PUBLIC, "sk-lf-other-key", `Basic ${AUTH}`],
                  },
                },
                {
                  id: "other",
                  traceId: "two",
                  ...times,
                  type: "SPAN",
                  name: "other",
                  level: "ERROR",
                  statusMessage: "second trace failed",
                },
              ],
              meta: { cursor: "last" },
            }
          : { data: [], meta: { cursor: "opaque+next" } };
    response
      .writeHead(200, { "content-type": "application/json" })
      .end(JSON.stringify(page));
  });
  try {
    const result = await mock.run("--session session+one", {
      TRACE_FROM: "2026-01-01T00:00:00Z",
      TRACE_TO: "2026-01-03T00:00:00+00:00",
    });
    expect(result.status, result.output).toBe(0);
    expect(seen).toHaveLength(6);
    for (const { url, auth } of seen) {
      expect(url.pathname).toBe("/langfuse/api/public/v2/observations");
      expect(url.searchParams.get("sessionId")).toBe("session+one");
      expect(url.searchParams.has("traceId")).toBe(false);
      expect(url.searchParams.get("fields")).toBe(
        "core,basic,time,io,metadata,model,usage,prompt,metrics,trace_context",
      );
      expect(url.searchParams.get("fromStartTime")).toBe(
        "2026-01-01T00:00:00Z",
      );
      expect(url.searchParams.get("toStartTime")).toBe(
        "2026-01-03T00:00:00+00:00",
      );
      expect(auth).toBe(`Basic ${AUTH}`);
    }
    expect(seen.map(({ url }) => url.searchParams.get("cursor"))).toEqual([
      null,
      "opaque+next",
      "last",
      null,
      "opaque+next",
      "last",
    ]);
    expect(result.output).toContain("trace demo id=one");
    expect(result.output).toContain(
      "    GENERATION call 0.25s model=fixture WARNING",
    );
    expect(result.output).toContain("status: first line");
    expect(result.output).toContain("status: second trace failed");
    expect(result.output).toContain("Flagged steps: 2");
    const path = result.output.match(/^Observation export: (.+)$/m)?.[1];
    if (!path) throw new Error("Trace export path was not reported.");
    const json = readFileSync(path.trim(), "utf8");
    for (const privateValue of [PUBLIC, SECRET, "sk-lf-other-key", AUTH]) {
      expect(result.output).not.toContain(privateValue);
      expect(json).not.toContain(privateValue);
    }
    expect(JSON.parse(json)).toMatchObject([
      {
        id: "one",
        sessionId: "session+one",
        observations: [
          { id: "root", metadata: { "***": ["***", "***", "Basic ***"] } },
          { id: "child" },
        ],
      },
      { id: "two", observations: [{ id: "other" }] },
    ]);
    if (process.platform !== "win32")
      expect(statSync(path.trim()).mode & 0o777).toBe(0o600);
  } finally {
    await mock.close();
  }
}, 20_000);

test("trace requests use a bounded default window and reject bad responses privately", async () => {
  const seen: URL[] = [];
  const mock = await fixture((request, response) => {
    const url = new URL(request.url ?? "/", "http://127.0.0.1");
    seen.push(url);
    switch (url.searchParams.get("traceId")) {
      case "repeat":
        response
          .writeHead(200)
          .end(JSON.stringify({ data: [], meta: { cursor: "same" } }));
        return;
      case "denied":
        response.writeHead(403).end(SECRET);
        return;
      case "malformed":
        response.writeHead(200).end(`broken ${SECRET}`);
        return;
      default:
        response.writeHead(200).end(JSON.stringify({ data: [] }));
    }
  });
  try {
    const start = Date.now();
    const empty = await mock.run("--trace no-observations", {
      TRACE_WAIT_SECONDS: "1",
    });
    const end = Date.now();
    expect(empty.status).toBe(1);
    expect(empty.output).toContain(
      "No matching Langfuse observations arrived before the deadline",
    );
    expect(seen[0].searchParams.get("traceId")).toBe("no-observations");
    const from = Date.parse(seen[0].searchParams.get("fromStartTime") ?? "");
    const to = Date.parse(seen[0].searchParams.get("toStartTime") ?? "");
    expect(from + 7 * 86_400_000).toBeGreaterThanOrEqual(start);
    expect(to - 1_000).toBeLessThanOrEqual(end);
    expect(to - from).toBe(7 * 86_400_000 + 1_000);

    for (const [id, error] of [
      ["repeat", "repeated observation cursor"],
      ["denied", "credentials rejected"],
      ["malformed", "unexpected JSON"],
    ]) {
      const result = await mock.run(`--trace ${id}`);
      expect(result.status).toBe(1);
      expect(result.output).toContain(error);
      expect(result.output).not.toContain(SECRET);
    }
    const requestCount = seen.length;
    expect((await mock.run("--session one --trace two")).output).toContain(
      "exactly one selector",
    );
    expect(
      (await mock.run("--trace one", { TRACE_FROM: "2026-01-03T00:00:00" }))
        .output,
    ).toContain("time zone");
    expect(
      (
        await mock.run("--trace one", {
          TRACE_FROM: "2026-01-03T00:00:00Z",
          TRACE_TO: "2026-01-01T00:00:00Z",
        })
      ).output,
    ).toContain("TRACE_FROM must be earlier");
    expect(seen).toHaveLength(requestCount);
  } finally {
    await mock.close();
  }
}, 20_000);
