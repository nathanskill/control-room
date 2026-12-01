<!--
Prompts for scheduled runs. A scheduled run starts with no memory and nobody watching.
So: say what to read, give one command per step, say when to stay silent, and say where
the result goes. Pin a cheap model for mechanical ones. Every command a task needs must
already be on the allow-list, or the run will sit on a permission prompt.
-->

# 1. Dispatcher round: heartbeats and relay sweep (session timer, every 2 hours)

```
Round check. Do exactly this, then stop.

1. Run: python3 tools/heartbeat_check.py check hub/timers.json
   - Exit 0: go to step 2.
   - Exit 1: for each line marked "!!":
       stale or missing heartbeat -> send that session one message: "Your round has
         stopped. Check your timer, re-create it if needed, run one round now."
       expiring or expired timer  -> send its owner one message: "Re-create your timer
         and update your line in hub/timers.json."
     One message per session, however many lines it has.
2. Run: python3 tools/relay_check.py list hub/outbox
   - For each pending note: deliver it to the recipient named in it, word for word, then
     run: python3 tools/relay_check.py mark <file> <line> --by dispatcher
   - A note you cannot deliver (unknown recipient, unclear action): leave it unmarked and
     add one line under it saying why.
3. Do not report to the owner unless a session is still silent after your message from
   the previous round. Then push one line: [TODAY] <session> has been silent since <time>.
4. If you re-created your own timer, update your line in hub/timers.json.
```

# 2. Keep-alive (durable task, twice a day, cheap model)

```
You are a scheduled run with no memory. Send the dispatcher session one message:

"Keep-alive. (1) Confirm your round-check timer exists; re-create it if not. (2) Run
python3 tools/heartbeat_check.py check hub/timers.json --warn-days 2 and have each owner
re-create anything expiring. Update hub/timers.json."

Then stop. Do not do the check yourself. Do not write a report.
```

# 3. Desk round (session timer, hourly during working hours)

```
Inbox round.

1. Read hub/AGENTS.md "Authorization" if you have not this session.
2. Open the support inbox. For each unanswered thread:
   - mechanical question (install, activation, expiry, error text): answer from
     `kb/`, record it in `ledgers/support.md`.
   - price, refund, complaint, partnership: write a draft to `drafts/<thread>.md` and
     push the owner: [TODAY] draft ready, <one line>. Do not send it.
   - wants to pay: push the owner now: [NOW] <who>, <what>, <where to reply>.
3. Last step, always:
   python3 tools/heartbeat_check.py beat hub/heartbeats/licence-desk "<threads seen>, <drafts pushed>"
4. Nothing to do is a valid round. Write the heartbeat anyway. Send no message.
```

# 4. Morning list for the owner (durable task, daily)

```
You are a scheduled run with no memory.

1. Read hub/decisions.md. Take only entries marked "must" that are due today or overdue.
2. Pick at most three. If there are more, take the ones with money or a deadline.
3. Push one message:
   [TODAY] 1. <item>: <what happens if not done>.  2. ...  3. ...
   If there are none, push nothing.
4. Do not add advice, context or a summary of yesterday.
```
