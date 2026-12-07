# <project-name>

<One sentence: what this project is for.>
Language: <only if the content is not English; otherwise delete this line>

Read at the start of every session:
@docs/status.md

## Hard rules
- <What no session may miss, one to three lines each. Delete the section if there is nothing.>

## Where things belong
Every fact, rule and piece of logic has one home. Before writing something down, find its topic
here, put it there and replace what it outdates. Other files refer to it, scripts read it from
there. New topic: new file, new line.

| Topic | Home |
|---|---|
| state, open items, next steps | `docs/status.md` |
| rejected or deferred ideas and why; read before proposing something | `docs/decisions.md` |
| <topic> | `docs/<topic>.md` |
| <scripts, data, results> | `<folder>/` |

## Before you finish
- What your answer leaves open, assumes or asks of the user is also in `docs/status.md`; what is
  done is gone from there.
- You have searched the whole project for every value you changed, and nothing old is left.
- What is only planned is marked as planned.
