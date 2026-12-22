"""The checks of check_structure. What is checked is described in check_structure.py."""
import os
import re
import sys
from urllib.parse import unquote

from structure import files as fs
from structure import markdown as md

ENTRY = "AGENTS.md"
POINTER_FILES = ("CLAUDE.md", "GEMINI.md")
POINTER_RE = re.compile(r"^\s*(?:@(?:\./)?AGENTS\.md|Read AGENTS\.md first\.?)\s*$", re.I)
OLD_STATUS = ("PLAN.md", "STATUS.md", "TODO.md")
OLD_BACKLOG = ("BACKLOG.md",)
DECISIONS = "docs/decisions.md"
LEGACY_MARK = "not yet restructured"
SKIP_DIRS = fs.CACHE_DIRS | fs.EDITOR_DIRS | fs.AGENT_DIRS
CASE_INSENSITIVE = os.name == "nt" or sys.platform == "darwin"
PLACEHOLDER_RE = re.compile(r"(<[^>]*>|\*)")

SKILL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENTRY_TEMPLATE = os.path.join(SKILL, "templates", "project-AGENTS.md")
FIXED_SECTIONS = ("Where things belong", "Before you finish")
STANDARD_FILES = {ENTRY, "README.md", "LICENSE", "CHANGELOG.md", *POINTER_FILES}

PROCEDURE_RE = re.compile(r"^(?:docs/procedures|stages)/[^/]+\.md$", re.I)
PROCEDURE_SECTIONS = ("Inputs", "Steps", "Outputs", "Check")
COMMAND_RE = re.compile(r"^\.[a-z]+/(?:commands/.+|skills/[^/]+/SKILL)\.md$", re.I)
MAX_COMMAND_LINES = 40

MAX_SCAN_BYTES = 1 << 20
SECRET_RE = re.compile(
    r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----"
    r"|\bgh[pousr]_[A-Za-z0-9]{36}|\bgithub_pat_[A-Za-z0-9_]{60}"
    r"|\bAKIA[0-9A-Z]{16}\b|\bAIza[0-9A-Za-z_-]{35}"
    r"|\bsk-ant-[A-Za-z0-9_-]{40}|\bxox[abprs]-[A-Za-z0-9-]{20}")
SECRET_NAME_RE = re.compile(
    r"^\.env(?!\.(?:example|sample|template)$)(?:\..+)?$"
    r"|^id_(?:rsa|dsa|ecdsa|ed25519)(?:_sk)?$"
    r"|\.(?:pem|key|pfx|p12|ppk|kdbx)$"
    r"|(?:^|[._-])(?:secrets?|credentials?|creds?|passwords?|passwort|kennwort)(?:[._-]|$)", re.I)
LEFTOVER_FILE_RE = re.compile(r"\.(?:bak|tmp|orig|old)$|~$| - (?:copy|kopie)\b", re.I)
LEFTOVER_DIRS = {"scratch", ".scratch", "tmp", "temp", ".tmp"}


class Options:
    def __init__(self, status="docs/status.md", backlog="docs/backlog.md", max_entry_lines=60, max_start_kb=30):
        self.status = status
        self.backlog = backlog
        self.max_entry_lines = max_entry_lines
        self.max_start_kb = max_start_kb


class Report:
    def __init__(self):
        self.items = []         # (label, level, message)
        self.accepted = 0

    def error(self, label, message):
        self.items.append((label, "ERROR", message))

    def warn(self, label, message):
        self.items.append((label, "WARN", message))

    def count(self, level):
        return sum(1 for item in self.items if item[1] == level)


def key(path):
    """Comparison key for paths, case-insensitive where the file system is."""
    return path.casefold() if CASE_INSENSITIVE else path


def text_of(*parts):
    return fs.read_text(os.path.join(*parts)) or ""


def is_pointer(text):
    lines = [line for line in text.splitlines() if line.strip()]
    return bool(lines) and all(POINTER_RE.match(line) for line in lines)


def has_entry(root):
    return any(fs.is_file(root, name) for name in (ENTRY,) + POINTER_FILES)


# --- entry file, files read at session start -------------------------------------------

def check_pointers(root, label, report, entry):
    """Agent-specific entry files must only point to AGENTS.md."""
    for name in POINTER_FILES:
        path = os.path.join(root, name)
        if name != entry and fs.is_file(root, name) and not is_pointer(text_of(path)):
            report.error(label, f"{name} must only point to {ENTRY} (\"@{ENTRY}\"); "
                                f"its content belongs in {ENTRY}")


