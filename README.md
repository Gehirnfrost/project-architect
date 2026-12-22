# project-architect

A schema for project folders that AI agents work in, and a skill that applies it. The goal:

> Every project can be continued at any time in a new session without explaining anything again,
> and nothing gets lost, contradicts itself or goes out of date unnoticed.

For projects of any kind, not only software: a server, a household, a collection, an app.

## The idea

An agent starts every session without memory. What it knows about a project is in the files.

- **The same few places in every project.** `AGENTS.md` is the entry, `docs/status.md` holds the
  state and the next steps. Everything else appears only when there is something to put there.
- **One home per fact.** `AGENTS.md` says which topic belongs where. Facts are replaced, not
  repeated; scripts read them from their home.
- **Nothing stays in the chat.** Before finishing, what is left open goes into the status.
- **Checks instead of rules.** A script finds files without a home, broken references, finished
  to-dos, leftovers and secrets. Git can refuse commits until errors are fixed.
- **It keeps itself in order, if you want.** With Claude Code, a script without a model checks at the
  start of a session whether something has changed and the last review is long enough ago. Only then
  one small agent reads the changes and reports contradictions. If it finds nothing useful, it comes
  less often.
- **You decide.** Contradictions are never resolved silently; existing projects are only
  restructured after a backup and your approval.

The whole schema: [schema.md](schema.md).

```
<project>/
├── AGENTS.md          purpose, hard rules, where things belong
├── CLAUDE.md          "@AGENTS.md", for Claude Code
├── docs/
│   ├── status.md      state, open items, next steps
│   ├── decisions.md   what was rejected, and why
│   └── <topic>.md     one file per topic
└── ...                scripts, data, results
```

## Installation

You need Python 3.8 or newer; no packages.

Clone the repository into your agent's skill folder and add the commands. For Claude Code:

```
git clone https://github.com/Gehirnfrost/project-architect.git "$HOME/.claude/skills/project-architect"
python -I "$HOME/.claude/skills/project-architect/scripts/install_commands.py"
```

`/pa-help` shows the commands, `/pa-update` updates the skill. Other agents:
[references/agents.md](references/agents.md).

Regular reviews are off until you switch them on (Claude Code; `--remove` switches them off):

```
python -I "$HOME/.claude/skills/project-architect/scripts/install_review.py"
```

## Usage

Ask in plain words or use a command:

| Command | In words |
|---|---|
| `/pa-new` | "Create a new project for our yearly audit." |
| `/pa-audit` | "Check this project: is anything outdated or contradictory?" |
| `/pa-maintain` | "Tidy up this project." |
| `/pa-restructure` | "Restructure this folder." |
| `/pa-help` | "What can project-architect do?" |

A check without an agent: `python -I scripts/check_structure.py <project>`

Projects also work where the skill is not installed; they are plain folders and Markdown.

## Development

Findings from use are noted on each machine in `~/.project-architect/findings.md` and never sent
anywhere. How they are taken over: [references/improve.md](references/improve.md).

Tests: `python -I tests/test_scripts.py`. A change to a script begins with a test. A change to the
schema needs an error that has really happened, and preferably removes something.

## License

[MIT](LICENSE)
