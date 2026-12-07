#!/usr/bin/env python3
"""Inventory of a folder for planning a restructure. Read-only.

Usage:
    python -I inventory.py <folder> [--also DIR ...] [--out inventory.csv]

Writes one CSV row per file:
    path          path relative to the folder, with forward slashes
    size          bytes
    lines         line count for text files, empty for binary files
    sha256        content hash
    duplicate_of  first file with identical content, if any
    referenced_by text files that contain this file's relative path
    mentioned_by  text files that contain only its file name (weaker hint)

With --also, text files in further folders (the workspace, other projects)
are searched too; there the path counts in the form "<folder name>/<path>".
Hits from outside are listed with their absolute path.
Matching ignores case and treats "\\" and "/" alike. The columns are hints
for planning, not proof: a file can be used in ways no text search finds.

A summary goes to stderr. Exit code: 0 ok, 2 usage error.
"""
import argparse
import csv
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from structure import files as fs  # noqa: E402

SKIP_DIRS = fs.CACHE_DIRS | fs.EDITOR_DIRS
MAX_TEXT_BYTES = 5 * 1024 * 1024


def all_files(root):
    return [os.path.join(root, *f.split("/")) for f in fs.walk(root, SKIP_DIRS)[0]]


def rel_path(path, root):
    return os.path.relpath(path, root).replace("\\", "/")


def searchable(text):
    return text.replace("\\", "/").casefold()


def main():
    fs.utf8_output()
    parser = argparse.ArgumentParser(description="File inventory for restructuring (read-only).")
    parser.add_argument("folder")
    parser.add_argument("--also", action="append", default=[],
                        help="further folder whose text files are searched for references")
    parser.add_argument("--out", help="CSV file to write (default: stdout)")
    args = parser.parse_args()

    root = os.path.abspath(args.folder)
    if not os.path.isdir(root):
        print(f"not a folder: {root}", file=sys.stderr)
        return 2
    out_path = os.path.abspath(args.out) if args.out else None
    name = os.path.basename(root)

    files = [p for p in all_files(root) if p != out_path]
    texts = {}            # absolute path -> searchable text, inside the folder
    rows, first_by_hash = [], {}
    for path in files:
        text = fs.read_text(path, MAX_TEXT_BYTES)
        rel = rel_path(path, root)
        digest = fs.sha256(path)
        rows.append({
            "path": rel,
            "size": os.path.getsize(path),
            "lines": "" if text is None else text.count("\n") + (0 if text.endswith("\n") or not text else 1),
            "sha256": digest,
            "duplicate_of": first_by_hash.get(digest, ""),
        })
        first_by_hash.setdefault(digest, rel)
        if text is not None:
            texts[path] = searchable(text)

    outside = {}          # absolute path -> searchable text, in --also folders
    for extra in args.also:
        extra = os.path.abspath(extra)
        if not os.path.isdir(extra):
            print(f"not a folder: {extra}", file=sys.stderr)
            return 2
        for full in all_files(extra):
            if os.path.normcase(full).startswith(os.path.normcase(root + os.sep)) or full == out_path:
                continue
            text = fs.read_text(full, MAX_TEXT_BYTES)
            if text is not None:
                outside[full] = searchable(text)

    for row, path in zip(rows, files):
        rel_cf = row["path"].casefold()
        base_cf = os.path.basename(row["path"]).casefold()
        long_cf = f"{name}/{row['path']}".casefold()
        by_path, by_name = [], []
        for other, text in texts.items():
            if other == path:
                continue
            if rel_cf in text:
                by_path.append(rel_path(other, root))
            elif base_cf in text:
                by_name.append(rel_path(other, root))
        for other, text in outside.items():
            if long_cf in text:
                by_path.append(other)
            elif base_cf in text:
                by_name.append(other)
        row["referenced_by"] = "; ".join(by_path)
        row["mentioned_by"] = "; ".join(by_name)

    fields = ["path", "size", "lines", "sha256", "duplicate_of", "referenced_by", "mentioned_by"]
    if out_path:
        with open(out_path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    else:
        writer = csv.DictWriter(sys.stdout, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    duplicates = sum(1 for r in rows if r["duplicate_of"])
    unreferenced = sum(1 for r in rows if not r["referenced_by"] and not r["mentioned_by"])
    print(f"{len(rows)} files, {sum(r['size'] for r in rows)} bytes, {len(texts)} text files; "
          f"{duplicates} identical copies; {unreferenced} files nobody names.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
