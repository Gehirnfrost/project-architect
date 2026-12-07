# Proven layouts

Suggestions for what a project may need beyond `AGENTS.md` and `docs/status.md`. Take only what
there is something for.

| Kind of work | Examples | Usual additions |
|---|---|---|
| maintain a system | server, website, smart home | `docs/access.md` (how to connect, what is dangerous, how to back up), `docs/system.md` (facts), `docs/changes.md` ([template](../templates/changes.md)), `docs/procedures/`, `scripts/`, `runs/<YYYY-MM-DD>/` (what was run, as evidence) |
| the same steps again and again | report, audit, data processing | `stages/01-<name>.md` (one procedure per step), `input/`, `runs/<run-id>/01-<name>/` (the result of a step is the input of the next) |
| a growing collection | invoices, contracts, customers | `docs/naming.md`, `records/<YYYY>/`; records that are worked on: `records/<name>/profile.md`, created from a template and read before work on that record |
| software | app, script collection | `docs/design.md` (how it is built and why), `src/`, `tests/`; `README.md` is for the people who use it |

In projects that maintain a system, what is written is not yet what is real: state whether a
change has been made on the system and how that was checked.
