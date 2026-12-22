"""The audit log of a project (docs/audit-log.md): findings and the time of the last review."""
import datetime
import os
import re

from structure import files, markdown

PATH = "docs/audit-log.md"
HEAD = """# Audit log

Findings of audits, so that recurring errors are recognized. Read and changed only by audits.
Rows with the source `check` are written by the skill's script `audit_log`; findings by reading
are added by hand. The line about the last review is written by the skill's script `review`.
"""
TABLE = """
| Finding | Source | First seen | Fixed | Returned |
|---|---|---|---|---|
"""
FIELDS = ("finding", "source", "seen", "fixed", "returned")
REVIEW = "Last review: {:%Y-%m-%d %H:%M}; reviews in a row without an accepted finding: {}\n"
REVIEW_RE = re.compile(r"^Last review: (\d{4}-\d\d-\d\d \d\d:\d\d); "
                       r"reviews in a row without an accepted finding: (\d+)\s*$", re.M)


class Log:
    def __init__(self, root):
        self.path = os.path.join(root, *PATH.split("/"))
        text = (files.read_text(self.path) or "") if os.path.isfile(self.path) else ""
        rows = [dict(zip(FIELDS, cells)) for cells in markdown.table_rows(text) if len(cells) == len(FIELDS)]
        self.rows = [r for r in rows if r["finding"] != "Finding" and not set(r["finding"]) <= set("-: ")]
        match = REVIEW_RE.search(text)
        self.reviewed = datetime.datetime.strptime(match.group(1), "%Y-%m-%d %H:%M") if match else None
        self.without_result = int(match.group(2)) if match else 0

    def write(self):
        """Write the log, unless there is nothing to remember."""
        if not self.rows and self.reviewed is None:
            return
        text = HEAD
        if self.reviewed is not None:
            text += "\n" + REVIEW.format(self.reviewed, self.without_result)
        if self.rows:
            text += TABLE + "".join("| " + " | ".join(r[f] for f in FIELDS) + " |\n" for r in self.rows)
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
