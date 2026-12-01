# Receipts

## The problem

A session finishes an order and says so in its conversation. The dispatcher was not
there. Neither were you. Later the conversation is compacted and the detail is gone:
which commit, which command verified it, what was skipped.

What reaches you is a summary of a summary, and each handoff rounds "mostly" up to "yes".

## What I do

Every order ends with a receipt file. Not a message; a file in `receipts/`, named after
the order.

A receipt has six short parts ([template](../templates/receipt.md)):

1. **What was asked**, in one line, so the receipt stands alone.
2. **What was done**, with identifiers: commit, deploy id, file paths, message ids.
3. **Evidence level for each claim**: changed, tested, deployed, or observed in the real
   world, and the command or observation behind it.
4. **What was not done**, and why.
5. **What was not verified.** This is the part that makes a receipt worth reading.
6. **What the human has to do**, if anything. Usually nothing.

The dispatcher then writes a short acceptance record
([template](../templates/acceptance-record.md)): which claims it checked itself, how,
and whether it accepts the order. Acceptance is done at a different reasoning tier, and
where possible by a different model, from the one that did the work.

For work handed to an outside helper (a second vendor's coding agent run from a script),
the receipt is a folder the script creates: the prompt as sent, the result, the run log,
the diff, and a small metadata file with who asked, which tier, when, and the exit code.
The helper's own account of what it did is input to acceptance, not a substitute for it.

## What went wrong

- **Self-reports are not facts.** A helper's own account of what it did earlier sits in a
  separate folder, labelled "not checked line by line". It does not go onto the board
  until someone has verified the claims that matter.
- **The missing "not verified" section.** When it is optional, sessions leave it out and
  everything reads as fine. It is required. "Nothing" is an allowed answer, but the
  session has to write it.
- **"Tests pass" is not an exit code.** A sentence in a summary is easy to write. The
  dispatch script records the real exit code in the metadata file, and the rule for
  pushing is "the full run exited 0", not "the summary says it passed".
- **Work done on the wrong copy.** A helper was given a clean copy of a repository and did
  a good job on it. Production was running a local branch with changes that were not in
  that copy. The order was sent back. Before making a copy for a helper, check what is
  actually live.
- **No sender on the order.** Without it, a finished job belongs to nobody and there is
  no one to chase. Every order carries a `from`; the status view and any follow-up depend
  on it.
- **Receipts as stories.** The one line that matters gets buried in the account of how the
  session got there. A receipt is a form, one screen long.

## Copy this

```markdown
## When you finish an order

Write `receipts/<order-id>.md` using templates/receipt.md. Do not send a message that says
you are done; the dispatcher reads the folder.

- Give identifiers (commit, deploy id, path, message id), not adjectives.
- For every claim, say which level it is: changed / tested / deployed / observed.
- The "Not verified" section is required. Write "nothing" only if that is true.
- Keep it under one screen. The story of how you got there stays in your session.
```
