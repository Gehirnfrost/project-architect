#!/usr/bin/env python3
"""Check a project and remember the findings, so that recurring errors show.

Usage:
    python -I audit_log.py <project>

Runs the project checks of check_structure and compares the findings with the
log docs/audit-log.md of the project:
    NEW       seen for the first time
    OPEN      was already open
    RETURNED  was fixed before and is back: the fix did not hold
    FIXED     was open and is gone
Then it updates the log. This is the only file it writes, and only if there is
something to remember.

The log has one row per finding. Rows with the source "check" belong to this
script; rows with another source (findings by reading) are written by the agent
and left alone. Numbers outside code spans are written as "n", so that a finding
keeps its identity when a line number changes.

Exit code: 0 no errors, 1 errors found, 2 usage error.
"""
import argparse
import datetime
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from structure import checks, files, markdown  # noqa: E402

LOG = "docs/audit-log.md"
HEAD = """# Audit log

Findings of audits, so that recurring errors are recognized. Read and changed only by audits.
Rows with the source `check` are written by the skill's script `audit_log`; findings by reading
are added by hand.

| Finding | Source | First seen | Fixed | Returned |
|---|---|---|---|---|
"""
FIELDS = ("finding", "source", "seen", "fixed", "returned")


def identity(level, message):
    """The finding as it stands in the log."""
    parts = re.split(r"(`[^`]*`)", message.replace("|", "/"))
    return f"{level} " + "".join(p if p.startswith("`") else re.sub(r"\d+", "n", p) for p in parts)


def read_log(path):
    if not os.path.isfile(path):
        return []
    rows = [dict(zip(FIELDS, cells)) for cells in markdown.table_rows(files.read_text(path) or "")
            if len(cells) == len(FIELDS)]
    return [r for r in rows if r["finding"] != "Finding" and not set(r["finding"]) <= set("-: ")]


def update(rows, findings, today):
    """Update the rows in place; return a list of (state, finding)."""
    states = []
    known = {r["finding"]: r for r in rows if r["source"] == "check"}
    for finding in findings:
        row = known.get(finding)
        if row is None:
            rows.append(dict(zip(FIELDS, (finding, "check", today, "-", "0"))))
            states.append(("NEW", finding))
        elif row["fixed"] == "-":
            states.append(("OPEN", f"{finding} (since {row['seen']})"))
        else:
            states.append(("RETURNED", f"{finding} (fixed on {row['fixed']})"))
            row["fixed"], row["returned"] = "-", str(int(row["returned"] or 0) + 1)
    for finding, row in known.items():
        if row["fixed"] == "-" and finding not in findings:
            row["fixed"] = today
            states.append(("FIXED", finding))
    return states


def main():
    files.utf8_output()
    parser = argparse.ArgumentParser(description="Check a project and remember the findings.")
    parser.add_argument("project")
    root = os.path.abspath(parser.parse_args().project)
    if not os.path.isdir(root):
        print(f"not a folder: {root}", file=sys.stderr)
        return 2

    report = checks.Report()
    checks.check_project(root, os.path.basename(root), checks.Options(), report)
    findings = list(dict.fromkeys(identity(level, message) for _, level, message in report.items))
    path = os.path.join(root, *LOG.split("/"))
    rows = read_log(path)
    states = update(rows, findings, datetime.date.today().isoformat())
    if rows:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(HEAD + "".join("| " + " | ".join(r[f] for f in FIELDS) + " |\n" for r in rows))

    order = ("RETURNED", "NEW", "OPEN", "FIXED")
    for state, finding in sorted(states, key=lambda s: order.index(s[0])):
        print(f"{state:<9} {finding}")
    print("Result: " + ", ".join(f"{sum(1 for s, _ in states if s == o)} {o.lower()}" for o in order) + ".")
    return 1 if report.count("ERROR") else 0


if __name__ == "__main__":
    sys.exit(main())
