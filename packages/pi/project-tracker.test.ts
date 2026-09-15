import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

type ExecCall = { command: string; args: string[]; opts: Record<string, unknown> };

let mod: typeof import("./index.ts");

beforeEach(async () => {
  vi.resetModules();
  vi.unstubAllEnvs();
  mod = await import("./index.ts");
});

function makePi(results: Array<{ stdout?: string; error?: Error }>) {
  const execCalls: ExecCall[] = [];
  let i = 0;
  const pi = {
    exec: async (command: string, args: string[], opts: Record<string, unknown>) => {
      execCalls.push({ command, args, opts });
      const r = results[Math.min(i, results.length - 1)];
      i++;
      if (r?.error) throw r.error;
      return { stdout: r?.stdout ?? "", stderr: "" };
    },
  };
  return { pi, execCalls };
}

function handlersOf(pi: ReturnType<typeof makePi>["pi"]) {
  const handlers = new Map<string, (e: unknown, ctx: unknown) => Promise<unknown>>();
  mod.default({
    on: (evt: string, h: (e: unknown, ctx: unknown) => Promise<unknown>) => handlers.set(evt, h),
    exec: (pi as { exec: unknown }).exec,
  } as never);
  return handlers;
}

describe("session_start hook", () => {
  it("runs rebuild then validate with the tracker dir and 15s timeout", async () => {
    const { pi, execCalls } = makePi([{}, {}]);
    const handlers = handlersOf(pi);
    await handlers.get("session_start")!(null, { cwd: "/proj" } as never);
    expect(execCalls.map((c) => [c.command, c.args])).toEqual([
      ["tracker", ["--tracker-dir", "tracker", "rebuild"]],
      ["tracker", ["--tracker-dir", "tracker", "validate"]],
    ]);
    expect(execCalls.every((c) => c.opts.timeout === 15_000)).toBe(true);
  });

  it("swallows failures (tracker not initialised)", async () => {
    const { pi, execCalls } = makePi([{ error: new Error("no tracker") }]);
    const handlers = handlersOf(pi);
    await expect(handlers.get("session_start")!(null, { cwd: "/proj" } as never)).resolves.toBeUndefined();
    expect(execCalls).toHaveLength(1);
  });
});

describe("tool_call hook", () => {
  let dir: string;
  beforeEach(() => {
    dir = mkdtempSync(join(tmpdir(), "pi-pt-"));
  });
  afterEach(() => rmSync(dir, { recursive: true, force: true }));

  it("accepts write/Write/edit/Edit casing and all path keys", async () => {
    const file = join(dir, "a.ts");
    writeFileSync(file, "x");
    for (const toolName of ["write", "Write", "edit", "Edit"]) {
      for (const key of ["path", "filePath", "file_path"]) {
        const { pi, execCalls } = makePi([{ stdout: "TASK-01KYX8RK9JJTKPBPY2CJ4RQEN6 affects a.ts" }]);
        const handlers = handlersOf(pi);
        const notify = vi.fn();
        await handlers.get("tool_call")!({ toolName, input: { [key]: file } }, { cwd: "/proj", ui: { notify } } as never);
        expect(execCalls[0].args).toEqual(["--tracker-dir", "tracker", "affects", file]);
        expect(notify).toHaveBeenCalledWith(`Tracker entries affecting ${file}:\nTASK-01KYX8RK9JJTKPBPY2CJ4RQEN6 affects a.ts`, "info");
      }
    }
  });

  it("resolves relative paths against ctx.cwd for both existsSync and affects (BUG-01KYXG69M3C8)", async () => {
    writeFileSync(join(dir, "rel.ts"), "x");
    const { pi, execCalls } = makePi([{ stdout: "TASK-01KYXG69M3C88QWMRNFSZQHRTC affects rel.ts" }]);
    const handlers = handlersOf(pi);
    const notify = vi.fn();
    await handlers.get("tool_call")!(
      { toolName: "write", input: { path: "rel.ts" } },
      { cwd: dir, ui: { notify } } as never,
    );
    const expected = join(dir, "rel.ts");
    expect(execCalls[0].args).toEqual(["--tracker-dir", "tracker", "affects", expected]);
    expect(notify).toHaveBeenCalledWith(`Tracker entries affecting ${expected}:\nTASK-01KYXG69M3C88QWMRNFSZQHRTC affects rel.ts`, "info");
  });

  it("skips new files that don't exist yet", async () => {
    const { pi, execCalls } = makePi([{}]);
    const handlers = handlersOf(pi);
    const notify = vi.fn();
    await handlers.get("tool_call")!(
      { toolName: "write", input: { path: join(dir, "brand-new.ts") } },
      { cwd: "/proj", ui: { notify } } as never,
    );
    expect(execCalls).toHaveLength(0);
    expect(notify).not.toHaveBeenCalled();
  });

  it("does not notify on empty affects output and ignores non-write tools", async () => {
    const file = join(dir, "b.ts");
    writeFileSync(file, "x");
    const { pi, execCalls } = makePi([{ stdout: "" }]);
    const handlers = handlersOf(pi);
    const notify = vi.fn();
    await handlers.get("tool_call")!({ toolName: "bash", input: { command: "ls" } }, { cwd: "/proj", ui: { notify } } as never);
    await handlers.get("tool_call")!({ toolName: "edit", input: { path: file } }, { cwd: "/proj", ui: { notify } } as never);
    expect(execCalls).toHaveLength(1);
    expect(notify).not.toHaveBeenCalled();
  });

  it("swallows exec failures", async () => {
    const file = join(dir, "c.ts");
    writeFileSync(file, "x");
    const { pi } = makePi([{ error: new Error("boom") }]);
    const handlers = handlersOf(pi);
    await expect(
      handlers.get("tool_call")!({ toolName: "edit", input: { path: file } }, { cwd: "/proj", ui: { notify: vi.fn() } } as never),
    ).resolves.toBeUndefined();
  });
});

