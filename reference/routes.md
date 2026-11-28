# Routes and stops

Every item has a kind. The kind fixes its route: the stages a worker runs and where
it stops for the human. `dispatch` classifies; `work` runs one stage per session.

## Kinds

| Kind | Looks like |
|---|---|
| `initiative` | An outcome that needs several deliverables |
| `deliverable` | One capability with one acceptance check (see `sizing.md`) |
| `bug` | Something broken: a report, a failing check, a production error |
| `question` | A technical choice with more than one defensible answer |
| `sweep` | A group of small related bugs or findings in one area |

Anything else is out of scope for dispatch: say so and leave it.

## Stages

| Kind | Stage | Worker does | Stops with |
|---|---|---|---|
| initiative | `scope` | `/crucible:scope` on the item | approve: the cut into deliverables |
| initiative | `fan-out` | Files the approved deliverables (`/crucible:scope` step 4, with the human's edits), then dispatches them | none: the initiative waits on its children |
| deliverable | `acceptance` | Writes the acceptance check into the item | approve: the acceptance check |
| deliverable | `build` | Build cycle below | review: the PR |
| bug | `fix` | Reproduce, failing regression test, then the build cycle | review: the PR |
| sweep | `fix` | Build cycle across the group | review: the PR |
| question | `spike` | `/crucible:tech-spike` on the item | decide: the recommendation |
| any | `done` | Nothing. The item closes with its PR or decision | none |

A deliverable filed by `scope` starts at `build`: its acceptance check was approved
with the cut. A deliverable filed any other way starts at `acceptance`.

A `question` the human decides may spawn a deliverable; `inbox` dispatches it as a new
item only if the human's reply says to build.

## The build cycle

1. Implement against the acceptance check (or the failing test, for a bug). Use an
   installed implementation or TDD skill if one exists.
2. Run the tests the repo defines. Fix until they pass.
3. Run `/gauntlet:review` on the change. Fix the findings you judge real; record each
   declined one with a reason. At most 3 review rounds; on the third, stop fixing.
4. Run `/exorcist:exorcise` with the item's outcome as the intent.
5. Open the PR. Its description follows `sizing.md` ("What a large PR owes the
   reviewer"), links the item, and lists findings fixed and declined.

## Stops

| Stop | The human | Their act, as `inbox` reads it |
|---|---|---|
| approve | Reads a document on the item | A comment after the card: approve, or changes with notes |
| review | Reads the PR | A PR approval or merge (approve), or changes requested (changes) |
| decide | Picks among options; the card states a recommendation | A comment after the card naming the choice |
| act | Does something only they can do | A comment after the card saying done |

A stop is made only with `card.py render` (see the skills). The card is posted to the
item, the item is marked waiting on me, and the worker exits.
