"""Files: walking folders, reading text, hashing. Shared by all scripts."""
import hashlib
import os
import subprocess
import sys

CACHE_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", ".trash",
              ".pytest_cache", ".ruff_cache", ".mypy_cache"}
EDITOR_DIRS = {".idea", ".vscode", ".obsidian"}
AGENT_DIRS = {".claude", ".codex", ".gemini", ".cursor", ".agents"}
IGNORED_FILES = {".DS_Store", "Thumbs.db", "desktop.ini"}

# Windows: the content is only in the cloud; reading it would download the file.
RECALL_ON_DATA_ACCESS = 0x400000


def utf8_output():
    """Write UTF-8 to pipes and files, whatever the system code page is."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")


def norm(path):
    """Normalize a relative path: forward slashes, no ./ prefix, no trailing slash."""
    p = (path or "").strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p.rstrip("/")


def walk(root, skip):
    """Return (files, dirs) below root as normalized relative paths, sorted.

    Folders named in skip are left out.
    """
    files, dirs = [], []
    for cur, dnames, fnames in os.walk(root):
        dnames[:] = sorted(d for d in dnames if d not in skip)
        rel = os.path.relpath(cur, root)
        prefix = "" if rel == "." else norm(rel) + "/"
        dirs += [prefix + d for d in dnames]
        files += [prefix + f for f in sorted(fnames) if f not in IGNORED_FILES]
    return files, dirs


def read_text(path, max_bytes=None):
    """Return the content of a text file, or None if it is binary, larger than
    max_bytes or not on this machine."""
    if max_bytes is not None:
        info = os.stat(path)
        if info.st_size > max_bytes or getattr(info, "st_file_attributes", 0) & RECALL_ON_DATA_ACCESS:
            return None
    with open(path, "rb") as fh:
        data = fh.read()
    if b"\0" in data[:8192]:
        return None
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def is_file(root, name):
    """True if root has a file with exactly this name. Where the file system does not
    distinguish case, os.path.isfile would also find agents.md for AGENTS.md."""
    return os.path.isdir(root) and name in os.listdir(root) and os.path.isfile(os.path.join(root, name))


def git(root, *args):
    """Output of a Git command in root, or None if it fails or Git is missing."""
    try:
        result = subprocess.run(["git", "-C", root, *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError:
        return None
    return result.stdout.decode("utf-8", errors="replace").strip() if result.returncode == 0 else None


def git_would_ignore(root, path):
    """True if Git ignores this path, which need not exist (yet)."""
    return any(git(root, "check-ignore", "-q", "--", p) is not None for p in (path, path + "/"))


def git_hook(root):
    """Path of the pre-commit hook if root is the top folder of a repository, else None."""
    top = git(root, "rev-parse", "--show-toplevel")
    if not top or not os.path.samefile(top, root):
        return None
    return os.path.join(root, git(root, "rev-parse", "--git-path", "hooks/pre-commit"))


def git_ignored(root):
    """Return a function that tells whether Git ignores a relative path in root.

    Outside a repository, or without Git, nothing counts as ignored.
    """
    try:
        result = subprocess.run(
            ["git", "-C", root, "ls-files", "--others", "--ignored", "--exclude-standard", "--directory", "-z"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError:
        return lambda path: False
    paths = result.stdout.decode("utf-8", errors="replace").split("\0") if result.returncode == 0 else []
    exact = {p for p in paths if p and not p.endswith("/")}
    folders = tuple(p for p in paths if p.endswith("/"))
    return lambda path: path in exact or path.startswith(folders)
