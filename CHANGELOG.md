# Changelog

## 2.1.1 – 2026-12-22
- The reader of the regular review uses Haiku. In a practice project with 8 planted errors it found 7
  and Sonnet 8, both without a false alarm; Haiku cost about a thirteenth.
- If there are more findings than the seven it may report, the reader says so.

## 2.1.0 – 2026-12-22
Projects and the skill each get an improvement cycle.
- **Regular review** (new, off until `install_review` is run; Claude Code only): at the start of a
  session a script without a model checks whether something has changed and two weeks have passed.
  Only then one agent, which can only read, looks at the changes. The user decides about every fix.
  Without useful findings the interval grows up to 112 days.
- **Findings about the skill** are noted in `~/.project-architect/findings.md`, on every machine and
  in every session. They are never sent anywhere. `references/improve.md` says how they are taken
  over, and how recommendations from outside are weighed.
- An installed copy can no longer push by mistake (`install_commands`).
- 16 checks (2.0.3: 14, 2.0.4: 16). About 420 lines of instructions (2.0.3: 307), because of the two
  cycles; both guides are only read when needed.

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
