# Changelog

## 2.0.4 – 2026-12-22
Corrections of `check_structure` after two weeks of use.
- "Where things belong": the paths are taken from the last column, so code in the topic column no
  longer causes false errors.
- A listed file that Git ignores may be missing, for example a build result in a fresh clone.
- A file that is not listed is a warning, no longer an error that stops commits.
- "Before you finish" and "Where things belong" may have additions below the text of the template.
- `references/agents.md` or similar is no longer taken for the entry file on Windows and macOS.
- New warning: a repository in which Git does not run the check before commits.
- In a workspace, folders starting with `_` are no longer checked.
## 2.0.3 – 2026-12-07
- Restructure asks first if a project looks finished, asks all other questions together with the
  plan, and leaves code alone unless the user wants otherwise.

## 2.0.2 – 2026-12-07
First release.