describe("agent_settled hook", () => {
  it("rebuilds, validates, and auto-commits only the tracker dir (BUG-01KYX8RK9JJTKPBPY2CJ4RQEN6)", async () => {
    const { pi, execCalls } = makePi([
      {}, // rebuild
      {}, // validate
      { stdout: " M tracker/graph.json\n" }, // porcelain shows a change
      {}, // git add
      {}, // git commit
    ]);
    const handlers = handlersOf(pi);
    await handlers.get("agent_settled")!(null, { cwd: "/proj" } as never);
    expect(execCalls.map((c) => [c.command, c.args.join(" ")])).toEqual([
      ["tracker", "--tracker-dir tracker rebuild"],
      ["tracker", "--tracker-dir tracker validate"],
      ["git", "status --porcelain tracker/"],
      ["git", "add tracker/"],
      ["git", "-c commit.gpgsign=false commit -m tracker: auto-sync [skip ci] -- tracker/"],
    ]);
  });

  it("skips validate and commit when rebuild fails", async () => {
    const { pi, execCalls } = makePi([{ error: new Error("no tracker") }]);
    const handlers = handlersOf(pi);
    await handlers.get("agent_settled")!(null, { cwd: "/proj" } as never);
    expect(execCalls.map((c) => (c.command === "tracker" ? c.args[2] : c.args[0]))).toEqual(["rebuild"]);
  });

  it("commits even when validate fails (informational warnings)", async () => {
    const { pi, execCalls } = makePi([
      {},
      { error: new Error("validation warnings") },
      { stdout: "?? tracker/bugs/\n" },
      {},
      {},
    ]);
    const handlers = handlersOf(pi);
    await handlers.get("agent_settled")!(null, { cwd: "/proj" } as never);
    expect(execCalls.map((c) => (c.command === "tracker" ? c.args[2] : c.args[0]))).toEqual(["rebuild", "validate", "status", "add", "-c"]);
  });

  it("does not commit when the porcelain output is empty", async () => {
    const { pi, execCalls } = makePi([{}, {}, { stdout: "" }]);
    const handlers = handlersOf(pi);
    await handlers.get("agent_settled")!(null, { cwd: "/proj" } as never);
    expect(execCalls.map((c) => (c.command === "tracker" ? c.args[2] : c.args[0]))).toEqual(["rebuild", "validate", "status"]);
  });

  it("honours TRACKER_DIR from the environment", async () => {
    vi.stubEnv("TRACKER_DIR", ".knowledge");
    vi.resetModules();
    mod = await import("./index.ts");
    const { pi, execCalls } = makePi([{}, {}, { stdout: " M .knowledge/graph.json" }, {}, {}]);
    const handlers = handlersOf(pi);
    await handlers.get("agent_settled")!(null, { cwd: "/proj" } as never);
    expect(execCalls[0].args[1]).toBe(".knowledge");
    expect(execCalls[2].args).toEqual(["status", "--porcelain", ".knowledge/"]);
    expect(execCalls[4].args.at(-1)).toBe(".knowledge/");
  });
});
