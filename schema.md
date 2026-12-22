# The schema

How a project folder is organized so that an AI agent can work on it over a long time. Read it
when creating, checking or restructuring a project. For everyday work the project's own
`AGENTS.md` is enough.

**Goal:** Every project can be continued at any time in a new session without explaining
anything again, and nothing gets lost, contradicts itself or goes out of date unnoticed.

Write for a stranger: every session starts without memory of the one before.

## The places
The same in every project. Only the first two always exist; the others appear when there is
something to put there. A small project needs no more.

| Place | Holds |
|---|---|
| `AGENTS.md` | the entry: purpose, hard rules, where things belong, what to check before finishing |
| `docs/status.md` | state, open items, next steps, questions for the user; read in every session |
| `docs/<topic>.md` | knowledge and instructions, one topic per file |
| `docs/decisions.md` | ideas that were rejected or deferred, with date, reason and who decided |
| `docs/backlog.md` | wishes without a date; read and mentioned only when the user asks |
| `docs/procedures/<name>.md` | tasks that recur |
| `docs/audit-log.md` | findings of maintenance and the time of the last review, written by script |
| folders by purpose | scripts, data, results; stable material apart from what each run produces |

## One home per fact
- Every fact, rule and piece of logic is in one place: in documents, configuration, data and code.
  Others refer to it, import it or are generated from it. The same logic is not written twice, not
  even in another language.
- If a copy cannot be avoided, both places name each other, a script compares them, and the user
  knows.
- Whoever changes a fact replaces the old one and searches for it in the whole project.
- Generated files say what generates them and are changed only that way.
- What code, data or file names show is not described again.
- Contradictions are for the user to decide.

## Entry
- `AGENTS.md` follows the template. Its sections "Where things belong" (the text above the
  table) and "Before you finish" are the same in every project.
- The table names the home of every topic. Folders of code, data or results get one line, files
  in `docs/` one each or a pattern (`docs/procedures/<name>.md`).
- Hard rules are what no session may miss: safety, secrets, approvals. Up to three lines each;
  details are in the topic file.
- Files that every session needs are listed as `@<path>` lines below the sentence that says so.
  That is the status file and rarely anything else.

## Status and decisions
- The status is the present: no history, nothing done. What a session leaves open goes there and
  not only into the answer to the user.
- A decision is recorded where its topic is. `docs/decisions.md` is for what someone would
  otherwise propose again. Without a reason there is no entry.

## Procedures
- A task that recurs is written down with the sections Inputs, Steps, Outputs and Check, with
  exact paths. It ends with exactly one concrete check: a script that passes or fails, a
  comparison with a stated target, or the approval of a named person.

## What stays out of a project
- Secrets; only a note where they are kept.
- Temporary files, copies, leftovers of a session.
- What can be recreated (environments, caches, downloads), if the folder is synchronized or
  under version control.
- Paths that only exist on one machine, where a relative one works.

## Agents
- `AGENTS.md` is plain Markdown for any agent. Files for a certain agent only point to it
  (`CLAUDE.md`: `@AGENTS.md`).
- Commands and skills in an agent's folder (`.claude/` and the like) are a few lines that name
  the procedure to follow.
- An agent's own memory holds preferences of the user, not knowledge about the project. If it is
  kept with the project, it is in `memory/`.

## Names and language
- English names in lowercase kebab-case, dates as `YYYY-MM-DD`. Existing projects keep their
  names; only the places above are introduced.
- Content is English unless `AGENTS.md` states `Language: <language>`.

## Checks instead of rules
- What a script can check is checked by script and does not have to be remembered.
- A new rule or check only for an error that has happened. One that no longer catches anything
  is removed.
