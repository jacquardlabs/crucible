# Sizing

crucible assumes an AI-native organization. The unit a worker takes is a
deliverable, not a story a developer would have finished in half a day. Agents
over-decompose by habit; these rules are the brake.

## A deliverable

- One capability a user or operator would notice, stated as an outcome in one line.
  "Google Ads at parity with Meta Ads" is one deliverable.
- One acceptance check that can be run: a parity matrix, acceptance tests, or eval
  thresholds. If it needs two acceptance checks, it is two deliverables.
- One PR, unless a split below applies.

## Splits

Size alone is never a reason to split. A split must cite one of these, by name:

| Reason | Example |
|---|---|
| `one-way-door` | A schema migration or backfill that must land and settle first |
| `value-sooner` | Read-only reporting wanted before write actions |
| `parallel-seam` | Backend integration and its UI, with no shared files |
| `risk-isolation` | Permission changes held apart from the feature |
| `deploy-order` | Producer before consumer, across services or repos |

## Lint

Before publishing deliverables, check each one. A failure is fixed, not reported.

1. The outcome is one line and names something a user or operator would notice.
2. The acceptance check is runnable as written: a command, a matrix with rows, or
   thresholds with numbers.
3. Every split names a reason from the table.
4. No item is under a day of human effort. Merge it into its neighbor.
5. No item is a layer (only the schema, only the API). Each cuts through every layer
   its outcome needs.

## Inside a deliverable

A worker's own task list lives in its scratch space, never in the tracker. The tracker
holds deliverables and nothing smaller.

## Small things

Related small bugs and findings are grouped by area into one item and fixed as one
sweep PR, not filed and shipped one by one.

## What a large PR owes the reviewer

- The description opens with the acceptance check, filled in.
- Commits follow logical steps; changes are grouped by theme in the description.
- High-risk regions (auth, permissions, IaC, migrations, product prompts, new
  dependencies, public API) are listed by path so review can start there.
- The change ships behind a flag when the code host and runtime allow it, so merging
  is reversible without a revert.
