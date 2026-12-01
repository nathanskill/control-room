# control-room

**How one person runs dozens of long-lived AI coding-agent sessions as the staff of a small company: one dispatcher, files instead of chat, receipts instead of trust.**

[中文说明](README.zh-CN.md)

This is a handbook, a set of templates and two small scripts. It is not a framework and
there is nothing to install. Everything here works with any agent tool that gives you
long-lived sessions, a per-directory instruction file (`AGENTS.md`, `CLAUDE.md` or
similar) and some way to schedule a prompt.

## Why

One agent session is easy. You talk to it, it does the thing, you look at the result.

Dozens are different. Each session knows only its own conversation. They forget on
compaction. They report success in the same confident tone whether the work landed or
not. They all want your attention, and you are the only shared memory between them.
After a few weeks the limit is not the model. It is you: relaying messages between
sessions, re-explaining rules, and finding out on Thursday that Tuesday's "deployed" meant
"committed".

The setup described here moves that load off the human and into plain files:

- **One session dispatches. It does not do the work.** Everything enters through it.
- **Long-lived project sessions each own one area** and keep their context for it.
- **Sessions talk through files, not messages.** Orders, receipts and relay notes live on
  disk, where the next session (and you) can read them.
- **Nothing counts as done without evidence**, and "changed", "tested", "deployed" and
  "it actually happened" are four different claims.
- **Standing grants replace per-action approval** for routine work. A short list of things
  always needs the human, in the moment.
- **Model and reasoning tiers are assigned per session**, by what a mistake would cost.
- **Scheduled prompts keep it alive**: heartbeats, relay sweeps, timer renewal.
- **Reports to the human are three sentences**: conclusion, reason, what you need from them.

## The shape

```
                         you  (decide, pay, sign in, speak as yourself)
                          |
                          |  one channel in, one channel out
                          v
                  +----------------+        scheduled prompts
                  |   dispatcher   | <----- (heartbeat check, relay sweep,
                  |  orders, checks|         timer keep-alive, morning brief)
                  |  and summaries |
                  +----------------+
                    |      |      |
          work orders      |      relay notes it delivers
                    v      v      v
        +-----------+ +-----------+ +-----------+ +---------------+
        | storefront| | licence   | |   ops     | | screen        |
        | session   | | desk      | | session   | | operator      |
        +-----------+ +-----------+ +-----------+ +---------------+
              |             |             |               |
              +------+------+------+------+-------+-------+
                     v             v              v
                 receipts/      outbox/       heartbeats/      <- plain files in one
                 board.md     decisions.md    timers.json         shared "hub" folder
```

The names are from the running example in the docs: a small shop that sells software
licences online. Yours will differ. The shape is the point.

## The patterns

Each page is short: the problem, what to do, what goes wrong, and a template
to copy.

| Pattern | One line |
|---|---|
| [Dispatcher only](docs/dispatcher-only.md) | The session you talk to hands work out, checks it and sums up. It does not do the work itself. |
| [Entry file](docs/entry-file.md) | One small file every session reads first. Pointers and rules, never data. |
| [Relay via files](docs/relay-via-files.md) | Cross-session messages are capped and lossy. Write the note to an outbox; the dispatcher delivers it. |
| [Receipts](docs/receipts.md) | Every finished order leaves a file that says what was done, what was not, and what was not checked. |
| [Evidence discipline](docs/evidence-discipline.md) | Changed ≠ tested ≠ deployed ≠ happened. Say which one you mean. |
| [Authorization tiers](docs/authorization-tiers.md) | Standing grants, ask-every-time, and hard limits, each written down with a date. |
| [Quota tiers](docs/quota-tiers.md) | Which model and reasoning level each session gets, and where the quota really goes. |
| [Heartbeats and timers](docs/heartbeat-cron.md) | Sessions on duty prove they are alive. Timers that expire get renewed before they do. |
| [Reporting format](docs/reporting-format.md) | Conclusion, one sentence of reason, what the human has to do. Nothing else. |

