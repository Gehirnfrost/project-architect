# Findings from use

Open problems found while using the skill, for whoever changes it next. Not needed for using the
skill. Remove an item in the commit that fixes or rejects it; delete this file and the references to
it (`SKILL.md`, `README.md`) when it is empty and no longer wanted.

Source: version 2.0.3 on Windows with Claude Code, one workspace with 9 projects, two weeks
(2026-12-08 to 2026-12-22). What worked: new sessions continued from `docs/status.md` without
explanations, and new projects passed the check on the day they were created. A maintenance run on
2026-12-22 fixed 23 findings: 3 from the script, 20 from the independent reader without the
conversation, among them the most severe ones. Keep that step.

## 1. False errors when the topic column contains a code span
`listed_rows` in `scripts/structure/markdown.py` takes the paths from the *first* cell with a code
span. In "Where things belong" the path is in the *last* column. This row gives two false errors
(`some_check` does not exist; `scripts/accept.sh` is not listed):

    | Topic | Home |
    |---|---|
    | confirm messages of `some_check` | `scripts/accept.sh` |

All 13 errors reported for the workspace on 2026-12-22 had this cause. Real errors would be lost
among them, and known false ones were left standing for 13 days. The workaround is to remove the
backticks in the topic column; each project runs into it again.

Proposal: below the heading "Where things belong" use the last cell with code spans; for maps of old
projects and the workspace table keep the first. Simulated in memory on the 9 projects: 13 errors
became 0. The workspace table was not part of that simulation.

Tests to write first: the row above gives no error; a missing path in the last column is still an
error; a map with the path in the first column and a code span in the description still works.

## 2. Noise from backup and inbox folders of a workspace
Open checkboxes in the workspace's own folders starting with `_` are reported (`own_markdown` in
`scripts/structure/checks.py`). 20 of 22 warnings came from old status files in a backup folder and
from notes waiting for a future project. Nobody acts on them.

Proposal: a way to exclude such folders from the checkbox check. How they are recognized (option,
name, or a word in the workspace table) is open.

## 3. No automatic check without Git
`install_hook` needs Git. In a workspace without Git the check only ran in sessions that had loaded
the skill; 7 later sessions never ran it.

Proposal: offer a hook of the agent (for Claude Code at the end of a turn) that runs
`check_structure --agent-hook`. Only after item 1, or it reports false errors every time. Not
tried yet; make sure it cannot loop.

## 4. Additions to "Before you finish" cause a warning
A project added one item of its own (rebuild a generated page) below the complete template text and
gets "missing or differs from the skill's template".

Proposal: accept additional items as long as the text of the template is complete.

## 5. Fixes of findings by reading did not hold
Two findings in the busiest project were fixed on 2026-12-08 and were back two weeks later:
- finished things in the status as prose ("fixed on ...", "done on ..."); the check only knows ticked
  checkboxes. The files read at session start grew to 39 KB (guide: 30 KB).
- archived runs with fixed dates recommended as tools; run again, they would wrongly report that all
  is well. They were replaced by scripts that take the period as an argument.

The maintenance answered with a check script in the project and a hard rule to run it. That follows
`references/audit.md` (choose a stronger fix), but the rule still has to be remembered (item 3), and
other projects do not benefit. Whether it holds is not known yet.

Proposal: see first whether that script helps. If it does, consider a way for `check_structure` to run
a project's own check, so that one hook covers both. A word list in the skill itself would depend on
the language and may cause false alarms.

## 6. The audit log does not see findings between maintenance runs
Only `audit_log` writes the log, and it only ran during maintenance. The two false errors of item 1
were reported by `check_structure` from 2026-12-10 on, but the log says "first seen 2026-12-22".
Three sessions mentioned them and left them.

Proposal: none that is clearly right. Perhaps the hook of item 3 is enough.
