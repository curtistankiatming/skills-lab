# Optional host instructions

The seven development-discipline skills (designing-before-building, test-first-changes, isolating-work, checking-claims, finishing-and-merging, before-irreversible-actions, authoring-skills) work as ordinary skills on their own. In testing they helped most when the agent also saw a short routing list at the start of each session, telling it which skill to open and to open it even when a task looks tiny or the user asks to skip steps. The Claude Code hook and the host instructions below load the [seven-skill routing list](routing.md).

These adapters are optional and are not skills. Nothing here installs itself.

## Claude Code

1. Copy the seven skill folders to `~/.claude/skills/`.
2. Copy this `adapters/` folder to `~/.claude/skills-lab-adapters/`.
3. Add the `SessionStart` entry from [claude-code/hooks.json](claude-code/hooks.json) to the `hooks` section of `~/.claude/settings.json`.

The hook runs [claude-code/session-start](claude-code/session-start), a two-line shell script that prints `routing.md`. On Windows without a POSIX shell, use `type` on `routing.md` as the command instead.

## Codex, Cursor and OpenCode

These hosts read `AGENTS.md`. Copy the skill folders where the host looks for skills (for Codex, `~/.codex/skills/`; for Cursor and OpenCode, the skills folder their documentation names), then paste the contents of `routing.md` into the project's `AGENTS.md` (or the host's global instructions file). If the host has no skill loader, keep the skill folders in the project and the routing list's last line tells the agent to read `<skills folder>/<skill-name>/SKILL.md`; replace `<skills folder>` with the real path.

## Gemini CLI

Paste the contents of `routing.md` into `GEMINI.md` (project or `~/.gemini/GEMINI.md`) and keep the skill folders in a known path, replacing `<skills folder>` in the last line with it. Where Gemini CLI's own skill support is enabled, copy the folders there instead.

## Repo Trace opt-in

Repo Trace works on its own with a narrow initial trigger. To make the fallback available before the first search, Codex users can paste the [host instruction](../skills/repo-trace/references/host-routing.md) into their project instructions. Claude Code users can add a separate SessionStart command that reads it from the installed skill. Remove the paragraph or the added command to return to standalone behavior. [Host setup and removal](../skills/repo-trace/scripts/README.md#optional-host-fallback)

## Tested hosts for the seven development-discipline skills

All recorded results for the seven-skill routing list come from Claude Code with Claude Haiku 4.5. The other hosts are untested. See [the evaluation record](../evaluations/dev-discipline/README.md).
