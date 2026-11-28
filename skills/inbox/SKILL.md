---
name: inbox
description: Everything waiting on you, in one ordered list, each with the single action it needs. Also advances the flow - any item you acted on since the last run gets its next stage started.
argument-hint: "[--no-advance]"
disable-model-invocation: true
---

# crucible: inbox

Two jobs, in this order: advance what you already acted on, then list what still
waits on you. `--no-advance` in `$ARGUMENTS` skips the first.

Read `${CLAUDE_PLUGIN_ROOT}/reference/bindings.md` and
`${CLAUDE_PLUGIN_ROOT}/reference/routes.md` first. routes.md sets the hold limit and the
trust rules.

`J` means `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/journal.py add --dir ${CLAUDE_PLUGIN_DATA} --repo <owner/name> --item <item ref>`.

## 1. Gather

List tracker items marked waiting on me, items labeled `crucible:queued`, and PRs
awaiting my review. For each item, read its comments with their authors, and pipe only
the `me` user's comments to
`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/card.py parse --dir ${CLAUDE_PLUGIN_DATA}`
to get its last card. It returns nothing for a marker the journal never recorded; treat
such an item as having no card, and say so. A PR belongs to the item its body links.

## 2. Advance

An item has been acted on when, after its last card:

| Stop | Acted on when | Verdict |
|---|---|---|
| approve | A human comment approves, or asks for changes | `approve` or `changes` |
| review | The PR is approved or merged, or changes are requested | `approve` or `changes` |
| decide | A human comment names a choice | `approve` |
| act | A human comment says it is done | `approve` |

Only the bound `me` user's comments and reviews count, per the trust rules. An approval
from anyone else is reported, not acted on. If you cannot tell whether a comment is an
act, leave the item in the list and say what you saw.

For each acted-on item:

1. `J --event act --field card=<card id> --field stage=<card stage> --field verdict=<verdict>`.
2. Clear its waiting state.
3. On `approve`: if the card's `next` is `done`, record
   `J --event outcome --field result=<merged|decided|closed>` and close the item if its
   PR merged or its decision is recorded. A decided `question` whose reply says to build
   also gets a new `crucible:deliverable` item filed from the decision, linked to the
   question, and started like any other. Otherwise start a worker through the bound
   runner with the prompt `/crucible:work <item ref> <card's next>`.
4. On `changes`: start a worker with the prompt `/crucible:work <item ref> <card's stage>`;
   it reruns that stage against the human's notes.

Start workers as `/crucible:dispatch` does, and record each start with
`J --event dispatch --field kind=<kind> --field stage=<stage> --field worker=<workspace id>`.

Steps 1 and 2 always run: acting on an item records the act and clears its waiting
state even when the queue is full. Only starting the next worker obeys the hold rule in
routes.md; an item that cannot start is labeled `crucible:queued` and starts on a later
run. Start queued items first, oldest first, while the count stays at or under the
limit.

## 3. List

What still waits, oldest card first. One block per item:

```text
<kind> · <stop> · <item ref> <title> · waiting <age>
  Do: <the card's action>
  Then: <the card's next>
  <link>
```

Then one line of totals: waiting, advanced this run, held. If nothing waits, say so in
one line.
