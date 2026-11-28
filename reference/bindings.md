# Bindings

crucible's skills name capabilities, never vendors. A repo binds each capability to a
tool in one table in its `CLAUDE.md`, under the heading `## crucible bindings`:

```markdown
## crucible bindings

| Capability | Tool | How to reach |
|---|---|---|
| tracker | GitHub Issues | `gh` |
| code host | GitHub | `gh` |
| runner | Orca | `orca` CLI |
| me | @handle | the tracker user crucible assigns stops to |
```

Read that table first. A missing row falls back to the default below. If a required
capability has no row and no usable default, say which one and stop.

| Capability | Required by | Default when unbound |
|---|---|---|
| tracker | dispatch, inbox, scope, work, retro | GitHub Issues through `gh`, when the repo's remote is on GitHub |
| code host | dispatch, inbox, work | GitHub through `gh` |
| runner | dispatch, inbox | Orca, when `orca` is on PATH; otherwise none |
| me | dispatch, inbox, work | `@me` on GitHub |

To add or change a binding, edit that table. Offer to write it the first time a
skill falls back to a default, with the defaults filled in. It is the only
configuration crucible writes in a repo, and only with the user's yes.

**Item refs** are written one way everywhere, so the journal can join on them: `#<n>`
on GitHub, the tracker's own identifier elsewhere (`ENG-123`).

## Operations

Every tracker and code host must support these. Use the bound tool's own means: a
CLI, an MCP server, or an API. The GitHub defaults are given.

| Operation | GitHub default |
|---|---|
| Read an item with its comments | `gh issue view <n> --comments --json number,title,body,labels,assignees,comments,state` |
| Create a sub-item | `gh issue create --title ... --body-file ...`, body starting `Parent: #<n>` |
| Comment | `gh issue comment <n> --body-file <file>` |
| Mark waiting on me | `gh issue edit <n> --add-label needs-you --add-assignee <me>` |
| Clear waiting | `gh issue edit <n> --remove-label needs-you` |
| List waiting on me | `gh issue list --label needs-you --state open --json number,title,url,updatedAt` |
| PRs awaiting my review | `gh pr list --search "review-requested:@me" --json number,title,url,headRefName` |
| PR state for an item | `gh pr list --search "<n> in:body" --state all --json number,state,reviewDecision,mergedAt,url` |
| PR reviews and review comments | `gh pr view <pr> --json reviews,comments` and `gh api repos/<owner/name>/pulls/<pr>/comments` |
| Who wrote a comment | The `author.login` field in the JSON above; compare it with the bound `me` |

Create the `needs-you` label once if the repo lacks it:
`gh label create needs-you --color FBCA04 --description "Waiting on a human (crucible)"`.

## Runner

The runner starts one worker per item in its own workspace and returns. Nothing comes
back to the caller: a worker reports by leaving a stop card on its item.

Orca:

```text
orca worktree create --repo path:<repo root> --name <slug> --no-parent \
  --agent claude --prompt "/crucible:work <item ref>" [--issue <n> | --linear-issue <id>] --json
```

`<slug>` is short and unique: the item number plus two or three words. Record the
`worktreeId` from the JSON in the dispatch journal event.

With no runner bound, print the same prompt for each item and tell the user to start
each in a new session in its own worktree.

## What never goes in the repo

Work state, proposals, task lists, spike briefs, stop cards, and audit findings live
in the tracker. What a change did lives in its PR description. Worker scratch lives in
the plugin's data directory, under `scratch/`. The only repo files crucible writes are
code, tests, the bindings table, and ADRs for one-way-door decisions.
