#!/usr/bin/env python3
"""Move files and folders inside a project according to a migration table.

Usage:
    python -I migrate.py <project> <table.csv>
    python -I migrate.py <project> <table.csv> --apply --backup <dir> [--remove-originals]

The table is a CSV file with the columns "old" and "new": paths relative to
the project folder. Further columns (role, note) are ignored.

Without --apply this is a dry run: the table is validated and the plan
printed; nothing changes.

--apply
    1. copies every old path into --backup (required; a new or empty folder
       outside the project) and verifies the copies,
    2. copies every old path to its new path and verifies every file by SHA-256,
    3. writes RESTORE.txt with the undo steps into the backup folder.
--remove-originals (only with --apply)
    removes the old paths afterwards, but only if every copy was verified.

References inside files are not changed. Fix them afterwards and run
check_structure.py.

Exit code: 0 ok, 1 validation or verification failed, 2 usage error.
"""
import argparse
import csv
import datetime
import os
import shutil
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from structure import files as fs  # noqa: E402


def is_within(path, root):
    path, root = os.path.normcase(os.path.abspath(path)), os.path.normcase(os.path.abspath(root))
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)


def under(child, parent):
    """True if relative path child lies below relative path parent (case-insensitive)."""
    return child.casefold().startswith(parent.casefold() + "/")


def load_table(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or "old" not in reader.fieldnames or "new" not in reader.fieldnames:
            raise ValueError("the table needs the columns 'old' and 'new'")
        return [(fs.norm(r["old"]), fs.norm(r["new"])) for r in reader if fs.norm(r.get("old"))]


def validate(root, table):
    """Return (moves, problems, warnings)."""
    moves, problems, warnings = [], [], []
    targets = {}
    olds = [old for old, _ in table]
    for old, new in table:
        where = f"{old} -> {new}"
        if not new:
            problems.append(f"{where}: new path is empty")
            continue
        if old == new:
            warnings.append(f"{where}: unchanged, skipped")
            continue
        src, dst = os.path.join(root, old), os.path.join(root, new)
        if not is_within(src, root) or not is_within(dst, root):
            problems.append(f"{where}: path leaves the project folder")
            continue
        if not os.path.exists(src):
            problems.append(f"{where}: old path does not exist")
        if old.casefold() == new.casefold():
            problems.append(f"{where}: differs only in case; rename in two steps via a temporary name")
            continue
        if os.path.exists(dst):
            problems.append(f"{where}: new path already exists")
        else:
            parent = os.path.dirname(dst)
            if os.path.isdir(parent):
                clash = [n for n in os.listdir(parent)
                         if n.casefold() == os.path.basename(dst).casefold()]
                if clash:
                    problems.append(f"{where}: collides with existing '{clash[0]}' on "
                                    f"case-insensitive file systems")
        if under(new, old):
            problems.append(f"{where}: new path lies inside the old path")
        for other in olds:
            if other != old and under(old, other):
                problems.append(f"{where}: old path lies inside another old path '{other}'")
            if other != old and (under(new, other) or new.casefold() == other.casefold()):
                problems.append(f"{where}: new path lies in or on old path '{other}', "
                                f"which is moved away")
        k = new.casefold()
        if k in targets:
            problems.append(f"{where}: same target as {targets[k]} (case-insensitive)")
        targets[k] = where
        moves.append((old, new))
    return moves, problems, warnings


def file_hashes(path):
    """Map relative file path -> hash for a file or a folder tree."""
    if os.path.isfile(path):
        return {"": fs.sha256(path)}
    result = {}
    for cur, _, fnames in os.walk(path):
        for f in fnames:
            full = os.path.join(cur, f)
            result[os.path.relpath(full, path).replace("\\", "/")] = fs.sha256(full)
    return result


def copy(src, dst):
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    if os.path.isdir(src):
        shutil.copytree(src, dst, copy_function=shutil.copy2)
    else:
        shutil.copy2(src, dst)


def copy_verified(src, dst, label):
    copy(src, dst)
    if file_hashes(src) != file_hashes(dst):
        raise RuntimeError(f"verification failed: {label}")


def main():
    fs.utf8_output()
    parser = argparse.ArgumentParser(description="Move files by migration table (dry run by default).")
    parser.add_argument("project")
    parser.add_argument("table")
    parser.add_argument("--apply", action="store_true", help="carry out the moves")
    parser.add_argument("--backup", help="backup folder outside the project (required with --apply)")
    parser.add_argument("--remove-originals", action="store_true",
                        help="remove old paths after successful verification")
    args = parser.parse_args()

    root = os.path.abspath(args.project)
    if not os.path.isdir(root):
        print(f"not a folder: {root}", file=sys.stderr)
        return 2
    if args.remove_originals and not args.apply:
        print("--remove-originals needs --apply", file=sys.stderr)
        return 2
    try:
        table = load_table(args.table)
    except (OSError, ValueError) as exc:
        print(f"cannot read table: {exc}", file=sys.stderr)
        return 2

    moves, problems, warnings = validate(root, table)
    for w in warnings:
        print(f"WARN   {w}")
    for p in problems:
        print(f"ERROR  {p}")
    for old, new in moves:
        print(f"MOVE   {old} -> {new}")
    if problems:
        print(f"Dry run failed: {len(problems)} problem(s). Nothing changed.")
        return 1
    if not args.apply:
        print(f"Dry run ok: {len(moves)} move(s). Nothing changed. Add --apply --backup <dir> to carry out.")
        return 0

    if not args.backup:
        print("--apply needs --backup <dir>", file=sys.stderr)
        return 2
    backup = os.path.abspath(args.backup)
    if is_within(backup, root):
        print("the backup folder must lie outside the project", file=sys.stderr)
        return 2
    if os.path.exists(backup) and (not os.path.isdir(backup) or os.listdir(backup)):
        print("the backup folder must be new or empty", file=sys.stderr)
        return 2

    try:
        for old, _ in moves:
            copy_verified(os.path.join(root, old), os.path.join(backup, old), f"backup of {old}")
        print(f"Backup verified: {backup}")
        for old, new in moves:
            copy_verified(os.path.join(root, old), os.path.join(root, new), f"{old} -> {new}")
            print(f"COPIED {old} -> {new} (verified)")
    except (OSError, RuntimeError) as exc:
        print(f"ERROR  {exc}. Originals are untouched; remove the new paths copied so far "
              f"by hand if needed.", file=sys.stderr)
        return 1

    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [f"Migration of {root}, {stamp}",
             "Originals removed: " + ("yes" if args.remove_originals else "no"),
             "",
             "To undo:",
             "1. Delete these new paths in the project:"]
    lines += [f"   {new}" for _, new in moves]
    lines += ["2. Copy these paths from this backup folder back into the project, same relative path:"]
    lines += [f"   {old}" for old, _ in moves]
    with open(os.path.join(backup, "RESTORE.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    if args.remove_originals:
        for old, _ in moves:
            src = os.path.join(root, old)
            if os.path.isdir(src):
                shutil.rmtree(src)
            else:
                os.remove(src)
            print(f"REMOVED {old}")
    print(f"Done: {len(moves)} move(s). Undo steps: {os.path.join(backup, 'RESTORE.txt')}")
    print("Next: fix references to the old paths, update the maps, run check_structure.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
