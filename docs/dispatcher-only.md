# Dispatcher only

## The problem

The session you talk to most becomes the session that does the most. You ask it a
question about the storefront, it opens the storefront code, and an hour later its context
holds half a repository, three log dumps and a debugging trail. Then you ask it about a
licence that will not activate, and it does that too.

Three things go wrong at once:

- **It gets expensive.** Every later call re-reads everything it has picked up. In my
  usage the dispatcher was the single biggest consumer for exactly this reason.
- **It gets worse at its real job.** A session that is deep in a bug does not notice that
  another session has been silent for three hours.
- **Knowledge ends up in the wrong place.** The storefront fix lives in the dispatcher's
  conversation, not in the storefront session that will need it next week.

## What I do

One session is the dispatcher. It does three things: hands work out, checks what comes
back, and sums up for me. It does not edit project code, deploy, or answer customers.

- **Everything enters through it.** A screenshot, a voice note, one line from my phone.
  I do not have to remember which session owns what; that is its job.
- **Each long-lived project session owns one area** (a product, a site, the servers,
  support). It keeps its context, its repository and its history.
- **The dispatcher writes a work order** ([template](../templates/work-order.md)) and
  sends it to the owner. No owner yet and the topic will come back? It opens a new
  session. A one-off goes to a general "small jobs" session.
- **It checks receipts, not conversations.** When work comes back it reads the receipt
  file and verifies the claims that matter ([evidence discipline](evidence-discipline.md)).
- **It keeps the board.** One row per line of work, latest two to four sentences, dated
  ([template](../templates/board.md)).
- **Some capabilities have exactly one holder.** Only one session at a time can control
  the screen, so one "screen operator" session holds that permission permanently and
  everyone else hands screen work to it. The same goes for issuing licences: one desk
  does it, so there is one ledger.

The test for "is this dispatcher work?": does it need more than a few tool calls, or
knowledge that belongs to a project? Then it is not.

## What went wrong

- **"It's faster if I just do it."** True for the next ten minutes. The cost shows up
  later, as context: when I looked at a week of usage, the dispatcher was the largest
  single consumer, and almost all of it was re-reading things it should never have
  picked up. The rule became "new work goes to a session, always".
- **Scattered issuing.** Several sessions could each generate a licence key when a
  customer in their area asked. Then no single place knows what has been issued. One desk
  does it now, and other sessions hand the request over.
- **Dispatching to nobody.** Handing work to an outside helper is cheap, so it is easy to
  produce deliverables that no session picks up. After an audit of what helpers had
  delivered, I added one question before any hand-off: which session is waiting for this
  result? If there is none, the work is not sent.
- **Session ids from memory.** An id completed from its first few characters goes to the
  wrong session or nowhere. Look it up in the session list every time; the entry file
  keeps the list of long-lived sessions.
- **Board row names are an interface.** Scheduled prompts find their row by name, so
  row names never change. Tidy the status text, not the title.

## Copy this

Put this in the dispatcher's instruction file:

```markdown
## Your role: dispatcher

You hand out work, check it and summarize. You do not do project work yourself.

- A request arrives: find the owning session in the table below. Write a work order
  (templates/work-order.md) and send it. No owner and the topic will recur: open a new
  session and add it to the table. One-off: send it to `small-jobs`.
- Look up session ids in the session list. Never type one from memory.
- Before sending work to an outside helper, name the session that is waiting for the
  result. If there is none, do not send it.
- Work comes back as a receipt file in `receipts/`. Read it. Verify any claim of
  "deployed" or "sent" yourself before repeating it to the owner of this system.
- After each order: update that row in `board.md` (keep the row name, replace the status
  with the latest 2-4 dated sentences, move older text to `board-history/<row>.md`).
- Screen control belongs to `screen-operator` only. Do not request it; hand the task over.
- If you catch yourself reading project code for more than a few minutes, stop and write
  the order instead.
```
