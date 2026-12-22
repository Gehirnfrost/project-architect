# Regular review

How a project keeps improving without anyone having to think of it. A script without a model decides
whether a review is due ([review.py](../scripts/review.py), rules at its top); only then an agent
reads, and only what has changed. The user decides about every fix.

It is switched on once per machine, with the user's consent: `install_review` for Claude Code. For
other agents, or by hand: `python -I <skill>/scripts/review.py <project>`.

## When a review is due
Reported by the hook, the user has agreed to the agent; otherwise ask first. The user's request comes
first; the review runs beside it and never delays the answer.

1. `python -I <skill>/scripts/review.py <project> --start`, so that no second session begins one. If
   this created `docs/audit-log.md`, add it to "Where things belong".
2. Start **one** agent in the background: `project-reviewer`, or a subagent with the text of
   [project-reviewer.md](../agents/project-reviewer.md). Give it the folder, the list of changed
   files (or "all" at the first review) and the path of [audit.md](audit.md). Nothing about this
   conversation: it has to read like a stranger.
3. Check every finding at the place named before you believe it. What you cannot confirm is dropped.
   If nothing is left, one sentence to the user is enough.
4. Show the rest at the end of an answer, most severe first, each with the fix you propose. What the
   user does not decide now goes into the status, under "Questions for the user".

## After the user's decision
- Accepted: fix and record as in [audit.md](audit.md), "Maintenance", steps 4 to 6, then
  `review.py <project> --done`.
- Rejected: only if it would come up again, a line in `docs/decisions.md` with the reason.
- The line `Schema:`, or if the skill itself was in the way: [SKILL.md](../SKILL.md), "Findings about
  this skill".

One agent per review, no second opinion, no repetition because the first one found little.
