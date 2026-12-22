---
name: project-architect
description: Set up, check, maintain and restructure project folders so that an AI agent can continue any project in a new session without explanations, with one home per fact, a current status file and automatic checks. Use when the user wants to create a project, check or tidy up a project, find contradictions, duplicates or outdated information in its files, reorganize an existing folder, or bring a folder of projects under one schema.
---

# project-architect

Applies [the schema](schema.md) to project folders. Works with any agent that can read and write
files and run commands.

| Request | Mode |
|---|---|
| Start a new project | New project |
| Check a project, without changes | Audit |
| Tidy up a project that already follows the schema | Maintenance |
| Bring an existing folder under the schema | Restructure |
| Do this for a folder with several projects | Workspace |
| Review projects regularly, without being asked | Regular review |
| Update this skill | Update |
| Take over findings about this skill, in the folder where it is developed | Improve |
| How does this work? | Help |

## For every mode
- Read [schema.md](schema.md) first.
- The user's own rules (approvals, backups, language) take precedence.
- Build the smallest structure that fits. A task done once needs no procedure, a single question
  no project.
- Never delete without the user's consent. Let the user decide contradictions.
- Change nothing outside the project without the user's consent.
- `<skill>` is the folder of this file. The scripts need Python 3.8 or newer and nothing else:
  `python -I <skill>/scripts/<name>.py` (or `python3`, `py`). Their options are described at the
  top of each script.

| Script | Purpose |
|---|---|
| `check_structure` | checks a project or workspace, changes nothing |
| `audit_log` | checks a project and remembers the findings |
| `install_hook` | Git refuses commits while there are errors |
| `review` | says whether a project is due for a review by reading |
| `install_review` | lets Claude Code ask that at the start of every session |
| `inventory` | lists files with duplicates and what refers to them, changes nothing |
| `migrate` | moves files by a table, with backup; a dry run by default |
| `install_commands` | makes the commands in `commands/` available to the agent |

## Findings about this skill
A false alarm, a rule that did not fit, a missing step: whenever the skill itself was wrong or in the
way, in any session, add it to `~/.project-architect/findings.md` and tell the user in one sentence:

    ## <YYYY-MM-DD> – <what is wrong>
    Version <x.y.z>. <What happened, how to reproduce it, how often. A proposal, if there is one.>

No names, paths or data from projects. It is only noted: no change to the installed copy, no commit,
no issue. The user decides if and when it is taken over (mode "Improve").

## New project
1. Ask only what the request leaves open: the purpose, the language if not English, what no
   session may ever do, what recurs.
2. Create `AGENTS.md` from [the template](templates/project-AGENTS.md), `docs/status.md` from
   [its template](templates/status.md) and the pointer file of the user's agent
   ([agents.md](references/agents.md)). More only if there is something to put there;
   [forms.md](references/forms.md) shows proven layouts.
3. Run `check_structure`, once more after a repository has been created: it warns if the commit
   hook is missing. Offer `install_hook` then.
4. `review.py <project> --done` starts the time until the first regular review; add
   `docs/audit-log.md` to "Where things belong".

## Audit
Follow [audit.md](references/audit.md). Report findings; change nothing.

## Maintenance
Follow [audit.md](references/audit.md), "Maintenance": check, ask, fix, remember.

## Regular review
Follow [review.md](references/review.md). To switch it on, explain in two sentences what it does and
that it uses one small agent per review; after the user's yes run `install_review`.

## Restructure
Follow [restructure.md](references/restructure.md). Nothing is changed before there is a backup
and the user has approved the plan.

## Workspace
1. Compare the rules the user already has for all projects (in the workspace or in an agent's
   global file) with the schema, statement by statement: *covered* (can go), *personal* (stays),
   *contradiction* (the user decides). Change nothing before that.
2. The skill is installed from its repository ([agents.md](references/agents.md)), not copied into the workspace.
3. If the user wants a workspace entry: `AGENTS.md` from
   [the template](templates/workspace-AGENTS.md), with one line per project. Projects that do not
   follow the schema yet get the words "not yet restructured"; `check_structure` skips them.
4. Restructure one project at a time, the ones that need it most first. A project that works well
   may stay as it is. Newer projects show how the user works today, old ones how it used to be.

## Update
In the installed skill: `git -C <skill> pull --ff-only`, then `install_commands`, and `install_review`
if there is an agent `project-reviewer` in the user's folder. Tell the user what
is new according to `CHANGELOG.md`. If Git refuses because files were changed there, show the
changes and ask; never discard them.

## Improve
Follow [improve.md](references/improve.md). Not in an installed copy.

## Help
Change nothing and read no more than this needs. In the user's language, in a few lines:
1. the commands with what they do, from the descriptions in `<skill>/commands/*/SKILL.md`;
2. whether the current folder follows the schema (it has an `AGENTS.md` with "Where things
   belong"), and which command would make sense now;
3. the installed version, from the top of `CHANGELOG.md`.
