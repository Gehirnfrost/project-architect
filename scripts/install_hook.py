#!/usr/bin/env python3
"""Let Git check the structure of a project before every commit.

Usage:
    python -I install_hook.py <project>

Writes the pre-commit hook of the project's Git repository. From then on a
commit is refused while check_structure reports errors; warnings do not stop
it. Where the skill or Python is missing, the hook says so and lets the commit
through, so that the project also works without the skill.

The project must be the top folder of a repository. A pre-commit hook that this
script has not written is never overwritten.

Exit code: 0 ok, 1 refused, 2 usage error.
"""
import argparse
import os
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from structure import files  # noqa: E402

MARK = "# written by project-architect, install_hook.py"
HOOK = """#!/bin/sh
{mark}
check="{relative}"
[ -f "$check" ] || check="{absolute}"
if [ ! -f "$check" ]; then
  echo "project-architect: structure not checked, $check not found" >&2
  exit 0
fi
for python in python3 python py; do
  if "$python" -c "" >/dev/null 2>&1; then
    "$python" -I "$check" . --mode project >&2
    if [ $? -eq 1 ]; then
      echo "project-architect: commit refused, fix the errors above" >&2
      exit 1
    fi
    exit 0
  fi
done
echo "project-architect: structure not checked, Python not found" >&2
exit 0
"""


def git(root, *args):
    result = subprocess.run(["git", "-C", root, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return result.stdout.decode("utf-8", errors="replace").strip() if result.returncode == 0 else None


def check_paths(root):
    """Paths of check_structure for the hook: relative, so that the project works
    in the same workspace on another machine, and absolute, because Git's shell
    on Windows mounts some folders elsewhere."""
    target = os.path.join(HERE, "check_structure.py")
    try:
        relative = os.path.relpath(target, root)
    except ValueError:      # another drive
        relative = target
    return {"relative": relative.replace("\\", "/"), "absolute": target.replace("\\", "/")}


def main():
    files.utf8_output()
    parser = argparse.ArgumentParser(description="Check the structure before every commit.")
    parser.add_argument("project")
    root = os.path.realpath(parser.parse_args().project)
    if not os.path.isdir(root):
        print(f"not a folder: {root}", file=sys.stderr)
        return 2
    top = git(root, "rev-parse", "--show-toplevel")
    if top is None or not os.path.samefile(top, root):
        print("not the top folder of a Git repository", file=sys.stderr)
        return 1
    hook = os.path.join(root, git(root, "rev-parse", "--git-path", "hooks/pre-commit"))
    if os.path.exists(hook) and MARK not in (files.read_text(hook) or ""):
        print(f"there is already another hook, nothing changed: {hook}", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(hook), exist_ok=True)
    with open(hook, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(HOOK.format(mark=MARK, **check_paths(root)))
    os.chmod(hook, 0o755)
    print(f"Installed: {hook}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
