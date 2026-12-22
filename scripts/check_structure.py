#!/usr/bin/env python3
"""Check a project or a workspace against the project-architect rules.

Read-only. Usage:
    python -I check_structure.py <folder> [--mode auto|project|workspace]
           [--status docs/status.md] [--backlog docs/backlog.md]
           [--max-entry-lines 60] [--max-start-kb 30] [--agent-hook]

The entry file is AGENTS.md. Agent-specific entry files (CLAUDE.md, GEMINI.md)
may exist but must only point to it: their non-empty lines are "@AGENTS.md",
"@./AGENTS.md" or "Read AGENTS.md first."

Project checks (E = error, W = warning):
  Entry
  E AGENTS.md exists; agent-specific entry files only point to it
  E every @ line (file to read at session start) in AGENTS.md resolves
  W AGENTS.md is short without its table; the files read at session start are small
  W its sections "Where things belong" (without the table) and "Before you
    finish" begin with the text of the skill's template; additions may follow
  Where things belong
  E every listed path exists (<placeholder> and * match one path segment), or
    Git ignores it, like generated files that have not been built yet
  E docs/ as a whole or a bare * is too broad
  W every file is listed: the file itself or a parent folder.
    Not needed: AGENTS.md and its pointers, README.md,
    LICENSE, CHANGELOG.md, top-level files starting with ".", files Git ignores
  W no line of the table has an empty column
  Status
  E the status file exists   W it is listed for session start; the backlog is not
  W open checkboxes ("- [ ]", "1. [ ]") only in the status file and the backlog,
    no done ones ("- [x]") there
  Content
  E relative Markdown links resolve, also in agent folders such as .claude/
  E procedures (docs/procedures/*.md, stages/*.md) have the sections Inputs,
    Steps, Outputs and Check; the paths listed as inputs exist
  W commands and skills in agent folders are short entry points
  What does not belong
  E no file contains a secret (private key, known kind of token); W if Git ignores it
  W no file is named like a secret; no leftovers (scratch folders, *.bak, copies)
  Git
  W in a repository, the hook of install_hook (or another one that calls
    check_structure) runs before every commit

Paths are listed as code spans in a table: below "Where things belong" in the last
column that has any. Old projects may have a map instead: a table with the path
first, or a folder tree in a code block.

Old projects are checked as far as possible: without AGENTS.md the content of
CLAUDE.md or GEMINI.md is checked, without docs/status.md a PLAN.md, STATUS.md
or TODO.md. Both are errors in themselves.

Accepted findings: a row of docs/decisions.md that contains a code span
`finding: <text of the finding without backticks, * allowed>`, the word "user"
in a cell of its own and no empty cell. Such findings are only counted.

Workspace checks (a folder with at least one subfolder that has an entry file):
  - entry file and map as above, but only top-level files and folders must be
    listed, and there is no status file
  - links and checkboxes in the workspace's own Markdown files at the top level
  - project checks for every top-level folder not starting with "_" or ".",
    except projects whose row in the workspace map contains the words
    "not yet restructured" (transition: reported as a warning, not checked)

Files below a folder named "templates" are skipped by the link and checkbox
checks, because templates contain placeholders.

Exit code: 0 no errors, 1 errors found, 2 usage error. With --agent-hook:
only errors are printed, to stderr, and the exit code is 2 if there are any
(the convention of agent hooks for "tell the agent").
"""
import argparse
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from structure import checks, files  # noqa: E402


def print_report(report, stream, levels):
    current = None
    for label, level, message in report.items:
        if level not in levels:
            continue
        if label != current:
            print(f"== {label}", file=stream)
            current = label
        print(f"{level:<6} {message}", file=stream)


def main():
    files.utf8_output()
    parser = argparse.ArgumentParser(
        description="Check a project or workspace against the project-architect rules (read-only).")
    parser.add_argument("folder")
    parser.add_argument("--mode", choices=["auto", "project", "workspace"], default="auto")
    parser.add_argument("--status", default="docs/status.md",
                        help="status file relative to each project (default: docs/status.md)")
    parser.add_argument("--backlog", default="docs/backlog.md",
                        help="backlog file relative to each project (default: docs/backlog.md)")
    parser.add_argument("--max-entry-lines", type=int, default=60)
    parser.add_argument("--max-start-kb", type=int, default=30)
    parser.add_argument("--agent-hook", action="store_true", help="print only errors, for agent hooks")
    args = parser.parse_args()

    root = os.path.abspath(args.folder)
    if not os.path.isdir(root):
        print(f"not a folder: {root}", file=sys.stderr)
        return 2
    options = checks.Options(files.norm(args.status), files.norm(args.backlog),
                             args.max_entry_lines, args.max_start_kb)
    workspace = args.mode == "workspace" or (args.mode == "auto" and checks.is_workspace(root))
    report = checks.Report()
    if workspace:
        checked = checks.check_workspace(root, options, report)
    else:
        checks.check_project(root, os.path.basename(root), options, report)
        checked = 1

    errors = report.count("ERROR")
    if args.agent_hook:
        print_report(report, sys.stderr, ("ERROR",))
        return 2 if errors else 0
    print_report(report, sys.stdout, ("ERROR", "WARN"))
    scope = f"{checked} project(s)" + (" and the workspace entry" if workspace else "")
    accepted = f" {report.accepted} accepted." if report.accepted else ""
    print(f"Result: {errors} error(s), {report.count('WARN')} warning(s) in {scope}.{accepted}")
    if errors:
        print('Is a finding wrong? Note it as described in SKILL.md, "Findings about this skill".')
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
