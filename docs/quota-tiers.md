# Quota tiers

## The problem

Subscriptions come with a weekly budget. Dozens of sessions on the strongest model at
the highest reasoning level will spend it by midweek, and then everything stops at once,
including the session that answers customers.

The first instinct is to blame the scheduled jobs, because there are many of them. That
was wrong.

## Where the quota actually goes

I looked at a week of usage per session before changing anything. Three findings:

1. **A handful of long-lived sessions used most of it.** The cause was the same in each:
   a huge context. Every call re-reads the whole conversation, so a session that has
   been open for days pays for its entire history on every turn.
2. **All scheduled tasks together were a rounding error.** They start fresh, do one thing
   and stop.
3. **For a session on duty, cost is set by how often it patrols**, not by which model it
   runs. A desk session on frequent rounds is a large slice of the total by call count
   alone.

So the levers, in order of effect: shorter contexts, fewer rounds, then model choice.

## What I do

**Assign each session a tier by what a mistake would cost.** Names here are generic;
map them to whatever your vendor sells.

| Tier | Sessions |
|---|---|
| Strongest model, medium reasoning | Anything where an error costs money or touches production: payments, the licence server, live operations. Also the dispatcher, because its mistakes fan out. |
| Mid model, high reasoning | Building sites and writing code. |
| Mid model, medium reasoning | Drafting, tidying, research, the desk session. |
| Cheap model | Mechanical scheduled tasks (patrol, forward, wake another session) and idle sessions kept only for their history. |
| A *different* model, highest reasoning | Final acceptance before release. Not because it is smarter, but because it did not write the thing it is checking. |

**Keep contexts short.**

- Set auto-compaction well below the maximum context size. This was the single largest
  saving. Note that in my tool it is one global number, and it only applies to a session
  after that session's process restarts, so old sessions keep running the old way until
  then.
- Finish one thing, write the receipt, stop. Read the section you need, not the file.
  Filter large output before it enters the conversation.

**Do not use an agent for what a shell script can do.** A check that is "run this command
and compare a number" is a cron job that wakes an agent only on failure.

**Patrol less often.** Lengthening the interval between a desk session's rounds cuts its
cost directly. The price is slower replies, so the interval is the owner's decision, not
the session's.

**Two modes, one switch.** A table lists every session and scheduled task with its tier
in "normal" and in "saving" mode. One script applies a mode. Saving mode leaves the
sessions that touch production where they are, drops everything else a step, and lowers
the compaction threshold.

**Sessions may ask for more.** A session on a low tier that meets a hard problem writes
one line, "this needs a higher tier", and the dispatcher changes it. It does not push on
and produce something plausible.

**Helpers have tiers too.** Work handed to a second vendor's agent goes through one
script with a `--tier` flag: hard (reviews of money and auth paths, large refactors),
normal (everyday code, the default), light (copy edits, small scripts), bulk (classify,
extract, convert), vision (look at a screenshot). Unsure: use normal, and re-send one
tier up if the result is clearly shallow.

## What went wrong

- **Everything on the strongest model.** The weekly budget runs out early, and sessions
  on duty stop along with everything else. Look at usage per session before cutting
  anything: the answer was contexts first, not scheduled tasks.
- **A burst on the top helper tier.** With quota about to expire, I tried to use it up
  fast: several jobs in parallel on the most expensive setting, which also spawns its own
  sub-agents. A visible share of the week went in a few minutes and none of the jobs
  produced a usable result. That tier is now for one hard problem at a time.
- **A switch can stop halfway.** Setting dozens of sessions takes a while and can be
  interrupted. So the switch script is a full reset from the table, not a delta: running
  it twice gives the same result. It marks the switch as unfinished until every
  session has been set, and a status command says so.
- **Manual tweaks that vanish.** Someone bumps one session by hand; the next mode switch
  puts it back. Lasting changes go into the table, and the script lists scheduled tasks
  that are in neither the table nor pinned to a model, so new ones do not drift.
- **Model names in forty places.** When a new model version arrives, there should be one
  line to edit. Tiers in the table are names; the mapping from name to model id lives in
  one place.
- **The dispatcher cannot change its own model.** Only the human can, from the menu.
  Worth knowing before you write an instruction that assumes otherwise.
- **Saving mode changes the default.** New sessions and unpinned scheduled tasks inherit
  the global default, so in saving mode they silently run low. Fine, as long as you
  remember to switch back.

## Copy this

```markdown
## Tiers and quota

- Your tier is set in `tiers.json`. Do not change your own model or reasoning level.
- If a task is beyond your tier (production, release, a promise to a customer), write
  "this needs a higher tier" in one line and stop. The dispatcher will adjust.
- Most of the cost is context. Finish one thing, write the receipt, stop. Read only the
  section you need. Filter long output before printing it.
- Cross-session messages cost both sides. Receipts go in files.
- A check that a shell script can do is not a job for you. Propose the script.
- Acceptance before release is done by `final-check`, which runs a different model on
  purpose.
```

A minimal tier table:

```json
{
  "tiers": {
    "critical": {"model": "<strongest>", "effort": "medium"},
    "build":    {"model": "<mid>",       "effort": "high"},
    "desk":     {"model": "<mid>",       "effort": "medium"},
    "chore":    {"model": "<cheap>",     "effort": "medium"},
    "accept":   {"model": "<other>",     "effort": "max"}
  },
  "sessions": {
    "dispatcher":      {"normal": "critical", "saving": "critical"},
    "licence-server":  {"normal": "critical", "saving": "critical"},
    "storefront":      {"normal": "build",    "saving": "desk"},
    "licence-desk":    {"normal": "desk",     "saving": "chore"},
    "final-check":     {"normal": "accept",   "saving": "build"}
  }
}
```
