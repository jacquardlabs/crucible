#!/usr/bin/env python3
"""Render a stop card and journal the stop. The only way a crucible worker stops.

A worker that needs the human runs `card.py render --out FILE`, posts FILE to the
tracker item (or PR) it is working, marks the item waiting, and exits. Rendering
is what journals the stop, so a stop cannot go unrecorded.

The card ends in a hidden marker that `card.py parse` reads back, so `inbox` can
tell which stop an item waits on and what follows it, without any ledger. A
marker is trusted only when its card id matches a stop in the journal and its
stages are known ones: anyone who can comment can paste a marker.

    card.py render --dir DIR --stop review --repo owner/name --item '#12' \
        --route deliverable --stage build --did "..." --recommend "..." \
        --action "..." --next done [--link URL] [--out FILE]
        # prints the card, or with --out writes it and prints the path
    card.py parse --dir DIR < comments.md
        # prints the last trusted marker as JSON; exit 1 when there is none

Standard library only, 3.9-compatible.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import journal  # sys.path must be set first

STOPS = {
    "approve": "Approve",
    "review": "Review",
    "decide": "Decide",
    "act": "Act",
}
# The stages in reference/routes.md. A marker naming anything else is not a card.
STAGES = ("scope", "fan-out", "acceptance", "build", "fix", "spike", "done")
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
) -> Tuple[str, Dict[str, str]]:
    did, recommend, action = did.strip(), recommend.strip(), action.strip()
    stage, next_step, item = stage.strip(), next_step.strip(), item.strip()
    if stop not in STOPS:
        raise ValueError(f"unknown stop {stop!r}; expected one of {', '.join(STOPS)}")
    for name, value in (("stage", stage), ("next", next_step)):
        if value not in STAGES:
            raise ValueError(f"--{name} {value!r} is not a stage; expected one of {', '.join(STAGES)}")
    for name, value in (("did", did), ("action", action)):
        if not value:
            raise ValueError(f"--{name} is required")
    marker = {
        "card": card_id or uuid.uuid4().hex[:12],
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
        f"**Done:** {did}",
    ]
    if recommend:
        lines.append(f"**Recommendation:** {recommend}")
    lines.append(f"**Your action:** {action}")
    if link:
        lines.append(f"**Where:** {link}")
    lines.append(f"**After you act:** {next_step}")
    # Escaping ">" keeps any "-->" in a value from closing the comment early.
    payload = json.dumps(marker, sort_keys=True).replace(">", "\\u003e")
    lines += ["", f"<!-- crucible:card {payload} -->"]
    return "\n".join(lines) + "\n", marker


def _load(raw: str) -> Optional[dict]:
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def journaled_cards(data_dir: str) -> Set[str]:
    return {str(r.get("card")) for r in journal.read(data_dir) if r.get("event") == "stop" and r.get("card")}


def parse(text: str, known: Optional[Set[str]] = None) -> Optional[dict]:
    """The last trusted marker in the text, or None.

    Trusted means well-formed, naming known stages, and, when `known` is given,
    carrying a card id the journal recorded as a stop.
    """
    markers = [_load(match.group(1)) for match in MARKER.finditer(text)]
    trusted = [
        m
        for m in markers
        if m is not None
        and m.get("stage") in STAGES
        and m.get("next") in STAGES
        and m.get("stop") in STOPS
        and (known is None or str(m.get("card")) in known)
    ]
    return trusted[-1] if trusted else None


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    r = sub.add_parser("render", help="print a card and journal the stop")
    r.add_argument("--dir", required=True, help="the plugin data directory")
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
    r.add_argument("--out", help="write the card here and print the path")

    p = sub.add_parser("parse", help="read the last trusted card marker from stdin")
    p.add_argument("--dir", required=True, help="the plugin data directory")

    args = parser.parse_args(argv)
    if args.command == "parse":
        marker = parse(sys.stdin.read(), journaled_cards(args.dir))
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
        # Write the card before journaling it: a stop on record must have a card.
        if args.out:
            out = Path(args.out).expanduser()
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text, encoding="utf-8")
        journal.append(
            args.dir,
            {
                "event": "stop",
                "repo": args.repo,
                "item": marker["item"],
                "card": marker["card"],
                "stop": args.stop,
                "route": args.route,
                "stage": marker["stage"],
            },
        )
    except ValueError as exc:
        print(f"card: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"card: could not write the card: {exc}", file=sys.stderr)
        return 2
    if args.out:
        print(args.out)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
