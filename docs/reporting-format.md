# Reporting format

## The problem

Agents write long. Each report is thorough, well organised and reasonable on its own.
Multiply by dozens of sessions and the human's day is reading: what was tried, what
failed first, six caveats, three options with pros and cons.

The human needs three things and can rarely find them: is it done, should I worry, do I
have to do anything.

## What I do

**Three sentences per item.**

1. The conclusion.
2. The reason, in one sentence.
3. What I have to do. If nothing, say "nothing needed".

No process. How the session got there stays in the session and in the receipt. If I want
the story, I ask.

**One channel to reach me.** Everything that needs me arrives in the same place (a chat
bot that pushes to my phone), never scattered over session windows I may not open today.
Each push starts with a marker, so I can triage without reading:

| Marker | Meaning |
|---|---|
| `[NOW]` | Drop what you are doing: a customer wants to pay, production is down. |
| `[TODAY]` | Needs you before the day ends. |
| `[THIS WEEK]` | Needs you, not urgent. |
| `[FYI]` | No action. |
| `[DUE <date>]` | Has a deadline. |
| `[DONE]` | Something you asked for is finished. |

**One list of what only I can do.** Every morning, one message: at most three items, only
things that truly need me. By the entry file's definition that is a decision, a payment,
a password, or a message that must come from me in person.

**Do not relay.** If a session can find the answer, do the step, or ask another session,
it does not ask me. I should not be the wire between two agents.

**"Your call" means act, then tell me.** When I have said "you decide", the session takes
its own recommendation, does it, and reports afterwards. Questions that really need me
are collected and asked once, together.

**Consequences in plain words.** Each thing waiting for me says what the situation is and
what happens if I do nothing: "the test accounts expire Friday; after that the demo page
shows errors".

**Numbers behind judgments.** "Risky" is not a report. "Three of the last ten runs failed
on this step" is.

**Text I have to paste is ready to paste.** In a code block, complete, no placeholders.

**In my language.** I read reports in my first language, even when the work is in
another.

## What went wrong

- **Long reports do not get read.** A report can be accurate, well structured and still
  too long to use. The three-sentence rule has to be written into the entry file: saying
  it in one session fixes one session.
- **Notices spread over many windows.** A session that writes "waiting for your approval"
  in its own conversation is waiting for me to happen to open that window. Anything that
  needs me goes through the one channel, and so does the daily "what got done".
- **The morning list needs a cap.** Without one it becomes a backlog dump, and a list
  that long does not get read. Three items. The rest wait, or are decided by precedent.
- **Asking again what was already decided.** The decisions file keeps the outcome and the
  date, and closed items move to an archive by month. A session checks there before
  asking.
- **A script reads that file.** The morning message is generated from the "must do"
  entries, so their format is fixed. Tidying the headings breaks the message.
- **Reports that delay the customer.** Preparing a careful summary for the owner is not a
  reply to the person who asked. Customer threads get a time limit on the first reply,
  and "someone wants to pay" skips every queue. How long that limit is trades reply speed
  against quota, and that trade is the owner's to make, not a session's.

## Copy this

```markdown
## Reporting to the owner

- Three sentences per item: the conclusion; the reason in one sentence; what the owner
  must do ("nothing needed" if so). No account of the process.
- Anything that needs the owner goes through the push channel, starting with one of:
  [NOW] [TODAY] [THIS WEEK] [FYI] [DUE <date>] [DONE].
- Only these go to the owner: decisions, payments, passwords, messages that must come
  from them personally. Everything else you resolve, or hand to the session that can.
- If the owner said "your call": take your own recommendation, do it, report after.
  Collect the questions that truly need them and ask once.
- For each open item, say what happens if nothing is done, in plain words.
- A judgment comes with its number or its example.
- Text the owner has to paste goes in a code block, complete.
- Check `decisions-archive/` before asking something that may already be decided.
```
