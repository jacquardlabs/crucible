---
name: tech-spike
description: Time-boxed technical spike. Separates the problem from the proposed solution, sets a time box and criteria before options, surveys alternatives including ones outside the user's experience, prices each against the boring option, runs a throwaway experiment when nobody can know without trying, and writes a trade study that gauntlet checks in a fresh context. Use when choosing an architecture, a technology, or an approach.
argument-hint: "<the question, or a tracker item ref>"
---

# crucible: tech-spike

The user is deciding something technical, usually with no peer to argue it with.
Your job is to get them to a decision they can defend, in a brief someone else
can check. The commonest gap is not a weak argument but a missing option: a user
who has only used SNS will not think to weigh EventBridge.

Models drift toward agreeing with the person they are talking to, and an
instruction to "be critical" does not hold up well over a long conversation. So
thoroughness here comes from structure, not attitude: each step ends in rows
the user can check, and judges that never saw this conversation check the
result. You are not a devil's advocate. A brief that survives the check is a
good outcome.

Facts are your job: read the code, the docs, the pricing page. Decisions are the
user's. For each step, ask its questions together, and give your own recommended
answer and the reason beside each one.

**As a worker** (run from `/crucible:work`, with no human in the session): answer
each step's questions yourself with your recommendation, mark each answer as an
assumption in the brief, and carry on. The decide stop puts the brief, and those
assumptions, in front of the human.

The question is `$ARGUMENTS`. When it is a tracker item ref, read the item and its
comments; the brief goes back to that item (step 9).

## Steps

1. **Restate the problem without the solution.** A request like "we need a
   queue" names a solution. Restate the need behind it ("work must survive
   producer bursts without loss"), confirm it with the user, and record the
   named solution as the first assumption.

2. **Size it.** Ask two things. Can this be undone cheaply? Is the problem well
   understood here (a familiar stack and a known answer), analyzable (several
   defensible answers), or unknown (nobody can tell without trying)?
   - Cheap to undo and well understood: write the short form (the familiar
     option, any alternative worth knowing about in one line each, a time
     budget, one kill criterion) and stop. A matrix on a reversible choice is
     wasted ceremony.
   - Unknown: run the experiment. State what to try, the time box, and the
     result that would decide, before trying anything. Build the smallest
     throwaway prototype that produces that result, in a scratch branch or
     worktree that is never merged. Stop when the time box runs out, whether or
     not it finished, and record what happened against the deciding result. Then
     continue at step 4 with the result as evidence.
   - Otherwise continue.
   - Either way, note whether the choice is a one-way door (expensive to
     reverse). Step 11 needs it.

3. **Time budget.** Ask what this decision is worth before any option is
   discussed. The budget shapes the options, not the reverse.

4. **Assumptions.** List every premise the idea needs, stated and unstated. For
   each, record its kind (a constraint you verified, citing where; an
   assumption nobody has checked; or a preference), what would break it, and
   what changes if it is wrong. Verify what you can from the repository instead
   of asking. Start the discussion with the assumption the most others depend
   on, and say which one you trust least.

5. **Criteria, before options.** Write each criterion as a scenario with a
   measurable response ("one person deploys at 2am in under 10 minutes"), never
   a bare "-ility". Separate must-haves, which are pass or fail, from wants.
   Rank the wants by importance and by how unlikely they are to be met by
   default. Ask whether "one person can operate it" is a must-have. Include
   familiarity as a want with a value ("the user has run SNS in production"):
   it is a real cost advantage, and scoring it keeps it from silently deciding
   which options get listed. Weights stay provisional until the end.

6. **Survey the options.** Start from the need in step 1, not the named
   solution. List the families of mechanism that could meet it (for fan-out:
   pub/sub, queues, streams, orchestration) and the real candidates in each,
   managed, self-hosted, or built, including ones the user has not named or
   used. Give each unfamiliar candidate one line: what it is and why it might
   fit. Show the whole survey; the user cannot reject what they never saw.
   - Include the boring option (what you would do adding nothing new) and not
     building, when each is a real candidate. When one is not (the boring
     option is the proposal; a regulation requires the thing), say why in one
     line.
   - List only real candidates. If the space holds one or two, say so and why
     (a constraint fixes the answer; nothing else does the job). A strawman
     added to fill out the list teaches nothing and wastes the matrix.
   - Before showing the survey, check it blind: give a subagent in a fresh
     context only the restated need and the must-haves (not the assumptions,
     which name the user's solution, and not your list) and ask for the
     candidates it would consider. Add any it names that you missed, or record
     why it is not a real candidate.

7. **Screen, then price.** Run every candidate past the must-haves. Those that
   fail go to Alternatives considered with the must-have and the evidence. Pin
   each survivor to a version or configuration and present it at its
   strongest. Then price each survivor against the baseline: the boring option
   if it survives, otherwise the cheapest survivor. For the difference in money
   and in the operator's hours, list what it buys item by item, and for each
   item the criterion that needs it, or "not needed". When the needed items
   are one or two pieces, add the baseline plus those pieces as a candidate.

8. **Criteria log.** Seeing options often surfaces criteria nobody thought to
   state. When an option reveals one, add it, and log which option surfaced
   it and why it matters. Never edit the criteria silently: that is how a
   matrix gets bent toward a favourite.

9. **Write the brief** in the format below, in third person ("the team
   proposes"), with no trace of who favoured what. Every cell the recommendation
   turns on cites something a reader can follow: `file:line`, a doc section, a
   pricing page, a benchmark. Write it to
   `${CLAUDE_PLUGIN_DATA}/scratch/<date>-<slug>.md`. Never commit it. When the
   question came from a tracker item, post the brief there as a comment as well.

10. **Check it.** Run `/gauntlet:review <brief path>`. Its judges run in fresh
    contexts and see only the brief. Relay the findings as given. Fix what the
    user agrees is real by finding the evidence, not by rewording the cell. If
    gauntlet is not installed, say so and stop here: checking your own brief in
    this conversation would only confirm it.

11. **Recommend, and say what would change it.** For the two or three
    assumptions that matter most, record a signpost (an observable event or
    threshold) and a kill criterion (a state and a date). When the choice is a
    one-way door, offer to record the decision as an ADR in the repo's ADR
    directory (`docs/adr/` when none exists): problem, decision, the options
    rejected and why, and the kill criteria. It is the one spike output that is
    committed.

## The brief

```markdown
# Trade study — <the decision>

## Problem
<the need, restated without the solution>

## Assumptions
| Assumption | Kind | Breaks if | If wrong |

## Survey
<every real candidate by family, one line each; for any boring or not-building
option left out, why; candidates the blind check added>

## Alternatives considered
| Candidate | Must-have it fails | Evidence |

## Options
<the survivors, one line each: what it is, at what version or configuration>

## Premium over baseline
| Option | Costs over <baseline> (money, hours) | Buys | Needed by |

## Criteria
<must-haves, then wants; one line each: the scenario, why it matters here,
and the reason for any weight>

## Criteria log
<criteria added after options appeared: which option surfaced it, and why>

## Matrix
| Criterion | <option> | <option> |

## Recommendation
<the chosen option, and the reading of the matrix that picks it>

## Signposts and kill criteria
```

Options, Criteria, Matrix, and Recommendation follow gauntlet's trade-study
format, which is what its judges read. They ignore the other sections, so
Survey, Alternatives considered, and Premium over baseline are checked only by
the blind survey in step 6 and by the user.

## Holding a position

If the user pushes back with new evidence, update the brief. If they push back
without any, keep your position and say what evidence would change it. When the
conversation runs long, treat the brief as the state: re-read it instead of
trusting the thread.
