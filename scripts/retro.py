#!/usr/bin/env python3
"""Read the flow journal and report where the flow is slow, noisy, or leaking.

Deterministic numbers only; the `retro` skill interprets them and proposes edits.

    retro.py --dir DIR [--repo owner/name] [--days 30] [--stale-days 3] [--json]

Standard library only, 3.9-compatible.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import journal  # sys.path must be set first

LANE_COUNTS = ("raised", "verified", "fixed", "declined")


def parse_ts(value: str) -> Optional[datetime]:
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def hours(seconds: float) -> float:
    return round(seconds / 3600, 2)


def summary(values: List[float]) -> Dict[str, float]:
    if not values:
        return {"n": 0}
    return {
        "n": len(values),
        "median_h": hours(statistics.median(values)),
        "max_h": hours(max(values)),
    }


def select(records: Iterable[dict], repo: Optional[str], since: Optional[datetime]) -> List[dict]:
    chosen = []
    for record in records:
        if journal.validate(record):
            continue
        if repo and record.get("repo") != repo:
            continue
        ts = parse_ts(record.get("ts", ""))
        if ts is None or (since and ts < since):
            continue
        chosen.append({**record, "_ts": ts})
    return sorted(chosen, key=lambda r: r["_ts"])


def human_wait(records: List[dict]) -> Dict[str, dict]:
    """Time from a stop card to the human acting on it, by stop kind."""
    stops = {r["card"]: r for r in records if r["event"] == "stop" and r.get("card")}
    waits: Dict[str, List[float]] = defaultdict(list)
    for r in records:
        if r["event"] == "act" and r.get("card") in stops:
            stop = stops[r["card"]]
            waits[stop.get("stop", "?")].append((r["_ts"] - stop["_ts"]).total_seconds())
    return {kind: summary(values) for kind, values in sorted(waits.items())}


def worker_time(records: List[dict]) -> Dict[str, dict]:
    """Time from stage_start to stage_end for the same item and stage."""
    open_stages: Dict[tuple, datetime] = {}
    spans: Dict[str, List[float]] = defaultdict(list)
    for r in records:
        key = (r["repo"], r["item"], r.get("stage"))
        if r["event"] == "stage_start":
            open_stages[key] = r["_ts"]
        elif r["event"] == "stage_end" and key in open_stages:
            spans[str(r.get("stage"))].append((r["_ts"] - open_stages.pop(key)).total_seconds())
    return {stage: summary(values) for stage, values in sorted(spans.items())}


def reviewer_yield(records: List[dict]) -> Dict[str, dict]:
    lanes: Dict[str, Counter] = defaultdict(Counter)
    for r in records:
        if r["event"] != "review":
            continue
        lane = str(r.get("lane", "all"))
        for count in LANE_COUNTS:
            value = r.get(count)
            if isinstance(value, (int, float)):
                lanes[lane][count] += value
        lanes[lane]["runs"] += 1
    report = {}
    for lane, counts in sorted(lanes.items()):
        raised = counts["raised"]
        report[lane] = {
            **{k: counts[k] for k in ("runs", *LANE_COUNTS)},
            "fixed_share": round(counts["fixed"] / raised, 2) if raised else None,
            "declined_share": round(counts["declined"] / raised, 2) if raised else None,
        }
    return report


def sizing(records: List[dict]) -> dict:
    prs = Counter((r["repo"], r["item"]) for r in records if r["event"] == "pr")
    splits = Counter(str(r.get("reason", "none")) for r in records if r["event"] == "split")
    lines = [r["lines"] for r in records if r["event"] == "pr" and isinstance(r.get("lines"), (int, float))]
    return {
        "items_with_prs": len(prs),
        "prs_per_item": dict(Counter(prs.values())),
        "pr_lines_median": statistics.median(lines) if lines else None,
        "split_reasons": dict(splits),
    }


def rework(records: List[dict]) -> dict:
    sent_back = Counter(
        str(r.get("stage", "?")) for r in records if r["event"] == "act" and r.get("verdict") == "changes"
    )
    capped = sum(1 for r in records if r["event"] == "review" and r.get("round_cap_hit") is True)
    return {"sent_back_by_stage": dict(sent_back), "round_cap_hits": capped}


def outcomes(records: List[dict]) -> dict:
    return dict(Counter(str(r.get("result", "?")) for r in records if r["event"] == "outcome"))


WORKER_STALL = ("dispatch", "stage_start", "hold")
HUMAN_WAIT = ("stop",)


def stalled(records: List[dict], now: datetime, stale: timedelta, kinds: Tuple[str, ...]) -> List[dict]:
    """Items whose last event is one of `kinds` and older than the stale window.

    WORKER_STALL: a worker was started, or held, and nothing followed. Restart or drop.
    HUMAN_WAIT: a card is waiting on the human. Not a restart; the human is the queue.
    """
    last: Dict[tuple, dict] = {}
    for r in records:
        last[(r["repo"], r["item"])] = r
    found = []
    for (repo, item), r in sorted(last.items()):
        if r["event"] in kinds and now - r["_ts"] > stale:
            found.append(
                {
                    "repo": repo,
                    "item": item,
                    "last_event": r["event"],
                    "stage": r.get("stage"),
                    "age_h": hours((now - r["_ts"]).total_seconds()),
                }
            )
    return found


def report(records: List[dict], now: datetime, stale: timedelta) -> dict:
    return {
        "events": len(records),
        "items": len({(r["repo"], r["item"]) for r in records}),
        "human_wait": human_wait(records),
        "worker_time": worker_time(records),
        "reviewers": reviewer_yield(records),
        "sizing": sizing(records),
        "rework": rework(records),
        "outcomes": outcomes(records),
        "holds": sum(1 for r in records if r["event"] == "hold"),
        "stalled": stalled(records, now, stale, WORKER_STALL),
        "waiting_long": stalled(records, now, stale, HUMAN_WAIT),
    }


def markdown(data: dict) -> str:
    out = [f"# crucible retro: {data['events']} events across {data['items']} items", ""]
    sections = (
        ("Waiting on you (by stop kind)", data["human_wait"]),
        ("Worker time (by stage)", data["worker_time"]),
        ("Reviewer yield (by lane)", data["reviewers"]),
        ("Sizing", data["sizing"]),
        ("Rework", data["rework"]),
        ("Outcomes", data["outcomes"]),
    )
    for title, body in sections:
        out += [f"## {title}", "```json", json.dumps(body, indent=2, sort_keys=True), "```", ""]
    for key, title in (("stalled", "Stalled workers"), ("waiting_long", "Cards waiting on you")):
        out += [f"## {title} ({len(data[key])})"]
        out += [
            f"- {s['repo']} {s['item']}: {s['last_event']} at {s['stage']}, {s['age_h']}h ago"
            for s in data[key]
        ] or ["- none"]
        out.append("")
    out += [f"Backpressure holds: {data['holds']}"]
    return "\n".join(out) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", required=True, help="data directory, normally ${CLAUDE_PLUGIN_DATA}")
    parser.add_argument("--repo")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--stale-days", type=float, default=3)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    now = datetime.now(timezone.utc)
    since = now - timedelta(days=args.days) if args.days > 0 else None
    records = select(journal.read(args.dir), args.repo, since)
    data = report(records, now, timedelta(days=args.stale_days))
    if args.json:
        print(json.dumps(data, indent=2, sort_keys=True, default=str))
    else:
        sys.stdout.write(markdown(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
