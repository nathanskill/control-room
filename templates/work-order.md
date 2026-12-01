<!-- Save as orders/<id>.md. One order, one outcome. If you need "and also", write two. -->
# Order <id>: <short title>

- **From:** <session that is asking, and will read the result>
- **To:** <session that owns this area>
- **Date:** <YYYY-MM-DD HH:MM>
- **Tier needed:** <default / "needs a higher tier because ...">

## Goal
<One or two sentences. What should be true when this is done, in terms the owner of the
business would recognise.>

## Context
<Only what the receiver cannot find itself. Point to files instead of pasting them.>
- Read: `<path>`, `<path>`
- Do not read: `<path>`

## Allowed
- <e.g. change code in `<repository>`, push, deploy>
- <e.g. read-only on `<production system>`>

## Not allowed
- <e.g. no messages to customers; no changes to prices; no schema changes>

## Done means
- [ ] <a check with a command or an observation, e.g. "full test run exits 0">
- [ ] <"live version id equals the commit">
- [ ] <"one real path driven from outside: place a test order and see it in the ledger">

## Deliver
Write `receipts/<id>.md` (templates/receipt.md). Do not send a message to say you are done.

## If blocked
Stop and write in the receipt what blocks you and what you would need. Do not widen the
scope to get around it.
