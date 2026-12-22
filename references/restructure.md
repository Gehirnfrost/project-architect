# Restructure an existing project

If the project looks finished (nothing changed for months, or its notes say so), ask before anything
else whether it is still worked on. If not, recommend leaving it as it is.

## 1. Backup first
Confirm that there is a way back and name it: a clean commit, or a copy of the whole folder
outside the workspace. If there is neither, make one before anything else.

## 2. Understand
- Read everything that gives instructions: entry files, README, notes, the agent's folders.
- `python -I <skill>/scripts/inventory.py <project> --also <workspace> --out <temporary folder>/inventory.csv`
  lists files, identical copies and what refers to them.
- Ask about users the scan cannot see: scheduled jobs, shortcuts, links from other tools or
  machines, folders linked from elsewhere.

## 3. Plan
Decide for each file, and for mixed files for each section, where it belongs:

| What it is | Home |
|---|---|
| purpose, hard rules | `AGENTS.md`; other entry files become pointers |
| state, to-dos | `docs/status.md`, wishes without date: `docs/backlog.md` |
| knowledge, instructions | `docs/<topic>.md`, recurring tasks: `docs/procedures/` |
| rejected or deferred ideas | `docs/decisions.md` |
| history ("done on ...") | lasting facts to their topic, the rest goes |
| scripts, data, results | stay where they are if they are grouped sensibly |
| secrets, leftovers, unclear | ask the user |

Keep names and places that work: every move can break something. Show the user:
- the new layout and the table of moves (CSV with the columns `old` and `new`, outside the project);
- which texts are split, merged or dropped;
- contradictions, each with the version you would keep;
- the way back from step 1;
- all questions together, four at most, each with a recommendation. One of them, unless it is
  already clear: only tidy up, or improve the code as well? Recommend tidying up; code then changes
  only where a move requires it.

Wait for approval. A plain "yes" accepts all recommendations.

## 4. Carry out
1. `python -I <skill>/scripts/migrate.py <project> <table.csv>` is a dry run. When it is clean, add
   `--apply --backup <new folder outside> --remove-originals`. A project that contains this skill is
   moved with a copy of the script outside.
2. Split and merge the texts; write `AGENTS.md`, `docs/status.md` and pointer files from the templates.
3. Correct references to everything that moved, in every kind of file: text, scripts, data, agent
   folders, scheduled jobs. Search again until nothing old is found.

## 5. Check
- `check_structure` reports no errors; scripts and tests of the project still run.
- The audit finds nothing that was not there before ([audit.md](audit.md)); compare with the
  original that no fact was lost.
- Offer `install_hook`. Write into the status what is left to do and where the backup is.
- `review.py <project> --done`; add `docs/audit-log.md` to "Where things belong".