## Who this is for

- You run several agent sessions for days or weeks, not one for an afternoon.
- The work is real operations: websites, deploys, support replies, scheduled chores. Not
  only code in one repository.
- You are the only human, or one of very few, and your attention is the scarce thing.

It is probably not for you if you run one session at a time, or if you want an
orchestration library with an API. This is closer to an operations manual for a very
small office whose staff happen to be agent sessions.

## Start with three sessions

Do not start with twenty. Three is enough to feel every problem this handbook is about.

1. **Make the hub.** One folder that all sessions can read and write:

   ```
   hub/
     AGENTS.md        entry file: pointers, red lines, grants   (templates/AGENTS.md)
     board.md         one row per line of work, latest status   (templates/board.md)
     decisions.md     things waiting for you
     orders/          work orders                               (templates/work-order.md)
     receipts/        one file per finished order               (templates/receipt.md)
     outbox/          relay notes waiting for the dispatcher    (templates/relay-note.md)
     heartbeats/      one file per session on duty
     timers.json      heartbeat limits and timer expiry dates   (examples/hub/timers.json)
   ```

2. **Open the dispatcher** in the hub folder. Give it the top model you have. Its
   instructions: read `AGENTS.md`, then `board.md`, then `decisions.md`; hand work to
   the session that owns it; check receipts; report to you in three sentences.

3. **Open one project session** in the repository it owns (say, the storefront). Its own
   instruction file points back at the hub entry file and adds only what is specific to
   that repository.

4. **Open one desk session** for a recurring duty (say, answering support mail). Give it
   a timer and have it write a heartbeat at the end of every round.

5. **Send the first work order through the dispatcher**, not directly. Read the receipt.
   If the receipt says "deployed", ask what was actually observed. This is the habit that
   matters most.

6. **Add two scheduled prompts** to the dispatcher: a relay sweep and a heartbeat check
   (`templates/scheduled-task-prompt.md`).

Add a fourth session when one topic keeps filling the dispatcher's context with detail
it does not need. That is the signal, not the number of projects on your list.

## Tools

Two scripts, standard library only, Python 3.9 or newer.

```sh
python3 tools/relay_check.py list examples/hub/outbox
python3 tools/heartbeat_check.py check examples/hub/timers.json --now 2026-01-10T12:00
```

- `tools/relay_check.py` lists relay notes that have no `Relayed HH:MM` mark, oldest
  first, and can add the mark. Exit code 1 when something is pending, so a scheduled
  prompt or a plain cron job can branch on it.
- `tools/heartbeat_check.py` reads a small register and reports sessions whose heartbeat
  is too old and timers that have expired or will within a few days. It knows about quiet
  hours.

Tests: `python3 -m unittest discover -s tests -v`.

Related tools: [jobgate](https://github.com/nathanskill/jobgate), a machine-wide queue so
many agents do not start heavy jobs at once, and
[blinddrop](https://github.com/nathanskill/blinddrop), for handing an agent a secret
without it seeing the value.

## What this is not

- **Not vendor documentation.** Limits such as "how many messages a session may send to
  other sessions" or "how long a session timer lives" are things I ran into with the
  tools and versions I use. Yours may differ or may have changed. The patterns are written
  so that they still hold when the exact numbers do not.
- **Not a safety system.** Authorization tiers written in a text file are instructions,
  not enforcement. Use your tool's permission settings for anything that must not happen.
- **Not measured.** I have no benchmark that says this is the best arrangement. It is the
  one I ended up with after the simpler ones broke.

## Where it came from

I run dozens of long-lived coding-agent sessions on one machine. The rules here are the
ones that were still standing after the simpler arrangements broke. The examples are
written around a made-up shop, and where a page says a case is illustrative, it is.

## License

Apache-2.0. See [LICENSE](LICENSE).
