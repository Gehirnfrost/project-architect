# Agents

Everything that differs between AI agents. The rest of the skill is neutral. Supporting another
agent means adding a line here, nothing else.

| Agent | Pointer file in a project | Skill folder of the user | Tested |
|---|---|---|---|
| Claude Code | `CLAUDE.md` with `@AGENTS.md` | `~/.claude/skills/` | yes |
| Gemini CLI | `GEMINI.md` with `@./AGENTS.md` | `~/.gemini/skills/` or `~/.agents/skills/` | no |
| Codex | none, reads `AGENTS.md` | `~/.agents/skills/` | no |
| others that read `AGENTS.md` | none | see the agent's documentation | no |
| any other agent | a file it reads, with `Read AGENTS.md first.` | none: ask it to follow `SKILL.md` | no |

Lines that are not tested are second-hand (October 2026).

## Install and update
As in the [README](../README.md), with the skill folder from the table. The folder must be named
`project-architect`. Never edit the installed copy: changes are made in the repository and arrive
with the next update. A private repository needs a GitHub login on every machine. For a second
agent on the same machine, link its skill folder to the first one.
## Claude Code
- It loads the entry files of all parent folders and the user's global `CLAUDE.md` into every
  session. What is not needed everywhere does not belong there.
- It does not load entry files from its own temporary session folders.
- Its memory is in `~/.claude/projects/<project path>/memory/`; a link to the project's `memory/`
  keeps it with the project.
