#!/usr/bin/env python3
"""Tests of the skill scripts. Standard library only; works in temporary folders.

Run from the project folder:
    python -I tests/test_scripts.py

Every check is tested from a project without findings plus one defect, so that
the expected findings are exact: a missing finding fails as well as an extra one.
"""
import csv
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(SKILL, "scripts")
with open(os.path.join(SKILL, "templates", "project-AGENTS.md"), encoding="utf-8") as template:
    TEMPLATE = template.read()
BELONG = re.search(r"^## Where things belong\n.*?(?=^\|)", TEMPLATE, re.M | re.S).group(0)
FINISH = re.search(r"^## Before you finish\n.*", TEMPLATE, re.M | re.S).group(0)

ENTRY = f"""# alpha

Purpose.

Read at the start of every session:
@docs/status.md

{FINISH}
{BELONG}| Topic | Home |
|---|---|
| state | `docs/status.md` |
"""

def run(script, *args):
    """Run a script; return (exit code, stdout lines, stderr lines)."""
    result = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, script + ".py"), *args],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, result.stdout.splitlines(), result.stderr.splitlines()


class TempFolderTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = os.path.realpath(temp.name)

    def path(self, rel):
        return os.path.join(self.base, *rel.split("/"))

    def write(self, rel, content):
        path = self.path(rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = content if isinstance(content, bytes) else content.encode("utf-8")
        with open(path, "wb") as fh:
            fh.write(data)

    def read(self, rel):
        with open(self.path(rel), "rb") as fh:
            return fh.read().decode("utf-8")

    def tree(self, rel):
        """Map relative path -> content of every file below a folder."""
        root, result = self.path(rel), {}
        for cur, _, names in os.walk(root):
            for name in names:
                full = os.path.join(cur, name)
                with open(full, "rb") as fh:
                    result[os.path.relpath(full, root).replace("\\", "/")] = fh.read()
        return result


class CheckProject(TempFolderTest):
    def setUp(self):
        super().setUp()
        self.write("alpha/AGENTS.md", ENTRY)
        self.write("alpha/CLAUDE.md", "@AGENTS.md\n")
        self.write("alpha/docs/status.md", "# Status\n- [ ] open item\n")

    def add_to_map(self, *paths):
        rows = "".join(f"| `{p}` | x | x |\n" for p in paths)
        self.write("alpha/AGENTS.md", self.read("alpha/AGENTS.md") + rows)

    def assert_findings(self, *expected, options=()):
        code, out, _ = run("check_structure", self.path("alpha"), "--mode", "project", *options)
        findings = [" ".join(line.split()) for line in out if line.startswith(("ERROR", "WARN"))]
        self.assertEqual(sorted(findings), sorted(expected))
        self.assertEqual(code, 1 if any(e.startswith("ERROR") for e in expected) else 0)

    def test_project_without_findings(self):
        self.assert_findings()

    def test_subfolder_with_another_agents_file(self):
        self.write("alpha/references/agents.md", "# About agents\n")
        self.add_to_map("references/")
        code, out, _ = run("check_structure", self.path("alpha"))       # must not be taken for a workspace
        self.assertEqual((code, out), (0, ["Result: 0 error(s), 0 warning(s) in 1 project(s)."]))

    def test_folder_missing(self):
        self.assertEqual(run("check_structure", self.path("nowhere"))[0], 2)

    def test_entry_missing(self):
        os.remove(self.path("alpha/AGENTS.md"))
        self.assert_findings("ERROR AGENTS.md missing")

    def test_entry_too_long(self):
        lines = sum(1 for line in ENTRY.splitlines() if not line.startswith("|"))
        self.assert_findings(options=("--max-entry-lines", str(lines)))
        self.assert_findings(f"WARN AGENTS.md has {lines} lines without its table (guide: up to {lines - 1}); "
                             "does it hold content?", options=("--max-entry-lines", str(lines - 1)))

    def test_pointer_file_with_content(self):
        finding = ('ERROR {} must only point to AGENTS.md ("@AGENTS.md"); '
                   'its content belongs in AGENTS.md')
        self.write("alpha/CLAUDE.md", "# Alpha\nContent.\n")
        self.write("alpha/GEMINI.md", "@./AGENTS.md\nAnd content.\n")
        self.add_to_map("GEMINI.md")
        self.assert_findings(finding.format("CLAUDE.md"), finding.format("GEMINI.md"))

    def test_pointer_file_in_words(self):
        self.write("alpha/CLAUDE.md", "Read AGENTS.md first.\n")
        self.assert_findings()

    def test_import_does_not_resolve(self):
        self.write("alpha/AGENTS.md", ENTRY.replace("## Before", "@docs/gone.md\n\n## Before"))
        self.assert_findings("ERROR AGENTS.md: @docs/gone.md does not resolve")

    def test_not_an_import(self):
        text = "Mail to a@example.com, or `@docs/fake.md` in code.\n\n## Before"
        self.write("alpha/AGENTS.md", ENTRY.replace("## Before", text))
        self.assert_findings()

    def test_status_missing(self):
        os.remove(self.path("alpha/docs/status.md"))
        self.assert_findings("ERROR AGENTS.md: @docs/status.md does not resolve",
                             "ERROR AGENTS.md: `docs/status.md` does not exist",
                             "ERROR status file docs/status.md missing")

    def test_status_not_listed(self):
        self.write("alpha/AGENTS.md", ENTRY.replace("@docs/status.md\n", ""))
        self.assert_findings("WARN status file docs/status.md is not listed for session start in AGENTS.md")

    def test_backlog_listed(self):
        self.write("alpha/docs/backlog.md", "# Backlog\n- [ ] later\n")
        self.write("alpha/AGENTS.md", ENTRY.replace("## Before", "@docs/backlog.md\n\n## Before"))
        self.add_to_map("docs/backlog.md")
        self.assert_findings("WARN backlog docs/backlog.md is listed for session start; "
                             "it is read only on request")

    def test_other_status_name(self):
        os.rename(self.path("alpha/docs/status.md"), self.path("alpha/PLAN.md"))
        self.write("alpha/AGENTS.md", ENTRY.replace("@docs/status.md", "@PLAN.md").replace("| state | `docs/status.md`", "| state | `PLAN.md`"))
        self.assert_findings(options=("--status", "PLAN.md"))

    def test_no_map(self):
        self.write("alpha/AGENTS.md", ENTRY.split("| Topic")[0])
        self.assert_findings("ERROR AGENTS.md: nothing says where things belong")

    def test_map_entry_does_not_exist(self):
        self.add_to_map("gone.txt", "reports/<YYYY>/")
        self.assert_findings("ERROR AGENTS.md: `gone.txt` does not exist",
                             "ERROR AGENTS.md: `reports/<YYYY>/` matches nothing")

    def test_file_not_in_map(self):
        self.write("alpha/loose.txt", "x")
        self.write("alpha/data/a.csv", "x")
        self.assert_findings("WARN `loose.txt` is not listed in AGENTS.md", "WARN `data/a.csv` is not listed in AGENTS.md")

    def test_table_below_another_heading_is_no_map(self):
        self.write("alpha/loose.txt", "x")
        self.write("alpha/AGENTS.md", ENTRY + "\n## Other\n| `loose.txt` | no map |\n")
        self.assert_findings("WARN `loose.txt` is not listed in AGENTS.md")

    def test_code_span_in_the_topic_column(self):
        self.write("alpha/scripts/accept.sh", "x")
        row = "| messages of `some_check` | `{}` |\n"
        self.write("alpha/AGENTS.md", ENTRY + row.format("scripts/accept.sh"))
        self.assert_findings()
        self.write("alpha/AGENTS.md", ENTRY + row.format("scripts/gone.sh"))
        self.assert_findings("ERROR AGENTS.md: `scripts/gone.sh` does not exist",
                             "WARN `scripts/accept.sh` is not listed in AGENTS.md")

    def test_code_span_in_the_description_of_a_map(self):
        table = "## Map\n| Path | Contents |\n|---|---|\n| `docs/status.md` | state, see `some_check` |\n"
        self.write("alpha/AGENTS.md", ENTRY.replace(BELONG, "").split("| Topic")[0] + table)
        self.assert_findings("WARN AGENTS.md: section \"Where things belong\" is missing or differs from the skill's template")

    def test_map_by_folder_pattern_and_backslash(self):
        self.write("alpha/docs/topic.md", "# Topic\n")
        self.write("alpha/runs/2026-01-01/out.txt", "x")
        self.write("alpha/data/a.csv", "x")
        self.write("alpha/src/deep/code.py", "x")
        self.add_to_map("docs\\topic.md", "runs/<YYYY-MM-DD>/", "data/*.csv", "src/")
        self.assert_findings()

    def test_skipped_folders(self):
        for folder in (".git", ".vscode", "__pycache__", ".pytest_cache", ".ruff_cache", "node_modules"):
            self.write(f"alpha/{folder}/x.md", "- [ ] todo\n[broken](gone.md)\n")
        self.assert_findings()

    def test_links(self):
        self.write("alpha/docs/my file.md", "x")
        self.write("alpha/docs/topic.md", "# Topic\n[ok](status.md) [ok](my%20file.md) [web](https://example.com)\n"
                                          "[anchor](#x) `[code](in-span.md)`\n```\n[code](in-block.md)\n```\n"
                                          "[broken](gone.md) ![broken](img/gone.png)\n")
        self.add_to_map("docs/topic.md", "docs/my file.md")
        self.assert_findings("ERROR docs/topic.md:7: link target `gone.md` not found",
                             "ERROR docs/topic.md:7: link target `img/gone.png` not found")

    def test_templates_are_not_checked_for_links_and_todos(self):
        self.write("alpha/templates/t.md", "[broken](gone.md)\n- [ ] todo\n")
        self.add_to_map("templates/")
        self.assert_findings()

    def test_open_todos_outside_the_status_file(self):
        self.write("alpha/docs/topic.md", "# Topic\n- [ ] todo\n1. [ ] numbered\n- [x] done\n")
        self.add_to_map("docs/topic.md")
        self.assert_findings("WARN docs/topic.md:2: open checkbox outside the status file",
                             "WARN docs/topic.md:3: open checkbox outside the status file")

    def test_done_items_in_the_status_file(self):
        self.write("alpha/docs/status.md", "- [ ] open\n- [x] done\n2. [X] done\n```\n- [x] in code\n```\n")
        self.assert_findings("WARN docs/status.md: 2 done checkbox(es); remove what no longer matters")

    def test_file_that_is_not_utf8(self):
        self.write("alpha/docs/old.md", "Grüße [broken](gone.md)\n".encode("cp1252"))
        self.add_to_map("docs/old.md")
        self.assert_findings("ERROR docs/old.md:1: link target `gone.md` not found")


    def test_junk_behind_a_folder_line(self):
        self.write("alpha/AGENTS.md", ENTRY.replace("| state | `docs/status.md` |", "| | `docs/` |"))
        self.write("alpha/docs/junk/notes_old.bak", "x")
        self.write("alpha/docs/junk/db_creds.php", "x")
        self.assert_findings("ERROR AGENTS.md: `docs/` is too broad; list what is in it",
                             "WARN `docs/status.md` is not listed in AGENTS.md",
                             "WARN `docs/junk/notes_old.bak` is not listed in AGENTS.md",
                             "WARN `docs/junk/db_creds.php` is not listed in AGENTS.md",
                             "WARN AGENTS.md: the line of `docs/` has an empty column",
                             "WARN docs/junk/db_creds.php looks like a secret",
                             "WARN docs/junk/notes_old.bak looks like a leftover")

    def test_map_entry_that_covers_everything(self):
        self.write("alpha/loose.txt", "x")
        self.add_to_map("*", "<anything>")
        self.assert_findings("ERROR AGENTS.md: `*` is too broad; list what is in it",
                             "ERROR AGENTS.md: `<anything>` is too broad; list what is in it",
                             "WARN `loose.txt` is not listed in AGENTS.md")

    def test_map_as_a_tree(self):
        tree = ("```\nalpha\\\n├── AGENTS.md ... «always» entry\n├── CLAUDE.md  pointer\n"
                "├── docs\\\n│   ├── status.md\n│   └── gone.md # x\n"
                "└── src\\ ... code\n    continued description\n```\n")
        self.write("alpha/AGENTS.md", ENTRY.split("| Topic")[0] + tree)
        self.write("alpha/src/deep/code.py", "x")
        self.write("alpha/docs/extra.md", "x")
        self.assert_findings("ERROR AGENTS.md: `docs/gone.md` does not exist",
                             "WARN `docs/extra.md` is not listed in AGENTS.md")

    def test_fixed_section_changed(self):
        self.write("alpha/AGENTS.md", ENTRY.replace("nothing old is left", "some is left"))
        self.assert_findings("WARN AGENTS.md: section \"Before you finish\" is missing or differs from the skill's template")

    def test_fixed_section_with_an_addition(self):
        self.write("alpha/AGENTS.md", ENTRY.replace(FINISH, FINISH.rstrip("\n") + "\n- The page is rebuilt.\n\n"))
        self.assert_findings()

    def test_fixed_section_missing(self):
        self.write("alpha/AGENTS.md", ENTRY.replace(FINISH, ""))
        self.assert_findings("WARN AGENTS.md: section \"Before you finish\" is missing or differs from the skill's template")

    def test_files_that_need_no_line(self):
        for name in ("README.md", "LICENSE", "CHANGELOG.md", ".editorconfig"):
            self.write(f"alpha/{name}", "x")
        self.write("alpha/sub/README.md", "x")
        self.assert_findings("WARN `sub/README.md` is not listed in AGENTS.md")

    def test_fixed_section_wrapped_differently(self):
        self.write("alpha/AGENTS.md", ENTRY.replace("nothing old is", "nothing\n  old is"))
        self.assert_findings()

    def test_too_much_at_session_start(self):
        self.write("alpha/docs/status.md", "x" * 3000)
        self.assert_findings("WARN 4 KB are read at the start of every session (guide: up to 3 KB); "
                             "move what not every session needs", options=("--max-start-kb", "3"))

    def test_old_project(self):
        os.remove(self.path("alpha/AGENTS.md"))
        os.rename(self.path("alpha/docs/status.md"), self.path("alpha/PLAN.md"))
        self.write("alpha/CLAUDE.md", "# Old\n\n## Map\n| `CLAUDE.md` | entry |\n| `gone.md` | x |\n")
        self.assert_findings("ERROR AGENTS.md missing; CLAUDE.md is checked instead",
                             "ERROR status file docs/status.md missing; PLAN.md is checked instead",
                             "ERROR CLAUDE.md: `gone.md` does not exist",
                             "WARN `PLAN.md` is not listed in CLAUDE.md")

    PROCEDURE = "# p\n## Inputs\n- `docs/status.md` - x\nDo not load: `docs/gone.md`\n## Steps\n1. x\n## Outputs\n- x\n## Check\nx\n"

    def test_procedures(self):
        self.write("alpha/docs/procedures/good.md", self.PROCEDURE)
        self.write("alpha/docs/procedures/bad.md", "# p\n## Inputs\n- `docs/gone.md`, `runs/<id>/x.md`\n## Steps\n1. x\n")
        self.add_to_map("docs/procedures/")
        self.assert_findings("ERROR docs/procedures/bad.md: procedure without section Outputs, Check",
                             "ERROR docs/procedures/bad.md:3: input `docs/gone.md` does not exist")

    def test_agent_folder(self):
        self.write("alpha/.claude/commands/short.md", "Follow [x](gone.md).\n")
        self.write("alpha/.claude/skills/long/SKILL.md", "line\n" * 41)
        self.write("alpha/.claude/agents/reviewer.md", "line\n" * 100)
        self.assert_findings("ERROR .claude/commands/short.md:1: link target `gone.md` not found",
                             "WARN .claude/skills/long/SKILL.md has 41 lines; a command only names its procedure "
                             "(guide: up to 40)")

    # Put together here so that this file itself contains no secret.
    TOKEN = "ghp_" + "a1B2" * 9

    def test_secrets_are_found_and_never_printed(self):
        self.write("alpha/config.txt", "token = " + self.TOKEN)
        self.write("alpha/.claude/settings.json", "-----BEGIN OPENSSH " + "PRIVATE KEY-----")
        self.write("alpha/.env", "x")
        self.write("alpha/.env.example", "x")
        self.add_to_map("config.txt", ".env", ".env.example")
        self.assert_findings("ERROR config.txt contains a secret (key or token)",
                             "ERROR .claude/settings.json contains a secret (key or token)",
                             "WARN .env looks like a secret")
        self.assertNotIn(self.TOKEN, "".join(run("check_structure", self.path("alpha"))[1]))

    def test_leftovers(self):
        self.write("alpha/scratch/a.bak", "x")
        self.write("alpha/plan - Copy.md", "x")
        self.add_to_map("scratch/", "plan - Copy.md")
        self.assert_findings("WARN scratch/ looks like a leftover", "WARN plan - Copy.md looks like a leftover")

    def accept(self, subject, by, reason="reason"):
        self.write("alpha/docs/decisions.md", "# Decisions\n| Date | Subject | Reason | By |\n|---|---|---|---|\n"
                                              f"| 2026-01-01 | {subject} | {reason} | {by} |\n")
        self.add_to_map("docs/decisions.md")
        self.write("alpha/loose.txt", "x")

    def test_accepted_by_the_user(self):
        self.accept("`finding: loose.txt is not listed*`", "user")
        self.assert_findings()
        self.assertTrue(run("check_structure", self.path("alpha"))[1][-1].endswith(" 1 accepted."))

    def test_not_accepted(self):
        note = "WARN docs/decisions.md: finding accepted without reason or not by the user: loose.txt*"
        for by, reason in (("agent", "reason"), ("user", "")):
            with self.subTest(by=by, reason=reason):
                self.write("alpha/AGENTS.md", ENTRY)
                self.accept("`finding: loose.txt*`", by, reason)
                self.assert_findings("WARN `loose.txt` is not listed in AGENTS.md", note)

    def test_accepted_but_gone(self):
        self.accept("`finding: other.txt*`", "user")
        self.assert_findings("WARN `loose.txt` is not listed in AGENTS.md",
                             "WARN docs/decisions.md: accepted finding no longer occurs: other.txt*")

    def test_where_to_note_a_wrong_finding(self):
        hint = "Is a finding wrong? Note it as described in SKILL.md, \"Findings about this skill\"."
        self.assertNotIn(hint, run("check_structure", self.path("alpha"), "--mode", "project")[1])
        self.add_to_map("gone.txt")
        self.assertEqual(run("check_structure", self.path("alpha"), "--mode", "project")[1][-1], hint)

    def test_agent_hook(self):
        command = ("check_structure", self.path("alpha"), "--mode", "project", "--agent-hook")
        self.write("alpha/docs/status.md", "- [x] only a warning\n")
        self.assertEqual(run(*command), (0, [], []))
        self.add_to_map("gone.txt")
        self.assertEqual(run(*command), (2, [], ["== alpha", "ERROR  AGENTS.md: `gone.txt` does not exist"]))

    @unittest.skipUnless(os.path.exists(os.path.join(SKILL, "AGENTS.md")), "only where the skill is developed")
    def test_the_skill_itself(self):
        code, out, _ = run("check_structure", SKILL, "--mode", "project")
        self.assertEqual((code, out), (0, ["Result: 0 error(s), 0 warning(s) in 1 project(s)."]))


@unittest.skipUnless(shutil.which("git"), "needs Git")
class WithGit(CheckProject):
    """All project checks again inside a Git repository, plus what depends on Git."""

    def setUp(self):
        super().setUp()
        self.git("init", "-q")
        self.git("config", "user.name", "test")
        self.git("config", "user.email", "test@example.com")
        run("install_hook", self.path("alpha"))

    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        return subprocess.run(["git", "-C", self.path("alpha"), *args], env=env,
                              capture_output=True, text=True, encoding="utf-8")

    def test_ignored_files(self):
        self.write("alpha/.gitignore", "build/\nlocal.txt\nsecret.txt\n")
        self.write("alpha/build/out.md", "[broken](gone.md)\n- [ ] todo\n")
        self.write("alpha/local.txt", "x")
        self.write("alpha/secret.txt", self.TOKEN)
        self.add_to_map(".gitignore", "build/*.md")
        self.assert_findings("WARN secret.txt contains a secret (key or token)")

    def test_ignored_files_that_do_not_exist_yet(self):
        self.write("alpha/.gitignore", "dist/\n")
        self.add_to_map("dist/", "dist/app.html", "dist/*.js", "gone/")
        self.assert_findings("ERROR AGENTS.md: `gone/` does not exist")

    def test_hook_missing(self):
        hook = self.path("alpha/.git/hooks/pre-commit")
        os.remove(hook)
        self.assert_findings("WARN Git does not run this check before a commit (install_hook)")
        self.write("alpha/.git/hooks/pre-commit", "#!/bin/sh\npython check_structure.py . && npm test\n")
        self.assert_findings()

    def commit(self):
        self.git("add", "-A")
        return self.git("commit", "-m", "x")

    def test_commit_is_refused_until_the_errors_are_fixed(self):
        self.assertEqual(run("install_hook", self.path("alpha"))[0], 0)
        self.add_to_map("later.txt")
        result = self.commit()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("`later.txt` does not exist", result.stderr)
        self.assertIn("commit refused", result.stderr)
        self.write("alpha/later.txt", "x")
        self.write("alpha/docs/status.md", "- [x] a warning does not stop the commit\n")
        result = self.commit()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_commit_works_without_the_skill(self):
        run("install_hook", self.path("alpha"))
        hook = self.read("alpha/.git/hooks/pre-commit")
        self.write("alpha/.git/hooks/pre-commit", re.sub(r'check="[^"]*"', 'check="../nowhere.py"', hook))
        self.add_to_map("gone.txt")
        result = self.commit()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("structure not checked", result.stderr)

    def test_hook_can_be_installed_again(self):
        self.assertEqual([run("install_hook", self.path("alpha"))[0] for _ in range(2)], [0, 0])

    def test_other_hook_is_kept(self):
        self.write("alpha/.git/hooks/pre-commit", "#!/bin/sh\nexit 0\n")
        self.assertEqual(run("install_hook", self.path("alpha"))[0], 1)
        self.assertEqual(self.read("alpha/.git/hooks/pre-commit"), "#!/bin/sh\nexit 0\n")

    def test_hook_only_in_the_top_folder_of_a_repository(self):
        self.assertEqual(run("install_hook", self.path("alpha/docs"))[0], 1)
        self.assertEqual(run("install_hook", self.base)[0], 1)


class AuditLog(TempFolderTest):
    def audit(self):
        code, out, _ = run("audit_log", self.path("alpha"))
        return code, [" ".join(line.split()) for line in out]

    def test_finding_is_new_open_fixed_and_returned(self):
        self.write("alpha/AGENTS.md", ENTRY + "| `docs/audit-log.md` | findings | audits |\n")
        self.write("alpha/CLAUDE.md", "@AGENTS.md\n")
        self.write("alpha/docs/status.md", "x\n")
        self.write("alpha/docs/audit-log.md", "| by reading | reading | 2026-01-01 | - | 0 |\n")
        self.assertEqual(self.audit(), (0, ["Result: 0 returned, 0 new, 0 open, 0 fixed."]))

        self.write("alpha/docs/status.md", "[x](gone.md)\n")
        finding = "ERROR docs/status.md:n: link target `gone.md` not found"
        self.assertEqual(self.audit(), (1, [f"NEW {finding}", "Result: 0 returned, 1 new, 0 open, 0 fixed."]))
        self.write("alpha/docs/status.md", "\n\n[x](gone.md)\n")     # other line, same finding
        code, out = self.audit()
        self.assertRegex(out[0], r"^OPEN .*gone\.md` not found \(since \d{4}-\d\d-\d\d\)$")
        self.write("alpha/docs/status.md", "x\n")
        self.assertEqual(self.audit(), (0, [f"FIXED {finding}", "Result: 0 returned, 0 new, 0 open, 1 fixed."]))
        self.write("alpha/docs/status.md", "[x](gone.md)\n")
        code, out = self.audit()
        self.assertRegex(out[0], r"^RETURNED .*gone\.md` not found \(fixed on \d{4}-\d\d-\d\d\)$")

        rows = [line for line in self.read("alpha/docs/audit-log.md").splitlines() if line.startswith("|")][2:]
        self.assertEqual(rows[0], "| by reading | reading | 2026-01-01 | - | 0 |")
        self.assertRegex(rows[1], r"^\| ERROR docs/status\.md:n: .* \| check \| [\d-]+ \| - \| 1 \|$")
        self.assertEqual(len(rows), 2)

    def test_folder_missing(self):
        self.assertEqual(run("audit_log", self.path("nowhere"))[0], 2)


class Review(TempFolderTest):
    def setUp(self):
        super().setUp()
        self.write("alpha/AGENTS.md", ENTRY)
        self.write("alpha/docs/status.md", "x\n")

    def review(self, *args, code=0):
        result = run("review", self.path("alpha"), *args)
        self.assertEqual((result[0], result[2]), (code, []))
        return result[1]

    def last_review(self, days_ago, empty=0):
        """Pretend that the last review was some days ago and nothing has changed since."""
        when = datetime.datetime.now() - datetime.timedelta(days=days_ago)
        self.write("alpha/docs/audit-log.md", f"# Audit log\n\nLast review: {when:%Y-%m-%d %H:%M}; "
                                              f"reviews in a row without an accepted finding: {empty}\n")
        before = (when - datetime.timedelta(days=1)).timestamp()
        for name in ("AGENTS.md", "docs/status.md"):
            os.utime(self.path("alpha/" + name), (before, before))

    def test_never_reviewed(self):
        out = self.review("--hook")
        self.assertIn("review of this project is due (never reviewed)", out[0])
        self.assertTrue(out[-1].replace("\\", "/").endswith("references/review.md"), out[-1])
        self.assertIn("The user has agreed", out[-1])
        self.assertNotIn("The user has agreed", "".join(self.review()))     # not switched on

    def test_due_only_after_two_weeks_and_a_change(self):
        for days, change, due in ((20, False, False), (13, True, False), (15, True, True)):
            with self.subTest(days=days, change=change):
                self.last_review(days)
                if change:
                    self.write("alpha/docs/status.md", "changed\n")
                out = self.review("--hook")
                self.assertEqual(bool(out), due)
                if due:
                    self.assertIn("Changed since: docs/status.md", out)
        self.last_review(20)
        self.assertEqual(self.review(), ["Not due: nothing has changed since the last review."])

    def test_interval_grows_while_nothing_is_accepted(self):
        for empty, days, due in ((1, 15, True), (2, 27, False), (2, 29, True), (3, 55, False), (9, 113, True)):
            with self.subTest(empty=empty, days=days):
                self.last_review(days, empty)
                self.write("alpha/docs/status.md", "changed\n")
                self.assertEqual(bool(self.review("--hook")), due)

    def test_many_changed_files_are_cut(self):
        self.last_review(15)
        for i in range(40):
            self.write(f"alpha/data/{i:02}.txt", "x")
        self.assertTrue(self.review()[1].endswith("data/29.txt and 10 more"))

    def test_start_and_done(self):
        self.review("--start")
        self.assertEqual(self.review("--hook"), [])         # a second session does not start another one
        self.assertIn("without an accepted finding: 1\n", self.read("alpha/docs/audit-log.md"))
        self.review("--start")
        self.assertIn("without an accepted finding: 2\n", self.read("alpha/docs/audit-log.md"))
        self.review("--done")
        self.assertIn("without an accepted finding: 0\n", self.read("alpha/docs/audit-log.md"))

    def test_audit_log_and_review_keep_what_the_other_wrote(self):
        row = "| by reading | reading | 2026-01-01 | - | 0 |"
        self.write("alpha/docs/audit-log.md", row + "\n")
        self.review("--done")
        self.write("alpha/docs/status.md", "[x](gone.md)\n")
        run("audit_log", self.path("alpha"))
        log = self.read("alpha/docs/audit-log.md")
        self.assertIn(row, log)
        self.assertIn("gone.md", log)
        self.assertEqual(log.count("Last review: "), 1)

    def test_silent_where_the_schema_is_not_used(self):
        self.write("alpha/AGENTS.md", "# Something else\n")
        self.assertEqual(self.review("--hook"), [])
        self.assertEqual(self.review("--start", code=1), ["This project does not follow the schema."])
        self.assertFalse(os.path.exists(self.path("alpha/docs/audit-log.md")))

    def test_folder_missing(self):
        self.assertEqual(run("review", self.path("nowhere"))[0], 2)


class InstallReview(TempFolderTest):
    SKILL_PATH = ".claude/skills/project-architect"

    def setUp(self):
        super().setUp()
        for folder in ("scripts", "agents", "references"):
            shutil.copytree(os.path.join(SKILL, folder), self.path(f"{self.SKILL_PATH}/{folder}"))

    def install(self, *args, where=SKILL_PATH):
        script = self.path(f"{where}/scripts/install_review.py")
        return subprocess.run([sys.executable, "-I", script, *args], capture_output=True, text=True, encoding="utf-8")

    def settings(self):
        return json.loads(self.read(".claude/settings.json"))

    def test_install_twice_and_remove(self):
        mine = {"model": "x", "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "mine"}]}]}, "ü": 1}
        self.write(".claude/settings.json", json.dumps(mine))
        for _ in range(2):
            result = self.install()
            self.assertEqual(result.returncode, 0, result.stderr)
        settings = self.settings()
        self.assertEqual(len(settings["hooks"]["SessionStart"]), 2)
        self.assertEqual((settings["model"], settings["ü"]), ("x", 1))
        self.assertIn("name: project-reviewer\n", self.read(".claude/agents/project-reviewer.md"))
        self.assertEqual(self.install("--remove").returncode, 0)
        self.assertEqual(self.settings(), mine)
        self.assertFalse(os.path.exists(self.path(".claude/agents/project-reviewer.md")))

    def test_the_hook_runs(self):
        self.assertEqual(self.install().returncode, 0)
        command = self.settings()["hooks"]["SessionStart"][0]["hooks"][0]["command"]
        self.write("alpha/AGENTS.md", ENTRY)
        result = subprocess.run(command, shell=True, cwd=self.path("alpha"), capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("never reviewed", result.stdout)

    def test_nothing_is_changed_if_something_is_in_the_way(self):
        self.write(".claude/settings.json", "{ broken")
        self.assertEqual(self.install().returncode, 1)
        self.assertEqual(self.read(".claude/settings.json"), "{ broken")
        self.assertFalse(os.path.exists(self.path(".claude/agents")))
        self.write(".claude/settings.json", "{}")
        self.write(".claude/agents/project-reviewer.md", "mine")
        self.assertEqual(self.install().returncode, 1)
        self.assertEqual((self.read(".claude/settings.json"), self.read(".claude/agents/project-reviewer.md")), ("{}", "mine"))

    def test_only_for_claude_code(self):
        shutil.copytree(self.path(self.SKILL_PATH), self.path(".agents/skills/project-architect"))
        self.assertEqual(self.install(where=".agents/skills/project-architect").returncode, 1)
        self.assertEqual(os.listdir(self.path(".agents")), ["skills"])


class CheckWorkspace(TempFolderTest):
    def setUp(self):
        super().setUp()
        self.write("AGENTS.md", "# Workspace\n@_rules/a.md\n\n## Map\n\n| Path | Contents |\n|---|---|\n"
                                "| `AGENTS.md` | entry |\n| `_rules/a.md` | rules |\n| `_skills/` | skills |\n"
                                "| `alpha/AGENTS.md` | alpha |\n| `old/` | old; Not Yet Restructured |\n")
        self.write("_rules/a.md", "# Rules\n")
        self.write("_skills/tool/AGENTS.md", "# Tool\n- [ ] own project, skipped\n")
        self.write("_skills/tool/docs/x.md", "[broken](skipped.md)\n")
        self.write("alpha/AGENTS.md", ENTRY)
        self.write("alpha/CLAUDE.md", "@AGENTS.md\n")
        self.write("alpha/docs/status.md", "# Status\n")
        self.write("old/CLAUDE.md", "# Old\nOld format.\n")
        self.skipped = ("old: WARN marked as not yet restructured in the workspace map; "
                        "project checks skipped")

    def assert_findings(self, *expected):
        _, out, _ = run("check_structure", self.base)
        findings, label = [], ""
        for line in out:
            if line.startswith("== "):
                label = line[3:]
            elif line.startswith(("ERROR", "WARN")):
                findings.append(f"{label}: " + " ".join(line.split()))
        self.assertEqual(sorted(findings), sorted(expected))

    def test_old_project_and_installed_skill_are_skipped(self):
        self.assert_findings(self.skipped)

    def test_standard_files_need_no_line(self):
        self.write("README.md", "x")
        self.write(".gitignore", "x")
        self.assert_findings(self.skipped)

    def test_project_not_listed(self):
        self.write("beta/readme.txt", "x")
        self.assert_findings(self.skipped, "(workspace): WARN `beta` is not listed in AGENTS.md",
                             "beta: WARN no AGENTS.md: project not yet structured")

    def test_findings_in_the_workspace_and_in_a_project(self):
        self.write("README.md", "[broken](gone.md)\n- [ ] todo\n")
        self.write("_inbox/idea.md", "[broken](gone.md)\n- [ ] skipped\n")
        self.write("_skills/tool/AGENTS.md", "x")
        self.write("AGENTS.md", self.read("AGENTS.md") + "| `_inbox/` | notes |\n")
        self.write("alpha/loose.txt", "x")
        self.assert_findings(self.skipped,
                             "(workspace): ERROR README.md:1: link target `gone.md` not found",
                             "(workspace): WARN README.md:2: open checkbox outside the status file",
                             "alpha: WARN `loose.txt` is not listed in AGENTS.md")


class Commands(TempFolderTest):
    def setUp(self):
        super().setUp()
        for folder in ("scripts", "commands"):
            shutil.copytree(os.path.join(SKILL, folder), self.path(f"skills/project-architect/{folder}"))

    def install(self, where="skills/project-architect"):
        script = self.path(f"{where}/scripts/install_commands.py")
        return subprocess.run([sys.executable, "-I", script], capture_output=True, text=True, encoding="utf-8")

    def test_links_are_installed_and_stay(self):
        for state in ("installed", "ok"):
            result = self.install()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(f"/pa-new {state}", result.stdout.splitlines())
        self.assertIn("name: pa-new", self.read("skills/pa-new/SKILL.md"))

    def test_something_else_is_never_replaced(self):
        self.write("skills/pa-new/SKILL.md", "mine")
        result = self.install()
        self.assertEqual((result.returncode, self.read("skills/pa-new/SKILL.md")), (1, "mine"))
        self.assertIn("/pa-audit installed", result.stdout.splitlines())

    @unittest.skipUnless(shutil.which("git"), "needs Git")
    def test_an_installed_copy_cannot_push(self):
        def git(*args):
            return subprocess.run(["git", "-C", self.path("skills/project-architect"), *args],
                                  capture_output=True, text=True, encoding="utf-8").stdout.strip()
        git("init", "-q")
        git("remote", "add", "origin", "https://example.com/x.git")
        self.assertEqual(self.install().returncode, 0)
        self.assertEqual(git("remote", "get-url", "origin"), "https://example.com/x.git")
        self.assertEqual(git("remote", "get-url", "--push", "origin"), "no-push")

    def test_only_where_the_skill_is_installed(self):
        shutil.copytree(self.path("skills/project-architect"), self.path("work/project-architect"))
        self.assertEqual(self.install("work/project-architect").returncode, 1)
        self.assertEqual(os.listdir(self.path("work")), ["project-architect"])

    def test_commands_name_themselves_and_an_existing_mode(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as fh:
            modes = re.findall(r"^## (.+)$", fh.read(), re.M)
        for name in os.listdir(os.path.join(SKILL, "commands")):
            with self.subTest(name):
                text = self.read(f"skills/project-architect/commands/{name}/SKILL.md")
                self.assertIn(f"name: {name}\n", text)
                self.assertIn(re.search(r'mode "(.+?)"', text).group(1), modes)


class Inventory(TempFolderTest):
    def test_rows(self):
        self.write("p/docs/topic.md", "one\ntwo")
        self.write("p/a.csv", "x,y\n")
        self.write("p/copy.csv", "x,y\n")
        self.write("p/bin.dat", b"\0\1\2")
        self.write("p/notes.md", "See docs\\TOPIC.md and a.csv.\n")
        self.write("other/readme.md", "Uses p/docs/topic.md.\n")
        self.write("p/.ruff_cache/x", "skipped")
        code, _, err = run("inventory", self.path("p"), "--also", self.base, "--out", self.path("inv.csv"))
        self.assertEqual(code, 0)
        self.assertIn("5 files", err[-1])
        with open(self.path("inv.csv"), encoding="utf-8", newline="") as fh:
            rows = {r["path"]: r for r in csv.DictReader(fh)}
        self.assertEqual(sorted(rows), ["a.csv", "bin.dat", "copy.csv", "docs/topic.md", "notes.md"])
        self.assertEqual(rows["copy.csv"]["duplicate_of"], "a.csv")
        self.assertEqual((rows["bin.dat"]["lines"], rows["docs/topic.md"]["lines"]), ("", "2"))
        self.assertEqual(rows["docs/topic.md"]["referenced_by"],
                         "notes.md; " + self.path("other/readme.md"))

    def test_folder_missing(self):
        self.assertEqual(run("inventory", self.path("nowhere"))[0], 2)


class Migrate(TempFolderTest):
    def setUp(self):
        super().setUp()
        self.write("p/docs/topic.md", "topic")
        self.write("p/docs/status.md", "status")
        self.write("p/loose.txt", "loose")
        self.write("p/runs/1/out.txt", "out")
        self.before = self.tree("p")

    def migrate(self, table, *options):
        self.write("plan.csv", "old,new,role\n" + "".join(f"{old},{new},x\n" for old, new in table))
        return run("migrate", self.path("p"), self.path("plan.csv"), *options)

    PLAN = (("docs/topic.md", "docs/topics/topic.md"), ("loose.txt", "data/loose.txt"), ("runs", "evidence"))

    def test_dry_run_changes_nothing(self):
        code, out, _ = self.migrate(self.PLAN)
        self.assertEqual((code, self.tree("p")), (0, self.before))
        self.assertTrue(out[-1].startswith("Dry run ok: 3 move(s). Nothing changed."))

    def test_apply_moves_without_loss(self):
        code, _, _ = self.migrate(self.PLAN, "--apply", "--backup", self.path("backup"), "--remove-originals")
        self.assertEqual(code, 0)
        self.assertEqual(self.tree("p"), {"docs/status.md": b"status", "docs/topics/topic.md": b"topic",
                                          "data/loose.txt": b"loose", "evidence/1/out.txt": b"out"})
        backup = self.tree("backup")
        restore = backup.pop("RESTORE.txt").decode("utf-8")
        self.assertEqual(backup, {"docs/topic.md": b"topic", "loose.txt": b"loose", "runs/1/out.txt": b"out"})
        self.assertIn("Originals removed: yes", restore)
        self.assertIn("   evidence\n", restore.replace("\r\n", "\n"))

    def test_apply_keeps_originals_by_default(self):
        self.migrate(self.PLAN, "--apply", "--backup", self.path("backup"))
        self.assertEqual({k: v for k, v in self.tree("p").items() if k in self.before}, self.before)

    def test_refused_tables(self):
        cases = {
            "old path does not exist": [("gone.md", "x.md")],
            "new path already exists": [("docs/topic.md", "docs/status.md")],
            "differs only in case": [("loose.txt", "LOOSE.txt")],
            "same target as": [("loose.txt", "x.txt"), ("docs/topic.md", "X.txt")],
            "new path lies inside the old path": [("docs", "docs/sub/docs")],
            "path leaves the project folder": [("../plan.csv", "x.csv")],
            "new path is empty": [("loose.txt", "")],
            "old path lies inside another old path": [("docs", "a"), ("docs/topic.md", "b.md")],
        }
        for message, table in cases.items():
            with self.subTest(message):
                code, out, _ = self.migrate(table, "--apply", "--backup", self.path("backup"), "--remove-originals")
                self.assertEqual((code, self.tree("p")), (1, self.before))
                self.assertTrue(any(line.startswith("ERROR") and message in line for line in out), out)
                self.assertFalse(os.path.exists(self.path("backup")))

    def test_refused_options(self):
        self.write("full/x.txt", "x")
        for options in (("--remove-originals",), ("--apply",), ("--apply", "--backup", self.path("p/backup")),
                        ("--apply", "--backup", self.path("full"))):
            with self.subTest(options):
                self.assertEqual((self.migrate(self.PLAN, *options)[0], self.tree("p")), (2, self.before))

    def test_table_without_the_columns(self):
        self.write("plan.csv", "from,to\nloose.txt,x.txt\n")
        self.assertEqual(run("migrate", self.path("p"), self.path("plan.csv"))[0], 2)


if __name__ == "__main__":
    unittest.main()
