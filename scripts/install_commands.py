#!/usr/bin/env python3
"""Make the commands of the skill available to the agent.

Usage, in the installed skill:
    python -I install_commands.py

For every folder in commands/ a link is created next to the installed skill, for
example ~/.claude/skills/pa-new. So the commands are updated together with the
skill; run this script again after an update that brings new ones.

It also makes sure that nothing is pushed from the installed copy by mistake: changes
are made where the skill is developed. This is no protection against someone who
wants to push; that is decided by the access rights on the server.

Only works where the skill is installed: in a folder named "skills". Nothing that
is not such a link is ever replaced.

Exit code: 0 ok, 1 refused.
"""
import os
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from structure import files  # noqa: E402

SKILL = os.path.dirname(HERE)


def make_link(link, target):
    if os.name == "nt":     # a junction needs no special rights, unlike a symbolic link
        subprocess.run(["cmd", "/c", "mklink", "/J", link, target], check=True, stdout=subprocess.DEVNULL)
    else:
        os.symlink(target, link, target_is_directory=True)


def main():
    files.utf8_output()
    skills = os.path.dirname(SKILL)
    if os.path.basename(skills) != "skills":
        print(f"the skill is not installed here (not in a folder named \"skills\"): {SKILL}", file=sys.stderr)
        return 1
    commands = os.path.join(SKILL, "commands")
    refused = 0
    for name in sorted(os.listdir(commands)):
        link, target = os.path.join(skills, name), os.path.join(commands, name)
        if not os.path.lexists(link):
            make_link(link, target)
            print(f"/{name} installed")
        elif os.path.realpath(link) == os.path.realpath(target):
            print(f"/{name} ok")
        else:
            print(f"/{name} refused, there is something else: {link}", file=sys.stderr)
            refused += 1
    if os.path.exists(os.path.join(SKILL, ".git")) and files.git(SKILL, "remote", "get-url", "origin"):
        files.git(SKILL, "remote", "set-url", "--push", "origin", "no-push")
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main())
