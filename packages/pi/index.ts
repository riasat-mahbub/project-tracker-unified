import { type ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { existsSync } from "node:fs";
import { join } from "node:path";

// Canonical Pi integration for the unified project-tracker monorepo.
// Lifecycle hooks that drive the `tracker` CLI (project-tracker-graph):
//   session_start  → tracker rebuild + validate
//   tool_call      → before write/edit, show tracker entries affecting the file
//   agent_settled  → rebuild, validate, auto-commit tracker/ changes
//
// Requires the `tracker` CLI on PATH — see install.sh (pip-installs
// project-tracker-graph) and the bundled SKILL.md for workflow docs.

const TRACKER_DIR = process.env.TRACKER_DIR || "tracker";

function trackerArgs(subcommand: string, ...rest: string[]): string[] {
  return ["--tracker-dir", TRACKER_DIR, subcommand, ...rest];
}

// pi's built-in write/edit tools use `path`; accept `file_path` too so the
// affects-hint fires regardless of which key the model emits.
function targetPath(input: any): string | undefined {
  if (!input) return undefined;
  const p = input.path ?? input.filePath ?? input.file_path;
  return typeof p === "string" ? p : undefined;
}

export default function (pi: ExtensionAPI) {
  /* ---- session_start: rebuild + validate on every session load ---- */
  pi.on("session_start", async (_event, ctx) => {
    try {
      await pi.exec("tracker", trackerArgs("rebuild"), { cwd: ctx.cwd, timeout: 15_000 });
      await pi.exec("tracker", trackerArgs("validate"), { cwd: ctx.cwd, timeout: 15_000 });
    } catch {
      /* tracker not yet initialised */
    }
  });

  /* ---- tool_call: before write/edit, show tracker entries that affect the file ---- */
  pi.on("tool_call", async (event, ctx) => {
    const writeTools = new Set(["write", "Write", "edit", "Edit"]);
    if (!writeTools.has(event.toolName)) return;

    const filePath = targetPath((event as any).input);
    if (!filePath) return;

    // Resolve relative paths against the SAME cwd the tracker command uses —
    // existsSync alone resolves against pi's process cwd, which can differ
    // from ctx.cwd and either miss the file or hint about the wrong one.
    const resolved = filePath.startsWith("/") ? filePath : join(ctx.cwd, filePath);

    // Brand-new files have no tracker history — don't hint "nothing affects
    // this file" on every creation.
    if (!existsSync(resolved)) return;

    try {
      const { stdout } = await pi.exec("tracker", trackerArgs("affects", resolved), {
        cwd: ctx.cwd,
        timeout: 10_000,
      });
      const text = stdout.toString().trim();
      if (text) {
        ctx.ui.notify(`Tracker entries affecting ${resolved}:\n${text}`, "info");
      }
    } catch {
      /* tracker not initialised */
    }
  });

  /* ---- agent_settled: rebuild, validate, auto-commit ---- */
  pi.on("agent_settled", async (_event, ctx) => {
    try {
      await pi.exec("tracker", trackerArgs("rebuild"), { cwd: ctx.cwd, timeout: 15_000 });
    } catch {
      return /* tracker not available */
    }

    try {
      await pi.exec("tracker", trackerArgs("validate"), { cwd: ctx.cwd, timeout: 15_000 });
    } catch {
      /* validation warnings are informational */
    }

    try {
      const { stdout } = await pi.exec("git", ["status", "--porcelain", `${TRACKER_DIR}/`], {
        cwd: ctx.cwd,
        timeout: 10_000,
      });
      if (stdout.toString().trim()) {
        await pi.exec("git", ["add", `${TRACKER_DIR}/`], { cwd: ctx.cwd, timeout: 10_000 });
        // Pathspec commit: only tracker/ changes are committed — unrelated
        // files the user has staged for their own commit stay untouched.
        // Disable gpg signing so a headless commit can't hang on a pin prompt.
        await pi.exec(
          "git",
          ["-c", "commit.gpgsign=false", "commit", "-m", "tracker: auto-sync [skip ci]", "--", `${TRACKER_DIR}/`],
          { cwd: ctx.cwd, timeout: 10_000 },
        );
      }
    } catch {
      /* not a git repo or nothing to commit */
    }
  });
}
