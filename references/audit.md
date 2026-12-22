# Audit and maintenance

## Audit
Changes nothing.

1. **Script.** `python -I <skill>/scripts/check_structure.py <project>`. Every error is a finding;
   judge each warning. If files have other names, see the options at the top of the script.
2. **Reading.** Read `AGENTS.md`, the status and everything in `docs/`. What is in
   `docs/decisions.md` is settled. Look for:
   - contradictions, outdated statements, the same fact in two places, also in scripts, data,
     agent memory, commands and skills;
   - open items that are done, or that appear anywhere but in the status;
   - planned things described as if they were real;
   - files that mix topics, or topics without a home;
   - rules that nobody needs any more.
3. **Walk test.** As a stranger who has only read `AGENTS.md` and the files it lists: What is the
   project for? What is the state and the next step? What must never be done? Where would a given
   new fact belong? Each question that needs more than one further file is a finding.

Report, most severe first:

| Severity | File | Finding | Proposed fix |
|---|---|---|---|

Files that look like secrets are named, never opened or printed.

## Maintenance
1. Run `python -I <skill>/scripts/audit_log.py <project>` instead of the check. It shows which
   findings are new and which have returned.
2. Do the audit by reading. Nobody sees their own contradictions: if the agent can start a
   session or subagent without this conversation, let that one read, and tell it only step 2.
3. Show the user the findings with proposed fixes and wait for approval.
4. Fix the cause, not only the case. A finding marked RETURNED was fixed before and the fix did
   not hold: choose a stronger one (one home instead of two, a check), never the same again.
5. Findings by reading that could come back get a line in `docs/audit-log.md` (source `reading`).
   What the user wants to keep as it is goes into `docs/decisions.md`; for a finding of the script
   as `finding: <its text>` in backticks, with the reason and "user" in the column "By".
6. Run `audit_log` again, then `review.py <project> --done`, and update the status.
7. Was the skill itself wrong or in the way? [SKILL.md](../SKILL.md), "Findings about this skill".