def find_entry(root, label, report):
    """Name of the entry file. An old project may have its content in a pointer file."""
    if fs.is_file(root, ENTRY):
        return ENTRY
    for name in POINTER_FILES:
        path = os.path.join(root, name)
        if fs.is_file(root, name) and not is_pointer(text_of(path)):
            report.error(label, f"{ENTRY} missing; {name} is checked instead")
            return name
    report.error(label, f"{ENTRY} missing")
    return None


def check_length(label, entry, text, options, report):
    count, in_tree = 0, False
    has_tree = bool(md.tree_entries(text))
    for line in text.splitlines():
        if has_tree and line.lstrip().startswith(("```", "~~~")):
            in_tree = not in_tree
        elif not in_tree and not line.strip().startswith("|"):
            count += 1
    if count > options.max_entry_lines:
        report.warn(label, f"{entry} has {count} lines without its table "
                           f"(guide: up to {options.max_entry_lines}); does it hold content?")


def check_imports(root, label, entry, text, report):
    """Check that the @ lines resolve; return their comparison keys."""
    imports = md.find_imports(text)
    for imp in imports:
        target = os.path.expanduser(imp) if imp.startswith("~") else os.path.join(root, imp)
        if not os.path.isfile(target):
            report.error(label, f"{entry}: @{imp} does not resolve")
    return imports


def check_start_load(root, label, entry, imports, options, report):
    paths = [os.path.join(root, entry)] + [os.path.join(root, i) for i in imports if not i.startswith("~")]
    size = sum(os.path.getsize(p) for p in paths if os.path.isfile(p))
    if size > options.max_start_kb * 1024:
        report.warn(label, f"{-(-size // 1024)} KB are read at the start of every session "
                           f"(guide: up to {options.max_start_kb} KB); move what not every session needs")


def fixed_text(text, title):
    """Normalized text of a section without its table."""
    lines = [line for _, line in md.sections(text).get(title.casefold(), []) if not line.lstrip().startswith("|")]
    return " ".join(" ".join(lines).split())


def check_fixed_sections(label, text, report):
    """Some text is the same in every project; the skill's template owns it. A project
    may add something below it."""
    template = text_of(ENTRY_TEMPLATE)
    for title in FIXED_SECTIONS:
        if not fixed_text(text, title).startswith(fixed_text(template, title)):
            report.warn(label, f"{ENTRY}: section \"{title}\" is missing or differs from the skill's template")


def check_hook(root, label, report):
    """In a repository, Git should run the check; which script does it does not matter."""
    hook = fs.git_hook(root)
    if hook and "check_structure" not in (text_of(hook) if os.path.isfile(hook) else ""):
        report.warn(label, "Git does not run this check before a commit (install_hook)")


def find_status(root, label, options, report):
    """Status and backlog file. An old project may use other names."""
    def existing(wanted, old_names):
        if os.path.isfile(os.path.join(root, wanted)):
            return wanted
        return next((n for n in old_names if os.path.isfile(os.path.join(root, n))), None)

    status = existing(options.status, OLD_STATUS)
    if status is None:
        report.error(label, f"status file {options.status} missing")
    elif status != options.status:
        report.error(label, f"status file {options.status} missing; {status} is checked instead")
    return status, existing(options.backlog, OLD_BACKLOG)


# --- where things belong ---------------------------------------------------------------

def entry_regex(entry):
    segments = []
    for segment in entry.split("/"):
        tokens = PLACEHOLDER_RE.split(segment)
        segments.append("".join("[^/]+" if PLACEHOLDER_RE.fullmatch(t) else re.escape(t) for t in tokens if t))
    return re.compile("/".join(segments), re.I if CASE_INSENSITIVE else 0)


def too_broad(path):
    """True for paths that would hide everything: docs/, *, <anything>."""
    return key(path) in ("docs", ".", "") or ("/" not in path and bool(PLACEHOLDER_RE.fullmatch(path)))


def is_standard(path):
    """Files every project may have in its top folder without listing them."""
    return "/" not in path and (path in STANDARD_FILES or path.startswith("."))


