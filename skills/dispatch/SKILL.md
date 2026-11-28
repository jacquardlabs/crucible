---
name: dispatch
description: Point workers at many items at once. Takes tracker items, error links, questions, or a list of work; files any that are not yet items, classifies each, holds new work when too much already waits on you, and starts one worker per item in its own workspace.
argument-hint: "<items: refs, URLs, or one per line>"
---

# crucible: dispatch

Start one worker per item and return. Nothing comes back to this session; workers
report through stop cards that `/crucible:inbox` collects.

Read `${CLAUDE_PLUGIN_ROOT}/reference/bindings.md` and
`${CLAUDE_PLUGIN_ROOT}/reference/routes.md` first.

`J` means `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/journal.py add --dir ${CLAUDE_PLUGIN_DATA} --repo <owner/name> --item <item ref>`.

## 1. Make every input an item

The input is `$ARGUMENTS`: tracker refs, URLs (an error-monitor issue, a PR), or plain
lines of work. For each input that is not already a tracker item, create one whose body
holds everything the input carried (the text, the link, any error detail you can
fetch). A worker reads only its item.

## 2. Classify

Give each item one kind from `routes.md` and add its `crucible:<kind>` label.

- An item a developer would finish in under a day is not a deliverable on its own.
  Group it with related small items in the same area into one `sweep`, and say which
  you grouped.
- An item that needs more than one acceptance check is an `initiative`.
- An item that fits no kind is left alone; say why.

Show the classified list before starting anything. Start without asking unless a
classification is a guess; then ask about only the guesses.

## 3. Hold when you are the bottleneck

Count what waits on the human now: tracker items marked waiting on me, plus PRs
awaiting their review. If the count is above 5, start nothing new. Report the count,
list the oldest three, and run `J --event hold --field waiting=<count>` once per held
item. Starting more work does not make review faster.

## 4. Check overlap

For each new item, compare its likely area (named paths or modules in its body) with
items already in flight (open, labeled `crucible:*`, not waiting on me). When two would
edit the same files, start the older one and tell the user which you held and why.

## 5. Start the workers

For each item, start a worker through the bound runner with the prompt
`/crucible:work <item ref>`, as `bindings.md` shows. Start at most 4 per batch; when
there are more, start the next batch in the same turn after the first returns.

After each start: `J --event dispatch --field kind=<kind> --field worker=<workspace id>`.

## 6. Report

One line per item: ref, kind, and the workspace started (or why it was held). Then
end. Do not watch the workers.
