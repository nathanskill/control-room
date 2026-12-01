# Entry file

## The problem

Every new session starts from zero. It needs to know what exists, what it may do, and
where the truth lives. The obvious answer is one big instruction file with everything in
it. That file grows every day, every session loads all of it on every turn, and within a
month it contradicts itself.

## What I do

One entry file at the root of the hub. Every session, whatever tool it runs in, starts
there. It holds only three kinds of thing:

1. **Pointers.** For each project: where it runs, which checkout is authoritative, and
   which stale copies not to touch. One table row each.
2. **Rules.** Red lines, authorization tiers, how to write back.
3. **A reading order that tells the session when to stop.** "Read this file, then the
   board, then the decisions list, then only the one row that matches your task."

Everything else is somewhere else and the entry file says where:

- Current status is on the board, not here.
- Deploy history is in a per-project log, not here.
- Business data stays in its own store. The hub never copies it.
- Old versions of rules go to a dated history file.

I keep a hard size limit on the entry file and treat hitting it as a reason to move
something out, not to raise the limit.

## What went wrong

- **The file became a changelog.** Every deploy added a line "so the next session knows":
  commit, deploy id, rollback id. The rules got buried under history. Those lines moved
  to `projects/<name>/deploy-log.md`, and the table kept only "where is the authoritative
  code".
- **Stale checkouts.** The same project existed in several folders, and the one with the
  obvious name was the oldest. A session that starts there does careful work on the wrong
  base. The table has a "do not use" column, and the rule is: start every change from a
  fresh checkout of the remote main branch, run `git status` first, and never touch
  someone else's uncommitted changes.
- **Rules without dates.** When two lines disagree, a session cannot tell which is newer.
  Every rule that came from me carries its date and, where it helps, my own words. A rule
  that overrides an earlier one says so on the spot.
- **"Read everything first."** The operations folder is large. A session that loads all of
  it has spent its context before it starts. The reading order ends with "then stop", and
  says in so many words not to pour the whole data store or old conversations into
  context.
- **Outdated files that look current.** Old status files sit next to live ones. The entry
  file lists which files count; anything else is history.

## Copy this

See [`templates/AGENTS.md`](../templates/AGENTS.md) for the full skeleton. The part that
does the most work is the project index:

```markdown
| Project | Live at | Authoritative code | Do not use |
|---|---|---|---|
| Storefront | shop.example.com | `~/work/storefront`, push to main deploys | `~/old/storefront-copy` |
| Licence server | licence.example.com | `~/work/licence-server`, deploy with `make release` | editing on the server |
| Support desk | n/a | session `licence-desk`; ledger at `hub/ledgers/licences.md` | issuing keys from other sessions |
```
