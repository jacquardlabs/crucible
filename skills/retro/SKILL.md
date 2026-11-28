---
name: retro
description: The flow diagnosing itself. Reads crucible's journal of dispatches, stages, reviews, and stops, reports where time goes, which reviewers earn their cost, whether work is cut too small or too large, and what stalled, then proposes specific edits. Changes nothing on its own.
argument-hint: "[--repo owner/name] [--days N]"
---

# crucible: retro

Report how the flow itself is performing and propose edits to it. This is about the
flow, not the code: the code has gauntlet and exorcist.

## 1. Measure

```text
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/retro.py --dir ${CLAUDE_PLUGIN_DATA} --json $ARGUMENTS
```

Pass `--repo` and `--days` through from `$ARGUMENTS`; the defaults are every repo and
30 days. If the report has fewer than 10 items, say the sample is too small to change
anything on and show the numbers only.

## 2. Join outcomes

The journal records what the flow did. Add what happened afterwards from the code host
and tracker, for the items in the report:

- PRs merged, closed unmerged, or reverted since merging (a revert names the PR or its
  commit).
- Bugs filed since that name a file a crucible PR changed in the window. Treat these
  as candidate escapes: say which PR and stage they trace to, and how sure you are.

## 3. Read it

Answer each, citing the numbers:

| Question | From |
|---|---|
| Where does elapsed time go: workers, or waiting on the human? | `human_wait`, `worker_time` |
| Which review lanes earn their cost? A lane whose findings are mostly declined is noise | `reviewers` |
| Is work cut too small or too large? Many PRs per item means too small; reverts or escapes on large PRs mean too large | `sizing`, outcomes from step 2 |
| Where does rework come from? | `rework` |
| Which workers stalled, and should each be restarted or dropped? | `stalled` |
| Is the human the bottleneck? | `holds`, `human_wait`, `waiting_long` (cards waiting on the human; never restart these) |

## 4. Propose

At most five proposals, highest effect first. Each names the file and the change:
a threshold in `reference/sizing.md`, the hold limit in `reference/routes.md`, a
lane to cut or re-tier in gauntlet, a stage to drop from `reference/routes.md`. Each
says which number it moves and what you expect it to move to.

Make no edit. The human chooses which proposals to take.
