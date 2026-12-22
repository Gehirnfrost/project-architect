"""Markdown: code, imports, links, checkboxes, tables and folder trees."""
import re

IMPORT_RE = re.compile(r"(?:^|(?<=\s))@([^\s`]+)")
LINK_RE = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
OPEN_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+\[ \]")
DONE_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+\[[xX]\]")
CODE_SPAN_RE = re.compile(r"`([^`]*)`")
HEADING_RE = re.compile(r"^#{1,6}\s+(.*?)\s*#*\s*$")
LIST_HEADING_RE = re.compile(r"\b(?:map|belongs?|karte|wohin)\b", re.I)
HOMES_HEADING_RE = re.compile(r"^where things belong$", re.I)
TREE_RE = re.compile(r"^(?P<lead>[│|\s]*)[├└]─+\s*(?P<name>.+)$")
TREE_NAME_END_RE = re.compile(r"\s+\.{2,}|\s{2,}|\s+[«#(←]|\s+—")
MIN_TREE_LINES = 3


def strip_code(text):
    """Return the lines of text with fenced code blocks and code spans blanked."""
    out, fence = [], None
    for line in text.splitlines():
        stripped = line.lstrip()
        if fence:
            if stripped.startswith(fence):
                fence = None
            out.append("")
        elif stripped.startswith(("```", "~~~")):
            fence = stripped[:3]
            out.append("")
        else:
            out.append(CODE_SPAN_RE.sub("", line))
    return out


def find_imports(text):
    """Paths of the @ lines (files to read at session start)."""
    imports = []
    for line in strip_code(text):
        for match in IMPORT_RE.finditer(line):
            token = match.group(1).rstrip(".,;:)")
            if token.startswith(("./", "../", ".\\", "..\\")):
                imports.append(token)
            elif any(c in token for c in "/\\.") and not token.startswith("."):
                imports.append(token)
    return imports


def sections(text):
    """Map lower-case heading -> list of (line number, line) below it, outside code blocks."""
    result, current, fence = {}, None, None
    for no, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip()
        if fence:
            fence = None if stripped.startswith(fence) else fence
            continue
        if stripped.startswith(("```", "~~~")):
            fence = stripped[:3]
            continue
        heading = HEADING_RE.match(line)
        if heading:
            current = result.setdefault(heading.group(1).casefold(), [])
        elif current is not None:
            current.append((no, line))
    return result


def table_rows(text):
    """Table rows as lists of cells."""
    rows = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("|"):
            cells = stripped[1:].split("|")
            if cells[-1].strip() == "":
                cells.pop()
            rows.append([c.strip() for c in cells])
    return rows


def listed_rows(text):
    """Rows of the table(s) in an entry file that list paths: (paths, other cells).

    paths are the code spans of one cell: below "Where things belong" the last cell
    that has any (topic first, then home), in a map the first one (path first, then
    description). If the file has a heading for such a table, only tables below such
    a heading count.
    """
    lines = text.splitlines()
    headings = [HEADING_RE.match(line) for line in lines]
    in_list = not any(h and LIST_HEADING_RE.search(h.group(1)) for h in headings)
    any_heading, homes, rows = in_list, False, []
    for line, heading in zip(lines, headings):
        if heading:
            in_list = any_heading or bool(LIST_HEADING_RE.search(heading.group(1)))
            homes = bool(HOMES_HEADING_RE.match(heading.group(1)))
        elif in_list:
            for cells in table_rows(line):
                with_paths = [i for i, cell in enumerate(cells) if CODE_SPAN_RE.search(cell)]
                if with_paths:
                    i = with_paths[-1 if homes else 0]
                    rows.append((CODE_SPAN_RE.findall(cells[i]), cells[:i] + cells[i + 1:]))
    return rows


def tree_entries(text):
    """Paths of a map drawn as a folder tree in a code block.

    A folder with its own lines below it stands only for those lines; a folder
    without lines below it stands for everything in it.
    """
    for block in re.findall(r"^(?:```|~~~)[^\n]*\n(.*?)^(?:```|~~~)", text, re.M | re.S):
        nodes = []
        for line in block.splitlines():
            match = TREE_RE.match(line)
            if match:
                name = TREE_NAME_END_RE.split(match.group("name"), maxsplit=1)[0].strip()
                nodes.append((len(match.group("lead")) // 4, name))
        if len(nodes) < MIN_TREE_LINES:
            continue
        entries, parents = [], []
        for i, (level, name) in enumerate(nodes):
            del parents[level:]
            path = "/".join(parents + [name.replace("\\", "/").rstrip("/")])
            has_children = i + 1 < len(nodes) and nodes[i + 1][0] > level
            if has_children:
                parents.append(name.replace("\\", "/").rstrip("/"))
            elif "," in name:
                entries += ["/".join(parents + [part.strip()]) for part in name.split(",") if part.strip()]
            else:
                entries.append(path)
        return entries
    return []
