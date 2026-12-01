# Heartbeats and timers

## The problem

A session that is supposed to sweep the support inbox every hour will, sooner or later,
stop. It does not crash. It just does not start its next round. Reasons I have seen:

- its timer expired;
- the app or the machine restarted and the timer was gone;
- the weekly quota ran out;
- it is waiting on a permission prompt that nobody is looking at.

From outside, a stopped session looks exactly like a session with nothing to do.

## Two kinds of timer

The tool I use has two, and mixing them up caused most of the trouble.

| | Durable scheduled task | Session timer |
|---|---|---|
| Lives in | the app's task list | one session |
| Survives restart | yes | no |
| Expires | no | yes, after about a week |
| Each run | opens a new session, no memory of the last | continues in the same session, with its context |
| Use for | anything that can start cold | work that must keep context or hold a resource, like the screen |

Prefer the durable kind. Use a session timer only when the round needs what the session
already knows or holds.

## What I do

1. **Every session on duty writes a heartbeat** at the end of each round: one file, one
   line, the time and what the round found.

   ```sh
   python3 tools/heartbeat_check.py beat hub/heartbeats/licence-desk "4 threads, 1 draft pushed"
   ```

2. **A register lists what should be alive.** For each heartbeat: the file, the longest
   acceptable silence, and the hours it is on duty. For each session timer: who owns it,
   what it does, and when it expires ([example](../examples/hub/timers.json)). Whoever
   creates or re-creates a timer edits their own line.

3. **The dispatcher checks on its own timer**, every couple of hours, and in the same
   round sweeps the [relay outbox](relay-via-files.md). The silence limit is a bit more
   than one missed round, not exactly one.

   ```
   $ python3 tools/heartbeat_check.py check hub/timers.json
   !! heartbeat stale    licence-desk  (last beat 131 min ago, limit 100)
      timer     ok       dispatcher: heartbeat check + relay sweep  (expires 2026-01-16 (6d left))
   !! timer     expiring licence-desk: inbox sweep, hourly  (expires 2026-01-12 (2d left))
   2 problem(s)
   ```

4. **A durable keep-alive task runs twice a day.** It tells the dispatcher to do two
   things: confirm its own checking timer still exists, and read the register for timers
   that expire within two days or heartbeats that have stopped, then tell those sessions
   to re-create them. The durable task is what guards the expiring ones.

5. **One-off timers go in the register too**, with what happened when they fired: "fired
   10:58, draft was not ready, picked up in the next round". Otherwise a one-off that
   misfired is invisible.

6. **The machine itself is watched from outside.** A small probe on another network
   notices when the host has been unreachable for a quarter of an hour and sends one
   message; it sends one more when the host is back. Nothing on the host can report that
   the host is down.

## What went wrong

- **Session timers expire quietly.** There is no error, because expiry is by design. A
  daily summary that nobody had cancelled simply stopped arriving after a week. Hence the
  register with dates.
- **A restart wipes them all.** After any restart of the app or the host, the first job
  is to walk the register and re-create.
- **The watcher shares a fate with the watched.** When the weekly quota ran out, the desk
  patrol stopped for hours. A dispatcher session that checks heartbeats is on the same
  budget. That is why the checker in this repository is a plain script with an exit code:
  it can run from cron, and an agent is only needed to act on what it finds.
- **Timers fire late.** Session timers in my setup ran up to half an hour after their
  nominal time. Do not schedule to the minute, and set silence limits with slack.
- **The host was in the wrong time zone.** After moving to a new always-on machine, the
  system scheduler was on a different time zone and every job ran hours early.
  Check the clock and the zone before trusting any schedule on a new host.
- **Two hosts, both on duty.** During that move, background services ran on the old and
  the new machine at once. Two copies of the same bot poller fight over the connection and
  both fail. Services run on exactly one host: the old one gives
  up the role first, then the new one takes it, and a check script looks for duplicates
  afterwards.
- **A new session per run fills the sidebar.** Durable tasks open a fresh session every
  time. After a week there are dozens of identical ones. Archive finished runs and keep
  the latest of each.
- **Night-time false alarms.** The desk is off overnight. A checker without
  quiet hours reports it as dead every night, and a checker that cries wolf stops being
  read. The register has an `active` window, and the session gets one full interval after the
  window opens before it counts as late.

## Copy this

For a session on duty:

```markdown
## Your round

You run every hour during your active window.
1. Do the round (see below).
2. Last step, every time, even if there was nothing to do:
   `python3 tools/heartbeat_check.py beat hub/heartbeats/<your-name> "<one line: what you found>"`
3. If you created or re-created your timer, update your line in `hub/timers.json` with
   the new expiry date.
Do not message the dispatcher to say the round is done. The heartbeat is the message.
```

For the dispatcher, see [`templates/scheduled-task-prompt.md`](../templates/scheduled-task-prompt.md).
