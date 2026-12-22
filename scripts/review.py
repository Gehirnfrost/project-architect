#!/usr/bin/env python3
"""Tell whether a project is due for a review by reading, without using a model.

Usage:
    python -I review.py <project>            says whether a review is due, and why
    python -I review.py <project> --hook     the same, but silent if none is due
    python -I review.py <project> --start    a review begins now
    python -I review.py <project> --done     findings were accepted and fixed, or the
                                             project was just created or restructured

A review is due if the project follows the schema, something has changed since the
last one, and enough time has passed: 14 days. From the second review in a row on
from which the user accepted nothing, the time doubles, up to 112 days; --done sets
it back. So a project nobody works on costs nothing, and one without errors little.

--start counts as a review without a result until --done follows. It is called before
the reading begins, so that a second session does not start another one.

What has changed is judged by the time of the files, without those Git ignores. A
fresh clone therefore counts as changed. The times are kept in docs/audit-log.md, the
only file this script writes.

Exit code: 0 ok, 1 the project does not follow the schema, 2 usage error.
"""
import argparse
import datetime
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from structure import checks, files, log, markdown  # noqa: E402

GUIDE = os.path.join(os.path.dirname(HERE), "references", "review.md")
DAYS, MAX_DAYS = 14, 112
MAX_NAMED = 30


def follows_schema(root):
    return files.is_file(root, checks.ENTRY) and \
        "where things belong" in markdown.sections(checks.text_of(root, checks.ENTRY))


def interval(without_result):
    return datetime.timedelta(days=min(DAYS * 2 ** max(0, without_result - 1), MAX_DAYS))


def changed_since(root, when):
    ignored = files.git_ignored(root)
    result = []
    for path in files.walk(root, checks.SKIP_DIRS)[0]:
        if path != log.PATH and not ignored(path):
            changed = datetime.datetime.fromtimestamp(os.path.getmtime(os.path.join(root, path)))
            if changed.replace(second=0, microsecond=0) > when:     # the log knows minutes
                result.append(path)
    return result


def judge(root, state, now, hook):
    """Return (due, lines to print). Only the hook means that the user has agreed."""
    title = "project-architect: a review of this project is due ({})."
    guide = ("The user has agreed to one reading agent for it. " if hook else "") + f"Follow {GUIDE}"
    if state.reviewed is None:
        return True, [title.format("never reviewed"), guide]
    earliest = state.reviewed + interval(state.without_result)
    changed = changed_since(root, state.reviewed)
    if not changed:
        return False, ["Not due: nothing has changed since the last review."]
    if now < earliest:
        return False, [f"Not due: the next review is possible from {earliest:%Y-%m-%d} on."]
    more = f" and {len(changed) - MAX_NAMED} more" if len(changed) > MAX_NAMED else ""
    return True, [title.format(f"last one {state.reviewed:%Y-%m-%d %H:%M}"),
                  "Changed since: " + ", ".join(changed[:MAX_NAMED]) + more, guide]


def main():
    files.utf8_output()
    parser = argparse.ArgumentParser(description="Tell whether a project is due for a review.")
    parser.add_argument("project")
    mode = parser.add_mutually_exclusive_group()
    for name in ("--hook", "--start", "--done"):
        mode.add_argument(name, action="store_true")
    args = parser.parse_args()
    root = os.path.abspath(args.project)
    if not os.path.isdir(root):
        print(f"not a folder: {root}", file=sys.stderr)
        return 2
    if not follows_schema(root):
        if args.hook:
            return 0
        print("This project does not follow the schema.")
        return 1

    state, now = log.Log(root), datetime.datetime.now()
    if args.start or args.done:
        state.reviewed = now
        state.without_result = 0 if args.done else state.without_result + 1
        state.write()
        return 0
    due, lines = judge(root, state, now, args.hook)
    if due or not args.hook:
        print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
