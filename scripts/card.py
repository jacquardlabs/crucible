#!/usr/bin/env python3
"""Render a stop card and journal the stop. The only way a crucible worker stops.

A worker that needs the human runs `card.py render`, posts the printed markdown
to the tracker item (or PR) it is working, sets the item's waiting state, and
exits. Because rendering is what journals the stop, a stop cannot go unrecorded.

The card ends in a hidden marker that `card.py parse` reads back, so `inbox` can
tell which stop an item is waiting on and what follows it without any ledger.

    card.py render --dir DIR --stop review --repo owner/name --item '#12' \
        --route deliverable --stage build --did "..." --recommend "..." \
        --action "..." --next "..." [--link URL]
    card.py parse < comment-or-file.md

Standard library only, 3.9-compatible.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from pathlib import Path
from typing import List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import journal  # sys.path must be set first

STOPS = {
    "approve": "Approve",
    "review": "Review",
    "decide": "Decide",
    "act": "Act",
}
MARKER = re.compile(r"<!--\s*crucible:card\s+(\{.*?\})\s*-->", re.DOTALL)


def render(
    *,
    stop: str,
    repo: str,
    item: str,
    route: str,
    stage: str,
    did: str,
    recommend: str,
    action: str,
    next_step: str,
    link: Optional[str] = None,
    card_id: Optional[str] = None,
) -> tuple:
    if stop not in STOPS:
        raise ValueError(f"unknown stop {stop!r}; expected one of {', '.join(STOPS)}")
    for name, value in (("did", did), ("action", action), ("next", next_step)):
        if not value.strip():
            raise ValueError(f"--{name} is required")
    card_id = card_id or uuid.uuid4().hex[:12]
    marker = {
        "card": card_id,
        "stop": stop,
        "item": item,
        "repo": repo,
        "route": route,
        "stage": stage,
        "next": next_step,
    }
    lines = [
        f"**crucible · {STOPS[stop]}** · {route} · {stage}",
        "",
        f"**Done:** {did.strip()}",
    ]
    if recommend.strip():
        lines.append(f"**Recommendation:** {recommend.strip()}")
    lines.append(f"**Your action:** {action.strip()}")
    if link:
        lines.append(f"**Where:** {link}")
    lines.append(f"**After you act:** {next_step.strip()}")
    lines += ["", f"<!-- crucible:card {json.dumps(marker, sort_keys=True)} -->"]
    return "\n".join(lines) + "\n", marker


def parse(text: str) -> Optional[dict]:
    """The last card marker in the text, or None."""
    markers = [_load(match.group(1)) for match in MARKER.finditer(text)]
    valid = [m for m in markers if m is not None]
    return valid[-1] if valid else None


def _load(raw: str) -> Optional[dict]:
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    r = sub.add_parser("render", help="print a card and journal the stop")
    r.add_argument("--dir", required=True, help="data directory, normally ${CLAUDE_PLUGIN_DATA}")
    r.add_argument("--stop", required=True, choices=sorted(STOPS))
    r.add_argument("--repo", required=True)
    r.add_argument("--item", required=True)
    r.add_argument("--route", required=True)
    r.add_argument("--stage", required=True)
    r.add_argument("--did", required=True)
    r.add_argument("--recommend", default="")
    r.add_argument("--action", required=True)
    r.add_argument("--next", required=True, dest="next_step")
    r.add_argument("--link")
    r.add_argument("--out", help="write the card here instead of stdout")

    sub.add_parser("parse", help="read the last card marker from stdin")

    args = parser.parse_args(argv)
    if args.command == "parse":
        marker = parse(sys.stdin.read())
        if marker is None:
            return 1
        print(json.dumps(marker, sort_keys=True))
        return 0

    try:
        text, marker = render(
            stop=args.stop,
            repo=args.repo,
            item=args.item,
            route=args.route,
            stage=args.stage,
            did=args.did,
            recommend=args.recommend,
            action=args.action,
            next_step=args.next_step,
            link=args.link,
        )
        journal.append(
            args.dir,
            {
                "event": "stop",
                "repo": args.repo,
                "item": args.item,
                "card": marker["card"],
                "stop": args.stop,
                "route": args.route,
                "stage": args.stage,
            },
        )
    except ValueError as exc:
        print(f"card: {exc}", file=sys.stderr)
        return 2
    if args.out:
        out = Path(args.out).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(args.out)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
