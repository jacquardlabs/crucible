---
name: scope
description: Cut an initiative into deliverable-sized work. Writes the outcome into the tracker item and files each deliverable as a sub-item with one runnable acceptance check, merging anything too small and rejecting any split that names no reason.
argument-hint: "<initiative item ref, or a description>"
---

# crucible: scope

Turn one initiative into the fewest deliverables that each ship on their own. The
default answer is one deliverable; every additional one has to earn its place.

Read `${CLAUDE_PLUGIN_ROOT}/reference/sizing.md` and
`${CLAUDE_PLUGIN_ROOT}/reference/bindings.md` first.

`J` means `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/journal.py add --dir ${CLAUDE_PLUGIN_DATA} --repo <owner/name> --item <initiative ref>`.

## 1. State the outcome

From `$ARGUMENTS` (an item ref, or text to file as a new `crucible:initiative` item),
write one line: what a user or operator can do when this is finished that they cannot
do now. Read the code the outcome touches before going further; a reference
implementation (the existing thing this one must match) changes the cut more than
anything else.

## 2. Cut

Start from a single deliverable covering the whole outcome. Split only where a reason
from `sizing.md` applies, and name it. For each deliverable write:

- **Outcome:** one line.
- **Acceptance:** the check, runnable as written. For parity work, the matrix rows come
  from the reference implementation's capability surface in the code.
- **Areas:** the modules or paths it will touch, so dispatch can check overlap.
- **Depends on:** other deliverables that must merge first, with the split reason.

Run the lint in `sizing.md` over the list and fix every failure before showing it.

## 3. Show the cut

Present the deliverables with their split reasons. Lead with the count, then any split
the user is most likely to question. When the user asks for a finer cut, ask which
split reason it serves; a cut with no reason is not made.

When running as a worker (from `/crucible:work`), do not ask: write the cut into the
item as a comment and let the approve stop carry it to the human.

## 4. File

Interactively, file on the user's approval. As a worker, file nothing now: the
`fan-out` stage runs this step after the human approves the cut.

1. Update the initiative's body with the outcome line and the list of deliverables.
2. Create each deliverable as a sub-item labeled `crucible:deliverable` and
   `crucible:scoped`, its body
   holding outcome, acceptance, areas, and depends-on. Nothing smaller than a
   deliverable goes in the tracker.
3. Record each split: `J --event split --field reason=<reason>` once per split, and
   `J --event split --field reason=none` once when the cut is a single deliverable.