def check_listed(root, label, entry, text, files, dirs, report, workspace=False, ignored=lambda path: False):
    rows = md.listed_rows(text)
    entries = [path for paths, _ in rows for path in paths] or md.tree_entries(text)
    if not entries:
        report.error(label, f"{entry}: nothing says where things belong")
        return
    for paths, cells in rows:
        if not cells or not all(cells):
            report.warn(label, f"{entry}: the line of `{paths[0]}` has an empty column")

    all_paths, covered = files + dirs, set()
    for raw in entries:
        path = fs.norm(raw)
        if not workspace and too_broad(path):
            report.error(label, f"{entry}: `{raw}` is too broad; list what is in it")
        elif PLACEHOLDER_RE.search(path):
            rx = entry_regex(path)
            hits = [p for p in all_paths if rx.fullmatch(p)]
            if not hits and not fs.git_would_ignore(root, path):
                report.error(label, f"{entry}: `{raw}` matches nothing")
            covered.update(key(p) for p in hits)
        else:
            full = os.path.normpath(os.path.join(root, path))
            if os.path.exists(full):
                covered.add(key(fs.norm(os.path.relpath(full, root))))
            elif not fs.git_would_ignore(root, path):       # generated files may be missing
                report.error(label, f"{entry}: `{raw}` does not exist")

    if workspace:
        for name in sorted({p.split("/")[0] for p in all_paths if not is_standard(p)}):
            if not any(c == key(name) or c.startswith(key(name) + "/") for c in covered):
                report.warn(label, f"`{name}` is not listed in {entry}")
    else:
        for path in (f for f in files if not ignored(f) and not is_standard(f)):
            parts = path.split("/")
            if not any(key("/".join(parts[:i])) in covered for i in range(1, len(parts) + 1)):
                report.warn(label, f"`{path}` is not listed in {entry}")


# --- content of Markdown files ---------------------------------------------------------

def check_links(root, label, path, report):
    full = os.path.join(root, path)
    for no, line in enumerate(md.strip_code(text_of(full)), 1):
        for match in md.LINK_RE.finditer(line):
            target = match.group(1)
            if "://" in target or target.startswith(("mailto:", "#")):
                continue
            target = unquote(target.split("#", 1)[0])
            if target and not os.path.exists(os.path.join(os.path.dirname(full), target)):
                report.error(label, f"{path}:{no}: link target `{target}` not found")


def check_todos(root, label, path, is_status, report):
    done = 0
    for no, line in enumerate(md.strip_code(text_of(root, path)), 1):
        if is_status:
            done += bool(md.DONE_RE.match(line))
        elif md.OPEN_RE.match(line):
            report.warn(label, f"{path}:{no}: open checkbox outside the status file")
    if done:
        report.warn(label, f"{path}: {done} done checkbox(es); remove what no longer matters")


def check_procedure(root, label, path, report):
    found = md.sections(text_of(root, path))
    missing = [name for name in PROCEDURE_SECTIONS if name.casefold() not in found]
    if missing:
        report.error(label, f"{path}: procedure without section {', '.join(missing)}")
    for no, line in found.get("inputs", []):
        if not re.match(r"\s*[-*+]\s", line):
            continue
        for span in md.CODE_SPAN_RE.findall(line):
            target = fs.norm(span)
            if "/" not in target or re.search(r"[\s<>*{}$:]", target) or target.startswith(("/", "~")):
                continue
            if not os.path.exists(os.path.join(root, target)):
                report.error(label, f"{path}:{no}: input `{span}` does not exist")


def is_template(path):
    return "templates" in path.split("/")[:-1]


def check_markdown(root, label, paths, status_files, report):
    for path in paths:
        if path.lower().endswith(".md") and not is_template(path):
            check_links(root, label, path, report)
            check_todos(root, label, path, key(path) in status_files, report)


def check_agent_folders(root, label, report):
    """Links in an agent's folder resolve; commands and skills are short entry points."""
    for folder in sorted(fs.AGENT_DIRS):
        files, _ = fs.walk(os.path.join(root, folder), fs.CACHE_DIRS | {"worktrees"})
        for path in (f"{folder}/{f}" for f in files if f.lower().endswith(".md")):
            check_links(root, label, path, report)
            lines = sum(1 for line in text_of(root, path).splitlines() if line.strip())
            if COMMAND_RE.match(path) and lines > MAX_COMMAND_LINES:
                report.warn(label, f"{path} has {lines} lines; a command only names its procedure "
                                   f"(guide: up to {MAX_COMMAND_LINES})")


# --- what does not belong in a project -------------------------------------------------

def check_secrets(root, label, ignored, report):
    """Never prints what was found, only where."""
    for path in fs.walk(root, fs.CACHE_DIRS)[0]:
        text = fs.read_text(os.path.join(root, path), MAX_SCAN_BYTES)
        if text and SECRET_RE.search(text):
            add = report.warn if ignored(path) else report.error
            add(label, f"{path} contains a secret (key or token)")
        elif SECRET_NAME_RE.search(path.rsplit("/", 1)[-1]):
            report.warn(label, f"{path} looks like a secret")


