# Relay via files

## The problem

Sessions need to tell each other things. The tool I use lets one session send a message
to another, and at first that looked like the whole answer.

It is not, for two reasons.

**There is a cap.** While the human has not typed in a session, that session can send
only a limited number of messages to other sessions. After that, sends fail until the
human types something there. The cap exists for a good reason (it stops agents from
driving each other in a loop with nobody watching), and I could not find a setting to
change it. A busy session hits it on exactly the days when I am not around.

**Messages are a bad record.** A message lands in the receiving session's conversation
and is compacted away later. Nobody else can see it. Two days on, "did the content
session ever tell support about the price change?" has no answer.

## What I do

1. **Receipts are not messages.** "Done", "sent", "got it", "nothing from my side" go into
   a file: the receipt, the ledger, the board. Never into a message. This alone removed
   most of the traffic.
2. **One message per recipient.** If three things are for the same session, they go in
   one message.
3. **Only send what the receiver has to act on.** Background goes in a file; the message
   says where.
4. **When the cap is hit, write a relay note.** The session writes
   `outbox/<date>_<from>_to_<recipient>.md`, one `##` section per item, each saying who
   it is for and exactly what to say or do ([template](../templates/relay-note.md)).
5. **The dispatcher sweeps the outbox on a timer**, delivers each note, and writes
   `Relayed HH:MM` under it. The human is in the dispatcher session often, so its own
   cap resets often.
6. **Only real urgency goes to the human.** A customer is waiting or money is involved:
   one push message that says "type anything in the `<name>` session, its messages are
   stuck". Everything else waits for the sweep.

[`tools/relay_check.py`](../tools/relay_check.py) lists notes with no mark, oldest first:

```
$ python3 tools/relay_check.py list hub/outbox
hub/outbox/2026-01-09_content_to_licence-desk.md:11  [3h20m]  to=licence-desk  2. Price page changed
1 pending
```

## What went wrong

- **Hitting the cap in the middle of customer work.** The content session had corrections
  for the support desk, the cap was reached, and the sends just failed. Nothing in its
  instructions said what to do next. The outbox rule was written that day.
- **No counter.** The tempting fix is for each session to count its sends and switch to
  files before the cap. Sessions cannot count reliably; the number is lost at the next
  context compaction. So there is no counter. A failed send is the signal, and the
  instruction says what to do when it happens.
- **Writing a note is not delivery.** A session that has written the note feels finished.
  The note is finished when it carries a mark with a time. That is why the sweep is on a
  timer and not on anyone's memory, and why there is a checker.
- **Notes that need the conversation.** "Tell support about the thing we discussed" is
  useless to a dispatcher that was not there. A note must stand alone: recipient, the
  exact words or the exact action, and the file to read if there is one.
- **Guesses forwarded as facts.** A half-formed theory about a customer's problem, passed
  along, reads like a finding by the time it reaches the customer. Notes separate "say
  this" (in a code block, ready to paste) from "context, do not forward", and theories
  stay with the session that has them until they are checked.
- **Quoted text.** Notes quote things: earlier notes, text to paste. The checker ignores
  headings and marks inside code fences, so quoted material goes in a fence.

## Copy this

Paste into the entry file:

```markdown
## Messages between sessions

- Do not send receipts as messages. "Done / sent / received" goes in the receipt file or
  the ledger.
- Combine everything for one session into one message. Send only what the receiver must
  act on.
- If a send fails because of the message cap, do not retry. Write the note to
  `outbox/<date>_<you>_to_<recipient>.md` (templates/relay-note.md). The dispatcher
  delivers the outbox every hour and marks each note `Relayed HH:MM`.
- Urgent only (a customer is waiting, or money): push the owner one line asking them to
  type anything in your session.
- Do not keep a count of your messages. You will lose it.
```
