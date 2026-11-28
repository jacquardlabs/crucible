# crucible

A principal engineer's AI-native delivery flow, as a Claude Code plugin.

One engineer can now point a dozen agents at a dozen problems. The bottleneck moves
to the human: remembering which agent is at which step, what each needs, and what
comes next. crucible holds the flow so you don't. You dispatch work, you read one
inbox, and every agent stops only where your judgment is needed.

It also pushes back on the habit agents have of cutting work into half-day stories
and a PR each. The unit here is a deliverable, such as "Google Ads at parity with Meta
Ads": one outcome, one runnable acceptance check, one PR unless a split names its
reason.

## Sixty seconds

```text
/plugin marketplace add jacquardlabs/marketplace
/plugin install crucible@jacquardlabs-marketplace

/crucible:dispatch #41 #42 "Google Ads at parity with Meta Ads" https://sentry.io/...
/crucible:inbox                          # what waits on you; advances what you acted on
/crucible:scope #50                      # cut an initiative into deliverables
/crucible:tech-spike "queue or stream for the ingest fan-out?"
/crucible:retro --days 30                # how the flow itself is doing
```

Installing crucible installs [gauntlet](https://github.com/jacquardlabs/gauntlet)
(review) and [exorcist](https://github.com/jacquardlabs/exorcist) (simplification),
which every build runs. Needs `python3` 3.9+, and `gh` for the GitHub defaults.

## How a day runs

1. **Dispatch.** Hand `/crucible:dispatch` any mix of issues, error links, questions,
   and plain lines of work. It files what isn't an item yet, classifies each, groups
   small related fixes into one sweep, and starts one worker per item in its own
   workspace. When more than 5 things already wait on you, it starts nothing and says
   why: more work in flight does not make review faster.
2. **Work.** Each worker runs one stage, then stops with a card on its item: approve a
   document, review a PR, decide between options, or do something only you can do.
   Every card says what was done, what the worker recommends, the one action it needs
   from you, and what happens after.
3. **Inbox.** `/crucible:inbox` lists every waiting card, oldest first. Act where you
   already work: approve or request changes on the PR, reply on the item. The next
   `inbox` run sees what you did and starts the next stage.

| Item | Stages | Your stops |
|---|---|---|
| Initiative | scope, fan-out | Approve the cut |
| Deliverable | acceptance, build | Approve the acceptance check; review the PR |
| Bug or sweep | fix | Review the PR |
| Question | spike | Decide |

A build implements against the acceptance check, runs the tests, runs
`/gauntlet:review` (fixing what's real, listing what's declined, at most 3 rounds),
runs `/exorcist:exorcise` against the item's outcome, and opens one PR.

## Nothing transient in your repo

Work state, proposals, spike briefs, and stop cards live in your tracker. What a
change did lives in its PR. The only repo files crucible writes are your code and
tests, one bindings table in `CLAUDE.md`, and ADRs for one-way-door decisions.

## Capabilities, not vendors

Skills ask for a tracker, a code host, and a runner, never a product. Bind them once
in the repo's `CLAUDE.md`:

```markdown
## crucible bindings

| Capability | Tool | How to reach |
|---|---|---|
| tracker | GitHub Issues | `gh` |
| code host | GitHub | `gh` |
| runner | Orca | `orca` CLI |
| me | @handle | the tracker user crucible assigns stops to |
```

Unbound, they default to GitHub through `gh` and Orca when `orca` is on PATH. With no
runner, dispatch prints each worker's prompt for you to start in its own session. See
[reference/bindings.md](reference/bindings.md).

## The flow diagnoses itself

Every dispatch, stage, review round, and stop is journaled as one line of JSON in the
plugin's data directory, outside every repo: identifiers and numbers, never code.
Stops can't go unrecorded, because the script that renders a card is the one that
journals it. `/crucible:retro` reads the journal and answers where time goes (workers
or waiting on you), which review lanes earn their cost, whether work is cut too small
or too large, and what stalled, then proposes edits. It changes nothing on its own.

The journal lives in `~/.claude/plugins/data/` and is removed when you uninstall the
plugin.

## Status

0.x and unmeasured. `dispatch` and `inbox` have not yet run against a real backlog;
the first `retro` reports will say whether the sizing rules and the hold limit of 5
are right.

## License

MIT