def check_leftovers(label, files, dirs, report):
    folders = [d for d in dirs if d.rsplit("/", 1)[-1].casefold() in LEFTOVER_DIRS]
    for folder in folders:
        report.warn(label, f"{folder}/ looks like a leftover")
    for path in files:
        if LEFTOVER_FILE_RE.search(path) and not path.startswith(tuple(f + "/" for f in folders)):
            report.warn(label, f"{path} looks like a leftover")


# --- accepted findings -----------------------------------------------------------------

def apply_accepted(root, label, report, start):
    """Remove findings the user has accepted in docs/decisions.md.

    A row counts if it contains a code span `finding: <text, * allowed>` and the
    word "user" in a cell of its own (column "By"), and has no empty cell.
    """
    path = os.path.join(root, DECISIONS)
    if not os.path.isfile(path):
        return
    for cells in md.table_rows(text_of(path)):
        patterns = [span[len("finding:"):].strip() for cell in cells for span in md.CODE_SPAN_RE.findall(cell)
                    if span.startswith("finding:")]
        if not patterns:
            continue
        if not all(cells) or "user" not in (cell.casefold() for cell in cells):
            report.warn(label, f"{DECISIONS}: finding accepted without reason or not by the user: {patterns[0]}")
            continue
        for pattern in patterns:
            rx = re.compile(".*".join(re.escape(part) for part in pattern.split("*")), re.I)
            hits = [item for item in report.items[start:]
                    if item[0] == label and rx.fullmatch(item[2].replace("`", ""))]
            if not hits:
                report.warn(label, f"{DECISIONS}: accepted finding no longer occurs: {pattern}")
            report.accepted += len(hits)
            report.items[start:] = [item for item in report.items[start:] if item not in hits]


# --- project and workspace -------------------------------------------------------------

def check_project(root, label, options, report):
    start = len(report.items)
    files, dirs = fs.walk(root, SKIP_DIRS)
    ignored = fs.git_ignored(root)
    visible = [f for f in files if not ignored(f)]

    entry = find_entry(root, label, report)
    check_pointers(root, label, report, entry)
    status, backlog = find_status(root, label, options, report)
    if entry:
        text = text_of(root, entry)
        imports = check_imports(root, label, entry, text, report)
        imported = {key(fs.norm(i)) for i in imports}
        check_length(label, entry, text, options, report)
        check_start_load(root, label, entry, imports, options, report)
        check_listed(root, label, entry, text, files, dirs, report, ignored=ignored)
        if entry == ENTRY:
            check_fixed_sections(label, text, report)
            check_hook(root, label, report)
            if status and key(status) not in imported:
                report.warn(label, f"status file {status} is not listed for session start in {ENTRY}")
        if backlog and key(backlog) in imported:
            report.warn(label, f"backlog {backlog} is listed for session start; it is read only on request")

    check_markdown(root, label, visible, {key(p) for p in (status, backlog) if p}, report)
    for path in visible:
        if PROCEDURE_RE.match(path):
            check_procedure(root, label, path, report)
    check_agent_folders(root, label, report)
    check_secrets(root, label, ignored, report)
    check_leftovers(label, visible, [d for d in dirs if not ignored(d + "/")], report)
    apply_accepted(root, label, report, start)


def legacy_projects(text):
    """Top-level folders whose workspace map row says LEGACY_MARK."""
    legacy = set()
    for paths, cells in md.listed_rows(text):
        if LEGACY_MARK in " ".join(cells).casefold():
            legacy.update(key(fs.norm(p).split("/")[0]) for p in paths)
    return legacy


def is_workspace(root):
    return any(name not in SKIP_DIRS and has_entry(os.path.join(root, name)) for name in os.listdir(root))


def check_workspace(root, options, report):
    """Check the workspace and its projects; return the number of projects checked."""
    label, checked = "(workspace)", 0
    files, dirs = fs.walk(root, SKIP_DIRS)
    entry = find_entry(root, label, report)
    check_pointers(root, label, report, entry)
    text = text_of(root, entry) if entry else ""
    if entry:
        check_imports(root, label, entry, text, report)
        check_length(label, entry, text, options, report)
        check_listed(root, label, entry, text, files, dirs, report, workspace=True)
    check_markdown(root, label, [f for f in files if "/" not in f], set(), report)

    legacy = legacy_projects(text)
    for name in (d for d in dirs if "/" not in d and not d.startswith(("_", "."))):
        project = os.path.join(root, name)
        if key(name) in legacy:
            report.warn(name, f"marked as {LEGACY_MARK} in the workspace map; project checks skipped")
        elif not has_entry(project):
            report.warn(name, f"no {ENTRY}: project not yet structured")
        else:
            check_project(project, name, options, report)
            checked += 1
    return checked
