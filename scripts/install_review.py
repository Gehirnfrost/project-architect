#!/usr/bin/env python3
"""Let projects be reviewed regularly without being asked. Only for Claude Code.

Usage, in the installed skill:
    python -I install_review.py             switch on, or update after a new version
    python -I install_review.py --remove    switch off

Two things are added to the user's folder of Claude Code (~/.claude):
  - in settings.json a hook that runs "review.py --hook" when a session starts. It
    uses no model and is silent unless a review is due;
  - in agents/ a copy of agents/project-reviewer.md, an agent that can only read.

Everything else in settings.json stays as it is. If the file is not valid JSON or
there is another agent of that name, nothing is changed.

Exit code: 0 ok, 1 refused.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from structure import files  # noqa: E402

SKILL = os.path.dirname(HERE)
AGENT = "project-reviewer.md"
MARK = "installed by project-architect, install_review.py"
SCRIPT = "project-architect/scripts/review.py"


def python_name():
    """A name of Python that works in every shell; the full path would need another
    syntax in PowerShell than in bash. "python3" may be an empty stub on Windows."""
    for name in ("python3", "python", "py"):
        if shutil.which(name) and subprocess.run([name, "-c", ""], stdout=subprocess.DEVNULL,
                                                 stderr=subprocess.DEVNULL).returncode == 0:
            return name
    return None


def without_our_hook(groups):
    """The hook groups without ours, whatever version wrote it."""
    result = []
    for group in groups:
        kept = [h for h in group.get("hooks", []) if SCRIPT not in str(h.get("command", "")).replace("\\", "/")]
        if kept or not group.get("hooks"):
            result.append({**group, "hooks": kept} if "hooks" in group else group)
    return result


def refuse(message):
    print(f"nothing changed: {message}", file=sys.stderr)
    return 1


def main():
    files.utf8_output()
    parser = argparse.ArgumentParser(description="Review projects regularly (Claude Code).")
    parser.add_argument("--remove", action="store_true")
    remove = parser.parse_args().remove

    skills = os.path.dirname(SKILL)
    home = os.path.dirname(skills)
    if os.path.basename(skills) != "skills" or os.path.basename(home) != ".claude":
        return refuse(f"the skill is not installed for Claude Code here: {SKILL}")
    settings_path, agent_path = os.path.join(home, "settings.json"), os.path.join(home, "agents", AGENT)
    try:
        settings = json.loads(files.read_text(settings_path) or "{}") if os.path.isfile(settings_path) else {}
        groups = settings.get("hooks", {}).get("SessionStart", [])
        others = without_our_hook(groups)
    except (ValueError, AttributeError, TypeError) as error:
        return refuse(f"{settings_path} is not as expected: {error}")
    if os.path.isfile(agent_path) and MARK not in (files.read_text(agent_path) or ""):
        return refuse(f"there is another agent: {agent_path}")
    python = python_name()
    if python is None and not remove:
        return refuse("Python cannot be started by name")

    if not remove:
        script = os.path.join(HERE, "review.py").replace("\\", "/")
        others = others + [{"matcher": "startup|clear", "hooks": [
            {"type": "command", "command": f'{python} -I "{script}" . --hook', "timeout": 20}]}]
    hooks = {**settings.get("hooks", {}), "SessionStart": others}
    if not others:
        del hooks["SessionStart"]
    settings["hooks"] = hooks
    if not hooks:
        del settings["hooks"]
    with open(settings_path + ".new", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(settings, indent=2, ensure_ascii=False) + "\n")
    os.replace(settings_path + ".new", settings_path)

    if remove:
        if os.path.isfile(agent_path):
            os.remove(agent_path)
        print("Regular reviews are off.")
    else:
        os.makedirs(os.path.dirname(agent_path), exist_ok=True)
        shutil.copyfile(os.path.join(SKILL, "agents", AGENT), agent_path)
        print(f"Regular reviews are on, from the next session.\n  hook:  {settings_path}\n  agent: {agent_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
