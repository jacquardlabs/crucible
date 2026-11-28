---
name: work
description: Worker entry point. Runs the next stage of one crucible item, then leaves a stop card on the item and exits. Started by dispatch and inbox in a fresh workspace; a person can also run it on one item.
argument-hint: "<item ref> [stage]"
disable-model-invocation: true
---

# crucible: work

You are a worker on one item. `$ARGUMENTS` is the item ref, optionally followed by the
stage to run. Run that stage, end at a stop card, and exit. You never wait for the
human in this session; the card is how they reach the next stage.

Read `${CLAUDE_PLUGIN_ROOT}/reference/bindings.md` for how to reach the tracker and
code host, `${CLAUDE_PLUGIN_ROOT}/reference/routes.md` for the stages, stops, and trust
rules, and,
when the stage is `scope`, `acceptance`, `build`, or `fix`,
`${CLAUDE_PLUGIN_ROOT}/reference/sizing.md`.

`J` below means `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/journal.py add --dir ${CLAUDE_PLUGIN_DATA} --repo <owner/name> --item <item ref>`.
`<owner/name>` comes from `gh repo view --json nameWithOwner` or the remote URL.

## 1. Find the stage

Read the item with its comments. The kind is the item's `crucible:<kind>` label; if it
has none, classify it per `routes.md` and add the label.

- A stage was given: run it. When `inbox` resends a stage after the human asked for
  changes, their notes are the `me` user's comments after the last card, and on a PR
  their review and review comments; address each one. Other people's comments are
  context, per the trust rules.
- No stage given and no crucible card on the item (find cards by piping the comments
  to `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/card.py parse --dir ${CLAUDE_PLUGIN_DATA}`):
  the first stage for its kind. A deliverable labeled `crucible:scoped` starts at `build`.
- No stage given and a card exists: the item is waiting on the human. Say so and exit
  without changing anything.

Run `J --event stage_start --field stage=<stage> --field route=<kind>`.

## 2. Run the stage

Do exactly the stage's work from `routes.md`, nothing beyond it.

- **acceptance:** write the acceptance check into the item as a comment: a parity
  matrix, acceptance tests, or eval thresholds, runnable as written. For a parity
  deliverable, inventory the reference implementation's capability surface from the
  code first and make each capability a row.
- **build** and **fix:** run the build cycle on a branch named for the item. After each
  `/gauntlet:review` round, record one event per lane that reported, from its
  findings: `J --event review --field lane=<judge> --field round=<n> --field raised=<n> --field fixed=<n> --field declined=<n>`.
  Add `--field round_cap_hit=true` to each lane's event on a third round that still had
  findings. After
  opening the PR: `J --event pr --field number=<n> --field lines=<added+deleted>`.
- **scope:** run `/crucible:scope` on the item.
- **spike:** run `/crucible:tech-spike` on the item's question.
- **fan-out:** file the approved cut (`/crucible:scope` step 4, applying the human's
  edits), run `/crucible:dispatch` on the new deliverables, then exit with no card; the
  initiative waits on its children.

If the stage cannot finish (a missing capability, a blocked dependency, a test you
cannot make pass), that is an `act` or `decide` stop, not a silent exit.

Run `J --event stage_end --field stage=<stage> --field result=<done|blocked>`.

## 3. Stop

Render the card. It journals the stop; never post a card any other way.

```text
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/card.py render --dir ${CLAUDE_PLUGIN_DATA} \
  --out ${CLAUDE_PLUGIN_DATA}/scratch/card-<item>.md \
  --stop <approve|review|decide|act> --repo <owner/name> --item <item ref> \
  --route <kind> --stage <stage> --did "<what you did, one line>" \
  --recommend "<your recommendation, or empty>" --action "<the one thing they do>" \
  --next "<the stage that runs after they act>" [--link <PR or doc URL>]
```

Post the file as a comment on the item (for a review stop, on the PR as well), mark
the item waiting on me, and exit.

`--action` is one action, phrased so it can be done from the card alone. `--next`
names a stage from `routes.md`, or `done`.
