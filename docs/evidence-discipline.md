# Evidence discipline

## The problem

Agents report in one register. "Fixed the checkout bug" can mean any of:

- I edited the file.
- I edited the file and the tests pass.
- It is deployed.
- A customer just bought something through it.

To the agent these feel like the same statement. To a business they are four different
facts, and only the last one pays.

## What I do

One paragraph in the entry file, repeated wherever it matters:

> Changed ≠ tested ≠ deployed ≠ the business event happened.
> A process is running ≠ the feature works.
> HTTP 200 ≠ the chain works end to end.
> Delivered ≠ read ≠ acted on.
> Do not write "verified" for a command you did not run.

In practice:

- **Every claim in a receipt carries its level** ([receipts](receipts.md)).
- **Each level has a named check.** Tested: the full suite, and its exit code. Deployed:
  the live version identifier matches the commit. Works: the real path, driven from
  outside, as a user would.
- **Gate on exit codes, not on reading output.** "Push only if the full test run exited 0"
  is a rule a session can follow. "Push if the tests look fine" is not.
- **Probe the chain, not the front door.** For the licence server that means: issue a
  test licence, activate it from a clean client, see the activation in the ledger.
  Fetching the home page proves the home page.
- **Acceptance repeats the check that matters**, from a different session.
- **Say what you did not check.** A plain "not tested on mobile" is worth more than a
  confident paragraph.

## What went wrong

These are the cases that produced the rules above, rewritten for the example shop.

- **200 on the front page, errors on every download.** A deploy went out from a fresh
  checkout. The site came up and the home page returned 200. The downloadable installers
  had never been in version control, so the fresh checkout did not have them, and every
  download link returned an error. Now a new checkout gets the release folder copied in
  before any deploy, and checking that site means downloading a file.
- **A backup job that reports success with nothing at the destination.** "The job ran"
  and "there is a backup" are different claims. The check has to ask the destination
  whether the file is there, not ask the job how it feels.
- **Pages return 200 while the background job has stopped.** A service can keep serving
  its pages long after the task that refreshes its data has stalled. Health is the age
  of the newest data, not the status code.
- **"I ran the script to see what it does."** A session ran a small notifier script with
  `--help` to learn its flags. The script had no argument parser, so any invocation sent
  a real message, and one went out. Rule: read a script's source before running it, and
  run anything that sends with its dry-run flag first.
- **Testing against production mail.** Trying a sign-up flow should not send real mail
  from the live sender. Tests run in a preview environment; the live path is checked with
  the mail provider's black-hole address.
- **Delivered is the provider's word.** It says the message was accepted. It says nothing
  about read, and "read" says nothing about "bought". Reports use the word that is true.

## Copy this

```markdown
## Evidence

Changed ≠ tested ≠ deployed ≠ the business event happened.
A running process ≠ a working feature. HTTP 200 ≠ the chain works. Delivered ≠ read.

- State the level of every claim: changed / tested / deployed / observed.
- "Tested" means the full suite exited 0. Push only then.
- "Deployed" means the live version identifier matches your commit. Say how you read it.
- "Works" means you drove the real path from outside (for this project: <the probe>).
- Read a script before you run it. Anything that sends messages or moves data is run with
  its dry-run flag first.
- Never write "verified" for something you did not run. Write "not verified" and why.
```
