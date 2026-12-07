# Procedures

For a task that has happened twice or will surely recur. [Template](../templates/procedure.md).

- **Inputs** are exact paths, with what is used from them, plus "Do not load:" for files that look
  relevant but are not. Rules and data are not repeated in the procedure.
- **Steps** are short and numbered; commands are written out, run from the project folder.
- **Outputs** are exact paths. Results of a run never go into `docs/`.
- **Check** is exactly one that passes or fails: a script, a comparison with a stated target, the
  approval of a named person. "Review the result" is not a check. If it fails, stop and note it in
  the status.

A step that never needs a decision becomes a script. An error that happens twice gets a check.
