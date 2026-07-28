// OpenCode plugin for project-tracker
// Install: copy to ~/.config/opencode/plugins/project-tracker.js
//   or add "plugin": ["./project-tracker-skill/plugin/project-tracker.js"] to opencode.json
//
// Depends on: tracker CLI (pip install -e /path/to/project-tracker-graph)

export const ProjectTrackerPlugin = async ({ client, $, worktree }) => {
  return {
    "session.created": async () => {
      try {
        await $`tracker rebuild && tracker validate`.quiet()
      } catch {
        // tracker may not be initialized yet — skip silently
      }
    },

    "tool.execute.before": async (input, output) => {
      const writeTools = ["write", "edit", "apply_patch"]
      if (!writeTools.includes(input.tool)) return

      const filePath = output.args?.filePath
      if (!filePath) return

      try {
        const result = await $`tracker affects ${filePath}`.quiet()
        const text = result.stdout.toString().trim()
        if (text && input.sessionId) {
          await client.session.prompt({
            path: { id: input.sessionId },
            body: {
              noReply: true,
              parts: [{
                type: "text",
                text: `\n## Tracker entries affecting ${filePath}\n\n${text}\n\nConsider updating these entries after your edit.`
              }]
            }
          })
        }
      } catch {
        // tracker might not be initialized
      }
    },

    "session.idle": async () => {
      try {
        await $`cd ${worktree} && tracker rebuild && tracker validate`.quiet()

        const status = await $`cd ${worktree} && git status --porcelain tracker/`.quiet()
        const text = status.stdout.toString().trim()
        if (text) {
          await $`cd ${worktree} && git add tracker/ && git commit -m "tracker: auto-sync [skip ci]"`.quiet()
        }
      } catch {
        // skip if tracker not available
      }
    }
  }
}
